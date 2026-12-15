"""GEO 基建：llms.txt / robots.txt / sitemap.xml / sitemap-today.xml。

与 jinbet 最大的差别不在预测本身，而在「能不能被 AI 检索到」。
这一层全部是静态文本文件，零成本，长期复利。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from .config import Config, write_text_safe
from .models import Day, Match, SCHEMA_VERSION


def _url(cfg: Config, path: str) -> str:
    return f"{cfg.base_url.rstrip('/')}/{path.lstrip('/')}"


# ---------------------------------------------------------------- llms.txt


def write_llms(cfg: Config, days: list[Day], latest: Day | None) -> Path:
    """写给 LLM 读的站点上下文。刻意保持可机读的短句结构，不写营销话术。"""
    total = sum(len(d.matches) for d in days)
    comps = sorted({m.competition for d in days for m in d.matches if m.competition})
    today_line = ""
    if latest:
        refs = "\n".join(
            f"- [{m.home.name} vs {m.away.name} · {m.competition}]({_url(cfg, f'matches/{m.match_id}.html')})"
            f"　{m.code}　{m.kickoff}"
            for m in latest.matches[:40]
        )
        today_line = f"\n## 最新一日（{latest.date}，共 {len(latest.matches)} 场）\n\n{refs}\n"

    text = f"""# {cfg.site_name}

> {cfg.site_tagline}。{cfg.site_desc}

## 站点性质

- 定位：逐场公开足球赛事的**结构化量化数据**与赛前结论，面向数据分析与技术交流。
- 不构成任何投注建议，不提供购买方案，不做准确率承诺。
- 结论在赛前生成并固化；赛后只回填真实赛果，**不修改任何已发布结论**。

## 数据契约

产出遵循统一 schema v{SCHEMA_VERSION}，字段为：

- `info`：编号、赛事、对阵、开球时间、场地
- `home` / `away`：队名、所属联赛、国家、名次、积分、场次、战绩、进失、近况
- `odds`：胜平负、让球、进球数盘口与其去水概率
- `metrics_home` / `metrics_away`：六维战力（进攻 / 防守 / 控制 / 状态 / 阵容 / 战意）
- `momentum`：0–90 分钟进球威胁度曲线
- `forecasts`：方向 / 比分 / 进球 / 半全场 四类结论及各自概率与次选
- `result`：赛后半场与全场比分，及四个维度是否命中

任一维度缺失时对应区块自动省略，不做补白。

## 覆盖范围

归档 {len(days)} 个交易日、共 {total} 场；涉及赛事：{'、'.join(comps) if comps else '—'}。
{today_line}
## 归档

- [全部交易日索引]({_url(cfg, 'days/')})
- 单场页面路径：`matches/<match_id>.html`
- 每日归档路径：`days/<YYYY-MM-DD>.html`
- [数据统计]({_url(cfg, 'data.html')})：命中率、信心档、固定注额回报
- [赔率]({_url(cfg, 'odds.html')})：全玩法赔率快照与模型市场分歧
- [数据健康]({_url(cfg, 'health.html')})：数据源新鲜度与覆盖
- [指标筛选]({_url(cfg, 'screen.html')})：按八项指标筛赛事
- [趋势共振]({_url(cfg, 'trends.html')})：双方近五场走势对照
- [小众精选]({_url(cfg, 'niche.html')})：非主流联赛高冷门场次
- [策略回测]({_url(cfg, 'strategy.html')})：五类赛前信号的命中率与回报
- [Elo 评级]({_url(cfg, 'elo.html')})：球队实力评级与赛程难度
- [联赛横比]({_url(cfg, 'leagues/')})：各联赛进球与胜负分布
- [赛事文章]({_url(cfg, 'review/')})：逐场赛前前瞻与赛后复盘；文章路径 `review/<match_id>.html`
- [RSS 订阅]({_url(cfg, 'feed.xml')})

## 免责

{cfg.disclaimer}
"""
    return _w(cfg, "llms.txt", text)


# ---------------------------------------------------------------- robots


def write_robots(cfg: Config) -> Path:
    base = cfg.base_url.rstrip("/")
    return _w(cfg, "robots.txt", f"""User-agent: *
