"""把全量赛果库拆成按日归档，供引擎按日期回放与校准读取。

引擎（calc_core）按 results_history/{date}.json 逐日读取赛果；本站只维护
一份全量 results_data.json，这里按需增量展开，避免两份数据各自漂移。

用法：python -m matlas.engine.history [--force]
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
SRC = DATA / "results_data.json"
OUT = DATA / "engine" / "results_history"


def materialize(force: bool = False) -> int:
    try:
        src_mtime = SRC.stat().st_mtime
    except OSError:
        print("[engine] 赛果库缺失，跳过归档展开")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = OUT / ".source_mtime"
    try:
        if not force and abs(float(stamp.read_text(encoding="utf-8").strip()) - src_mtime) < 1:
            return 0
    except (OSError, ValueError):
        pass

    raw = json.loads(SRC.read_text(encoding="utf-8"))
    buckets: dict[str, dict] = {}
    for key, rec in raw.items():
        if not isinstance(rec, dict):
            continue
        d = str(rec.get("date") or str(key).split("_", 1)[0])
        if len(d) != 10:
            continue
        buckets.setdefault(d, {})[key] = rec

    for d, rows in buckets.items():
        with open(OUT / f"{d}.json", "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False)
    stamp.write_text(str(src_mtime), encoding="utf-8")
    print(f"[engine] 赛果归档 {len(buckets)} 天 → {OUT.relative_to(ROOT)}")
    return len(buckets)


if __name__ == "__main__":
    import sys

    materialize("--force" in sys.argv)
