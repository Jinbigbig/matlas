"""一次性回补：给已落盘的 FotMob events 补 short/进球后比分/助攻/乌龙球。

助攻来自 data/match_details.json 的 ESPN 真实文本（"Assisted by X"），
进球后比分按 is_home 累计，乌龙球按阵容归属判定。均为真实数据推导，不臆造。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FM = ROOT / "data" / "fotmob_details.json"
ES = ROOT / "data" / "match_details.json"

fm = json.loads(FM.read_text(encoding="utf-8"))
es = json.loads(ES.read_text(encoding="utf-8"))


def short_name(name):
    name = str(name or "").strip()
    return name.split()[-1] if name else ""


updated = assist_n = own_n = score_n = 0
for mid, v in fm.items():
    events = v.get("events") or []
    if not events:
        continue
    lu = v.get("lineup") or {}
    home, away = set(), set()
    for side, bucket in (("home", home), ("away", away)):
        node = lu.get(side) or {}
        for pl in (node.get("starters") or []) + (node.get("subs") or []):
            if pl.get("name"):
                bucket.add(str(pl["name"]).strip())

    esp_by_min = {}
    for x in (es.get(mid) or {}).get("events") or []:
        mm = re.search(r"(\d+)", str(x.get("minute") or ""))
        if mm and x.get("scoring"):
            esp_by_min.setdefault(int(mm.group(1)), x.get("text") or "")

    gh = ga = 0
    changed = False
    for e in events:
        if e.get("type") == "Half":
            gh, ga = 0, ga
        if e.get("type") != "Goal":
            continue
        m = re.search(r"(\d+)", str(e.get("minute") or ""))
        try:
            hg = int(e.get("home_score") or 0)
            ag = int(e.get("away_score") or 0)
        except (TypeError, ValueError):
            hg = ag = 0
        own = ((e.get("player") in home and not e.get("is_home"))
               or (e.get("player") in away and e.get("is_home")))
        if own and not e.get("own_goal"):
            e["own_goal"] = True
            own_n += 1
            changed = True
        if e.get("is_home"):
            hg += 1
        else:
            ag += 1
        if e.get("new_home") is None:
            e["new_home"] = hg
            e["new_away"] = ag
            score_n += 1
            changed = True
        if not e.get("short"):
            s = short_name(e.get("player"))
            e["short"] = s
            changed = True
        if not e.get("assist") and m:
            txt = esp_by_min.get(int(m.group(1)), "")
            am = re.search(r"Assisted by ([^,.]+)", txt)
            if am:
                e["assist"] = am.group(1).strip()
                assist_n += 1
                changed = True
    if changed:
        updated += 1

FM.write_text(json.dumps(fm, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"回补场次 {updated}，进球后比分 {score_n}，助攻 {assist_n}，乌龙 {own_n}")
