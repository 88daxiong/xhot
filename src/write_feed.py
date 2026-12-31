#!/usr/bin/env python3
"""写出 build.py 所读的 feed/ 按天分片（新站采集链路专用）。

不生成任何 HTML，也不会调用旧的 generate_v15 / light_run。
需要本地 SQLite（含正文），默认路径：
  $XHOT_DB 或 <repo>/src/xhot.db 或 /workspace/xhot/xhot.db

行格式（长度 13）：
  [id, ts, excerpt, like, rt, reply, quote, view, heat, score, handle, tagsCSV, is_en]

用法：
  XHOT_DB=/path/to/xhot.db python3 src/write_feed.py
  python3 src/write_feed.py --out feed --max-days 30 --min-per-day 8
  python3 src/write_feed.py --dry-run

之后通常再跑：
  python3 src/export_data.py          # 更新 data/tweets 指标（含 bookmark/impression）
  python3 src/update_entities.py --from-daily --write
  python3 build.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import html as _h
import json
import math
import os
import re
import sqlite3
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(__file__).resolve().parent


def find_db() -> Path:
    env = os.environ.get("XHOT_DB", "").strip()
    cands = []
    if env:
        cands.append(Path(env))
    cands += [SRC / "xhot.db", ROOT / "xhot.db", Path("/workspace/xhot/xhot.db")]
    for p in cands:
        if p.is_file():
            return p
    raise SystemExit(
        "ABORT: 找不到 xhot.db。请设置 XHOT_DB，或把库放到 src/xhot.db。"
        "（feed 摘录需要正文，data/tweets 只有指标不够。）"
    )


TAGS = [
    ("model", "模型", "ai", r"\b(gpt-?\d\w*|gemini|claude|llama|qwen|deepseek|kimi|mistral|grok|llm|benchmarks?|reasoning|fine-?tun\w*|models?|opus|sonnet|haiku)\b|模型|推理|基准|微调"),
    ("agent", "智能体", "ai", r"\bagents?\b|\bmcp\b|agentic|智能体|工作流|workflows?|computer use|subagents?"),
    ("code", "编程", "ai", r"claude code|codex|cursor|copilot|vibe coding|\bcoding\b|\bide\b|编程|代码|\bcli\b|devin|windsurf|replit|\bgithub\b"),
    ("oss", "开源", "ai", r"open[- ]?source|open[- ]?weights?|开源|hugging ?face|github\.com|apache 2|mit license"),
    ("product", "产品发布", "ai", r"\blaunch\w*|\breleased?\b|introducing|rolling out|now available|announc\w+|发布|上线|推出|新功能|available today|\bv\d+(\.\d+)?\b"),
    ("research", "研究", "ai", r"\bpaper\b|arxiv|\bresearch\w*|\bstudy\b|论文|研究|实验|\bsota\b|datasets?|alignment|interpretab\w+"),
    ("chips", "算力芯片", "ai", r"\bgpus?\b|nvidia|\btpus?\b|\bchips?\b|semiconductor|data ?cent(er|re)s?|\bcompute\b|算力|芯片|显卡|数据中心|h100|b200"),
    ("policy", "监管安全", "ai", r"regulat\w+|\bpolicy\b|\bsafety\b|eu ai act|legislat\w+|congress|government|export control|监管|安全|法案|政策|合规|版权|copyright|lawsuit|诉讼"),
    ("startup", "创业", "money", r"startups?|founders?|\bsaas\b|\bmrr\b|\barr\b|revenue|bootstrapp\w*|创业|创始人|营收|商业化|一人公司|盈利|\byc\b|y combinator"),
    ("creator", "创作者", "money", r"creators?|youtube|newsletter|audience|followers|创作者|博主|涨粉|流量|短视频|\bviral\b"),
    ("funding", "融资投资", "money", r"funding|valuation|\bipo\b|invest\w*|\bvcs?\b|融资|估值|投资|上市|series [a-d]\b|raised \$|\$\d+(\.\d+)?\s?[mb]\b"),
    ("indie", "独立开发", "money", r"indie|solopreneur|side project|\bship(ped|ping)?\b|build in public|出海|独立开发|副业|pricing|定价|订阅|subscription|stripe"),
    ("habit", "习惯效率", "growth", r"habits?|productivity|\bfocus\b|routine|\bsleep\b|discipline|习惯|效率|专注|自律|精力|时间管理|早起|健身|deep work"),
    ("write", "写作阅读", "growth", r"\bwriting\b|\bessays?\b|clarity|communicat\w+|storytelling|写作|表达|文章|笔记|沟通|阅读|\breading\b|\bbooks?\b"),
    ("career", "职业认知", "growth", r"career|\bjobs?\b|hiring|\blearn(ing)?\b|\bskills?\b|mindset|advice|decisions?|职业|认知|学习|成长|思考|人生|焦虑|面试|晋升"),
]
TAGRX = [(k, re.compile(rx, re.I)) for k, _, _, rx in TAGS]


def tags_of(t: str) -> list[str]:
    t = re.sub(r"https?://\S+", "", t or "")
    return [k for k, rx in TAGRX if rx.search(t)][:2]


def excerpt(t: str, n: int = 220) -> str:
    t = re.sub(r"https?://t\.co/\w+", "", t or "")
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    t = re.sub(r"[ \t]{2,}", " ", t)
    if len(t) <= n:
        return t
    cut = t[:n]
    m = max(cut.rfind(x) for x in ("。", "！", "？", ".\n", ". ", "! ", "? ", "\n\n", "；"))
    if m >= n * 0.55:
        return cut[: m + 1].rstrip() + " …"
    m = max(cut.rfind(" "), cut.rfind("，"), cut.rfind("、"))
    return (cut[:m] if m >= n * 0.7 else cut).rstrip(" ,，、") + "…"


def is_en(t: str) -> bool:
    t = re.sub(r"https?://\S+|[@#]\w+", "", t or "")
    cj = len(re.findall(r"[\u3400-\u9fff]", t))
    la = len(re.findall(r"[A-Za-z]", t))
    return (la >= 12 and cj <= max(2, 0.05 * (cj + la))) or (la >= 4 and cj == 0)


def zts(s: str) -> str:
    return (s or "")[:19] + "Z"


BJ = dt.timezone(dt.timedelta(hours=8))


def dkey(s: str) -> str:
    """按北京时间（UTC+8）自然日分片，与仓库现有 feed/YYYY-MM-DD.json 一致。"""
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(BJ).strftime("%Y-%m-%d")
    except Exception:
        return (s or "")[:10]


def load_handles() -> set[str]:
    p = ROOT / "data" / "accounts.json"
    if not p.exists():
        return set()
    data = json.loads(p.read_text(encoding="utf-8"))
    accs = data.get("accounts") if isinstance(data, dict) else data
    out = set()
    for a in accs or []:
        h = str(a.get("handle") or "").lower().strip()
        if h:
            out.add(h)
    return out


def load_takedown() -> set[str]:
    p = SRC / "takedown.txt"
    if not p.exists():
        return set()
    out = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        x = line.split("#")[0].strip().lower()
        if x:
            out.add(x)
    return out


def lang_ok(text: str, lang) -> bool:
    try:
        sys.path.insert(0, str(SRC))
        import langf  # type: ignore

        return bool(langf.ok(text, lang))
    except Exception:
        return True


def build_posts(db: sqlite3.Connection, handles: set[str], takedown: set[str]) -> list[dict]:
    sys.path.insert(0, str(SRC))
    from account_ids import STABLE_IDS, ID_TO_HANDLE

    id2u = {}
    for u, i in db.execute("select username, user_id from followers"):
        u = (u or "").lower()
        if i in ID_TO_HANDLE:
            id2u[i] = ID_TO_HANDLE[i]
        elif u not in STABLE_IDS:
            id2u[i] = u
    posts: list[dict] = []
    for uid, handle in id2u.items():
        if handles and handle not in handles:
            continue
        if handle in takedown:
            continue
        rows = []
        for r in db.execute(
            "select id,created_at,text,likes,rts,replies,quotes,views,bm,lang from tweets where author_id=? order by created_at desc",
            (uid,),
        ):
            pid = str(r[0])
            if pid in takedown:
                continue
            text = _h.unescape(r[2] or "")
            if not lang_ok(text, r[9]):
                continue
            if len(re.sub(r"https?://\S+|\s", "", text)) < 4:
                continue
            like = int(r[3] or 0)
            rt = int(r[4] or 0)
            reply = int(r[5] or 0)
            quote = int(r[6] or 0)
            view = int(r[7] or 0)
            bm = int(r[8] or 0)
            heat = like + 2 * rt + 3 * quote + reply + bm
            rows.append(
                {
                    "id": pid,
                    "u": handle,
                    "ts": r[1],
                    "ex": excerpt(text, 220),
                    "like": like,
                    "rt": rt,
                    "reply": reply,
                    "quote": quote,
                    "view": view,
                    "bm": bm,
                    "heat": heat,
                    "en": is_en(text),
                    "tags": tags_of(text),
                }
            )
        base_heats = [y["heat"] for y in rows[:30]]
        base = statistics.median(base_heats) if len(base_heats) >= 5 else 50
        for x in rows:
            s = 6 * math.log1p(x["heat"]) + 10 * max(
                -1, min(2.5, math.log((x["heat"] + 20) / (base + 20)))
            )
            x["score"] = int(max(0, min(100, round(s))))
            posts.append(x)
    posts.sort(key=lambda p: (-p["score"], p["ts"], p["id"]))
    return posts


def write_shards(posts, out_dir: Path, max_days: int, min_per_day: int, dry_run: bool, recent_days: int = 0, allow_shrink: bool = False):
    by = {}
    for p in posts:
        by.setdefault(dkey(p["ts"]), []).append(p)
    written = []
    days_desc = sorted(by, reverse=True)
    # recent_days>0：只重写最新 N 个有数据的北京日，历史分片保持原样
    todo = days_desc[:recent_days] if recent_days and recent_days > 0 else days_desc
    existing = sorted(f.stem for f in out_dir.glob("*.json")) if out_dir.exists() else []
    newest_existing = existing[-1] if existing else ""
    newest_db = days_desc[0] if days_desc else ""
    if newest_existing and newest_db and newest_db < newest_existing and not allow_shrink:
        raise SystemExit(
            f"ABORT: 本地库最新北京日 {newest_db} 早于现有 feed 最新分片 {newest_existing}，"
            "本地库数据过旧，拒绝写入（先入库新帖；确需覆盖加 --allow-shrink）"
        )
    for k in todo:
        if len(by[k]) < min_per_day:
            continue
        if len(written) >= max_days:
            break
        dest0 = out_dir / f"{k}.json"
        if dest0.exists() and not allow_shrink:
            try:
                old_n = len(json.loads(dest0.read_text(encoding="utf-8")))
            except Exception:
                old_n = 0
            new_n = min(200, len(by[k]))
            if old_n >= 20 and new_n < old_n * 0.5:
                raise SystemExit(
                    f"ABORT: {dest0.name} 现有 {old_n} 行，新生成仅 {new_n} 行，疑似数据缺失，拒绝覆盖（加 --allow-shrink 可强制）"
                )
        rows = sorted(by[k], key=lambda p: -p["score"])[:200]
        data = [
            [
                p["id"],
                zts(p["ts"]),
                p["ex"],
                p["like"],
                p["rt"],
                p["reply"],
                p["quote"],
                p["view"],
                p["heat"],
                p["score"],
                p["u"],
                ",".join(p["tags"]),
                1 if p["en"] else 0,
            ]
            for p in rows
        ]
        for row in data:
            if len(row) != 13:
                raise SystemExit(f"ABORT: bad feed row len={len(row)} id={row[0]!r}")
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        dest = out_dir / f"{k}.json"
        written.append((k, len(rows)))
        if dry_run:
            print(f"DRY {dest} rows={len(rows)} bytes={len(payload)}")
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        old = dest.read_text(encoding="utf-8") if dest.exists() else None
        if old != payload:
            dest.write_text(payload, encoding="utf-8")
            rel = dest.relative_to(ROOT) if dest.is_relative_to(ROOT) else dest
            print(f"WRITE {rel} rows={len(rows)}")
        else:
            rel = dest.relative_to(ROOT) if dest.is_relative_to(ROOT) else dest
            print(f"KEEP  {rel} rows={len(rows)}")
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description="Write feed/*.json shards for build.py")
    ap.add_argument("--out", default=str(ROOT / "feed"), help="feed output directory")
    ap.add_argument("--max-days", type=int, default=30)
    ap.add_argument("--min-per-day", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--recent-days", type=int, default=0, help="只重写最新 N 个北京日（0=按 max-days 全量）")
    ap.add_argument("--allow-shrink", action="store_true", help="允许覆盖为更少行 / 本地库比现有分片旧")
    args = ap.parse_args()

    db_path = find_db()
    handles = load_handles()
    takedown = load_takedown()
    print(f"db={db_path} handles={len(handles) or 'ALL'} takedown={len(takedown)} out={args.out}")
    db = sqlite3.connect(str(db_path))
    posts = build_posts(db, handles, takedown)
    print(f"posts_scored={len(posts)}")
    written = write_shards(posts, Path(args.out), args.max_days, args.min_per_day, args.dry_run, args.recent_days, args.allow_shrink)
    print(f"shards={len(written)} sample_days={[d for d,_ in written[:5]]}")
    if not written:
        raise SystemExit("ABORT: 没有写出任何分片（检查 DB 是否为空或 min-per-day 过高）")


if __name__ == "__main__":
    main()
