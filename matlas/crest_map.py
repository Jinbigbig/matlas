"""队名 → 队徽素材的自动补图与持久映射（来源：网易红彩 / 备用联赛库）。

素材落在 `assets/logo/teams/`，本模块用网易命名（`wy_<nanoTeamCode>.png`）
与备用联赛库命名（`tsdb_<id>.png`）；旧球小策静态编号表已不参与取数。

映射落在 `data/crest_map.json` 随仓库走：补一次，之后每次构建直接命中。
本轮补不到图的队记进 `data/crest_pending.json`，下一轮采集自动重试，
等该队进入赛程源或网易赛程即可自动补齐，不需要人工加映射。
"""

from __future__ import annotations

import functools
import json
import urllib.parse
import urllib.request
from pathlib import Path

from .config import write_text_safe

ROOT = Path(__file__).resolve().parent.parent
CREST_DIR = ROOT / "assets" / "logo" / "teams"
MAP_FILE = ROOT / "data" / "crest_map.json"
PENDING_FILE = ROOT / "data" / "crest_pending.json"
ALIAS_FILE = ROOT / "data" / "crest_alias.json"

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
TSDB_SEARCH = "https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t={q}"

_CACHE: dict | None = None


def _load(path: Path) -> dict:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _all() -> dict:
    global _CACHE
    if _CACHE is None:
        _CACHE = _load(MAP_FILE)
    return _CACHE


def _save() -> None:
    MAP_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_text_safe(
        MAP_FILE,
        json.dumps(_all(), ensure_ascii=False, indent=1, sort_keys=True) + "\n",
    )


@functools.lru_cache(maxsize=8192)
def file_for(name: str) -> str:
    """队名对应的素材文件名；文件不在盘上就视为没有。"""
    rec = _all().get((name or "").strip()) or {}
    f = str(rec.get("file") or "")
    return f if f and (CREST_DIR / f).exists() else ""


def path_for(name: str) -> str:
    """站点相对路径；没有素材返回空串，渲染层退回首字占位。"""
    f = file_for(name)
    return f"assets/logo/teams/{f}" if f else ""


