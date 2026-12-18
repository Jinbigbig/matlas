#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""回填 FotMob 明细里的裁判/教练本人头像 id。

背景：_extract 旧版本只保存了 infoBox.Referee.imgUrl（这是国家足协队徽，不是裁判本人）
与教练 name/age/country，导致单场页绝大多数裁判、教练只能显示首字母占位。
这里按已落盘明细里的 match_id（FotMob 数字 matchId）重取 matchDetails 的身份字段：
  Referee.id                              -> playerimages/<id>.png
  lineup.homeTeam.coach.id / awayTeam...  -> playerimages/<id>.png
只补 identity 与头像 URL，不覆盖已落盘的统计/事件/势头。
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import importlib.util
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DETAILS_DIR = ROOT / "data" / "fotmob_details"
IMG = "https://images.fotmob.com/image_resources/playerimages/{}.png"

spec = importlib.util.spec_from_file_location("fdc", pathlib.Path(__file__).with_name("_fetch_fotmob_details.py"))
fdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdc)


def fetch_people(mid: str, fm_id: str) -> tuple[str, dict | None]:
    raw = fdc.api(f"/api/data/matchDetails?matchId={fm_id}", timeout=45)
    if not isinstance(raw, dict):
        return mid, None
    c = raw.get("content") or {}
    ib = (c.get("matchFacts") or {}).get("infoBox") or {}
    ref = ib.get("Referee") or {}
    out: dict = {"referee": {}, "coach": {}}
    if ref.get("id"):
        out["referee"] = {"id": str(ref["id"]), "img": IMG.format(ref["id"])}
    lu = c.get("lineup") or {}
    for side, key in (("home", "homeTeam"), ("away", "awayTeam")):
        co = (lu.get(key) or {}).get("coach") or {}
        if co.get("id"):
            out["coach"][side] = {"id": str(co["id"]), "img": IMG.format(co["id"]),
                                  "name": co.get("name") or ""}
    return mid, out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 场（调试）")
    ap.add_argument("--only", default="", help="只处理指定 match_id，逗号分隔")
    ap.add_argument("--missing", action="store_true", help="只补头像仍缺失的场次")
    args = ap.parse_args()
    sys.path.insert(0, str(ROOT))
    from matlas import fmstore

    details = fmstore.load_all()
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    items = [(mid, str(d.get("match_id") or "")) for mid, d in details.items() if d.get("match_id")]
    if args.missing:
        def _complete(d: dict) -> bool:
            ref_img = str((d.get("referee") or {}).get("img") or "")
            lu = d.get("lineup") or {}
            return all(
                "/playerimages/" in ref_img
                and "/playerimages/" in str(((lu.get(side) or {}).get("coach") or {}).get("img") or "")
                for side in ("home", "away")
            )
        items = [x for x in items if not _complete(details.get(x[0]) or {})]
    if only:
        items = [x for x in items if x[0] in only]
    if args.limit:
        items = items[: args.limit]
    print(f"[people] targets={len(items)} workers={args.workers}", flush=True)
    t0 = time.time()
    done = failed = 0
    with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(fetch_people, mid, fm_id) for mid, fm_id in items]
        for fut in cf.as_completed(futs):
            mid, people = fut.result()
            if not people or not (people.get("referee") or people.get("coach")):
                failed += 1
                continue
            d = details.get(mid)
            if not d:
                failed += 1
                continue
            ref = d.setdefault("referee", {})
            if people["referee"]:
                ref.update(people["referee"])
            for side in ("home", "away"):
                p = people["coach"].get(side)
                if not p:
                    continue
                co = d.setdefault("lineup", {}).setdefault(side, {}).setdefault("coach", {})
                co["id"] = p["id"]
                co["img"] = p["img"]
            fmstore.save(mid, d)
            done += 1
            if done % 25 == 0:
                print(f"[people] {done}/{len(items)} failed={failed} {time.time() - t0:.0f}s", flush=True)
    print(f"[people] done={done} failed={failed} total={len(items)} {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
