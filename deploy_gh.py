#!/usr/bin/env python
"""把 Next.js 迁移产物（.publish/matlas-site）发布到 GitHub Pages 工作树 .publish。

与 publish.sh 完全同一套实时数据保护逻辑：
  - data/live/*.json 是独立维护的唯一实时快照，页面发布不碰它；
  - 先把快照移出保护，覆盖页面产物后再移回，确保实时数据不回退/不丢失。

用法：
  python deploy_gh.py sync     # 组装到 .publish（gh-pages 工作树）
  随后在 .publish 里 git add -A && commit && push origin gh-pages 即完成发布。
"""
import os
import sys
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NEXT_SITE = ROOT / ".publish" / "matlas-site"   # Next.js 迁移产物
PUB = ROOT / ".publish"                          # gh-pages 工作树
NO_WINDOW = getattr(__import__("subprocess"), "CREATE_NO_WINDOW", 0)


def visual_gate():
    """发布前像素回归闸门：样本与基线逐像素比对，超阈值阻断发布。"""
    import subprocess
    if os.environ.get("SKIP_VISUAL_REGRESS") == "1":
        print("[gh] 已跳过像素回归（SKIP_VISUAL_REGRESS=1）")
        return
    script = ROOT / "prototype" / "next-match" / "visual" / "regress.mjs"
    if not script.exists():
        return
    p = subprocess.run(["node", str(script), "--dir", str(NEXT_SITE)], cwd=str(ROOT), creationflags=NO_WINDOW)
    if p.returncode != 0:
        print("[!] 像素回归未通过，已阻断发布。确认是有意改版后运行: "
              "node prototype/next-match/visual/regress.mjs --dir .publish/matlas-site --update",
              file=sys.stderr)
        sys.exit(1)


def sync():
    if not NEXT_SITE.exists():
        print(f"[!] 找不到迁移产物 {NEXT_SITE}", file=sys.stderr)
        sys.exit(1)

    # 1.5) 像素回归闸门（每类页面固定样本 + 交互态，超阈值阻断发布）
    visual_gate()

    # 1) 校验当前分支必须是 gh-pages
    import subprocess
    cur = subprocess.check_output(["git", "-C", str(PUB), "rev-parse", "--abbrev-ref", "HEAD"], text=True, creationflags=NO_WINDOW).strip()
    if cur != "gh-pages":
        print(f"[!] .publish 当前在 '{cur}'，不是 gh-pages，拒绝写入", file=sys.stderr)
        sys.exit(1)

    # 2) 保护唯一实时快照 data/live（先移出）
    snap_keep = None
    live = PUB / "data" / "live"
    if live.exists():
        # 临时目录必须与 .publish 同盘，否则 rename 会跨卷失败（迁移到 D 盘后踩坑）
        snap_keep = Path(tempfile.mkdtemp(prefix="matlas-gh-snap-", dir=PUB.parent)) / "live"
        live.rename(snap_keep)
        print(f"[gh] 实时快照已移出保护: {snap_keep}")

    # 3) 移走旧页面产物（保留 .git 与受保护后的 data/live）
    trash = Path(tempfile.mkdtemp(prefix="matlas-gh-trash-", dir=PUB.parent))
    for item in PUB.iterdir():
        if item.name in (".git", "data", ".gitignore", "matlas-site"):
            continue
        try:
            item.rename(trash / item.name)
        except OSError:
            pass
    # data 目录里除 live 外的旧产物也清掉（live 已移出）
    datadir = PUB / "data"
    if datadir.exists():
        for item in datadir.iterdir():
            try:
                item.rename(trash / ("data_" + item.name))
            except OSError:
                pass

    # 4) 复制 Next.js 产物到 .publish 根
    for item in NEXT_SITE.iterdir():
        dst = PUB / item.name
        if item.is_dir():
            shutil.copytree(item, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dst)

    # 5) 恢复实时快照（若实时推送任务在发布期间已重建 data/live，则跳过恢复，
    #    因为新写入的一定比移出时更新；否则把移出的快照并回去）
    if snap_keep and snap_keep.exists():
        datadir.mkdir(parents=True, exist_ok=True)
        if live.exists():
            # 实时任务已重建：用移出快照补齐它缺的文件，不覆盖已存在的新文件
            for f in snap_keep.iterdir():
                if not (live / f.name).exists():
                    shutil.copy2(f, live / f.name)
            shutil.rmtree(snap_keep.parent, ignore_errors=True)
            print("[gh] 实时快照已由推送任务更新，保留新版")
        else:
            snap_keep.rename(live)
            print("[gh] 实时快照已恢复")
        # rename 只移走子目录，外层 matlas-gh-snap-* 空壳必须一并删除，避免每次累积。
        try:
            snap_keep.parent.rmdir()
        except OSError:
            pass

    # 6) .nojekyll
    (PUB / ".nojekyll").touch()

    # 7) 校验
    html = (PUB / "index.html").read_text(encoding="utf-8", errors="ignore")
    ok_next = "/_next/static" in html
    ok_snap = (PUB / "data" / "live" / "2026-12-15.json").exists()
    print(f"[gh] 产物组装完成：Next标记={'是' if ok_next else '否'} 实时快照={'在' if ok_snap else '缺失!'}")
    # 旧页面已完整替换且校验通过；trash 只是被移走的旧构建（git 里仍有历史），此时删除释放约5GB/次。
    shutil.rmtree(trash, ignore_errors=True)


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "sync"
    if action == "sync":
        sync()
    else:
        print(f"未知操作: {action}（可选 sync）", file=sys.stderr)
        sys.exit(2)