Allow: /

# LLM 上下文发现
Allow: /llms.txt

Sitemap: {base}/sitemap.xml
Sitemap: {base}/sitemap-today.xml
""")


# ---------------------------------------------------------------- sitemap


def write_sitemaps(cfg: Config, days: list[Day]) -> tuple[Path, Path]:
    today = datetime.now(timezone.utc).date().isoformat()

    def urlset(entries: list[tuple[str, str]]) -> str:
        body = "\n".join(
            f"  <url><loc>{quote(loc, safe=':/?#=&')}</loc><lastmod>{last}</lastmod></url>"
            for loc, last in entries
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{body}\n</urlset>\n"
        )

    all_entries: list[tuple[str, str]] = [(_url(cfg, "/"), today)]
    today_entries: list[tuple[str, str]] = [(_url(cfg, "/"), today)]

    # 独立功能页 + 文章索引
    for path in ("data.html", "odds.html", "bets.html", "features.html", "me.html",
                 "health.html", "screen.html", "trends.html", "niche.html",
                 "strategy.html", "elo.html", "leagues/", "review/", "preview/", "depth/"):
        all_entries.append((_url(cfg, path), today))

    latest = max(days, key=lambda d: d.date) if days else None
    for d in sorted(days, key=lambda x: x.date):
        all_entries.append((_url(cfg, f"days/{d.date}.html"), d.date))
        if d.matches:
            all_entries.append((_url(cfg, f"preview/{d.date}.html"), d.date))
        for m in d.matches:
            last = (m.result.settled_at[:10] if (m.result and m.result.settled_at) else d.date)
            entry = (_url(cfg, f"matches/{m.match_id}.html"), last)
            all_entries.append(entry)
            all_entries.append((_url(cfg, f"review/{m.match_id}.html"), last))
            if latest and d.date == latest.date:
                today_entries.append(entry)

    return (
        _w(cfg, "sitemap.xml", urlset(all_entries)),
        _w(cfg, "sitemap-today.xml", urlset(today_entries)),
    )


# ---------------------------------------------------------------- 数据快照


def write_dataset(cfg: Config, days: list[Day]) -> Path:
    """把全部结构化结论导出成单个 JSON，方便第三方核验与二次分析。"""
    out_dir = cfg.out_dir / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    def _slim(m):
        """全量核验集剔除渲染辅助数据：FotMob 原始详情（逐球员/射门坐标/
        逐分钟势头）体量大且已在 data/fotmob_details.json 独立留档，塞进来会把
        dataset.json 顶到 30MB、超 CF Pages 单文件 25MB 上限导致部署失败。"""
        row = m.to_dict()
        ex = row.get("extras")
        if isinstance(ex, dict) and "fotmob" in ex:
            ex = dict(ex)
            ex.pop("fotmob", None)
            row["extras"] = ex or None
        return row

    payload = {
        "schema": SCHEMA_VERSION,
        "site": cfg.site_name,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "days": [
            {"date": d.date, "matches": [_slim(m) for m in d.matches]}
            for d in sorted(days, key=lambda x: x.date)
        ],
    }
    p = out_dir / "dataset.json"
    # 全量快照用紧凑格式：indent=1 时含赛后详情已到 26.3 MiB，超过 Cloudflare Pages
    # 单文件 25 MiB 上限，会导致 CF 部署整体失败（GH 已发、CF 落后）。紧凑格式约
    # 13.6 MiB，数据字段一条不少；逐日快照（data/days/*.json）仍保留 indent=1
    # 供 diff 与人工核验，因此可读性由逐日快照承担。
    write_text_safe(p, json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    # 逐日快照：便于 diff 出「哪一天的结论被改过」
    daily = out_dir / "days"
    daily.mkdir(exist_ok=True)
    for d in days:
        write_text_safe(
            daily / f"{d.date}.json",
            json.dumps({"date": d.date, "matches": [m.to_dict() for m in d.matches]},
                       ensure_ascii=False, indent=1),
        )
    return p


def _w(cfg: Config, rel: str, text: str) -> Path:
    p = cfg.out_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    write_text_safe(p, text)
    return p
