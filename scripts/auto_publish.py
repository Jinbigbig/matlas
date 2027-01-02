#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据变化后的完整自动发布：Python strict → Next build → sync → 视觉门 → GH → CF。

由 scripts/collect_lottery.py::run_version 触发的独立计划任务 matlas-auto-publish 执行。
全过程持有 data/.auto_publish.lock 阻止重复全量发布，但不阻塞分钟级实时采集；
仅在同步/校验/提交 .publish 的短窗口另持 data/.git_publish.lock，和实时快照提交互斥。
每一步输出与失败原因追加到 data/auto_publish.log 和 data/.auto_publish_last.json。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = Path(sys.executable)
PUB = ROOT / ".publish"
PAGE = PUB / "matlas-site"
STAGE = PUB / "matlas-site-cf"
NEXT = ROOT / "prototype" / "next-match"
LOCK = ROOT / "data" / ".auto_publish.lock"
GIT_LOCK = ROOT / "data" / ".git_publish.lock"
LOG = ROOT / "data" / "auto_publish.log"
LAST = ROOT / "data" / ".auto_publish_last.json"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# 17 个像素样本都随当天真实数据变化（比分/名单/排行/赔率）；自动链只允许更新这些已知样本，
# 且 pageErrors 必须为0，未知样本/页面脚本错误仍然阻断。结果读取机器可读 JSON，不解析带 ANSI 的终端表格。
ALLOW_DYNAMIC = {
    "home", "home-fav", "home-cal", "matches", "match-facts", "match-compare", "match-intel", "preview",
    "league-epl", "league-seriea", "league-ucl", "standings-epl", "standings-seriea", "standings-ucl",
    "team-ars", "team-liv", "team-juve",
}


def log(msg: str) -> None:
    line = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        # pythonw/重定向到 gbk 文件时 wrangler 的 emoji 不能直接 print；日志文件始终 UTF-8。
        try:
            sys.stdout.buffer.write((line + "\n").encode("utf-8"))
            sys.stdout.buffer.flush()
        except Exception:  # noqa: BLE001
            pass
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def write_last(obj: dict) -> None:
    try:
        LAST.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def acquire() -> bool:
    try:
        if LOCK.exists() and time.time() - LOCK.stat().st_mtime > 3 * 3600:
            LOCK.unlink(missing_ok=True)
        fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"{os.getpid()} {dt.datetime.now().isoformat()}\n".encode())
        os.close(fd)
        return True
    except FileExistsError:
        return False
    except OSError:
        return False


def run(label: str, cmd: list[str], *, cwd: Path = ROOT, timeout: int = 900, env: dict | None = None) -> bool:
    t0 = time.time()
    log(f"开始 {label}: {cmd[0]}")
    try:
        p = subprocess.run(cmd, cwd=str(cwd), env=env, timeout=timeout, creationflags=NO_WINDOW,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        log(f"失败 {label}: 超时 {timeout}s")
        return False
    except OSError as ex:
        log(f"失败 {label}: {type(ex).__name__}: {ex}")
        return False
    out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
    for ln in (out.splitlines() or [""])[-4:]:
        log(f"  {label}: {ln[:240]}")
    if p.returncode != 0:
        log(f"失败 {label} exit={p.returncode}: {out[-1200:]}")
        return False
    log(f"完成 {label} ({time.time() - t0:.0f}s)")
    return True


def env_next(node: str) -> dict:
    env = os.environ.copy()
    env.update({"NEXT_BASE": "matlas", "NEXT_DIST_DIR": ".next-live-final",
                "NEXT_BUILD_CPUS": "2", "NODE_OPTIONS": "--max-old-space-size=3072"})
    env["PATH"] = str(Path(node).parent) + os.pathsep + env.get("PATH", "")
    return env


def read_env() -> dict:
    env = os.environ.copy()
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k == "CF_ACCOUNT_ID":
                    env["CF_ACCOUNT_ID"] = v
                    env["CLOUDFLARE_ACCOUNT_ID"] = v
                elif k == "CF_API_TOKEN":
                    env["CF_API_TOKEN"] = v
                    env["CLOUDFLARE_API_TOKEN"] = v
    env["NO_COLOR"] = "1"
    return env


def git_pub(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(PUB)] + args, capture_output=True, timeout=timeout, creationflags=NO_WINDOW)


