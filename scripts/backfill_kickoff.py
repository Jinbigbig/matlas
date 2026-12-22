#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""开赛时间回填：data/days/*.json 中 kickoff 为空的场次按真实来源补齐。

顺序：
  1. match_times.json（网易竞彩赛程，按日期窗口 + 编号）
  2. FotMob 联赛赛程（data/fotmob_fixtures.json 的 utc，按队名→teamId 配对）
同时把全部非空 kickoff 写入 data/kickoffs.json（持久库，供 import_data 重导沿用）。
找不到的时间保持为空，不臆造。
"""
from __future__ import annotations

import json
import pathlib
import sys
import datetime as dt

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import import_data as I  # noqa: E402
from matlas.config import write_text_safe  # noqa: E402


def main() -> None:
    days_dir = I.OUT_DIR
    times_days, times_idx = I._load_match_times()
    store = I._load_kickoff_store()
    try:
        fx_days = (json.loads((ROOT / "data" / "fixtures.json").read_text(encoding="utf-8")).get("days") or {})
    except (OSError, ValueError):
        fx_days = {}
    filled_times = filled_fm = still_empty = 0
    for f in sorted(days_dir.glob("*.json")):
        if len(f.stem) != 10:
            continue
        date = f.stem
        day = json.loads(f.read_text(encoding="utf-8"))
        changed = False
        for m in day.get("matches") or []:
            mid = str(m.get("match_id") or "")
            ko = str(m.get("kickoff") or "").strip()
            if ko:
                store.setdefault(mid, ko)
                continue
            if not ko and date in times_days:
                ko = str(times_idx.get(str(m.get("code") or ""), "") or "")
                if ko:
                    filled_times += 1
            if not ko:
                ko = I._fm_fixture_kickoff(date, str(m.get("home", {}).get("name") or ""),
                                           str(m.get("away", {}).get("name") or ""))
                if ko:
                    filled_fm += 1
            if not ko:
                # 冷门杯赛（如意超杯）不在 FotMob 联赛白名单，仍可由当日竞彩赛程的时间补齐。
                for r in fx_days.get(date) or []:
                    if str(r.get("code") or "") != str(m.get("code") or "") or not r.get("time"):
                        continue
                    tm = str(r.get("time") or "")
                    try:
                        hh = int(tm[:2])
                        gd = dt.date.fromisoformat(date) + dt.timedelta(days=1 if hh < 12 else 0)
                        ko = f"{gd.isoformat()} {tm}"
                        filled_fm += 1
                    except ValueError:
                        pass
                    break
            if not ko:
                ko = store.get(mid, "")
            if ko:
                m["kickoff"] = ko
                store[mid] = ko
                changed = True
            else:
                still_empty += 1
        if changed:
            write_text_safe(f, json.dumps(day, ensure_ascii=False, indent=1) + "\n")
    write_text_safe(I.KICKOFF_STORE_JSON,
                    json.dumps(store, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"[ok] 网易补 {filled_times} 场 / FotMob 补 {filled_fm} 场 / 仍为空 {still_empty} 场 / 持久库 {len(store)} 条")


if __name__ == "__main__":
    main()
