#!/usr/bin/env python3
"""维护 data/inspire.json（武器库「启发」标签）。由 src/refresh_site.py 的 morning / evening 在全文写出之后、build 之前调用。

只读本地已入库内容：data/post_full.json（全文）与本地库 xhot.db 的 tweets（正文、链接）。不联网，不新建采集。
规则：
  - 人工收录（origin=manual）只读不改、不删；自动条目（origin=auto）只追加。
  - 只收原作者自己发出的原帖：正文以「RT @」开头的转发直接排除；正文被截断（以 … 结尾）或找不到全文的不收。
  - 同一玩法（神经可塑性文章 + 让 AI 结合聊天记录自查）的改写，归入置顶条目的「同类变体」，不单独占卡。
  - 其他疑似「让 AI 帮你看清自己或一件事」的提示词帖只写入 auto_candidates，留给人工判断是否收录、放哪一组。
  - 每个检查过的帖子记入 auto_checked，避免重复处理。
用法：python3 src/update_inspire.py [--db PATH] [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "inspire.json"
FULL = ROOT / "data" / "post_full.json"
BJ = dt.timezone(dt.timedelta(hours=8))

PROMPT_RX = re.compile(r"提示词|prompt", re.I)
QUOTE_RX = re.compile(r"[「“\"']")
SELF_RX = re.compile(
    r"对我的了解|结合你对我|你对我的了解|了解我|我们过去的聊天|过去的聊天记录|历史聊天记录|过去的对话|know about me|learned about me",
    re.I,
)
FAMILY_RX = re.compile(r"神经可塑性|neuroplasticity", re.I)
ANGLES = [
    (re.compile(r"5\s*年后|五年后"), "加入推演若干年后的结局"),
    (re.compile(r"商业|变现|收入|赚钱"), "改成商业 / 收入角度的诊断"),
    (re.compile(r"拖延"), "聚焦拖延习惯"),
    (re.compile(r"触发"), "要求拆解触发、反应与回报"),
    (re.compile(r"14\s*天"), "改为 14 天计划"),
    (re.compile(r"21\s*天"), "改为 21 天计划"),
]


def find_db(arg: str | None) -> Path | None:
    for c in (arg, os.environ.get("XHOT_DB"), str(ROOT.parent / "xhot" / "xhot.db")):
        if c and Path(c).is_file():
            return Path(c)
    return None


def bj(s: str) -> str:
    try:
        return dt.datetime.fromisoformat((s or "").replace("Z", "+00:00")).astimezone(BJ).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


def handle_of(url: str) -> str:
    m = re.match(r"https?://(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/", url or "")
    return m.group(1) if m else ""


def known_ids(d: dict) -> set[str]:
    ids = {str(d.get("pinned", {}).get("source", {}).get("post_id", ""))}
    ids |= {str(v.get("post_id", "")) for v in d.get("variants", [])}
    ids |= {str(m.get("post_id", "")) for m in d.get("methods", [])}
    ids |= {str(c.get("post_id", "")) for c in d.get("auto_candidates", [])}
    ids |= {str(c.get("post_id", "")) for c in d.get("auto_excluded", [])}
    ids.discard("")
    return ids


def angle(text: str) -> str:
    hits = [label for rx, label in ANGLES if rx.search(text)]
    return "同一玩法的改写" + ("：" + "；".join(hits) if hits else "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not DATA.is_file():
        print("inspire: data/inspire.json 不存在，跳过")
        return
    d = json.loads(DATA.read_text(encoding="utf-8"))

    def manual_snapshot(dd: dict) -> str:
        return json.dumps(
            {k: [x for x in (dd.get(k) or []) if x.get("origin") == "manual"] for k in ("variants", "methods")}
            | {"pinned": dd.get("pinned"), "frames": dd.get("frames")},
            ensure_ascii=False, sort_keys=True)

    manual_before = manual_snapshot(d)

    texts: dict[str, str] = {}
    meta: dict[str, tuple[str, str]] = {}
    dbp = find_db(a.db)
    if dbp:
        db = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
        for pid, t, url, ca in db.execute("select id, text, url, created_at from tweets"):
            texts[str(pid)] = str(t or "")
            meta[str(pid)] = (str(url or ""), str(ca or ""))
    if FULL.is_file():
        for pid, t in json.loads(FULL.read_text(encoding="utf-8")).items():
            pid = str(pid)
            if len(str(t or "")) > len(texts.get(pid, "")):
                texts[pid] = str(t)

    seen = known_ids(d) | set(d.get("auto_checked") or [])
    checked = list(d.get("auto_checked") or [])
    added_var = added_cand = excluded = 0
    for pid, text in sorted(texts.items()):
        if pid in seen:
            continue
        t = (text or "").strip()
        if not t:
            continue
        is_family = bool(FAMILY_RX.search(t) and QUOTE_RX.search(t))
        is_self = bool(PROMPT_RX.search(t) and SELF_RX.search(t) and QUOTE_RX.search(t))
        if not (is_family or is_self):
            continue
        checked.append(pid)
        url, ca = meta.get(pid, ("", ""))
        h = handle_of(url)
        if t.startswith("RT @"):
            d.setdefault("auto_excluded", []).append({"post_id": pid, "reason": "转发（RT），未追溯到原帖，不收"})
            excluded += 1
            continue
        if t.endswith("…") or t.endswith("...") or len(t) < 60 or not h:
            d.setdefault("auto_excluded", []).append({"post_id": pid, "reason": "全文或作者链接缺失，不收"})
            excluded += 1
            continue
        if is_family:
            d.setdefault("variants", []).append({
                "post_id": pid, "author_name": h, "handle": h, "url": f"https://x.com/{h}/status/{pid}",
                "created_bj": bj(ca), "changed": angle(t), "text": t, "post_kind": "original", "origin": "auto",
            })
            added_var += 1
        else:
            d.setdefault("auto_candidates", []).append({
                "post_id": pid, "handle": h, "url": f"https://x.com/{h}/status/{pid}", "created_bj": bj(ca),
                "excerpt": t[:160], "origin": "auto",
            })
            added_cand += 1
    d["auto_checked"] = checked

    if manual_before != manual_snapshot(d):
        raise SystemExit("ABORT: inspire 人工收录被改动")
    changed = added_var or added_cand or excluded or len(checked) != len(d.get("auto_checked") or [])
    print(f"inspire: 新增同类变体 {added_var}，待人工判断候选 {added_cand}，排除 {excluded}，同类变体共 {len(d.get('variants', []))}")
    if (added_var or added_cand or excluded or checked) and not a.dry_run:
        DATA.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