def publish_gh(runid: str) -> str:
    """提交并推送已通过视觉门的 .publish；返回短 commit，失败返回空串。"""
    for i in range(18):
        a = git_pub(["add", "-A"])
        if a.returncode != 0:
            time.sleep(4)
            continue
        if git_pub(["diff", "--cached", "--quiet"]).returncode == 0:
            break
        # 大仓库自动 gc/repack 往往额外阻塞数分钟；自动发布提交禁用后台维护，避免尾延迟。
        c = git_pub(["-c", "maintenance.auto=false", "-c", "gc.auto=0", "commit", "-q", "-m",
                     f"site: 自动发布 {runid} 已验证全站数据/静态产物"])
        if c.returncode == 0:
            break
        time.sleep(4)
    else:
        log("失败 GH 提交: index.lock/commit 重试耗尽")
        return ""
    head = git_pub(["rev-parse", "--short", "HEAD"]).stdout.decode("utf-8", "replace").strip()
    for i in range(4):
        try:
            # 大仓库（数万文件、含实时快照持续提交）推送常超过4分钟；2026-12-28 多次 240s 超时把整条链卡在 CF 之前。
            p = git_pub(["push", "origin", "gh-pages"], timeout=1200)
        except subprocess.TimeoutExpired:
            log(f"GH push 第{i + 1}次超过1200s，检查远端后重试")
            time.sleep(8)
            continue
        if p.returncode == 0:
            log(f"GH 已推送 {head}")
            return head
        log(f"GH push 重试 {i + 1}: {p.stderr.decode('utf-8', 'replace').strip()[-160:]}")
        git_pub(["fetch", "origin", "gh-pages"])
        git_pub(["rebase", "origin/gh-pages"])
        time.sleep(5)
    log("失败 GH push 重试耗尽")
    return ""


def deploy_cf(runid: str) -> str:
    """完整 CF staging + wrangler deploy；返回最终 URL，失败返回空串。"""
    try:
        if STAGE.exists():
            shutil.rmtree(STAGE)
        rc = subprocess.run(["robocopy", str(PAGE), str(STAGE), "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP", "/MT:8"], creationflags=NO_WINDOW,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600).returncode
        if rc >= 8:
            log(f"失败 CF robocopy rc={rc}")
            return ""
        # CF Pages 免费版上限 20000 文件；assets/logo/players 有一万多张历史球员图，仅保留页面引用的 ID。
        ref_file = ROOT / "scripts" / "player_ref_ids.json"
        players_dir = STAGE / "assets" / "logo" / "players"
        if ref_file.exists() and players_dir.exists():
            refs = set(json.loads(ref_file.read_text(encoding="utf-8")))
            removed = 0
            for img in players_dir.iterdir():
                if img.is_file() and img.suffix.lower() == ".png" and img.stem not in refs:
                    img.unlink(missing_ok=True)
                    removed += 1
            log(f"CF staging 清理未引用球员图 {removed} 张，保留 {len(refs)} 个引用 ID")
        live_src = PUB / "data" / "live"
        if live_src.exists():
            shutil.copytree(live_src, STAGE / "data" / "live", dirs_exist_ok=True)
        (STAGE / "_redirects").write_bytes(b"/matlas/*\t/:splat\t200\n")
        local = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))
        # npx 的缓存目录哈希会随 npm cache 清理/重装变化（本机曾是320266…，12-28变成612146…），不能写死。
        npx_root = Path(local) / "npm-cache" / "_npx"
        matches = sorted(npx_root.glob("*/node_modules/wrangler/bin/wrangler.js"), key=lambda p: p.stat().st_mtime, reverse=True)
        wrangler = matches[0] if matches else None
        node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
        if wrangler is None or not wrangler.exists():
            log(f"失败 CF: wrangler 不存在 {npx_root}")
            return ""
        t0 = time.time()
        log("开始 CF deploy（约15分钟）")
        p = subprocess.run([node, str(wrangler), "pages", "deploy", str(STAGE.relative_to(ROOT)), "--project-name", "matlas",
                            "--branch", "main", "--commit-dirty=true"], cwd=str(ROOT), env=read_env(),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1800, creationflags=NO_WINDOW)
        out = (p.stdout or b"").decode("utf-8", errors="replace")
        urls = re.findall(r"https://[a-z0-9]+\.matlas-ath\.pages\.dev", out)
        if p.returncode != 0 or not urls:
            log(f"失败 CF deploy exit={p.returncode}: {out[-1000:]}")
            return ""
        url = urls[-1]
        log(f"完成 CF deploy ({time.time() - t0:.0f}s): {url}")
        return url
    except Exception as ex:  # noqa: BLE001
        log(f"失败 CF deploy: {type(ex).__name__}: {ex}")
        return ""
    finally:
        try:
            if STAGE.exists():
                shutil.rmtree(STAGE, ignore_errors=True)
        except OSError:
            pass


