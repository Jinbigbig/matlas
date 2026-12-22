"""构建流水线：读数据 → 渲染 → 写 GEO 文件 → 红线自检。

刻意保持单趟、无状态、幂等：同样的输入永远产出同样的 HTML，
只有明文变化（数据变了）才会改变输出。
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone

from .config import Config, write_text_safe
from .models import Day, Match
from .render import layout as L
from .render import pages as P
from . import power
from . import seo
from .source.base import DataSource


def _copy_assets(cfg: Config) -> int:
    """把 `assets/`（队徽等静态图）复制到产物目录。

    样式表由 layout 直接写进 out/assets/style.css，这里只补其余静态资源，
    所以必须用 dirs_exist_ok=True 合并而不是覆盖整个目录。
    """
    src = cfg.site_root / "assets"
    if not src.is_dir():
        return 0
    dst = cfg.out_dir / "assets"
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in src.rglob("*"):
        if not p.is_file():
            continue
        t = dst / p.relative_to(src)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, t)
        n += 1
    return n


def _write_headers(cfg: Config) -> None:
    """产出 Pages 平台文件：`_headers` + `_routes.json`。

    `_headers` 给 HTML 与数据声明可缓存时长——页面是构建快照，实时比分/赔率
    由前端调 /api 取，因此 HTML 短缓存即可让重复访问命中边缘；静态图与分日
    数据放长缓存，`data/live/*` 是实时快照必须极短。

    `_routes.json` 限定只有 /api/* 走 Functions：否则 Pages 会把所有路径都
    交给 Functions，函数里的 env.ASSETS.fetch 读静态快照时被路由回来，导致
    永远拿不到文件（KV 配额耗尽后的回退通道就失效）。
    """
    headers = (
        # Service Worker 与 manifest 必须 no-cache，否则浏览器/边缘留着旧 SW，
        # 新缓存策略（图片 cache-first）永远不生效（2026-12-15 实测教训）。
        "/sw.js\n  Cache-Control: no-cache, no-store, must-revalidate\n\n"
        "/manifest.webmanifest\n  Cache-Control: public, max-age=3600\n\n"
        # 实时快照必须短缓存，否则部署后边缘会留着旧数据
        "/data/live/*\n  Cache-Control: public, max-age=20\n\n"
        "/\n  Cache-Control: public, max-age=300\n\n"
        "/*.html\n  Cache-Control: public, max-age=300\n\n"
        "/data/*\n  Cache-Control: public, max-age=1800\n\n"
        "/assets/*\n  Cache-Control: public, max-age=604800, immutable\n"
    )
    write_text_safe(cfg.out_dir / "_headers", headers)
    write_text_safe(cfg.out_dir / "_routes.json",
                    json.dumps({"version": 1, "include": ["/api/*"], "exclude": []}))


def render(cfg: Config, days: list[Day], source: DataSource | None = None) -> dict[str, int]:
    cfg.ensure_dirs()
    stats: dict[str, int] = {"days": len(days), "matches": 0, "files": 0}

    ordered = sorted(days, key=lambda d: d.date)
    latest = ordered[-1] if ordered else None
    ranking = P.compute_ranking(ordered)
    team_ranking = P.compute_team_ranking(ordered)
    dates_desc = [d.date for d in reversed(ordered)]  # 筛选面板时间行：最新在前
    # 全量历史赛果（站内 3534 场，2025-12 起）：深度页的场次/进失球/近期状态用真实总量
    hist: list = []
    _hp = cfg.data_dir / "history.json"
    if _hp.exists():
        try:
            hist = json.loads(_hp.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            hist = []
    board = power.team_board(ordered, hist)   # 球队级六维 + 赔率/让球走势（深度页与球队页共用）
    # 完整联赛榜：四源积分按联赛聚合，一页一榜，单场页积分排名可跳入
    from .render import standings_pages as SP

    _boards = SP._load_boards(cfg.data_dir)
    _standings_leagues = set(_boards)
    # 竞彩联赛名 → 积分榜页名（同源不同叫法），单场页跳转与联赛专题页积分榜共用
    _standings_alias = {"日职联": "日职", "美职联": "美职", "韩K联": "韩职",
                        "日职乙": "日乙", "日联赛杯": "日职", "沙特联": "沙职"}
    # 首页左栏「所有联赛」展开面板用的全量联赛（竞彩赛事名，去重排序）
    _all_leagues = sorted({m.competition for d in ordered for m in d.matches if m.competition})
    # 右栏「AI 预测」卡：最近 6 个交易日的报告预测首选（最新在前）
    ai_digest = P.build_ai_digest(ordered)
    # 未来赛程（今天+明天，竞彩在售期次）：比赛列表页里没有预测的场次靠它补全
    fixtures: dict = {}
    _fx_all: dict = {}
    _fp = cfg.data_dir / "fixtures.json"
    if _fp.exists():
        try:
            _fx_all = json.loads(_fp.read_text(encoding="utf-8")) or {}
            fixtures = _fx_all.get("days") or {}
        except (json.JSONDecodeError, OSError):
            fixtures = {}

    # 1. 今日首页 = 最新一日
    if latest:
        L.write(cfg, "index.html", P.render_day(cfg, latest, is_today=True,
                                                ranking=ranking, team_ranking=team_ranking,
                                                dates=dates_desc, ai_digest=ai_digest,
                                                all_leagues=_all_leagues,
                                                fixtures=fixtures.get(latest.date) or [],
                                                boards=_boards))
        stats["files"] += 1

    # 2. 按日归档 + 单场落地页。
    # 近况/交锋按「赛前视角」聚合：渲染某日单场页时只用该日**之前**的已结算
    # 场次（时间截断），历史页可回溯、不穿越。半全场结果由 halfScore+fullScore 推导。
    def _half_ft(fh: int, fa: int, sh: int, sa: int) -> str:
        def side(a: int, b: int) -> str:
            return "主" if a > b else ("客" if a < b else "平")
        return f"{side(fh, fa)}/{side(sh, sa)}"

    from collections import defaultdict

    hist_by_team: dict[str, list] = defaultdict(list)   # 队名 -> RecentItem（时间升序）
    hist_h2h: dict[tuple[str, str], list] = defaultdict(list)  # (甲,乙) 有序对 -> 交手列表
    for d in ordered:
        for m in d.matches:
            # 先填当前场（此时 hist 只含更早日期），再落账当天结果
            home_hist = [r for r in hist_by_team.get(m.home.name, [])][-5:]
            away_hist = [r for r in hist_by_team.get(m.away.name, [])][-5:]
            m.recent_home = list(reversed(home_hist))   # 新 -> 旧
            m.recent_away = list(reversed(away_hist))
            pair = tuple(sorted((m.home.name, m.away.name)))
            # 交锋 = import 侧预算的全量赛果库（已按赛前日期截断）+ 站内已结算，去重后新→旧
            merged = {(h.date, h.home, h.away): h for h in (m.h2h or [])}
            for h in hist_h2h.get(pair, []):
                merged[(h.date, h.home, h.away)] = h
            m.h2h = sorted(merged.values(), key=lambda h: h.date, reverse=True)[:6]
            if not (m.result and m.result.full_score):
                continue
            try:
                sh, sa = (int(x) for x in m.result.full_score.split("-"))
                h_rec = "W" if sh > sa else ("D" if sh == sa else "L")
                a_rec = "W" if sa > sh else ("D" if sa == sh else "L")
                half_ft = ""
                if m.result.half_score:
                    fh, fa = (int(x) for x in m.result.half_score.split("-"))
                    half_ft = _half_ft(fh, fa, sh, sa)
            except ValueError:
                continue
            from .models import H2HItem, RecentItem

            hist_by_team[m.home.name].append(RecentItem(
                date=m.day, competition=m.competition, opponent=m.away.name,
                venue="home", score=m.result.full_score, outcome=h_rec, half_ft=half_ft))
            hist_by_team[m.away.name].append(RecentItem(
                date=m.day, competition=m.competition, opponent=m.home.name,
                venue="away", score=m.result.full_score, outcome=a_rec, half_ft=half_ft))
            hist_h2h[pair].append(H2HItem(
                date=m.day, competition=m.competition,
                home=m.home.name, away=m.away.name, score=m.result.full_score))
        rel = f"days/{d.date}.html"
        _day_html = P.render_day(cfg, d, is_today=False, rel=rel,
                                 ranking=ranking, team_ranking=team_ranking,
                                 dates=dates_desc, ai_digest=ai_digest,
                                 all_leagues=_all_leagues,
                                 fixtures=fixtures.get(d.date) or [],
                                 boards=_boards)
        L.write(cfg, rel, _day_html)
        stats["files"] += 1
        for m in d.matches:
            L.write(cfg, f"matches/{m.match_id}.html",
                    P.render_match(cfg, m, standings_leagues=_standings_leagues,
                                   standings_alias=_standings_alias))
            stats["files"] += 1
            stats["matches"] += 1

    # 聚合：联赛 / 球队 → 全部已收录场次（供专题页与归档索引使用）
    from collections import defaultdict

    lg_matches: dict[str, list] = defaultdict(list)
    tm_matches: dict[str, list] = defaultdict(list)
    for d in ordered:
        for m in d.matches:
            if m.competition:
                lg_matches[m.competition].append(m)
            tm_matches[m.home.name].append(m)
            tm_matches[m.away.name].append(m)

    def _dir_stats(ms: list) -> tuple[int, int]:
        rows = [m for m in ms if m.result and m.result.direction_hit is not None]
        return sum(1 for m in rows if m.result.direction_hit), len(rows)

    DIMS = ("direction", "score", "goals", "htft")

    def _dim_stats(ms: list) -> dict[str, tuple[int, int]]:
        """四个维度各自的命中数与有存档场次（半全场只有部分场次有存档）。"""
        out: dict[str, list[int]] = {d: [0, 0] for d in DIMS}
        for m in ms:
            r = m.result
            if r is None:
                continue
            for d in DIMS:
                hit = getattr(r, f"{d}_hit", None)
                if hit is None:
                    continue
                out[d][1] += 1
                if hit:
                    out[d][0] += 1
        return {d: (v[0], v[1]) for d, v in out.items()}

    lg_stat: dict[str, list] = {}
    tm_stat: dict[str, list] = {}
    for lg, ms in lg_matches.items():
        lg_stat[lg] = [len(ms), _dim_stats(ms)]
    for tm, ms in tm_matches.items():
        if not tm:
            continue
        tm_stat[tm] = [len(ms), _dim_stats(ms)]

    # 3. 归档索引（交易日 / 联赛 / 球队 三视图）+ 页头四按钮落地页
    L.write(cfg, "days/index.html", P.render_archive_index(
        cfg, [d.date for d in ordered],
        leagues=[(k, v[0], v[1]) for k, v in
                 sorted(lg_stat.items(), key=lambda x: -x[1][0])],
        teams=[(k, v[0], v[1]) for k, v in sorted(tm_stat.items(), key=lambda x: -x[1][0])],
    ))
    L.write(cfg, "data.html", P.render_stats(cfg, ordered))
    # 全玩法赔率按日切片：赔率页首屏只内联最近一日，历史日期按需拉 data/odds/<date>.json
    _odds_dates, _odds_rows = P._odds_payload(ordered)
    if _odds_rows:
        from collections import defaultdict as _dd

        _by_day: dict[str, list] = _dd(list)
        for _r in _odds_rows:
            _by_day[_r["d"]].append(_r)
        for _d, _rows in _by_day.items():
            L.write(cfg, f"data/odds/{_d}.json",
                    json.dumps(_rows, ensure_ascii=False, separators=(",", ":")))
            stats["files"] += 1
    L.write(cfg, "odds.html", P.render_odds(cfg, ordered))
    L.write(cfg, "bets.html", P.render_bets(cfg, ordered))
    L.write(cfg, "preview/index.html", P.render_preview_index(cfg, ordered))
    # 单日 AI 报告页：一天一页留档（六大板块 + 前日验证），列表页点日期进入。
    from .render import report_pages as RP

    for _i, _d in enumerate(ordered):
        _prev = ordered[_i - 1] if _i else None
        if not _d.matches:
            continue
        L.write(cfg, f"preview/{_d.date}.html", RP.render_report_day(cfg, _d, _prev))
        stats["files"] += 1
    L.write(cfg, "matches.html", P.render_matches(cfg, ordered, fixtures, board))

    # 世界杯专题：读 ESPN 采集的 data/worldcup.json，真实淘汰赛树 + 小组积分榜。
    # 数据由 cloud_collector 每小时重采，赛后自动刷新，无需手改页面。
    _wc_path = cfg.data_dir / "worldcup.json"
    if _wc_path.exists():
        try:
            import json as _wcjson
            from .render import worldcup_page as WC
            _wc_data = _wcjson.loads(_wc_path.read_text(encoding="utf-8"))
            L.write(cfg, "worldcup/index.html", WC.render_worldcup(cfg, _wc_data))
        except Exception as _wcerr:  # noqa: BLE001 - 专题页失败不影响主站
            print(f"[!] 世界杯专题页跳过：{_wcerr}")

    # 分析页：指标筛选 / 趋势共振 / 小众精选 / 策略回测 / Elo / 联赛横比
    # 全部由站内已结算 + history.json 现算，不新增抓取。
    from . import analytics as AN
    from .render import extra_pages as XP

    _samples = AN.team_samples(ordered, hist)
    _elo = AN.elo_table(ordered, hist)
    _elo_diff = AN.schedule_difficulty(_fx_all, _elo)
    _trend_list = AN.trend_rows(ordered, _samples, _fx_all)
    _trend_map = {r.match_id: r for r in _trend_list if r.match_id}
    L.write(cfg, "screen.html",
            XP.render_screen(cfg, AN.screen_rows(ordered, _samples), trends=_trend_map))
    L.write(cfg, "depth/index.html",
            P.render_depth(cfg, ordered, board,
                           elo_html=XP.render_elo_body(cfg, _elo, _elo_diff, teams=set(tm_matches), pre="../")))
    L.write(cfg, "niche.html", XP.render_niche(cfg, AN.niche_rows(ordered)))
    L.write(cfg, "strategy.html",
            XP.render_strategy(cfg, AN.backtest(ordered), len(AN.settled(ordered))))
    L.write(cfg, "leagues/index.html",
            XP.render_league_index(cfg, AN.league_board(ordered),
                                   _standings_leagues, _standings_alias))
    # 完整联赛榜：四源积分按联赛聚合，一页一榜，单场页积分排名可跳入
    L.write(cfg, "standings/index.html", SP.render_standings_index(cfg, _boards))
    for _lg, _groups in _boards.items():
        L.write(cfg, f"standings/{_lg}.html", SP.render_standings_league(cfg, _lg, _groups))
    # 全量逐场 CSV：预测概率、首选结论、赛果与赔率
    import csv as _csv
    import io as _io

    _buf = _io.StringIO()
    _w = _csv.DictWriter(_buf, fieldnames=AN.CSV_HEAD, lineterminator="\n")
    _w.writeheader()
    _w.writerows(AN.export_rows(ordered))
    L.write(cfg, "data/csv/matches.csv", _buf.getvalue())
    stats["files"] += 7
    L.write(cfg, "search.html", P.render_search(cfg, ordered))

    # 顶部栏实时联想搜索索引：球队/联赛去重 + 最近比赛，供全站搜索下拉异步加载。
    import json as _json
    _search_teams = sorted({n for n in tm_matches if n})
    _search_leagues = sorted(lg_matches)
    _search_matches = [
        [d.date, m.competition or "", m.home.name, m.away.name, m.match_id]
        for d in ordered for m in d.matches
    ][-400:]  # 最近 400 场足够联想，避免索引过大
    from . import logos as _logos
    _team_ic = {n: _logos.crest_url(n) for n in _search_teams}
    _lg_ic = {n: _logos.league_crest_url(n) for n in _search_leagues}
    _lg_search_names = sorted({("世界杯" if n == "国际赛" else n) for n in _search_leagues})
    # 同队中文别名（如 巴萨 ↔ 巴塞罗那）：球队结果保留一个主名称，但两个叫法都能搜到。
    _team_aliases: dict[str, list[str]] = {}
    try:
        _tid_map = json.loads((cfg.site_root / "data" / "fotmob_team_ids.json").read_text(encoding="utf-8"))
        _by_id: dict[str, set[str]] = {}
        for _nm, _tid in _tid_map.items():
            if any("\u4e00" <= _ch <= "\u9fff" for _ch in str(_nm)):
                _by_id.setdefault(str(_tid), set()).add(str(_nm))
        for _nm in _search_teams:
            _tid = str(_tid_map.get(_nm) or "")
            _als = sorted(x for x in _by_id.get(_tid, set()) if x != _nm)
            if _als:
                _team_aliases[_nm] = _als
    except Exception:
        pass
    _search_index = {
        "teams": [({"n": n, "u": f"team/{n}/", "ic": _team_ic.get(n, ""),
                    "aliases": _team_aliases[n]} if n in _team_aliases
                   else {"n": n, "u": f"team/{n}/", "ic": _team_ic.get(n, "")})
                  for n in _search_teams],
        "leagues": [{"n": n, "u": "worldcup/" if n == "世界杯" else f"leagues/{n}/",
                     "ic": _lg_ic.get(n, "") or (_lg_ic.get("国际赛", "") if n == "世界杯" else "")}
                    for n in _lg_search_names],
        "matches": [{"d": r[0][5:].replace("-", "/"), "lg": "世界杯" if r[1] == "国际赛" else r[1], "h": r[2], "a": r[3],
                     "u": f"match/{r[4]}/"} for r in reversed(_search_matches)],
    }
    L.write(cfg, "data/search_index.json",
            _json.dumps(_search_index, ensure_ascii=False, separators=(",", ":")))

    # 洞察页：数据健康（战绩/信心档/ROI 已并入 data.html，模型分歧已并入 odds.html）
    from . import insights
    from .render import insight_pages as IP

    L.write(cfg, "health.html", IP.render_health(cfg, insights.data_health(cfg.data_dir, ordered)))
    stats["files"] += 10

    # 赛前/赛后文章页 + RSS：每场一个可索引静态页
    L.write(cfg, "review/index.html", IP.render_review_index(cfg, ordered))
    L.write(cfg, "feed.xml", IP.build_feed(cfg, ordered))
    _n_articles = 0
    for _d in ordered:
        for _m in _d.matches:
            L.write(cfg, f"review/{_m.match_id}.html", IP.render_article(cfg, _m, board=board))
            _n_articles += 1
    stats["files"] += 2 + _n_articles

    # 新闻动态详情页：红彩资讯流每条一个可点开的站内页（另出索引）
    from .render import news_pages as NP

    stats["files"] += NP.write_all(cfg, ordered)

    # 4. 联赛 / 球队专题页（卡片上的联赛名、球队名可点跳转；数据随导入自动生长）
    for lg, ms in sorted(lg_matches.items()):
        # 竞彩联赛名 → 积分榜数据名（同源不同叫法），供联赛页积分榜表使用
        _lg_board = _boards.get(lg)
        if _lg_board is None:
            _bk = _standings_alias.get(lg)
            _lg_board = _boards.get(_bk) if _bk else None
        # FotMob 数据齐全的联赛用目标站 6 板块版；其余回退旧版（保证所有联赛有页）
        from .render import league_page as LP
        if LP.has(lg):
            _fm_lg = LP.load_leagues()[lg]
            L.write(cfg, f"leagues/{lg}.html",
                    LP.render_league_fotmob(cfg, lg, _fm_lg, _dir_stats(ms)))
        else:
            L.write(cfg, f"leagues/{lg}.html",
                    P.render_league(cfg, lg, ms, _dir_stats(ms), board=_lg_board))
        stats["files"] += 1
    for tm, ms in sorted(tm_matches.items()):
        if not tm:
            continue
        L.write(cfg, f"teams/{tm}.html",
                P.render_team(cfg, tm, ms, _dir_stats(ms), board=board.get(tm)))
        stats["files"] += 1

    # 4. 静态资源（队徽）
    stats["assets"] = _copy_assets(cfg)
    _write_headers(cfg)

    # 5. GEO 基建
    seo.write_llms(cfg, ordered, latest)
    seo.write_robots(cfg)
    seo.write_sitemaps(cfg, ordered)
    seo.write_dataset(cfg, ordered)
    stats["files"] += 5

    # Next.js 数据桥：把上面已算好的中间结果原样导出成 JSON，供 React 页面只读渲染。
    # 复用同一批对象（ordered / hist / board / _samples / _elo ...），不重算、不臆造，
    # 与旧站渲染逐字同源。导出失败不影响旧站产物（try/except 兜底）。
    try:
        _export_next_data(
            cfg, ordered=ordered, hist=hist, board=board, boards=_boards,
            ranking=ranking, team_ranking=team_ranking, ai_digest=ai_digest,
            all_leagues=_all_leagues, fixtures=fixtures, fx_all=_fx_all,
            lg_stat=lg_stat, tm_stat=tm_stat,
        )
    except Exception as _exp_err:  # noqa: BLE001 - 桥接失败不阻断旧站构建
        print(f"[!] Next.js 数据桥跳过：{_exp_err}")

    return stats


def _export_next_data(cfg: Config, *, ordered, hist, board, boards,
                      ranking, team_ranking, ai_digest, all_leagues,
                      fixtures, fx_all, lg_stat, tm_stat) -> None:
    """把构建期已算好的分析结果导出到 data/next/，供 Next.js 只读渲染。

    关键约束：所有数值都复用本次 render 已经生成的同一批对象与同一套纯函数，
    绝不在导出层重新实现任何计算——这样 Next.js 与旧站结果逐字一致。
    """
    import dataclasses as _dc

    from . import analytics as AN
    from . import insights

    out = cfg.data_dir / "next"
    out.mkdir(parents=True, exist_ok=True)

    def plain(obj):
        """递归把 dataclass / 容器转成纯 JSON 对象，避免 default=str 把嵌套对象转成字符串。"""
        if _dc.is_dataclass(obj) and not isinstance(obj, type):
            return {f.name: plain(getattr(obj, f.name)) for f in _dc.fields(obj)}
        if isinstance(obj, dict):
            return {str(k): plain(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [plain(v) for v in obj]
        return obj

    def dump(name: str, obj) -> None:
        (out / f"{name}.json").write_text(
            json.dumps(plain(obj), ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    def rows(items) -> list:
        return [plain(x) for x in items]

    # analytics 依赖的样本/Elo 与 render 中完全一致
    samples = AN.team_samples(ordered, hist)
    elo = AN.elo_table(ordered, hist)

    dump("screen", rows(AN.screen_rows(ordered, samples)))
    dump("trends", rows(AN.trend_rows(ordered, samples, fx_all)))
    dump("niche", rows(AN.niche_rows(ordered)))
    dump("strategy", {
        "tracks": rows(AN.backtest(ordered)),
        "total": len(AN.settled(ordered)),
    })
    _difficulty = AN.schedule_difficulty(fx_all, elo)
    dump("elo", {
        "rows": {k: plain(v) for k, v in elo.items()},
        "difficulty": {k: plain(v) for k, v in _difficulty.items()},
    })
    dump("leagues_board", rows(AN.league_board(ordered)))
    dump("health", insights.data_health(cfg.data_dir, ordered))
    dump("odds_alerts", insights.odds_alerts(ordered, cfg.data_dir))
    dump("export_rows", AN.export_rows(ordered))

    # 新闻聚合：按 matchId-topicId 索引，供 Next.js 新闻页数据驱动渲染（正文原样，不改写）
    news_items: list[dict] = []
    for _d in ordered:
        for _m in _d.matches:
            _news = (_m.extras or {}).get("hc_news") or []
            _ana = (_m.extras or {}).get("hc_analyse") or {}
            for _n in _news:
                news_items.append({
                    "slug": f"{_m.match_id}-{_n.get('id')}",
                    "match_id": _m.match_id,
                    "home": _m.home.name, "away": _m.away.name,
                    "competition": _m.competition or "", "code": _m.code or "",
                    "kickoff": _m.kickoff or "",
                    "title": _n.get("title") or "", "content": _n.get("content") or "",
                    "time": _n.get("time") or "", "source": _n.get("source") or "",
                    "area": _n.get("area") or "", "comments": _n.get("comments"),
                    "img": _n.get("img") or "",
                    "analyse": _ana,
                    "related": [{"title": str(x.get("title") or ""), "time": str(x.get("time") or ""),
                                 "slug": f"{_m.match_id}-{x.get('id')}"}
                                for x in _news if x is not _n][:6],
                })
    dump("news", news_items)

    # 联赛最佳阵容：按已完赛轮次的真实球员评分选 4-4-2 最佳 11 人（门将/后卫/中场/前锋）
    try:
        from .render import league_xi as _LXI
        dump("league_xi", _LXI.build(cfg.data_dir))
    except Exception as _xi_err:  # noqa: BLE001 - 导出失败不影响主流程
        print(f"[!] 联赛最佳阵容导出跳过：{_xi_err}")

    # 完整队徽映射：导出 logos.crest_url 的全部结果，供 Next.js 用同一映射显示队徽。
    # 覆盖 TEAM_CREST + 自动补图映射 + 站内出现的所有队名，与旧站渲染完全同源。
    try:
        from . import logos as _logos
        _names = set(_logos.TEAM_CREST.keys())
        try:
            _names |= set(_logos.crest_map.all_names())
        except (AttributeError, TypeError):
            pass
        for _d in ordered:
            for _m in _d.matches:
                _names.add(_m.home.name)
                _names.add(_m.away.name)
        for _v in boards.values():
            for _rs in _v.values():
                for _r in _rs:
                    if _r.get("name"):
                        _names.add(_r["name"])
        _crest_full = {}
        for _n in _names:
            _u = _logos.crest_url(_n)
            if _u:
                # 保留完整相对路径（fmteams/<id>.png 官方 / teams/wy_*.png 网易），
                # 消费层直接拼 assets/logo/，避免把官方 ID 误拼到球小策 teams 目录。
                _crest_full[_n] = _u.split("assets/logo/", 1)[-1] if "assets/logo/" in _u else _u
        dump("crest_full", _crest_full)
    except Exception as _crest_err:  # noqa: BLE001
        print(f"[!] 队徽映射导出跳过：{_crest_err}")

    # power/board 与归档数据：直接落盘调用方已算好的对象
    dump("board", board)
    dump("standings", boards)
    dump("ranking", ranking)
    dump("team_ranking", team_ranking)
    dump("ai_digest", ai_digest)
    dump("all_leagues", all_leagues)
    dump("fixtures", fixtures)
    dump("archive", {
        "dates": [d.date for d in ordered],
        "leagues": [[k, v[0], v[1]] for k, v in
                    sorted(lg_stat.items(), key=lambda x: -x[1][0])],
        "teams": [[k, v[0], v[1]] for k, v in
                  sorted(tm_stat.items(), key=lambda x: -x[1][0])],
    })
    print(f"[i] Next.js 数据桥：导出 {len(list(out.glob('*.json')))} 个 JSON 到 {out}")


def stamp(m: Match) -> Match:
    if not m.generated_at:
        m.generated_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    return m
