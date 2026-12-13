"""引擎运行入口：装配输入 → 展开赛果归档 → 计算 → 快照落盘到 data/pred。

一次调用只算一个交易日（引擎在导入时即固定日期），多日请分批调用。

用法：
    python -m matlas.engine.run                 # 今天
    python -m matlas.engine.run 2026-12-13      # 指定交易日
"""
from __future__ import annotations

import datetime as dt
import sys

from . import history, input as engine_input


def run(date: str | None = None) -> str:
    day = date or dt.date.today().isoformat()
    engine_input.write(day)
    history.materialize()
    sys.argv = [sys.argv[0], day]
    from . import calc_core

    calc_core.main()
    return f"data/pred/{day}.json"


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else None)
