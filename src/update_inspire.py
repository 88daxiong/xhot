#!/usr/bin/env python3
"""维护 data/inspire.json（武器库「启发」标签）。由 src/refresh_site.py 的 morning / evening 在全文写出之后、build 之前调用。

只读本地已入库内容：data/post_full.json（全文）与本地库 xhot.db 的 tweets（正文、链接）。不联网，不新建采集。
规则：
  - 人工收录（origin=manual）只读不改、不删；自动条目（origin=auto）只追加。
  - 只收原作者自己发出的原帖：正文以「RT @」开头的转发直接排除；正文被截断（以 … 结尾）或找不到全文的不收。
  - 同一玩法（神经可塑性文章 + 让 AI 结合聊天记录自查）的改写，归入置顶条目的「同类变体」，不单独占卡。
  - 识别范围（扩充后）：可直接使用的提示词、Skill、方法总结、技术长文。命中的原帖只追加到 auto_candidates，确认后再上页面；不直接写入 collections / variants。
  - 同一玩法的改写（把一篇文章交给了解你的 AI、学习提示词清单、苏格拉底式追问）归入对应条目的同类变体。
  - 转述、翻译、搬运（转译、[译]、据说、整理了以下、有人分享 等）写入 auto_candidates，留给人工判断，不直接上页。
  - 线索帖（主帖只说「👇」而正文在回复里）、转发、截断文本不收。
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
# 扩充后的识别规则
USE_RX = re.compile(
    r"提示词|prompt|skill|技能|方法论|思维模型|心智模型|第一性原理|费曼|苏格拉底|元认知|复盘|盲区|"
    r"框架|学习法|决策|追问|interview me|mental model|first principles",
    re.I,
)
USABLE_RX = re.compile(r"[「“\"']|提示词[:：]|prompt[:：]|SKILL\.md|步骤|①|1[.、]|•|\n-", re.I)
RETELL_RX = re.compile(r"转译|\[译\]|【译】|据说|有人整理|大佬整理|搬运|有人分享|刷到一位|看到一位", re.I)
TEASER_RX = re.compile(r"(👇|↓)\s*$")
SELF_GROUP_RX = re.compile(r"盲区|自我|审视自己|了解我|对我的了解|回避|人生复盘|认知复盘|blind spot|about me", re.I)
FRAME_GROUP_RX = re.compile(r"思维模型|心智模型|决策|第一性原理|元认知|苏格拉底|批判|反驳|mental model|first principles|framework", re.I)
ARTICLE_PLAY_RX = re.compile(r"文章|长文|article", re.I)
ARTICLE_SELF_RX = re.compile(r"对我的了解|了解我|结合你对我|know about me|knows about me|based on everything you know|all you know about me", re.I)
LEARN_LIST_RX = re.compile(r"学习|learn", re.I)
LIST_RX = re.compile(r"\d+\s*(个|条)\s*(提示词|prompt)|prompts", re.I)
SOCRATIC_RX = re.compile(r"苏格拉底|反向提问|interview me|one question at a time", re.I)
AUTO_TOPIC = "定时新收录"
LEARN_CORE_RX = re.compile(r"费曼|主动回忆|间隔重复|learn anything|学会任何|学任何东西|学习效率|快速学习", re.I)
# 只有能直接拿来用的提示词 / Skill / 方法帖才自动上页；只是提到 skill、prompt 的资讯帖进候选
DIRECT_RX = re.compile(
    r"提示词[:：]|prompt[:：]|^prompt|这段提示词|这句提示词|下面这段|复制这|直接复制|SKILL\.md|提示词模板|"
    r"\d+\s*(个|条)[^\n]{0,6}(提示词|prompts?)|prompts?\s+(to|that|for)|思维模型|方法论",
    re.I | re.M,
)
NOISE_RX = re.compile(r"changelog|system prompt updates|破甲|jailbreak", re.I)
GROUP_LABEL = {"self": "自我审视", "frames": "思考框架", "methods": "长文与方法"}



_NEW_INSPIRE_IDS: list[str] = []


def _record_inspire_added(ids: list[str]) -> None:
    """把本次新收录的启发条目收录日期（北京时间）记到 data/added_dates.json，供「今天」标记使用。只新增，不改已有记录。"""
    if not ids:
        return
    path = ROOT / "data" / "added_dates.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except Exception:
        return
    insp = data.setdefault("inspire", {})
    have = {k.lower() for k in insp}
    day = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
    changed = False
    for k in ids:
        if k.lower() not in have:
            insp[k] = day
            have.add(k.lower())
            changed = True
    if changed:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

def classify(t: str) -> str | None:
    """返回 family / article_play / retell / inspire / None。"""
    if FAMILY_RX.search(t) and QUOTE_RX.search(t):
        return "family"
    if ARTICLE_PLAY_RX.search(t) and ARTICLE_SELF_RX.search(t) and QUOTE_RX.search(t):
        return "article_play"
    if PROMPT_RX.search(t) and SELF_RX.search(t) and QUOTE_RX.search(t):
        return "self_old"
    if NOISE_RX.search(t):
        return None
    if DIRECT_RX.search(t) and USABLE_RX.search(t) and len(t) >= 80:
        return "retell" if RETELL_RX.search(t) else "inspire"
    if USE_RX.search(t) and len(t) >= 80:
        return "weak"
    return None


def group_of(t: str) -> str:
    if SELF_GROUP_RX.search(t):
        return "self"
    if FRAME_GROUP_RX.search(t):
        return "frames"
    return "methods"


def title_of(t: str) -> str:
    line = next((x.strip() for x in t.splitlines() if x.strip()), t.strip())
    return line[:48] + ("…" if len(line) > 48 else "")


def find_variant_host(d: dict, kind: str, t: str) -> dict | None:
    items = [i for c in d.get("collections", []) or [] for i in c.get("items", []) or []]
    if kind == "article_play":
        return next((i for i in items if i.get("post_id") == "2128487002337333409"), None)
    if LEARN_LIST_RX.search(t) and LIST_RX.search(t) and LEARN_CORE_RX.search(t):
        return next((i for i in items if i.get("post_id") == "2126459559799918970"), None)
    if SOCRATIC_RX.search(t):
        return next((i for i in items if i.get("post_id") == "2110579708610158769"), None)
    return None


def append_auto(d: dict, group: str, entry: dict) -> None:
    cols = d.setdefault("collections", [])
    col = next((c for c in cols if c.get("group") == group and c.get("topic") == AUTO_TOPIC), None)
    if col is None:
        col = {"group": group, "topic": AUTO_TOPIC, "items": []}
        # 放在该组最后一个主题之后
        idx = max((n for n, c in enumerate(cols) if c.get("group") == group), default=len(cols) - 1)
        cols.insert(idx + 1, col)
    col.setdefault("items", []).append(entry)


ANGLES = [
    (re.compile(r"5\s*年后|五年后"), "加入推演若干年后的结局"),
    (re.compile(r"商业|变现|收入|赚钱"), "改成商业 / 收入角度的诊断"),
    (re.compile(r"拖延"), "聚焦拖延习惯"),
    (re.compile(r"触发"), "要求拆解触发、反应与回报"),
    (re.compile(r"14\s*天"), "改为 14 天计划"),
    (re.compile(r"21\s*天"), "改为 21 天计划"),
]


def _manual_item(i: dict) -> dict:
    mv = [v for v in i.get("variants", []) or [] if v.get("origin") == "manual"]
    out = {k: v for k, v in i.items() if k != "variants"}
    if mv:
        out["variants"] = mv
    return out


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
    for c in d.get("collections", []) or []:
        for it in c.get("items", []) or []:
            ids.add(str(it.get("post_id", "")))
            ids |= {str(v.get("post_id", "")) for v in it.get("variants", []) or []}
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
            | {"pinned": dd.get("pinned"), "frames": dd.get("frames")}
            | {"collections_manual": [
                rows for rows in (
                    [_manual_item(i) for i in c.get("items", []) or [] if i.get("origin") == "manual"]
                    for c in dd.get("collections", []) or []
                ) if rows
            ]},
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
    added_var = added_cand = excluded = added_auto = 0
    for pid, text in sorted(texts.items()):
        if pid in seen:
            continue
        t = (text or "").strip()
        if not t:
            continue
        if t.startswith("RT @"):
            if classify(t) or USE_RX.search(t):
                checked.append(pid)
                d.setdefault("auto_excluded", []).append({"post_id": pid, "reason": "转发（RT），未追溯到原帖，不收"})
                excluded += 1
            continue
        kind = classify(t)
        if not kind:
            continue
        checked.append(pid)
        url, ca = meta.get(pid, ("", ""))
        h = handle_of(url)
        if t.startswith("RT @"):
            d.setdefault("auto_excluded", []).append({"post_id": pid, "reason": "转发（RT），未追溯到原帖，不收"})
            excluded += 1
            continue
        if t.endswith("…") or t.endswith("...") or len(t) < 40 or not h:
            d.setdefault("auto_excluded", []).append({"post_id": pid, "reason": "全文或作者链接缺失，不收"})
            excluded += 1
            continue
        if TEASER_RX.search(t) and len(t) < 160:
            d.setdefault("auto_excluded", []).append({"post_id": pid, "reason": "线索帖，正文在回复或图片里，不收"})
            excluded += 1
            continue
        link = f"https://x.com/{h}/status/{pid}"
        # 自动结果只进候选，确认后再上页面（不直接写入 variants / collections）
        if kind == "family":
            d.setdefault("auto_candidates", []).append({
                "post_id": pid, "handle": h, "url": link, "created_bj": bj(ca),
                "excerpt": t[:160], "origin": "auto",
                "note": "疑似置顶提示词的同类变体，需人工确认后再上页",
                "full_text": t, "kind": kind, "changed": angle(t),
            })
            added_cand += 1
            continue
        if kind in ("article_play", "inspire"):
            host = find_variant_host(d, kind, t)
            note = "同一玩法改写，需人工确认后再挂到对应条目" if host is not None else "可直接使用的提示词/方法，需人工确认后再上页"
            d.setdefault("auto_candidates", []).append({
                "post_id": pid, "handle": h, "url": link, "created_bj": bj(ca),
                "excerpt": t[:160], "origin": "auto", "note": note,
                "full_text": t, "kind": kind,
                "type": "提示词" if PROMPT_RX.search(t) else ("Skill" if re.search(r"skill", t, re.I) else "方法"),
                "title": title_of(t),
            })
            added_cand += 1
            continue
        if kind in ("retell", "weak"):
            if kind == "weak" and not (SELF_GROUP_RX.search(t) or FRAME_GROUP_RX.search(t) or PROMPT_RX.search(t)):
                continue
            d.setdefault("auto_candidates", []).append({
                "post_id": pid, "handle": h, "url": link, "created_bj": bj(ca),
                "excerpt": t[:160], "origin": "auto", "note": "疑似转述或翻译，需人工确认原作者" if kind == "retell" else "相关但不确定能否直接使用，需人工判断",
            })
            added_cand += 1
            continue
        # self_old 等其余可上页候选
        g = "self" if kind in ("article_play", "self_old") else group_of(t)
        d.setdefault("auto_candidates", []).append({
            "post_id": pid, "handle": h, "url": link, "created_bj": bj(ca),
            "excerpt": t[:160], "origin": "auto",
            "note": "定时识别到的方法/提示词，需人工确认后再上页",
            "full_text": t, "kind": kind, "group": g,
            "type": "提示词" if PROMPT_RX.search(t) else ("Skill" if re.search(r"skill", t, re.I) else "方法"),
            "title": title_of(t),
        })
        added_cand += 1
    d["auto_checked"] = checked

    if manual_before != manual_snapshot(d):
        raise SystemExit("ABORT: inspire 人工收录被改动")
    changed = added_cand or excluded or len(checked) != len(d.get("auto_checked") or [])
    print(f"inspire: 新增候选 {added_cand}（自动结果只进候选），排除 {excluded}，变体仍为人工/既有 {len(d.get('variants', []))}")
    if (added_cand or excluded or checked) and not a.dry_run:
        DATA.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _record_inspire_added(_NEW_INSPIRE_IDS)


if __name__ == "__main__":
    main()