def _get(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _is_image(blob: bytes) -> bool:
    """上游队徽库混用 PNG/GIF/JPEG/WEBP（扩展名未必对），按魔数收。"""
    return (blob[:4] == b"\x89PNG" or blob[:3] == b"GIF"
            or blob[:2] == b"\xff\xd8" or blob[:4] == b"RIFF")


def _write_img(blob: bytes, fname: str) -> bool:
    if not _is_image(blob) or len(blob) < 200:
        return False
    CREST_DIR.mkdir(parents=True, exist_ok=True)
    (CREST_DIR / fname).write_bytes(blob)
    return True


def _tsdb_badge(en: str) -> tuple[str, str]:
    """英文队名 → (队徽地址, 备用库编号)；搜不到返回空。"""
    q = (en or "").strip()
    if not q:
        return "", ""
    try:
        payload = json.loads(_get(TSDB_SEARCH.format(q=urllib.parse.quote(q))))
    except Exception:  # noqa: BLE001 - 备用源失败不影响主流程
        return "", ""
    teams = payload.get("teams") or []
    if not teams:
        return "", ""
    hit = teams[0]
    return str(hit.get("strBadge") or ""), str(hit.get("idTeam") or "")


def add(name: str, icon: str = "", en: str = "", src: str = "wy") -> bool:
    """给单个队名补图并记映射。已有素材直接返回 True（幂等）。"""
    name = (name or "").strip()
    if not name:
        return False
    if file_for(name):
        return True
    if _static_hit(name):
        return True
    icon = (icon or "").strip()
    en = (en or "").strip() or alias(name)
    code = ""
    if icon and src == "wy":
        # 网易队徽按 nanoTeamCode 组织，文件名取末段数字便于人工核对
        stem = icon.rsplit("/", 1)[-1]
        digits = "".join(ch for ch in stem.split(".")[0] if ch.isdigit())
        code = digits.split("_")[-1] if digits else ""
        fname = f"wy_{code}.png" if code else f"wy_{abs(hash(name)) % 10**8}.png"
    else:
        badge, tid = _tsdb_badge(en)
        if not badge:
            return False
        icon, code = badge, tid
        fname = f"tsdb_{tid}.png" if tid else f"tsdb_{abs(hash(name)) % 10**8}.png"
    if not icon:
        return False
    try:
        blob = _get(icon, timeout=20)
    except Exception:  # noqa: BLE001
        return False
    if not _write_img(blob, fname):
        return False
    _all()[name] = {"file": fname, "src": src if src == "wy" else "tsdb",
                    "en": en}
    _save()
    remember_alias(name, en)
    file_for.cache_clear()
    return True


def _static_hit(name: str) -> bool:
    """官方 teamId 表已覆盖的队名不必再补（避免同一支队存两份素材）。

    2026-12-16：原先查球小策 TEAM_CREST，现改为查 FotMob 官方 ID 表——
    官方图由 crest_url 实时取，已覆盖的队无需网易补图。
    """
    try:
        from .logos import _fm_team_ids
        return bool(_fm_team_ids().get((name or "").strip()))
    except Exception:  # noqa: BLE001 - 导入期循环保护
        return False


def alias(name: str) -> str:
    """中文队名 → 英文名（红彩给过的、或历史上补图时确认过的）。"""
    key = (name or "").strip()
    if not key:
        return ""
    return str(_load(ALIAS_FILE).get(key) or "")


def remember_alias(name: str, en: str) -> None:
    """把中文队名与英文名绑起来，下次没图标地址时可直接查备用库。"""
    name, en = (name or "").strip(), (en or "").strip()
    if not name or not en:
        return
    reg = _load(ALIAS_FILE)
    if reg.get(name) == en:
        return
    reg[name] = en
    ALIAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_text_safe(ALIAS_FILE, json.dumps(reg, ensure_ascii=False,
                                           indent=1, sort_keys=True) + "\n")


def link(name: str, target: str) -> bool:
    """同一支队的另一个叫法，共用一份素材（如「马姆洛迪」=「马姆洛迪日落」）。"""
    name, target = (name or "").strip(), (target or "").strip()
    f = file_for(target)
    if not name or not f:
        return False
    rec = _all().get(target) or {}
    _all()[name] = {"file": f, "src": rec.get("src", "tsdb"),
                    "en": rec.get("en", "")}
    _save()
    if rec.get("en"):
        remember_alias(name, rec["en"])
    file_for.cache_clear()
    return True


def fill(rows: list[dict]) -> dict:
    """批量补图。rows 元素：{name, icon, en}。

    顺序：静态编号表 → 既有映射 → 网易图标 → 备用联赛库（靠英文名）
    → 仍失败记 pending。
    返回 {'ok': n, 'fail': [...]}，失败不抛异常。
    """
    ok, fail = 0, []
    for r in rows or []:
        name = str(r.get("name") or "").strip()
        if not name:
            continue
        if file_for(name) or _static_hit(name):
            ok += 1
            continue
        if add(name, str(r.get("icon") or ""), str(r.get("en") or ""),
               "wy" if r.get("icon") else "tsdb"):
            ok += 1
        else:
            fail.append(name)
    if fail:
        pend = _load(PENDING_FILE)
        for n in fail:
            pend[n] = pend.get(n, 0) + 1
        PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
        write_text_safe(PENDING_FILE, json.dumps(pend, ensure_ascii=False,
                                                 indent=1, sort_keys=True) + "\n")
    return {"ok": ok, "fail": fail}


def pending_names() -> list[str]:
    return sorted(_load(PENDING_FILE))


def sweep(days: int = 7) -> dict:
    """回扫近期交易日里仍缺队徽的队，用已知英文名/备用库再补一次。

    每天采集后自动跑：漏掉的队只要后来出现过（或被别名表记住），
    下一轮就会自动补齐，不需要人工加映射。
    """
    from . import logos  # 运行时导入：logos 顶层反向依赖本模块

    rows, seen = [], set()
    files = sorted((ROOT / "data" / "days").glob("*.json"))[-days:]
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for m in d.get("matches") or []:
            for side in ("home", "away"):
                nm = str((m.get(side) or {}).get("name") or "").strip()
                if not nm or nm in seen:
                    continue
                seen.add(nm)
                if logos.crest_url(nm):
                    continue
                rows.append({"name": nm, "en": alias(nm)})
    return fill(rows) if rows else {"ok": 0, "fail": []}


def stats() -> str:
    return (f"映射 {len(_all())} 队 / 别名 {len(_load(ALIAS_FILE))} 个"
            f" / 缺图待补 {len(pending_names())} 队")
