#!/usr/bin/env python3
"""维护 data/post_full.json：站内「原文」区域展示的推特全文（按帖子 id）。

背景：feed/ 分片第 3 列是 write_feed.excerpt() 截到约 220 字的摘录，build.py 过去直接把它当「原文」展示，
导致长推 / note 展开后仍以「…」结尾。本脚本把本地已有的完整正文汇总成 id -> 全文 映射：
  1. 本地库 xhot.db 的 tweets.text（入库时已优先取 note_tweet 全文）
  2. 本地原始 API 结果目录 raw/**（排除 tweet_context.json，那是截断的上下文片段）
  3. 可选 --fx 缓存：公开接口 api.fxtwitter.com 返回的全文（用于本地库只存了约 280 字预览、
     或帖子已从本地库滚动淘汰的情况）
规则：
  - 与 feed 摘录同样的清洗（去 t.co 链接、合并空行），并做与公开页一致的隐私脱敏（redact）
  - 只在候选文本确实是现有文本的「延长」（现有文本去掉结尾省略号后是候选的前缀）时才替换，
    避免把已脱敏或人工处理过的文本换掉；已有条目只增不减
  - 不修改 xhot.db，不修改 feed/ 分片
用法：
  python3 src/write_fulltext.py [--fx /path/fx_cache.json] [--dry-run]
"""
from __future__ import annotations

import argparse
import glob
import html as _h
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
from redact import redact  # noqa: E402

OUT = ROOT / "data" / "post_full.json"
RAW_DIR = Path(os.environ.get("XHOT_RAW") or (ROOT.parent / "xhot" / "raw"))


def find_db() -> Path | None:
    env = os.environ.get("XHOT_DB", "").strip()
    for p in ([Path(env)] if env else []) + [SRC / "xhot.db", ROOT / "xhot.db", ROOT.parent / "xhot" / "xhot.db"]:
        if p.is_file():
            return p
    return None


def norm(t: str) -> str:
    t = _h.unescape(t or "")
    t = re.sub(r"https?://t\.co/[A-Za-z0-9]+", "", t)  # 只删 t.co 短码；\w 会连着吃掉后面的中文
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    t = re.sub(r"[ \t]{2,}", " ", t)
    return redact(t)


def key(t: str) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


URL_RX = re.compile(r"(?:https?://)?(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}(?:/[^\s]*)?")


def skeleton(t: str) -> str:
    """比较用：忽略空白与链接差异（feed 会去掉 t.co 链接，公开接口会把链接展开成真实网址）。"""
    s = URL_RX.sub(" ", key(t))
    return re.sub(r"\s+", "", s)


def extends(cur: str, cand: str) -> bool:
    """cand 是否是 cur 的延长：cur 去掉结尾省略号后，是 cand 的前缀（忽略空白与链接差异）。"""
    c = re.sub(r"(\.\.\.|…)\s*$", "", skeleton(cur))
    k = skeleton(cand)
    if not c:
        return bool(k)
    return k.startswith(c) and len(k) > len(c)


def is_subseq(a: str, b: str) -> bool:
    it = iter(b)
    return all(ch in it for ch in a)


def loose_extends(cur: str, cand: str) -> str | None:
    """宽松判断：返回可用的补全文本，否则 None。
    1. feed 生成时 t.co 链接后紧跟的中文被一起删掉，导致摘录不是全文的严格前缀：
       改为「开头一致 + 现有文本是候选的子序列 + 候选明显更长」。
    2. 回复帖：本地文本以 @某人 开头，公开接口返回的正文不含开头的 @：
       去掉本地开头的 @ 后再比较，补全时保留开头的 @。"""
    if extends(cur, cand):
        return cand
    a = re.sub(r"(…|\.\.\.)\s*$", "", skeleton(cur))
    b = skeleton(cand)
    if len(b) > len(a) + 3 and a[:12] == b[:12] and is_subseq(a, b) and len(cand) > len(cur):
        return cand
    # 3. 开头是链接的帖子：feed 删掉开头 t.co 链接后，现有文本是候选正文的中段子串
    if len(a) > 20 and len(b) > len(a) + 3 and a in b and 0 < b.index(a) < 40 and len(cand) > len(cur):
        return cand
    m = re.match(r"^((?:@\w+\s+)+)", cur.strip())
    if m:
        rest = cur.strip()[m.end():]
        if extends(rest, cand) or (
            len(skeleton(cand)) > len(skeleton(rest)) + 3
            and skeleton(rest)[:12] == b[:12]
            and is_subseq(re.sub(r"(…|\.\.\.)\s*$", "", skeleton(rest)), b)
        ):
            return m.group(1) + cand
    return None


def article_text(art: dict) -> str:
    blocks = (art or {}).get("blocks") or ((art or {}).get("content") or {}).get("blocks") or []
    lines = []
    for b in blocks:
        t = str(b.get("text") or "").rstrip()
        typ = str(b.get("type") or "")
        if typ == "atomic" and not t:
            continue
        if typ.startswith("header"):
            t = "## " + t if t else t
        elif typ in ("unordered-list-item", "ordered-list-item"):
            t = "- " + t
        lines.append(t)
    body = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    title = str((art or {}).get("title") or "").strip()
    return (f"【X 文章】{title}\n\n" if title else "") + body