def main() -> int:
    # 无论从计划任务 pythonw 还是手工触发，子 Python(build/import/Next数据桥)都以 UTF-8 输出，避免 emoji 日志在 cp936 下崩溃。
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("PYTHONUTF8", "1")
    # 仅用于本次构建/视觉门已成功、后续提交超时的恢复；正常定时任务永远完整重建。
    if "--resume-publish" in sys.argv:
        if not acquire():
            print("已有自动发布在运行")
            return 75
        runid = "resume-" + dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        info = {"runid": runid, "started": dt.datetime.now().isoformat(), "ok": False, "resumed": True}
        t0 = time.time()
        try:
            log(f"========== 恢复已验证产物的发布 {runid} ==========")
            commit = publish_gh(runid)
            if not commit:
                return 1
            info["gh_commit"] = commit
            url = deploy_cf(runid)
            if not url:
                return 1
            info.update({"ok": True, "cf_url": url, "duration_s": round(time.time() - t0)})
            log(f"========== 恢复发布成功 {runid}: GH {commit} / CF {url} ==========")
            return 0
        finally:
            info.setdefault("duration_s", round(time.time() - t0))
            info["finished"] = dt.datetime.now().isoformat()
            write_last(info)
            LOCK.unlink(missing_ok=True)
    if not acquire():
        print("已有自动发布在运行，跳过本轮")
        # 忙碌不是成功：collect_lottery 看到非0不会推进 version_state，下一轮会继续确认。
        return 75
    runid = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    t0 = time.time()
    info: dict = {"runid": runid, "started": dt.datetime.now().isoformat(), "ok": False}
    # 版本状态由实际完成构建发布的 auto_publish 写回，采集父进程只负责快速触发，不再阻塞分钟实时任务。
    sys.path.insert(0, str(ROOT / "scripts"))
    import collect_lottery as _collector
    start_stamp = _collector._stamp()
    start_results = _collector._results_mtime()
    git_lock_held = False
    backup = ROOT / ".tmp" / f"next-old-auto-{runid}"
    try:
        log(f"========== 自动发布开始 {runid} ==========")
        write_last(info)
        # 被历史超时强杀的运行来不及执行 finally，启动时顺手清理超过2小时的旧 Next 备份。
        try:
            for old in (ROOT / ".tmp").glob("next-old-auto-*"):
                if old.is_dir() and time.time() - old.stat().st_mtime > 7200:
                    shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass
        # 1) Python strict
        if not run("Python strict 构建", [str(PY), "build.py", "--strict"], timeout=2700):
            return 1
        # 2) Next build（失败恢复旧构建，绝不把半成品同步到线上）
        node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
        dist = NEXT / ".next-live-final"
        if dist.exists():
            backup.parent.mkdir(exist_ok=True)
            if backup.exists():
                shutil.rmtree(backup)
            shutil.move(str(dist), str(backup))
        if not run("Next build", [node, str(NEXT / "node_modules/next/dist/bin/next"), "build"], cwd=NEXT,
                   timeout=2700, env=env_next(node)):
            if backup.exists():
                if dist.exists():
                    shutil.rmtree(dist, ignore_errors=True)
                shutil.move(str(backup), str(dist))
            return 1
        # Next 已成功产出完整新 dist，旧回滚备份不再需要；在同步/CF前就释放约7GB，避免一直压盘到整轮结束。
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
        # 3) sync_next.ps1
        ps = shutil.which("powershell.exe") or r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
        if not run("sync Next → .publish", [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "sync_next.ps1")],
                   timeout=1800):
            return 1
        # 4) 数据/视觉门；只允许纯数据驱动样本更新基线，其余回归必须阻断
        # 仅在真正改写 .publish / 提交 Git 的短窗口持有 git_publish.lock；构建与CF上传期间允许实时快照正常提交。
        for _try in range(360):
            try:
                _fd = os.open(str(GIT_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(_fd, f"{os.getpid()} auto-publish\n".encode())
                os.close(_fd)
                git_lock_held = True
                break
            except FileExistsError:
                try:
                    if time.time() - GIT_LOCK.stat().st_mtime > 1800:
                        GIT_LOCK.unlink(missing_ok=True)
                        continue
                except OSError:
                    pass
                time.sleep(5)
            except OSError:
                break
        if not git_lock_held:
            log("等待 git_publish.lock 超时，发布稍后重试")
            return 1
        gate = subprocess.run([str(PY), "deploy_gh.py", "sync"], cwd=str(ROOT), stdout=subprocess.PIPE, creationflags=NO_WINDOW,
                              stderr=subprocess.STDOUT, timeout=600)
        out = (gate.stdout or b"").decode("utf-8", errors="replace")
        if gate.returncode != 0:
            try:
                rr = json.loads((NEXT / "visual" / "regress-last.json").read_text(encoding="utf-8"))
                bad_entries = [x for x in rr.get("results", []) if not x.get("pass")]
                failed = [str(x.get("name")) for x in bad_entries]
                bad_errors = [str(x.get("name")) for x in bad_entries if int(x.get("pageErrors") or 0) > 0]
            except Exception as ex:  # noqa: BLE001
                log(f"无法读取视觉门结果: {ex}")
                failed, bad_errors = [], ["unknown"]
            log(f"视觉门首轮失败样本: {failed}")
            if not failed or bad_errors or not set(failed) <= ALLOW_DYNAMIC:
                log("阻断发布：存在非数据驱动或未知差异\n" + out[-2500:])
                return 1
            if not run("更新数据驱动基线", [node, str(NEXT / "visual/regress.mjs"), "--dir", str(PAGE), "--update",
                                           "--only", ",".join(failed)], cwd=NEXT, timeout=300):
                return 1
            if not run("视觉门复核", [str(PY), "deploy_gh.py", "sync"], timeout=600):
                return 1
        log("视觉门 17/17 PASS")
        # 5) GH
        commit = publish_gh(runid)
        if not commit:
            return 1
        info["gh_commit"] = commit
        # GH 提交完成即释放 Git 写锁，快照任务可继续提交；CF 使用已准备好的静态产物，不再改 .publish。
        GIT_LOCK.unlink(missing_ok=True)
        git_lock_held = False
        # 6) CF
        url = deploy_cf(runid)
        if not url:
            return 1
        info.update({"ok": True, "cf_url": url, "duration_s": round(time.time() - t0)})
        _collector.STATE.write_text(json.dumps({"stamp": start_stamp, "results": start_results,
                                                "at": time.time()}, ensure_ascii=False), encoding="utf-8")
        write_last(info)
        log(f"========== 自动发布成功 {runid}: GH {commit} / CF {url} / {info['duration_s']}s ==========")
        return 0
    except Exception as ex:  # noqa: BLE001
        log(f"自动发布异常: {type(ex).__name__}: {ex}")
        return 1
    finally:
        info.setdefault("duration_s", round(time.time() - t0))
        info["finished"] = dt.datetime.now().isoformat()
        if not info.get("ok"):
            write_last(info)
        try:
            if backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
        except OSError:
            pass
        if git_lock_held:
            GIT_LOCK.unlink(missing_ok=True)
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
