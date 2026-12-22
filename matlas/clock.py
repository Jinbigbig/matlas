"""比赛时钟：下一次该做什么、隔多久做，全由赛程表算，不写死时间点。

分档规则（按距开球时间）：
  开球前 4~1.5 小时   warm   15 分钟
  开球前 1.5 小时~开球 hot     5 分钟
  开球~开球后 2.5 小时 live    3 分钟
  开球后 2.5~4 小时    post   10 分钟
  当日还有比赛但不在窗内  idle   30 分钟
  当日无比赛                    长睡到下一比赛日前 4 小时（上限 6 小时）

用法：
    python -m matlas.clock           # 打印当前档位与建议间隔
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIXTURES = DATA / "fixtures.json"

SLOTS: tuple[tuple[int, int, str], ...] = (
    # (起始分钟差, 结束分钟差, 档位)；分钟差 = now - ko
    (-240, -90, "warm"),
    (-90, 0, "hot"),
    (0, 150, "live"),
    (150, 240, "post"),
)
INTERVAL = {"warm": 900, "hot": 300, "live": 180, "post": 600, "idle": 1800, "sleep": 3600}


def _load() -> dict:
    try:
        return json.loads(FIXTURES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def kickoffs(day: str | None = None) -> list[dt.datetime]:
    """某日开球时间列表（已完赛/取消的保留，用于 post 结算窗口）。"""
    days = _load().get("days") or {}
    out: list[dt.datetime] = []
    for d, rows in days.items():
        if day and d != day:
            continue
        for m in rows:
            t = str(m.get("time") or "")
            if len(t) != 5 or ":" not in t:
                continue
            try:
                hh, mm = (int(x) for x in t.split(":"))
                sales_day = dt.date.fromisoformat(d)
                # fixtures.days 以「销售日」分组：12:00 之前开球的场次属于次日凌晨。
                # 例如 2026-12-22 的周二002 04:00 实际是 12-23 04:00，不能再拼成当日凌晨。
                game_day = sales_day + dt.timedelta(days=1) if hh < 12 else sales_day
                out.append(dt.datetime.combine(game_day, dt.time(hh, mm)))
            except ValueError:
                continue
    return sorted(out)


def phase(now: dt.datetime | None = None) -> dict:
    """返回 {phase, interval, active, next_ko, in_window}。"""
    now = now or dt.datetime.now()
    kos = kickoffs()
    best = None
    for ko in kos:
        delta = (now - ko).total_seconds() / 60
        for lo, hi, name in SLOTS:
            if lo <= delta < hi:
                rank = ("live", "hot", "warm", "post").index(name)
                if best is None or rank < best[0]:
                    best = (rank, name, ko)
    upcoming = [k for k in kos if k > now]
    next_ko = upcoming[0].isoformat(" ") if upcoming else ""

    if best:
        name = best[1]
        return {"phase": name, "interval": INTERVAL[name], "active": True,
                "next_ko": next_ko, "in_window": True}

    # 窗外的两种情况：当日还有未开球的比赛 → idle；否则长睡
    same_day = [k for k in upcoming if k.date() == now.date()]
    # 销售日当日尚未开球（包括次日凌晨场）都仍属于活跃日历，版本任务必须继续检测赔率/赛程变化。
    sales_upcoming = [k for k in kickoffs(now.date().isoformat()) if k > now]
    active_idle = bool(same_day or sales_upcoming)
    name = "idle" if active_idle else "sleep"
    interval = INTERVAL[name]
    if name == "sleep" and upcoming:
        gap = (upcoming[0] - now - dt.timedelta(hours=4)).total_seconds()
        # 上限 1 小时：空转只读文件指纹，代价可忽略，
        # 但当天最后一批赛果靠它被及时发现并入静态。
        interval = int(max(1800, min(3600, gap)))
    return {"phase": name, "interval": interval, "active": active_idle,
            "next_ko": next_ko, "in_window": False}


if __name__ == "__main__":
    info = phase()
    print(f"档位 {info['phase']} · 间隔 {info['interval']}s · 下一场 {info['next_ko'] or '—'}")
