#!/usr/bin/env python3
"""新站（build.py）定时刷新入口。只处理数据与构建，不调用旧 generate_v15 / light_run。

子命令：
  morning   早间完整刷新后的数据写出：同步编辑好的 daily/weekly → feed 分片 → 指标 → entities → build → 检查
  evening   晚间轻量刷新：只更新 feed 分片与指标 → build → 检查（不改 daily / entities）
  radar     开源雷达：把新项目合并进 assets/entities.json → build → 检查
  weekly    周报：同步 weekly → entities.week_bullets → build（自动生成 deep/reports/<周>/）→ 检查
  check     只检查当前生成结果是否仍是新站
  publish   ff-only 拉取 → 新站断言 → 敏感信息扫描 → 提交 → 普通 push（无 force）→ 线上校验

通用参数：
  --db PATH            本地 SQLite，默认 $XHOT_DB 或 /workspace/xhot/xhot.db
  --editorial-dir DIR  编辑稿目录（含 daily/ weekly/），默认 /workspace/xhot
  --recent-days N      重写最新 N 个北京日的 feed 分片（morning 默认 3，evening 默认 2）
  --repos FILE         radar 用：新增项目 JSON
  --dry-run            只打印将执行的步骤

publish 额外参数：
  --message MSG        提交信息
  --no-push            只提交不推送（测试用）
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import re
from collections import Counter
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
BJ = dt.timezone(dt.timedelta(hours=8))
STRIP = {"text_orig", "text_orig_zh", "text"}
NEW_MARKERS = ("今日情报", "xhot.min.css")
OLD_MARKERS = ("固定关注", "风向信源")
PROTECTED = ("build.py", "radar/", "history/", "prompts/", "assets/entities.json", "assets/xhot.css", "assets/xhot.js")


def say(*a):
    print(*a, flush=True)


def run(cmd, env=None, cwd=ROOT):
    r = subprocess.run(cmd, cwd=str(cwd), env=env, text=True, capture_output=True)
    out = (r.stdout + r.stderr).strip()
    say(f"$ {' '.join(str(c) for c in cmd)}")
    if out:
        say("\n".join(out.splitlines()[-12:]))
    if r.returncode != 0:
        raise SystemExit(f"ABORT: 步骤失败（exit {r.returncode}）")
    return out


def find_db(arg: str | None) -> Path:
    for c in (arg, os.environ.get("XHOT_DB"), str(SRC / "xhot.db"), "/workspace/xhot/xhot.db"):
        if c and Path(c).is_file():
            return Path(c)
    raise SystemExit("ABORT: 找不到 xhot.db（用 --db 或 XHOT_DB 指定）")


def scrub(o):
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items() if k not in STRIP}
    if isinstance(o, list):
        return [scrub(x) for x in o]
    return o


def long_strings(o, path=""):
    bad = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k in STRIP:
                bad.append(f"{path}/{k}")
            bad += long_strings(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, x in enumerate(o):
            bad += long_strings(x, f"{path}[{i}]")
    elif isinstance(o, str) and len(o) > 400:
        bad.append(f"{path} ({len(o)})")
    return bad


def sync_editorial(editorial: Path, sub: str, dry: bool) -> int:
    """把编辑稿 daily/weekly 同步进仓库 data/。只新增或更新，不删除仓库已有文件。"""
    src_dir = editorial / sub
    if not src_dir.is_dir():
        say(f"editorial {sub}: 目录不存在 {src_dir}，跳过")
        return 0
    changed = 0
    for fp in sorted(src_dir.glob("*.json")):
        try:
            data = scrub(json.loads(fp.read_text(encoding="utf-8")))
        except Exception as ex:
            raise SystemExit(f"ABORT: 读取 {fp} 失败：{type(ex).__name__}")
        bad = long_strings(data)
        if bad:
            raise SystemExit(f"ABORT: {fp.name} 含全文或超长字段：{bad[:3]}")
        text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        dest = ROOT / "data" / sub / fp.name
        if dest.exists():
            try:
                if json.loads(dest.read_text(encoding="utf-8")) == data:
                    continue
            except Exception:
                pass
        changed += 1
        say(f"{'DRY ' if dry else ''}sync {sub}/{fp.name}")
        if not dry:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
    say(f"editorial {sub}: changed {changed}")
    return changed


def check_site() -> None:
    idx = ROOT / "index.html"
    if not idx.is_file():
        raise SystemExit("ABORT: 缺少 index.html")
    html = idx.read_text(encoding="utf-8", errors="ignore")
    missing = [m for m in NEW_MARKERS if m not in html]
    old = [m for m in OLD_MARKERS if m in html]
    for rel in ("build.py", "radar/index.html", "history/index.html", "prompts/index.html", "deep/index.html"):
        if not (ROOT / rel).is_file():
            missing.append(rel)
    if missing or old:
        raise SystemExit(f"ABORT: 页面不是新站（缺 {missing}，旧标记 {old}）")
    say("check OK：首页仍为「今日情报」新站，radar/history/prompts/deep 齐全")


def build() -> None:
    run([sys.executable, "build.py"])
    check_site()


def step_feed(db: Path, recent: int, dry: bool) -> None:
    cmd = [sys.executable, "src/write_feed.py", "--recent-days", str(recent)]
    if dry:
        cmd.append("--dry-run")
    run(cmd, env=dict(os.environ, XHOT_DB=str(db)))


def step_fulltext(db: Path, dry: bool) -> None:
    """更新 data/post_full.json（站内原文区域的推特全文），只用本地库与本地原始结果，不联网。"""
    cmd = [sys.executable, "src/write_fulltext.py"]
    if dry:
        cmd.append("--dry-run")
    run(cmd, env=dict(os.environ, XHOT_DB=str(db)))


def step_inspire(db: Path, dry: bool) -> None:
    """武器库「启发」：从已入库的全文与本地库识别新内容，只追加，不改人工收录。"""
    cmd = [sys.executable, "src/update_inspire.py", "--db", str(db)]
    if dry:
        cmd.append("--dry-run")
    run(cmd)


def step_export(db: Path, dry: bool) -> None:
    if dry:
        say("DRY export_data.py（跳过写入）")
        return
    run([sys.executable, "src/export_data.py"], env=dict(os.environ, XHOT_DB=str(db)))


def git(*a, extra=None):
    return subprocess.run(["git", "-C", str(ROOT), *(extra or []), *a], text=True, capture_output=True)


def _blob(spec: str) -> str | None:
    """读取 git 对象内容；不存在返回 None。解码失败按替换字符处理（不会漏掉 ASCII 模式）。"""
    r = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", spec], capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", "replace")


SENSITIVE_VALUE_CHARS = re.compile(r"[A-Za-z0-9_.@+/\-]*")
SENSITIVE_VALUE_MAX = 80


def sensitive_matches(text: str, pattern: str) -> "Counter[str]":
    """某模式在文本中的匹配多重集合。

    键 = 匹配本身 + 紧随其后的「值」字符（字母、数字、_ . @ + -，最多 80 个），
    例如本地用户目录前缀后面的用户名、token 前缀后面的 token 片段。
    只看紧跟匹配的值，不看更远的上下文，因此同一敏感串所在行被整体改写、
    或前后无关文字变化时，不会被误判为新增；而换成另一个用户名/token、
    或同一匹配次数变多，都会体现为新的键或更多的次数。
    """
    out: Counter[str] = Counter()
    for m in re.finditer(pattern, text):
        tail = SENSITIVE_VALUE_CHARS.match(text, m.end()).group(0)[:SENSITIVE_VALUE_MAX]
        out[m.group(0) + tail] += 1
    return out


def new_sensitive_hits(head_text: str, staged_text: str, patterns: list[str]) -> list[tuple[str, str]]:
    """返回暂存版本相对 HEAD 版本「真正新增」的敏感匹配（新出现的匹配，或同一匹配次数变多）。"""
    hits = []
    for p in patterns:
        extra = sensitive_matches(staged_text, p) - sensitive_matches(head_text, p)
        for key, n in extra.items():
            hits.append((p, f"x{n} {key[:100]}"))
    return hits


def scan_staged_sensitive(patterns: list[str]) -> list[tuple[str, str, str]]:
    """按文件比较暂存区与 HEAD：修改文件比较两边的匹配多重集合；新增文件按 HEAD 为空处理。

    任何无法读取/无法判定的情况都按失败处理（fail closed）。
    """
    r = git("diff", "--cached", "--name-status", "-z", "--no-renames", "--diff-filter=ACMT")
    if r.returncode != 0:
        return [("*", "scan-error", "git diff --cached 失败")]
    fields = r.stdout.split("\0")
    hits: list[tuple[str, str, str]] = []
    i = 0
    while i < len(fields) - 1:
        status, path = fields[i], fields[i + 1]
        i += 2
        if not status or not path:
            continue
        staged = _blob(":" + path)
        if staged is None:
            hits.append((path, "scan-error", "无法读取暂存版本"))
            continue
        if status.startswith("A"):
            head = ""
        else:
            head_blob = _blob("HEAD:" + path)
            if head_blob is None:
                # 无法取得 HEAD 版本时按新增文件严格检查
                head = ""
            else:
                head = head_blob
        for p, info in new_sensitive_hits(head, staged, patterns):
            hits.append((path, p, info))
    return hits


def publish(message: str | None, no_push: bool) -> None:
    check_site()
    r = git("fetch", "origin")
    if r.returncode:
        raise SystemExit("ABORT: git fetch 失败")
    r = git("pull", "--ff-only", "origin", "main")
    if r.returncode:
        raise SystemExit("ABORT: git pull --ff-only 失败（远端有新提交或本地分叉，不要 force）\n" + r.stderr[-400:])
    check_site()
    git("add", "-A", ".")
    names = git("diff", "--cached", "--name-status").stdout.strip().splitlines()
    if not names:
        say("没有变化，无需发布")
        return
    bad_del = []
    for line in names:
        parts = line.split("\t")
        if parts[0].startswith("D"):
            path = parts[-1]
            if any(path == p or path.startswith(p) for p in PROTECTED):
                bad_del.append(path)
    if bad_del:
        git("reset", "-q")
        raise SystemExit(f"ABORT: 暂存区删除了新站关键文件 {bad_del[:10]}")
    patterns = [r"ghp_[A-Za-z0-9]", r"github_pat_", r"XHOT_GITHUB_TOKEN", r"X_BEARER_TOKEN\s*=", r"/workspace/", r"/home/", r"/Users/", r"dingxiong"]
    hits = scan_staged_sensitive(patterns)
    if hits:
        git("reset", "-q")
        raise SystemExit(f"ABORT: 暂存区发现敏感模式 {hits[:5]}")
    staged_index = git("show", ":index.html").stdout
    if "今日情报" not in staged_index or any(m in staged_index for m in OLD_MARKERS):
        git("reset", "-q")
        raise SystemExit("ABORT: 待提交的 index.html 不是新站首页")
    msg = message or ("site refresh " + dt.datetime.now(BJ).strftime("%F %H:%M"))
    r = git("-c", "user.name=xhot-bot", "-c", "user.email=xhot-bot@users.noreply.github.com", "commit", "-qm", msg)
    if r.returncode:
        raise SystemExit("ABORT: commit 失败 " + r.stderr[-300:])
    say(f"committed {git('rev-parse', '--short', 'HEAD').stdout.strip()} ({len(names)} files)")
    if no_push:
        say("--no-push：未推送")
        return
    tok = os.environ.get("XHOT_GITHUB_TOKEN", "")
    extra = None
    if tok:
        hdr = "Authorization: Basic " + base64.b64encode(f"x-access-token:{tok}".encode()).decode()
        extra = ["-c", f"http.https://github.com/.extraHeader={hdr}"]
    r = git("push", "origin", "HEAD:main", extra=extra)
    out = (r.stdout + r.stderr)
    if tok:
        out = out.replace(tok, "***")
    out = re.sub(r"(?i)authorization[^\n]*", "", out)
    say(out.strip()[-400:])
    if r.returncode:
        raise SystemExit("PUSH FAILED（未 force；先处理远端变化）")
    say("pushed")
    time.sleep(45)
    for u in ("index.html", "radar/", "deep/", "history/", "prompts/"):
        try:
            req = urllib.request.urlopen(f"https://88daxiong.github.io/xhot/{u}?v={int(time.time())}", timeout=20)
            body = req.read().decode("utf-8", "ignore")
            flag = "今日情报" if u == "index.html" else ""
            say("live", u, req.status, ("新站" if flag and flag in body else ("旧页!" if flag else "")))
        except Exception as e:
            say("live", u, str(e)[:60])


def main() -> None:
    ap = argparse.ArgumentParser(description="XHOT new-site refresh pipeline")
    ap.add_argument("cmd", choices=["morning", "evening", "radar", "weekly", "check", "publish"])
    ap.add_argument("--db")
    ap.add_argument("--editorial-dir", default="/workspace/xhot")
    ap.add_argument("--recent-days", type=int)
    ap.add_argument("--repos")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--message")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()

    if a.cmd == "check":
        check_site()
        return
    if a.cmd == "publish":
        publish(a.message, a.no_push)
        return

    editorial = Path(a.editorial_dir)
    if a.cmd in ("morning", "evening"):
        db = find_db(a.db)
        if not a.dry_run:
            run([sys.executable, "src/account_ids.py", "--db", str(db)])
        recent = a.recent_days or (3 if a.cmd == "morning" else 2)
        if a.cmd == "morning":
            sync_editorial(editorial, "daily", a.dry_run)
            sync_editorial(editorial, "weekly", a.dry_run)
        step_feed(db, recent, a.dry_run)
        step_fulltext(db, a.dry_run)
        step_export(db, a.dry_run)
        step_inspire(db, a.dry_run)
        if a.cmd == "morning":
            cmd = [sys.executable, "src/update_entities.py", "--from-daily", "--from-weekly"]
            if not a.dry_run:
                cmd.append("--write")
            run(cmd)
        if a.dry_run:
            say("DRY：跳过 build")
            return
        build()
    elif a.cmd == "radar":
        if not a.repos:
            raise SystemExit("用法: refresh_site.py radar --repos <file.json>")
        cmd = [sys.executable, "src/update_entities.py", "--add-repos", a.repos]
        if not a.dry_run:
            cmd.append("--write")
        run(cmd)
        if not a.dry_run:
            build()
    elif a.cmd == "weekly":
        sync_editorial(editorial, "weekly", a.dry_run)
        cmd = [sys.executable, "src/update_entities.py", "--from-weekly"]
        if not a.dry_run:
            cmd.append("--write")
        run(cmd)
        if not a.dry_run:
            build()


if __name__ == "__main__":
    main()
