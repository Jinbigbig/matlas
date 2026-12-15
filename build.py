#!/usr/bin/env python
"""Matlas 构建入口。

    python build.py                     构建 data/days 下全部交易日
    python build.py --strict            红线自检命中即退出非零
    python build.py --reference 2026-10-22
                                        额外拉第三方对照数据（需联网，默认关闭）

全程离线可跑：不联网、不依赖 CDN、不引第三方 JS。
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from matlas.config import Config, DEFAULT_BASE_URL  # noqa: E402
from matlas.pipeline import render, stamp  # noqa: E402
from matlas.rules import check_site, report  # noqa: E402
from matlas import logos  # noqa: E402
from matlas import power  # noqa: E402
from matlas import slots as slot_registry  # noqa: E402
from matlas.source.base import LocalDirSource, merge_reference  # noqa: E402


def build(cfg: Config, *, strict: bool = False, reference_date: str | None = None) -> int:
    t0 = datetime.now(timezone.utc)

    source = LocalDirSource(cfg.days_dir)
    days = source.load_days()
    if not days:
        print(f"[!] {cfg.days_dir} 下没有交易日数据，先放一份符合契约的 JSON 进去。")
        print("    契约定义见 matlas/models.py，示例见 data/days/。")
        return 1

    # 当场红牌（ESPN 赛后事件，按 match_id 索引）：注入 extras 供比分上方红牌方块渲染。
    # 只有真实赛后数据才写；采集缺失的场次不写，渲染层据此不显示方块。
    red_path = cfg.data_dir / "red_cards.json"
    red_map: dict = {}
    if red_path.exists():
        try:
            red_map = json.loads(red_path.read_text(encoding="utf-8")) or {}
        except (json.JSONDecodeError, OSError):
            red_map = {}
    red_filled = 0

    for d in days:
        for m in d.matches:
            stamp(m)
            rc = red_map.get(m.match_id)
            if rc and (rc.get("home") or rc.get("away")):
                m.extras["red_cards"] = {"home": int(rc.get("home") or 0),
                                         "away": int(rc.get("away") or 0)}
                red_filled += 1
    print(f"[i] 当场红牌：{red_filled} 场有真实赛后红牌数据（data/red_cards.json）")

    # 赛中/赛后详情（ESPN summary：阵容/技术统计/实况事件）：按 match_id 注入 extras，
    # 渲染层据此填充单场页「实况 / 阵容 / 技术统计」tab。未采集到的场次不显示，不臆造。
    detail_path = cfg.data_dir / "match_details.json"
    detail_map: dict = {}
    if detail_path.exists():
        try:
            detail_map = json.loads(detail_path.read_text(encoding="utf-8")) or {}
        except (json.JSONDecodeError, OSError):
            detail_map = {}
    detail_filled = 0
    for d in days:
        for m in d.matches:
            det = detail_map.get(m.match_id)
            if det:
                m.extras["match_detail"] = det
                detail_filled += 1
    print(f"[i] 赛后详情：{detail_filled} 场有 ESPN 阵容/技术统计/实况（data/match_details.json）")

    # FotMob 官方接口采集的专有字段（xG / 禁区触球 / 真实势头 / 球员评分年龄国籍 /
    # 逐脚射门坐标 / 换人双人）——ESPN 不提供，作为第二数据源注入 extras['fotmob']。
    # 采集器 scripts/collectors/_fetch_fotmob_details.py，按 match_id 索引，
    # 未采集到的场次不写，渲染层据此回退到 ESPN / 显示「—」，不臆造。
    fm_path = cfg.data_dir / "fotmob_details.json"
    fm_map: dict = {}
    if fm_path.exists():
        try:
            fm_map = json.loads(fm_path.read_text(encoding="utf-8")) or {}
        except (json.JSONDecodeError, OSError):
            fm_map = {}
    fm_filled = 0
    for d in days:
        for m in d.matches:
            fm = fm_map.get(m.match_id)
            if fm:
                m.extras["fotmob"] = fm
                fm_filled += 1
    print(f"[i] FotMob 数据：{fm_filled} 场有 xG/势头/球员评分/射门坐标（data/fotmob_details.json）")

    filled = logos.apply(days)
    print(f"[i] 队徽：{filled} 处按队名补齐（assets/logo/teams，共 {len(logos.TEAM_CREST)} 个队名可查）")

    history: list = []
    history_path = cfg.data_dir / "history.json"
    if history_path.exists():
        try:
            history = json.loads(history_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            history = []
    drawn = power.compute(days, history=history)
    print(f"[i] 六维战力：{drawn} 场出图（历史赛果自算，样本不足向联赛均值收缩；外补先例 {len(history)} 条）")

    if reference_date:
        try:
            from matlas.source import qiuxiaoce as ref

            raw = ref.fetch_day(reference_date)
            for d in days:
                if d.date == reference_date:
                    merge_reference(d, raw, ref.REF_ATTRIBUTION)
            print(f"[i] 对照数据已并入 {reference_date}：{len(raw.get('matches', []))} 场")
            print(f"    {ref.REF_ATTRIBUTION}")
        except Exception as ex:  # noqa: BLE001
            print(f"[!] 对照源不可用，已跳过（不影响构建）：{ex}")

    stats = render(cfg, days, source)
    print(
        f"[✓] 生成完毕：{stats['days']} 个交易日 / {stats['matches']} 场 / "
        f"{stats['files']} 个文件 → {cfg.out_dir}"
    )

    violations = check_site(cfg.out_dir)
    print(report(violations))
    if violations and strict:
        print("[×] strict 模式下红线违规不允许发布。")
        return 2

    print(f"[i] {slot_registry.summary()}（python build.py --slots 查看明细）")

    dt = (datetime.now(timezone.utc) - t0).total_seconds()
    print(f"[✓] 用时 {dt:.2f}s")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Matlas 静态站点构建器")
    ap.add_argument("--data", type=Path, default=ROOT / "data", help="数据目录")
    ap.add_argument("--out", type=Path, default=ROOT / "_site", help="输出目录")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="站点根 URL，默认线上地址")
    ap.add_argument("--site-name", default="Matlas")
    ap.add_argument("--strict", action="store_true", help="红线违规时以非零码退出")
    ap.add_argument("--reference", metavar="YYYY-MM-DD", help="启用第三方对照源（需联网）")
    ap.add_argument("--slots", action="store_true", help="打印槽位登记表并写入 SLOTS.md")
    ns = ap.parse_args()

    if ns.slots:
        print(slot_registry.summary())
        for s in slot_registry.SLOTS:
            print(f"  [{s.status:7}] {s.name:<8} {s.contract}")
        out = ROOT / "SLOTS.md"
        out.write_text(slot_registry.markdown(), encoding="utf-8")
        print(f"[✓] 已写入 {out}")
        return 0

    cfg = Config(
        site_root=ROOT,
        out_dir=ns.out,
        data_dir=ns.data,
        base_url=ns.base_url.rstrip("/"),
        site_name=ns.site_name,
    )
    try:
        return build(cfg, strict=ns.strict, reference_date=ns.reference)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
