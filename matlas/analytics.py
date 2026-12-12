"""派生指标、评级与回测。

全部由 `data/days/*.json` 已结算场次与 `data/history.json` 现算，
不新增任何抓取源，数字均可由落盘数据复算。
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable

from .models import Day, Match

# ---------------------------------------------------------------- 基础


def split_score(s: str | None) -> tuple[int, int] | None:
    """把 "2-1" / "2:1" 之类的比分拆成两球。"""
    if not s:
        return None
    for sep in ("-", ":", "："):
        if sep in s:
            a, b = s.split(sep, 1)
            try:
                return int(a.strip()), int(b.strip())
            except ValueError:
                return None
    return None


def outcome(gf: int, ga: int) -> str:
    return "W" if gf > ga else ("L" if gf < ga else "D")


def same_team(a: str | None, b: str | None) -> bool:
    """队名双向包含匹配：历史库多用竞彩全称，站内多用简称。"""
    return bool(a and b and len(a) >= 2 and len(b) >= 2 and (a in b or b in a))


def settled(days: Iterable[Day]) -> list[Match]:
    out = [m for d in sorted(days, key=lambda x: x.date) for m in d.matches
           if m.result and m.result.full_score and split_score(m.result.full_score)]
    return out


@dataclass
class _Event:
    date: str
    league: str
    home: str
    away: str
    gh: int
    ga: int


def _events(days: list[Day], history: list[dict] | None) -> list[_Event]:
    """合并站内已结算 + 历史库，按「日期 + 双方」去重，站内优先。"""
    evs: list[_Event] = []
    seen: set[frozenset[str]] = set()

    for d in sorted(days, key=lambda x: x.date):
        for m in d.matches:
            sc = split_score(m.result.full_score) if m.result else None
            if not sc or not m.home.name or not m.away.name:
                continue
            key = (m.day, frozenset((m.home.name, m.away.name)))
            if key in seen:
                continue
            seen.add(key)
            evs.append(_Event(m.day, m.competition or "", m.home.name, m.away.name, sc[0], sc[1]))

    for h in history or []:
        try:
            gh, ga = int(h.get("gf")), int(h.get("ga"))
        except (TypeError, ValueError):
            continue
        date, home, away = str(h.get("date") or ""), str(h.get("home") or ""), str(h.get("away") or "")
        if not date or not home or not away:
            continue
        key = (date, frozenset((home, away)))
        if key in seen:
            continue
        seen.add(key)
        evs.append(_Event(date, str(h.get("competition") or ""), home, away, gh, ga))

    evs.sort(key=lambda e: e.date)
    return evs


# ---------------------------------------------------------------- 球队样本


@dataclass
class TeamSample:
    name: str = ""
    league: str = ""
    played: int = 0
    gf: int = 0
    ga: int = 0
    clean: int = 0          # 零封场次
    btts: int = 0           # 双方均进球
    over3: int = 0          # 总进球 ≥ 3
    home_played: int = 0
    home_gf: int = 0
    home_ga: int = 0
    away_played: int = 0
    away_gf: int = 0
    away_ga: int = 0
    seq: list[str] = field(default_factory=list)   # 时间序 W/D/L，左旧右新

    @property
    def gf_pg(self) -> float:
        return self.gf / self.played if self.played else 0.0

    @property
    def ga_pg(self) -> float:
        return self.ga / self.played if self.played else 0.0

    @property
    def clean_rate(self) -> float:
        return self.clean / self.played * 100 if self.played else 0.0

    @property
    def btts_rate(self) -> float:
        return self.btts / self.played * 100 if self.played else 0.0

    @property
    def over3_rate(self) -> float:
        return self.over3 / self.played * 100 if self.played else 0.0

    def last(self, n: int = 5) -> list[str]:
        return self.seq[-n:]

    def momentum(self, n: int = 5) -> float:
        """近 n 场得分率 0~1（胜 3 / 平 1 / 负 0）。"""
        seq = self.last(n)
        if not seq:
            return 0.0
        pts = sum(3 if x == "W" else 1 if x == "D" else 0 for x in seq)
        return pts / (3 * len(seq))


def team_samples(days: list[Day], history: list[dict] | None = None) -> dict[str, TeamSample]:
    """全量球队样本：场次、进失球、零封率、双方进球率、大球率、近况序列。"""
    evs = _events(days, history)

    # 站内队名优先，历史库队名尽量归并到站内同名
    known = {m.home.name for d in days for m in d.matches if m.home.name}
    known |= {m.away.name for d in days for m in d.matches if m.away.name}
    alias: dict[str, str] = {}

    def canon(n: str) -> str:
        if n in known:
            return n
        a = alias.get(n)
        if a is None:
            a = next((k for k in known if same_team(n, k)), n)
            alias[n] = a
        return a

    board: dict[str, TeamSample] = {}

    def slot(name: str) -> TeamSample:
        s = board.get(name)
        if s is None:
            s = board[name] = TeamSample(name=name)
        return s

    for e in evs:
        h, a = canon(e.home), canon(e.away)
        sh, sa = slot(h), slot(a)
        for s, side in ((sh, "home"), (sa, "away")):
            s.league = s.league or e.league
        gh, ga = e.gh, e.ga

        sh.played += 1
        sh.gf += gh
        sh.ga += ga
        sh.home_played += 1
        sh.home_gf += gh
        sh.home_ga += ga
        sh.seq.append(outcome(gh, ga))

        sa.played += 1
        sa.gf += ga
        sa.ga += gh
        sa.away_played += 1
        sa.away_gf += ga
        sa.away_ga += gh
        sa.seq.append(outcome(ga, gh))

        if ga == 0:
            sh.clean += 1
        if gh == 0:
            sa.clean += 1
        if gh > 0 and ga > 0:
            sh.btts += 1
            sa.btts += 1
        if gh + ga >= 3:
            sh.over3 += 1
            sa.over3 += 1

    for s in board.values():
        if len(s.seq) > 40:
            s.seq = s.seq[-40:]
    return board


# ---------------------------------------------------------------- Elo 评级


@dataclass
class EloRow:
    name: str
    league: str = ""
    rating: float = 1500.0
    played: int = 0
    peak: float = 1500.0


def elo_table(days: list[Day], history: list[dict] | None = None,
              k: float = 20.0, base: float = 1500.0, home_edge: float = 65.0) -> dict[str, EloRow]:
    """逐场迭代 Elo。净胜球越大 K 越大，主场带固定优势。"""
    evs = _events(days, history)
    rating: dict[str, float] = defaultdict(lambda: base)
    played: dict[str, int] = defaultdict(int)
    peak: dict[str, float] = defaultdict(lambda: base)
    league: dict[str, str] = {}

    for e in evs:
        h, a = e.home, e.away
        league.setdefault(h, e.league)
        league.setdefault(a, e.league)
        rh, ra = rating[h], rating[a]
        exp_h = 1.0 / (1.0 + 10 ** (-((rh + home_edge) - ra) / 400.0))
        score_h = 1.0 if e.gh > e.ga else (0.5 if e.gh == e.ga else 0.0)
        diff = abs(e.gh - e.ga)
        mult = 1.0 if diff <= 1 else (1.5 if diff == 2 else 1.75 + (diff - 3) / 8.0)
        delta = k * mult * (score_h - exp_h)
        rating[h] = rh + delta
        rating[a] = ra - delta
        played[h] += 1
        played[a] += 1
        peak[h] = max(peak[h], rating[h])
        peak[a] = max(peak[a], rating[a])

    return {
        n: EloRow(name=n, league=league.get(n, ""), rating=round(rating[n], 1),
                  played=played[n], peak=round(peak[n], 1))
        for n in rating
    }


# ---------------------------------------------------------------- 趋势共振


@dataclass
class TrendRow:
    match_id: str
    day: str
    code: str
    league: str
    home: str
    away: str
    home_seq: list[str]
    away_seq: list[str]
    home_mom: float
    away_mom: float
    tag: str            # 共振上行 / 共振下行 / 强弱分化 / 均势
    score: str = ""     # 已结算时的全场比分
    settled: bool = False


def _find(samples: dict[str, TeamSample], name: str) -> TeamSample | None:
    s = samples.get(name)
    if s is not None:
        return s
    return next((v for k, v in samples.items() if same_team(name, k)), None)


def _tag_of(hm: float, am: float) -> str:
    if hm >= 0.6 and am >= 0.6:
        return "共振上行"
    if hm <= 0.4 and am <= 0.4:
        return "共振下行"
    if (hm >= 0.6 and am <= 0.4) or (am >= 0.6 and hm <= 0.4):
        return "强弱分化"
    return "均势"


def trend_rows(days: list[Day], samples: dict[str, TeamSample],
               fixtures: dict | None = None, limit: int = 0) -> list[TrendRow]:
    """未开赛场次的双方近 5 场走势对照；未来赛程由 fixtures 补齐。"""
    rows: list[TrendRow] = []
    seen: set[frozenset[str]] = set()
    ordered = sorted((d for d in days if d.matches), key=lambda d: d.date, reverse=True)

    for d in ordered:
        for m in d.matches:
            if m.result and m.result.full_score:
                continue
            hs = _find(samples, m.home.name)
            as_ = _find(samples, m.away.name)
            if not hs or not as_ or len(hs.seq) < 3 or len(as_.seq) < 3:
                continue
            seen.add(frozenset((m.home.name, m.away.name)))
            hm, am = hs.momentum(5), as_.momentum(5)
            rows.append(TrendRow(
                match_id=m.match_id, day=m.day, code=m.code, league=m.competition or "",
                home=m.home.name, away=m.away.name,
                home_seq=hs.last(5), away_seq=as_.last(5),
                home_mom=hm, away_mom=am, tag=_tag_of(hm, am),
            ))

    for date, items in sorted((fixtures or {}).get("days", {}).items(), reverse=True):
        for r in items:
            home, away = str(r.get("home") or ""), str(r.get("away") or "")
            if not home or not away:
                continue
            key = frozenset((home, away))
            if key in seen:
                continue
            hs = _find(samples, home)
            as_ = _find(samples, away)
            if not hs or not as_ or len(hs.seq) < 3 or len(as_.seq) < 3:
                continue
            seen.add(key)
            hm, am = hs.momentum(5), as_.momentum(5)
            rows.append(TrendRow(
                match_id="", day=date, code=str(r.get("code") or ""),
                league=str(r.get("league") or ""), home=home, away=away,
                home_seq=hs.last(5), away_seq=as_.last(5),
                home_mom=hm, away_mom=am, tag=_tag_of(hm, am),
            ))

    if limit:
        rows = rows[:limit]
    return rows


# ---------------------------------------------------------------- 赛程难度


@dataclass
class FixtureDifficulty:
    name: str
    games: int = 0
    avg_elo: float = 0.0
    next_opp: str = ""
    next_elo: float = 0.0
    next_day: str = ""


def schedule_difficulty(fixtures: dict | None, elo: dict[str, EloRow],
                        days_ahead: int = 7) -> dict[str, FixtureDifficulty]:
    """未来赛程里各队对手的平均 Elo，作为赛程难度。"""
    out: dict[str, FixtureDifficulty] = {}
    if not fixtures:
        return out
    today = str(fixtures.get("today") or "")

    for date, rows in sorted((fixtures.get("days") or {}).items()):
        if today and date < today:
            continue
        for r in rows:
            home, away = str(r.get("home") or ""), str(r.get("away") or "")
            if not home or not away:
                continue
            for me, opp in ((home, away), (away, home)):
                d = out.get(me)
                if d is None:
                    d = out[me] = FixtureDifficulty(name=me)
                oe = elo.get(opp)
                val = oe.rating if oe else 1500.0
                d.avg_elo = (d.avg_elo * d.games + val) / (d.games + 1)
                d.games += 1
                if not d.next_opp:
                    d.next_opp, d.next_elo, d.next_day = opp, val, date

    for d in out.values():
        d.avg_elo = round(d.avg_elo, 1)
        d.next_elo = round(d.next_elo, 1)
    return out


# ---------------------------------------------------------------- 联赛横比


@dataclass
class LeagueRow:
    name: str
    n: int = 0
    goals: int = 0
    home_w: int = 0
    draw: int = 0
    away_w: int = 0
    over3: int = 0
    btts: int = 0
    clean: int = 0
    shots: float = 0.0
    corners: float = 0.0
    yellow: float = 0.0
    shots_n: int = 0
    corners_n: int = 0
    yellow_n: int = 0

    @property
    def shots_avg(self) -> float:
        return self.shots / self.shots_n if self.shots_n else 0.0

    @property
    def corners_avg(self) -> float:
        return self.corners / self.corners_n if self.corners_n else 0.0

    @property
    def yellow_avg(self) -> float:
        return self.yellow / self.yellow_n if self.yellow_n else 0.0

    @property
    def goals_pg(self) -> float:
        return self.goals / self.n if self.n else 0.0

    @property
    def home_rate(self) -> float:
        return self.home_w / self.n * 100 if self.n else 0.0

    @property
    def draw_rate(self) -> float:
        return self.draw / self.n * 100 if self.n else 0.0

    @property
    def away_rate(self) -> float:
        return self.away_w / self.n * 100 if self.n else 0.0

    @property
    def over3_rate(self) -> float:
        return self.over3 / self.n * 100 if self.n else 0.0

    @property
    def btts_rate(self) -> float:
        return self.btts / self.n * 100 if self.n else 0.0


def league_board(days: list[Day], min_games: int = 3) -> list[LeagueRow]:
    """联赛维度横比：进球、胜负分布、大球、双方进球、射门与角球。"""
    board: dict[str, LeagueRow] = {}

    def slot(name: str) -> LeagueRow:
        r = board.get(name)
        if r is None:
            r = board[name] = LeagueRow(name=name)
        return r

    for d in days:
        for m in d.matches:
            sc = split_score(m.result.full_score) if m.result else None
            if not sc:
                continue
            lg = (m.competition or "未分类").strip()
            r = slot(lg)
            gh, ga = sc
            r.n += 1
            r.goals += gh + ga
            if gh > ga:
                r.home_w += 1
            elif gh == ga:
                r.draw += 1
            else:
                r.away_w += 1
            if gh + ga >= 3:
                r.over3 += 1
            if gh > 0 and ga > 0:
                r.btts += 1
            if ga == 0 or gh == 0:
                r.clean += 1

            st = (m.extras or {}).get("hc_stats") or {}
            hs, as_ = st.get("home") or {}, st.get("away") or {}
            shots = [x for x in (hs.get("shots"), as_.get("shots")) if isinstance(x, (int, float))]
            corners = [x for x in (hs.get("corners"), as_.get("corners")) if isinstance(x, (int, float))]
            yellow = [x for x in (hs.get("yellow"), as_.get("yellow")) if isinstance(x, (int, float))]
            if shots:
                r.shots += sum(shots) / len(shots)
                r.shots_n += 1
            if corners:
                r.corners += sum(corners) / len(corners)
                r.corners_n += 1
            if yellow:
                r.yellow += sum(yellow) / len(yellow)
                r.yellow_n += 1

    rows = [r for r in board.values() if r.n >= min_games]
    rows.sort(key=lambda r: (-r.n, r.name))
    return rows


# ---------------------------------------------------------------- 策略回测


@dataclass
class Track:
    key: str
    name: str
    rule: str
    n: int = 0
    hit: int = 0
    stake: float = 0.0
    ret: float = 0.0
    curve: list[float] = field(default_factory=list)

    @property
    def hit_rate(self) -> float:
        return self.hit / self.n * 100 if self.n else 0.0

    @property
    def roi(self) -> float:
        return (self.ret - self.stake) / self.stake * 100 if self.stake else 0.0

    @property
    def profit(self) -> float:
        return self.ret - self.stake


def _price(m: Match, pick: str) -> float | None:
    """取某个方向的竞彩赔率。pick ∈ 胜/平/负。"""
    spf = ((m.extras or {}).get("odds_full") or {}).get("spf") or {}
    v = spf.get(pick)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f > 1.0 else None


def _implied(spf: dict) -> tuple[float, float, float] | None:
    vals = []
    for k in ("胜", "平", "负"):
        try:
            vals.append(float(spf[k]))
        except (KeyError, TypeError, ValueError):
            return None
    if any(v <= 1.0 for v in vals):
        return None
    raw = [1.0 / v for v in vals]
    tot = sum(raw)
    return (raw[0] / tot * 100, raw[1] / tot * 100, raw[2] / tot * 100)


def _probs(m: Match) -> tuple[float, float, float] | None:
    ex = m.extras or {}
    vals = [ex.get("prob_home"), ex.get("prob_draw"), ex.get("prob_away")]
    if not all(isinstance(x, (int, float)) for x in vals):
        return None
    return (float(vals[0]), float(vals[1]), float(vals[2]))


def backtest(days: list[Day]) -> list[Track]:
    """固定注额 1 单位回测几类信号，输出命中率与回报。"""
    ms = settled(days)

    tracks = {
        "high": Track("high", "高信心主推", "信心档为高，跟随主推方向"),
        "edge": Track("edge", "模型高估", "模型与市场分歧最大项达 5 个百分点"),
        "pick": Track("pick", "模型首选", "首选方向概率不低于 0.45，投该方向"),
        "low": Track("low", "低赔主胜", "主胜赔率不高于 1.80"),
        "cold": Track("cold", "冷门预警", "冷门判定概率不低于 0.40，投概率最低方向"),
    }

    for m in ms:
        sc = split_score(m.result.full_score)
        if not sc:
            continue
        gh, ga = sc
        actual = "胜" if gh > ga else ("平" if gh == ga else "负")
        ex = m.extras or {}

        # 1 高信心主推：main_pick 里的方向词
        if m.confidence == "high" and m.main_pick:
            pick = next((k for k in ("主胜", "客胜", "平局") if k in m.main_pick), None)
            key = {"主胜": "胜", "客胜": "负", "平局": "平"}.get(pick or "")
            price = _price(m, key) if key else None
            if key and price:
                _book(tracks["high"], key == actual, price)

        # 2 模型高估：模型概率 - 市场隐含最大项
        pr = _probs(m)
        spf = ((ex.get("odds_full") or {}).get("spf")) or {}
        mk = _implied(spf) if spf else None
        if pr and mk:
            i = max(range(3), key=lambda j: pr[j] - mk[j])
            gap = pr[i] - mk[i]
            key = ("胜", "平", "负")[i]
            price = _price(m, key)
            if gap >= 5.0 and price:
                _book(tracks["edge"], key == actual, price)

        # 3 模型首选：首选方向概率 ≥ 45% 跟注
        dirs = m.forecasts_of("direction")
        if dirs and dirs[0].prob >= 0.45:
            key = {"主胜": "胜", "平局": "平", "客胜": "负"}.get(dirs[0].label)
            price = _price(m, key) if key else None
            if key and price:
                _book(tracks["pick"], key == actual, price)

        # 4 低赔主胜
        price = _price(m, "胜")
        if price and price <= 1.80:
            _book(tracks["low"], actual == "胜", price)

        # 5 冷门预警：冷门概率 ≥ 40% 买概率最低方向
        up = ex.get("upset_prob")
        if isinstance(up, (int, float)) and up >= 40 and pr:
            i = min(range(3), key=lambda j: pr[j])
            key = ("胜", "平", "负")[i]
            price = _price(m, key)
            if price:
                _book(tracks["cold"], key == actual, price)

    out = list(tracks.values())
    for t in out:
        if t.curve:
            # 每 10 注取一点，做累计净利曲线
            pts = []
            acc = 0.0
            for i, v in enumerate(t.curve):
                acc += v
                if (i + 1) % max(1, len(t.curve) // 40) == 0:
                    pts.append(round(acc, 2))
            if pts[-1:] != [round(acc, 2)]:
                pts.append(round(acc, 2))
            t.curve = pts
    return out


def _book(t: Track, win: bool, price: float) -> None:
    t.n += 1
    t.stake += 1.0
    if win:
        t.hit += 1
        t.ret += price
        t.curve.append(round(price - 1.0, 3))
    else:
        t.curve.append(-1.0)


def _goals_pick(m: Match) -> tuple[str, float] | None:
    """总进球玩法里赔率最低（市场最看好）的那一档。"""
    goals = ((m.extras or {}).get("odds_full") or {}).get("goals") or {}
    best: tuple[str, float] | None = None
    for k, v in goals.items():
        try:
            f = float(v)
        except (TypeError, ValueError):
            continue
        if f <= 1.0:
            continue
        if best is None or f < best[1]:
            best = (str(k), f)
    return best


# ---------------------------------------------------------------- 筛选器数据


@dataclass
class ScreenRow:
    match_id: str
    day: str
    code: str
    league: str
    home: str
    away: str
    kickoff: str
    home_win: float          # 主胜概率 %
    draw: float
    away_win: float
    goals_expect: float      # 预期总进球
    home_gf: float
    away_gf: float
    home_ga: float
    away_ga: float
    home_poss: float
    away_poss: float
    home_shots: float
    away_shots: float
    home_conv: float         # 射门转换率 %
    away_conv: float
    over3_rate: float        # 双方合计大球率 %
    upset: float
    finished: bool


def screen_rows(days: list[Day], samples: dict[str, TeamSample]) -> list[ScreenRow]:
    """给指标筛选器准备逐场八项指标。"""
    rows: list[ScreenRow] = []
    ordered = sorted((d for d in days if d.matches), key=lambda d: d.date, reverse=True)

    for d in ordered:
        for m in d.matches:
            ex = m.extras or {}
            pr = _probs(m)
            if not pr:
                continue
            hs = samples.get(m.home.name)
            as_ = samples.get(m.away.name)
            if not hs or not as_:
                continue
            st = ex.get("hc_stats") or {}
            hst, ast = st.get("home") or {}, st.get("away") or {}
            h_poss = float(hst.get("possession") or 0)
            a_poss = float(ast.get("possession") or 0)
            h_shots = float(hst.get("shots") or 0)
            a_shots = float(ast.get("shots") or 0)
            # 转换率 = 场均进球 / 场均射门
            h_conv = (hs.gf_pg / h_shots * 100) if h_shots else 0.0
            a_conv = (as_.gf_pg / a_shots * 100) if a_shots else 0.0
            over = (hs.over3_rate + as_.over3_rate) / 2
            lt = ex.get("lam_total")
            rows.append(ScreenRow(
                match_id=m.match_id, day=m.day, code=m.code, league=m.competition or "",
                home=m.home.name, away=m.away.name, kickoff=m.kickoff,
                home_win=pr[0], draw=pr[1], away_win=pr[2],
                goals_expect=float(lt) if isinstance(lt, (int, float)) else 0.0,
                home_gf=hs.gf_pg, away_gf=as_.gf_pg, home_ga=hs.ga_pg, away_ga=as_.ga_pg,
                home_poss=h_poss, away_poss=a_poss,
                home_shots=h_shots, away_shots=a_shots,
                home_conv=h_conv, away_conv=a_conv,
                over3_rate=over,
                upset=float(ex.get("upset_prob") or 0),
                finished=bool(m.result and m.result.full_score),
            ))
    return rows


# ---------------------------------------------------------------- 数据导出


CSV_HEAD = [
    "日期", "编号", "联赛", "开赛", "主队", "客队",
    "主胜概率", "平概率", "客胜概率", "主队预期进球", "客队预期进球", "预期总进球",
    "首选方向", "首选概率", "首选比分", "全场比分", "半场比分",
    "方向命中", "比分命中", "进球命中", "主胜赔率", "平赔率", "客胜赔率", "让球",
]


def export_rows(days: list[Day]) -> list[dict]:
    """全量逐场导出：预测概率、首选结论、赛果与赔率。"""
    out: list[dict] = []
    for d in sorted(days, key=lambda x: x.date):
        for m in d.matches:
            ex = m.extras or {}
            pr = _probs(m)
            dirs = m.forecasts_of("direction")
            scores = m.forecasts_of("score")
            r = m.result
            spf = (ex.get("odds_full") or {}).get("spf") or {}
            hcp = ""
            if m.odds is not None and m.odds.handicap is not None:
                hcp = m.odds.handicap
            out.append({
                "日期": d.date,
                "编号": m.code,
                "联赛": m.competition,
                "开赛": m.kickoff,
                "主队": m.home.name,
                "客队": m.away.name,
                "主胜概率": round(pr[0], 1) if pr else "",
                "平概率": round(pr[1], 1) if pr else "",
                "客胜概率": round(pr[2], 1) if pr else "",
                "主队预期进球": ex.get("lam_home", ""),
                "客队预期进球": ex.get("lam_away", ""),
                "预期总进球": ex.get("lam_total", ""),
                "首选方向": dirs[0].label if dirs else "",
                "首选概率": round(dirs[0].prob * 100, 1) if dirs else "",
                "首选比分": scores[0].label if scores else "",
                "全场比分": r.full_score if r else "",
                "半场比分": r.half_score if r else "",
                "方向命中": "" if not r or r.direction_hit is None else int(bool(r.direction_hit)),
                "比分命中": "" if not r or r.score_hit is None else int(bool(r.score_hit)),
                "进球命中": "" if not r or r.goals_hit is None else int(bool(r.goals_hit)),
                "主胜赔率": spf.get("胜", ""),
                "平赔率": spf.get("平", ""),
                "客胜赔率": spf.get("负", ""),
                "让球": hcp,
            })
    return out


@dataclass
class NicheRow:
    match_id: str
    day: str
    code: str
    league: str
    home: str
    away: str
    upset: float
    level: str
    home_win: float
    draw: float
    away_win: float
    pick: str
    pick_prob: float


# ---------------------------------------------------------------- 小众精选


MAJOR = ("英超", "西甲", "意甲", "德甲", "法甲", "欧冠", "欧罗巴", "欧协联", "欧国联")


def niche_rows(days: list[Day], limit: int = 40) -> list[NicheRow]:
    """非主流联赛、冷门判定概率偏高的场次。"""
    rows: list[NicheRow] = []
    ordered = sorted((d for d in days if d.matches), key=lambda d: d.date, reverse=True)

    for d in ordered:
        for m in d.matches:
            if m.result and m.result.full_score:
                continue
            ex = m.extras or {}
            lg = (m.competition or "").strip()
            if not lg or any(k in lg for k in MAJOR):
                continue
            pr = _probs(m)
            up = ex.get("upset_prob")
            if not pr or not isinstance(up, (int, float)):
                continue
            dirs = m.forecasts_of("direction")
            rows.append(NicheRow(
                match_id=m.match_id, day=m.day, code=m.code, league=lg,
                home=m.home.name, away=m.away.name,
                upset=float(up), level=str(ex.get("upset_level") or ""),
                home_win=pr[0], draw=pr[1], away_win=pr[2],
                pick=dirs[0].label if dirs else "",
                pick_prob=dirs[0].prob * 100 if dirs else 0.0,
            ))

    rows.sort(key=lambda r: (-r.upset, r.day))
    return rows[:limit]
