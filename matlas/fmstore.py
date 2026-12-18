"""FotMob 单场明细存储：data/fotmob_details/<match_id>.json（一场一文件）。

全量 1300+ 场的明细合计 100MB+，单文件会超出 GitHub 单文件上限，且构建时
逐页读取整份文件代价过高，故按 match_id 分文件存放。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DETAIL_DIR = ROOT / "data" / "fotmob_details"
LEGACY = ROOT / "data" / "fotmob_details.json"
_CACHE: dict[str, dict | None] = {}


def path_of(mid: str) -> Path:
    return DETAIL_DIR / f"{mid}.json"


def one(mid: str) -> dict:
    """单场明细，无则返回空 dict。"""
    key = str(mid)
    if key in _CACHE:
        return _CACHE[key] or {}
    p = path_of(key)
    obj = None
    if p.exists():
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            obj = None
    _CACHE[key] = obj
    return obj or {}


def has(mid: str) -> bool:
    return path_of(str(mid)).exists()


def save(mid: str, obj: dict) -> None:
    key = str(mid)
    DETAIL_DIR.mkdir(parents=True, exist_ok=True)
    p = path_of(key)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(p)
    _CACHE[key] = obj


def ids() -> list[str]:
    if not DETAIL_DIR.exists():
        return []
    return sorted(p.stem for p in DETAIL_DIR.glob("*.json"))


def load_all() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for mid in ids():
        obj = one(mid)
        if obj:
            out[mid] = obj
    return out


def clear_cache() -> None:
    _CACHE.clear()
