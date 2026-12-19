#!/usr/bin/env python3
"""安全更新 assets/entities.json（新站策展数据写入入口）。

设计原则：
- 默认 dry-run；加 --write 才落盘
- 绝不整表清空 people / repos / prompts / topics
- 只做增量合并：日期、signals、people.week_bullets、可选 topics 补丁文件
- 保留既有 why_it_matters / diff_one_liner / 人工议题文案（同 id 时人工字段优先，除非 --force-text）

用法：
  python3 src/update_entities.py --from-daily                 # 预览
  python3 src/update_entities.py --from-daily --write
  python3 src/update_entities.py --from-weekly --write
  python3 src/update_entities.py --from-daily --from-weekly --write
  python3 src/update_entities.py --set-date 2026-12-15 --write
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

BJ = timezone(timedelta(hours=8))

ROOT = Path(__file__).resolve().parents[1]
ENT_PATH = ROOT / "assets" / "entities.json"


def load_json(p: Path, default=None):
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def latest_daily(day: str | None):
    ddir = ROOT / "data" / "daily"
    files = sorted(ddir.glob("*.json"))
    if not files:
        raise SystemExit("ABORT: data/daily 为空")
    if day:
        p = ddir / f"{day}.json"
        if not p.exists():
            raise SystemExit(f"ABORT: 没有 data/daily/{day}.json")
        return load_json(p)
    return load_json(files[-1])


def latest_weekly(week: str | None):
    wdir = ROOT / "data" / "weekly"
    files = sorted(wdir.glob("*.json"))
    if not files:
        raise SystemExit("ABORT: data/weekly 为空")
    if week:
        p = wdir / f"{week}.json"
        if not p.exists():
            raise SystemExit(f"ABORT: 没有 data/weekly/{week}.json")
        return load_json(p)
    return load_json(files[-1])


def slot_of(tags, text_zh: str) -> str:
    tags = [str(t).lower() for t in (tags or [])]
    blob = (text_zh or "") + " " + " ".join(tags)
    if any(t in tags for t in ("agent", "code", "oss", "mcp")) or re.search(r"Skill|Agent|上下文|工程|MCP|Codex|Claude Code", blob, re.I):
        return "engineering"
    if any(t in tags for t in ("startup", "funding", "indie", "creator", "money")) or re.search(r"创业|融资|搞钱|营收|定价", blob):
        return "money"
    if any(t in tags for t in ("habit", "write", "career", "growth")) or re.search(r"成长|习惯|写作|认知|人生", blob):
        return "growth"
    return "ai"


def why_fallback(conclusion: str) -> str:
    c = (conclusion or "").strip()
    if not c:
        return "值得对照你现有工作流，看是否已覆盖同类信号。"
    # 短结论直接复用并加一句动作提示
    return c if len(c) > 40 else (c + "——对照你现有链路是否已覆盖。")


def merge_signals(ent: dict, daily: dict, force_text: bool) -> tuple[int, int]:
    day = daily.get("date") or ent.get("date")
    highlights = daily.get("highlights") or []
    old = {s.get("url"): s for s in ent.get("signals") or [] if s.get("url")}
    new_sigs = []
    added = updated = 0
    for i, h in enumerate(highlights[:3], 1):
        url = (h.get("url") or "").strip()
        pid = str(h.get("post_id") or "")
        if not url and pid and h.get("handle"):
            url = f"https://x.com/{h['handle']}/status/{pid}"
        conclusion = (h.get("text_zh") or h.get("excerpt_zh") or "").strip()
        handle = str(h.get("handle") or "").lower()
        sid = f"sig-{day}-{i}"
        prev = old.get(url) if url else None
        why = (prev or {}).get("why_it_matters") if prev and not force_text else None
        if not why:
            why = why_fallback(conclusion)
            if prev and force_text:
                updated += 1
            elif not prev:
                added += 1
            else:
                updated += 1
        else:
            updated += 1
        new_sigs.append(
            {
                "id": (prev or {}).get("id") or sid,
                "date": day,
                # 同一 URL 已有人工 slot（engineering / prompt / macro 等）时保留，不重新猜测
                "slot": (prev or {}).get("slot") or slot_of(h.get("tags"), conclusion),
                "conclusion": conclusion or (prev or {}).get("conclusion") or "",
                "why_it_matters": why,
                "url": url,
                "person_ids": [handle] if handle else list((prev or {}).get("person_ids") or []),
                "prompt_ids": list((prev or {}).get("prompt_ids") or []),
                "repo_ids": list((prev or {}).get("repo_ids") or []),
            }
        )
    # 保留非当日、且 URL 不在新 highlights 里的旧 signals（避免误删人工条目）
    keep_old = []
    new_urls = {s["url"] for s in new_sigs if s.get("url")}
    for s in ent.get("signals") or []:
        if s.get("date") == day:
            continue
        if s.get("url") and s["url"] in new_urls:
            continue
        keep_old.append(s)
    # 只保留最近若干条旧信号，防止无限增长
    keep_old = keep_old[-9:]
    ent["signals"] = new_sigs + keep_old
    if day:
        ent["date"] = day
    return added, updated


def merge_week_bullets(ent: dict, weekly: dict) -> int:
    people = weekly.get("people") or {}
    by_id = {p.get("id") or str(p.get("handle") or "").lower(): p for p in ent.get("people") or []}
    n = 0
    for handle, payload in people.items():
        hid = str(handle).lower()
        p = by_id.get(hid)
        if not p:
            continue
        bullets = payload.get("bullets") if isinstance(payload, dict) else None
        if not isinstance(bullets, list):
            continue
        clean = [str(b).strip() for b in bullets if str(b).strip()][:5]
        if clean and p.get("week_bullets") != clean:
            p["week_bullets"] = clean
            n += 1
    return n


def apply_topics_patch(ent: dict, patch_path: Path, force_text: bool) -> int:
    patch = load_json(patch_path, [])
    if not isinstance(patch, list):
        raise SystemExit("ABORT: topics patch 必须是数组")
    by_id = {t.get("id"): t for t in ent.get("topics") or []}
    n = 0
    for item in patch:
        tid = item.get("id")
        if not tid:
            continue
        if tid not in by_id:
            # 允许新增议题，但不删除既有
            ent.setdefault("topics", []).append(item)
            n += 1
            continue
        cur = by_id[tid]
        for k, v in item.items():
            if k == "id":
                continue
            if not force_text and k in ("judgment", "consensus", "topic_title") and cur.get(k):
                continue
            if cur.get(k) != v:
                cur[k] = v
                n += 1
    return n



def _record_added(rid: str, day: str) -> None:
    """把新加入开源雷达的仓库收录日期（北京时间）记到 data/added_dates.json，供「今天」标记使用。只新增，不改已有记录。"""
    path = ROOT / "data" / "added_dates.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except Exception:
        data = {}
    repos = data.setdefault("repos", {})
    if str(rid).lower() not in {k.lower() for k in repos}:
        repos[str(rid)] = day
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def merge_repos(ent: dict, repos_path: Path, force_text: bool) -> tuple[int, int]:
    """开源雷达：按 id（owner/repo，忽略大小写）合并。只新增或补字段，绝不删除已有 repos。
    已有的 diff_one_liner / tags / anatomy_url 默认保留；解剖链接只在 anatomy/<stem>.html 真实存在时才写入。"""
    incoming = load_json(repos_path, None)
    if isinstance(incoming, dict):
        incoming = incoming.get("repos")
    if not isinstance(incoming, list):
        raise SystemExit("ABORT: repos 文件必须是数组或 {\"repos\": [...]}")
    repos = ent.setdefault("repos", [])
    by_id = {str(r.get("id") or "").lower(): r for r in repos}
    added = updated = 0
    for item in incoming:
        if not isinstance(item, dict):
            continue
        rid = str(item.get("id") or item.get("name") or "").strip()
        if "/" not in rid:
            print("skip repo without owner/name:", rid)
            continue
        key = rid.lower()
        anatomy_url = str(item.get("anatomy_url") or "").strip()
        if anatomy_url:
            rel = anatomy_url.lstrip("/")
            if not (ROOT / rel).is_file():
                print("drop anatomy_url (file missing):", anatomy_url)
                anatomy_url = ""
        cur = by_id.get(key)
        if cur is None:
            new = {
                "id": rid,
                "name": str(item.get("name") or rid),
                "has_anatomy": bool(anatomy_url),
                "diff_one_liner": str(item.get("diff_one_liner") or "").strip(),
                "tags": list(item.get("tags") or []),
                "prompt_ids": list(item.get("prompt_ids") or []),
                "anatomy_url": anatomy_url,
            }
            if not new["diff_one_liner"]:
                print("skip new repo without diff_one_liner:", rid)
                continue
            new["added_bj"] = str(item.get("added_bj") or datetime.now(BJ).date().isoformat())
            repos.append(new)
            by_id[key] = new
            added += 1
            _record_added(rid, new["added_bj"])
            continue
        changed = False
        for k in ("diff_one_liner", "tags", "prompt_ids"):
            v = item.get(k)
            if v in (None, "", []):
                continue
            if cur.get(k) and not force_text:
                continue
            if cur.get(k) != v:
                cur[k] = v
                changed = True
        if anatomy_url and (force_text or not cur.get("anatomy_url")):
            if cur.get("anatomy_url") != anatomy_url:
                cur["anatomy_url"] = anatomy_url
                changed = True
            if not cur.get("has_anatomy"):
                cur["has_anatomy"] = True
                changed = True
        if changed:
            updated += 1
    return added, updated

def counts(ent: dict) -> dict:
    return {
        "date": ent.get("date"),
        "people": len(ent.get("people") or []),
        "repos": len(ent.get("repos") or []),
        "prompts": len(ent.get("prompts") or []),
        "topics": len(ent.get("topics") or []),
        "signals": len(ent.get("signals") or []),
        "deep_dives": len(ent.get("deep_dives") or []),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-daily", nargs="?", const="LATEST", default=None)
    ap.add_argument("--from-weekly", nargs="?", const="LATEST", default=None)
    ap.add_argument("--topics-patch", type=str, default=None, help="可选：议题补丁 JSON 数组路径")
    ap.add_argument("--add-repos", type=str, default=None, help="可选：开源雷达新增/补充项目 JSON（数组或 {repos:[...]}）")
    ap.add_argument("--set-date", type=str, default=None)
    ap.add_argument("--force-text", action="store_true", help="覆盖已有 why_it_matters / 议题文案")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    if not ENT_PATH.exists():
        raise SystemExit(f"ABORT: 缺少 {ENT_PATH}")
    ent = load_json(ENT_PATH)
    before = counts(ent)
    # 硬护栏：不允许 people/repos/prompts 数量下降
    guard = {k: before[k] for k in ("people", "repos", "prompts", "topics")}

    actions = []
    if args.set_date:
        ent["date"] = args.set_date
        actions.append(f"set-date={args.set_date}")
    if args.from_daily is not None:
        day = None if args.from_daily == "LATEST" else args.from_daily
        daily = latest_daily(day)
        a, u = merge_signals(ent, daily, args.force_text)
        actions.append(f"from-daily={daily.get('date')} signals +{a}/~{u}")
    if args.from_weekly is not None:
        week = None if args.from_weekly == "LATEST" else args.from_weekly
        weekly = latest_weekly(week)
        n = merge_week_bullets(ent, weekly)
        actions.append(f"from-weekly={weekly.get('week')} week_bullets~{n}")
    if args.topics_patch:
        n = apply_topics_patch(ent, Path(args.topics_patch), args.force_text)
        actions.append(f"topics-patch~{n}")
    if args.add_repos:
        a, u = merge_repos(ent, Path(args.add_repos), args.force_text)
        actions.append(f"add-repos +{a}/~{u}")

    after = counts(ent)
    for k, v in guard.items():
        if after[k] < v:
            raise SystemExit(f"ABORT: {k} 数量从 {v} 降到 {after[k]}，拒绝写入（防止误清空策展数据）")

    print("before", before)
    print("after ", after)
    print("actions", actions or ["(noop)"])
    if not args.write:
        print("DRY-RUN：未写入。加 --write 才会保存 assets/entities.json")
        return
    # 保持仓库原有排版：原来是单行紧凑 JSON 就继续紧凑写，避免无意义的整文件格式变化
    compact = "\n" not in ENT_PATH.read_text(encoding="utf-8").strip()
    if compact:
        text = json.dumps(ent, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(ent, ensure_ascii=False, indent=2) + "\n"
    ENT_PATH.write_text(text, encoding="utf-8")
    print(f"WROTE {ENT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