def walk_raw(o, out: dict) -> None:
    if isinstance(o, dict):
        if "id" in o and isinstance(o.get("text"), str):
            pid = str(o["id"])
            nt = o.get("note_tweet") if isinstance(o.get("note_tweet"), dict) else None
            t = (nt or {}).get("text") or o["text"]
            if pid not in out or len(t) > len(out[pid]):
                out[pid] = t
        for v in o.values():
            walk_raw(v, out)
    elif isinstance(o, list):
        for v in o:
            walk_raw(v, out)


def load_raw() -> dict:
    out: dict = {}
    if not RAW_DIR.is_dir():
        return out
    for f in glob.glob(str(RAW_DIR / "**" / "*"), recursive=True):
        if not os.path.isfile(f) or os.path.basename(f) == "tweet_context.json":
            continue
        try:
            s = open(f, encoding="utf-8", errors="ignore").read()
            i = min([x for x in (s.find("{"), s.find("[")) if x >= 0] or [-1])
            if i < 0:
                continue
            j = json.loads(s[i : max(s.rfind("}"), s.rfind("]")) + 1])
        except Exception:
            continue
        walk_raw(j, out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fx", default="", help="api.fxtwitter.com 结果缓存 JSON：{id: {code, text}}")
    ap.add_argument("--articles", default="", help="X 文章正文 JSON：{id: {title, blocks}}")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    full: dict = {}
    if OUT.exists():
        full = {str(k): str(v) for k, v in json.loads(OUT.read_text(encoding="utf-8")).items()}

    # 站内出现的帖子：feed 分片 + 日报 highlights
    shown: dict[str, str] = {}
    for f in sorted(glob.glob(str(ROOT / "feed" / "*.json"))):
        for r in json.loads(Path(f).read_text(encoding="utf-8")):
            if isinstance(r, list) and len(r) >= 3:
                shown.setdefault(str(r[0]), str(r[2] or ""))
    for f in sorted(glob.glob(str(ROOT / "data" / "daily" / "*.json"))):
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            continue
        for h in d.get("highlights") or []:
            if h.get("post_id"):
                shown.setdefault(str(h["post_id"]), str(h.get("excerpt") or ""))

    cands: dict[str, list[str]] = {}
    dbp = find_db()
    if dbp:
        db = sqlite3.connect(str(dbp))
        for pid, t in db.execute("select id, text from tweets"):
            cands.setdefault(str(pid), []).append(norm(t))
    for pid, t in load_raw().items():
        cands.setdefault(pid, []).append(norm(t))
    if a.fx:
        fx = json.loads(Path(a.fx).read_text(encoding="utf-8"))
        for pid, v in fx.items():
            if isinstance(v, dict) and v.get("code") == 200 and v.get("text"):
                cands.setdefault(str(pid), []).append(norm(v["text"]))

    # 公开存档（Wayback Machine 保存的原帖 JSON）里的全文：原帖已被作者删除、公开接口 404 时使用
    arch = ROOT / "data" / "post_archive.json"
    if arch.is_file():
        for pid, t in json.loads(arch.read_text(encoding="utf-8")).items():
            if t:
                cands.setdefault(str(pid), []).append(norm(t))

    articles = {}
    if a.articles:
        articles = json.loads(Path(a.articles).read_text(encoding="utf-8"))

    added = upgraded = 0
    n_art = 0
    for pid, shown_text in shown.items():
        if pid in articles:
            base_txt = max([shown_text] + cands.get(pid, []) + ([full[pid]] if pid in full else []), key=lambda x: len(skeleton(x)))
            base_txt = re.sub(r"\s*https?://(?:x|twitter)\.com/i/article/\d+\s*$", "", base_txt).strip()
            art = article_text(articles[pid])
            if art and "【X 文章】" not in base_txt:
                merged = redact((base_txt + "\n\n" + art).strip())
                if full.get(pid) != merged:
                    full[pid] = merged
                    n_art += 1
            continue
        cur = full.get(pid, shown_text)
        best = cur
        for c in cands.get(pid, []):
            got = loose_extends(best, c)
            if got is None and pid not in full and len(c) > len(best):
                got = loose_extends(shown_text, c)
            if got is not None and len(got) > len(best):
                best = got
        if best != cur and len(best) > len(key(shown_text)) :
            if pid in full:
                upgraded += 1
            else:
                added += 1
            full[pid] = best
        elif pid not in full and best != shown_text and len(best) >= len(shown_text):
            full[pid] = best
            added += 1

    # 只保留比 feed 摘录更长的条目，控制文件体积
    full = {k: v for k, v in full.items() if k not in shown or len(v) > len(shown[k].rstrip("… .")) }
    payload = json.dumps(dict(sorted(full.items())), ensure_ascii=False, separators=(",", ":"))
    print(f"shown={len(shown)} full_entries={len(full)} added={added} upgraded={upgraded} articles={n_art} bytes={len(payload.encode())}")
    if not a.dry_run:
        old = OUT.read_text(encoding="utf-8") if OUT.exists() else None
        if old != payload:
            OUT.write_text(payload, encoding="utf-8")
            print(f"WRITE {OUT.relative_to(ROOT)}")
        else:
            print("KEEP")


if __name__ == "__main__":
    main()
