#!/usr/bin/env python3
"""XHOT v3.0 Static Site Generator (Zero external dependencies, Python 3.9+).
Musk (first-principles signal & truth) x Jobs (typographic restraint & zero rough edges):
- Joins bookmark & impression metrics from data/tweets/*.json (Bookmark Rate signal + sorting)
- Joins all 57 data/daily/*.json excerpt_zh translations & gists (strict EN-original / ZH-translation)
- Deduplicates noisy candidate prompt titles into assets/prompts_candidate_v3.json (leaves upstream JSON untouched)
- Cross-links Radar repos to related Skills/Prompts via in-page Reader Modal ([排版阅读 | 原始 Markdown])
"""
import glob
import hashlib
import html as _h
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def esc(s) -> str:
    txt = re.sub(r"(?<=\s)\(\s*\)", "", str(s or ""))
    txt = re.sub(r"  +", " ", txt)
    return _h.escape(txt, quote=True)


def safe_url(u: str) -> str:
    u = str(u or "").strip()
    return esc(u) if re.match(r"^https?://", u, re.I) else "#"


def hue(s: str) -> int:
    h = 0
    for ch in str(s or ""):
        h = (h * 31 + ord(ch)) % 360
    return h


def fmt_num(n) -> str:
    try:
        n = int(n)
    except Exception:
        return "0"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1000:
        return f"{n/1000:.1f}k"
    return str(n)


def is_english(text: str) -> bool:
    t = re.sub(r"https?://\S+|[@#]\w+", "", str(text or ""))
    cjk = len(re.findall(r"[\u3400-\u9fff]", t))
    lat = len(re.findall(r"[A-Za-z]", t))
    return (lat >= 12 and cjk <= max(2, 0.08 * (cjk + lat))) or (lat >= 4 and cjk == 0)


def minify_css(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};:,>])\s*", r"\1", css)
    css = css.replace(";}", "}")
    return css.strip()


def load_json(rel: str, default=None):
    p = ROOT / rel
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


# --- Data Loading ---
CSS_MIN = minify_css((ROOT / "assets/xhot.css").read_text(encoding="utf-8"))
CSS_HASH = hashlib.sha1(CSS_MIN.encode("utf-8")).hexdigest()[:8]
JS_HASH = hashlib.sha1((ROOT / "assets/xhot.js").read_bytes()).hexdigest()[:8]
ENT = load_json("assets/entities.json", {})
SKILLS_RAW = load_json("assets/skills_full.json", {})
PROMPTS_V = load_json("assets/prompts_verified.json", [])
PROMPTS_C = load_json("assets/prompts_candidate.json", [])
ACCS_RAW = load_json("data/accounts.json", {})
ACCS_LIST = ACCS_RAW.get("accounts", []) if isinstance(ACCS_RAW, dict) else []

COMPANIES = {
    "openai", "anthropicai", "google", "googleai", "googledeepmind", "geminiapp",
    "nvidia", "claudeai", "deepseek_ai", "huggingface", "minimax_ai", "xai",
    "cursor_ai", "perplexity_ai", "vercel", "github", "microsoft", "aiatmeta",
}
CORE_VIP = {
    "elonmusk", "thedankoe", "karpathy", "sama", "darioamodei", "paulg", "naval",
    "hwchase17", "bcherny", "trq212", "alexhormozi", "jamesclear", "andrewyng",
    "ylecun", "demishassabis", "aravsrinivas", "gdb", "mrbeast", "goan999999",
}

ACCS = {}
for a in ACCS_LIST:
    u = str(a.get("handle", "")).lower()
    if u:
        ACCS[u] = a

sys.path.insert(0, str(ROOT / "src"))
from account_ids import DEFAULT_CURRENT as _RENAMED_HANDLES, STABLE_IDS as _RENAMED_IDS


def x_username(acc, fallback):
    handle = str(acc.get("handle", fallback)).lower()
    if handle in _RENAMED_IDS and acc.get("user_id") == _RENAMED_IDS[handle]:
        return _RENAMED_HANDLES[handle]
    return acc.get("handle", fallback)


ENT_PEOPLE = {}
for p in ENT.get("people", []):
    u = str(p.get("handle", "")).lower()
    if u:
        ENT_PEOPLE[u] = p
        if u not in ACCS:
            ACCS[u] = {
                "handle": p.get("handle", u),
                "name": p.get("name") or p.get("handle", u),
                "domains": p.get("domains") or ["ai"],
                "followers": 0,
                "groups": [],
            }

# Compute real follower growth deltas from data/followers_history.json
FOLLOWER_DELTA = {}
_fh = load_json("data/followers_history.json", {})
_hist = _fh.get("history", {}) if isinstance(_fh, dict) else {}
for _u, _pts in _hist.items():
    if isinstance(_pts, list) and len(_pts) >= 2:
        _pts_s = sorted(_pts, key=lambda x: str(x.get("ts", "")))
        _f0 = int(_pts_s[0].get("followers") or 0)
        _f1 = int(_pts_s[-1].get("followers") or 0)
        if _f0 > 0 and _f1 > _f0:
            FOLLOWER_DELTA[_u.lower()] = _f1 - _f0

# Join true engagement metrics (including bookmarks & impressions) from data/tweets/*.json
TWEET_METRICS = {}
for tf in glob.glob(str(ROOT / "data/tweets/*.json")):
    td = load_json(os.path.relpath(tf, ROOT), {})
    tlist = td.get("tweets") if isinstance(td, dict) else (td if isinstance(td, list) else [])
    for tw in tlist or []:
        tid = str(tw.get("id") or tw.get("post_id") or "")
        if tid and isinstance(tw.get("metrics"), dict):
            TWEET_METRICS[tid] = tw["metrics"]

AV_SM = {}
AV_LG = {}
av_dir = ROOT / "assets/av"
if av_dir.exists():
    for f in sorted(av_dir.iterdir()):
        if not f.name.endswith(".webp"):
            continue
        u = f.name.split(".")[0].lower()
        if ".s." in f.name:
            AV_SM[u] = f.name
        else:
            AV_LG[u] = f.name

# Harvest gists & excerpt_zh translations across ALL daily JSON files
daily_files = sorted(glob.glob(str(ROOT / "data/daily/*.json")))
DAILIES = [load_json(os.path.relpath(f, ROOT), {}) for f in daily_files]
LATEST_DAILY = DAILIES[-1] if DAILIES else {}
SITE_DATE = ENT.get("date") or LATEST_DAILY.get("date") or "2026-12-14"

# 「今天」标记：按北京时间判断。TODAY_BJ 默认取构建时的北京日期，可用环境变量 XHOT_TODAY=YYYY-MM-DD 覆盖（测试用）。
from datetime import datetime as _dt, timezone as _tz, timedelta as _td
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import deepread  # 人物「深度阅读」页面
BJ_TZ = _tz(_td(hours=8))
TODAY_BJ = os.environ.get("XHOT_TODAY") or _dt.now(BJ_TZ).date().isoformat()
YESTERDAY_BJ = (_dt.now(BJ_TZ).date() - __import__("datetime").timedelta(days=1)).isoformat()
ADDED_DATES = load_json("data/added_dates.json", {}) or {}
REPO_ADDED = {str(k).lower(): str(v) for k, v in (ADDED_DATES.get("repos") or {}).items()}
INSPIRE_ADDED = {str(k).lower(): str(v) for k, v in (ADDED_DATES.get("inspire") or {}).items()}
TODAY_TAG = '<span class="badge today-tag" title="今天（北京时间）新增或发布">今天</span>'


def bj_dt(ts):
    """把帖子时间转成北京时间 datetime；只有日期或无法解析时返回 None。"""
    s_ = str(ts or "").strip()
    if len(s_) <= 10:
        return None
    try:
        d = _dt.fromisoformat(s_.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=_tz.utc)
    return d.astimezone(BJ_TZ)


def bj_day(ts) -> str:
    d = bj_dt(ts)
    return d.date().isoformat() if d else str(ts or "")[:10]


def today_tag(is_today: bool) -> str:
    return TODAY_TAG if is_today else ""


def repo_added_day(r: dict) -> str:
    return str(r.get("added_bj") or REPO_ADDED.get(str(r.get("id") or r.get("name") or "").lower()) or "")


def inspire_is_today(item: dict) -> bool:
    """启发条目：北京时间当天发布（created_bj）或当天收录（data/added_dates.json）即算今天。没有日期的不标。"""
    created = str(item.get("created_bj") or "")[:10]
    keys = [str(item.get("id") or "").lower()]
    if item.get("post_id"):
        keys.append(("insp-" + str(item["post_id"])).lower())
    added = next((INSPIRE_ADDED[k] for k in keys if k and k in INSPIRE_ADDED), "")
    return bool(created and created == TODAY_BJ) or bool(added and added == TODAY_BJ)


RECENT_FROM_BJ = (_dt.fromisoformat(TODAY_BJ).date() - _td(days=6)).isoformat()


def in_recent(day: str) -> bool:
    """近 7 天（含构建日，北京时间）。"""
    day = str(day or "")[:10]
    return bool(day) and RECENT_FROM_BJ <= day <= TODAY_BJ


def inspire_added_day(item: dict) -> str:
    keys = [str(item.get("id") or "").lower()]
    if item.get("post_id"):
        keys.append(("insp-" + str(item["post_id"])).lower())
    return next((INSPIRE_ADDED[k] for k in keys if k and k in INSPIRE_ADDED), "")


def inspire_new_day(item: dict) -> str:
    """启发条目的「新增日」：优先收录日期，没有收录记录时用发布日期（北京时间）。"""
    return inspire_added_day(item) or str(item.get("created_bj") or "")[:10]


def report_day(slug: str) -> str:
    """深解报告的日期：周报取该 ISO 周的周一；专题取 slug 里的日期（只有月份时取月初）。"""
    m = re.fullmatch(r"(\d{4})-W(\d{2})", slug)
    if m:
        try:
            return _dt.fromisocalendar(int(m.group(1)), int(m.group(2)), 1).date().isoformat()
        except ValueError:
            return ""
    m = re.search(r"(20\d{2})-(\d{2})-(\d{2})", slug)
    if m:
        return m.group(0)
    rf = ROOT / "deep/reports" / slug / "index.html"
    if rf.exists():
        txt = rf.read_text(encoding="utf-8", errors="ignore")
        mp = re.search(r'<article class="prose"[^>]*>(.*?)</article>', txt, re.S)
        scope = mp.group(1) if mp else txt
        days = sorted(d for d in re.findall(r"20\d{2}-\d{2}-\d{2}", scope) if d <= TODAY_BJ)
        if days:
            return days[0]
    m = re.search(r"(20\d{2})-(\d{2})", slug)
    if m:
        return f"{m.group(1)}-{m.group(2)}-01"
    return ""


def quarter_label(day: str) -> str:
    day = str(day or "")
    if len(day) < 7:
        return "日期未知"
    return f"{day[:4]} Q{(int(day[5:7]) - 1) // 3 + 1}"

GISTS = {}
LOCAL_FULL = {}
LOCAL_META = {}
# 推特全文（data/post_full.json，由 src/write_fulltext.py 维护）。feed/ 与日报里的 excerpt 只是约 220 字摘录，
# 「原文」区域优先展示这里的全文。
INSPIRE = load_json("data/inspire.json", {}) or {}
POST_FULL = {str(k): str(v) for k, v in (load_json("data/post_full.json", {}) or {}).items() if str(v or "").strip()}


def post_full_text(pid: str, shown: str) -> str:
    """若有更完整的本地全文则返回全文，否则返回原展示文本。"""
    shown = str(shown or "").strip()
    full = str(POST_FULL.get(str(pid or ""), "") or "").strip()
    if full and len(full) > len(shown.rstrip("… .")):
        return full
    return shown
for _lf in sorted(glob.glob(str(ROOT / 'local_originals/*.json'))):
    _ld = load_json(os.path.relpath(_lf, ROOT), {})
    if isinstance(_ld, dict):
        for _k, _v in _ld.items():
            if isinstance(_v, str) and _v.strip():
                LOCAL_FULL[str(_k)] = _v.strip()
            elif isinstance(_v, dict) and str(_v.get("combined_text") or "").strip():
                LOCAL_FULL[str(_k)] = str(_v["combined_text"]).strip()
                LOCAL_META[str(_k)] = _v
ZH_TRANS = {}
HL_BY_ID = {}
for d in DAILIES:
    for pid, txt in (d.get("gists") or {}).items():
        if txt:
            GISTS[str(pid)] = str(txt).strip()
    for h in d.get("highlights") or []:
        pid = str(h.get("post_id") or "")
        if pid:
            HL_BY_ID[pid] = h
            if h.get("excerpt_zh"):
                ZH_TRANS[pid] = str(h["excerpt_zh"]).strip()
            if h.get("text_zh") and pid not in GISTS:
                GISTS[pid] = str(h["text_zh"]).strip()

# 补充中文要点（data/gists_supplement.json），不覆盖已有 gist
_GIST_SUP = load_json("data/gists_supplement.json", {}) or {}
if isinstance(_GIST_SUP, dict):
    _gmap = _GIST_SUP.get("gists") if isinstance(_GIST_SUP.get("gists"), dict) else {
        k: v for k, v in _GIST_SUP.items() if isinstance(v, str) and re.fullmatch(r"\d{6,}", str(k))
    }
    for _pid, _g in (_gmap or {}).items():
        _pid, _g = str(_pid), str(_g or "").strip()
        if _g and _pid not in GISTS:
            GISTS[_pid] = _g

weekly_files = sorted(glob.glob(str(ROOT / "data/weekly/*.json")))
WEEKLY = load_json(os.path.relpath(weekly_files[-1], ROOT), {}) if weekly_files else {}
WEEKLY_PEOPLE = {k.lower(): v for k, v in (WEEKLY.get("people") or {}).items()}

feed_files = sorted(glob.glob(str(ROOT / "feed/*.json")))
FEED_POSTS = []
SEEN_POSTS = set()
for ff in reversed(feed_files):
    rows = load_json(os.path.relpath(ff, ROOT), [])
    for r in rows:
        if not isinstance(r, list) or len(r) < 13:
            continue
        pid = str(r[0])
        if pid in SEEN_POSTS:
            continue
        SEEN_POSTS.add(pid)
        u = str(r[10]).lower()
        ex = str(r[2] or "").strip()
        tm = TWEET_METRICS.get(pid, {})
        views = int(tm.get("impression") or r[7] or 0)
        bms = int(tm.get("bookmark") or 0)
        bm_rate = round((bms / views) * 100, 2) if views >= 500 and bms > 0 else 0.0
        FEED_POSTS.append({
            "id": pid,
            "ts": str(r[1]),
            "excerpt": ex,
            "like": int(tm.get("like") or r[3] or 0),
            "rt": int(tm.get("retweet") or r[4] or 0),
            "reply": int(tm.get("reply") or r[5] or 0),
            "quote": int(tm.get("quote") or r[6] or 0),
            "view": views,
            "bm": bms,
            "bmr": bm_rate,
            "heat": int(r[8] or 0),
            "score": int(r[9] or 0),
            "u": u,
            "tags": [t for t in str(r[11] or "").split(",") if t],
            "is_en": bool(r[12]) or is_english(ex),
            "gist": GISTS.get(pid, ""),
            "zh_trans": ZH_TRANS.get(pid, ""),
        })


def clean_md_line(s: str) -> str:
    s = re.sub(r"\*\*|__|`|\[([^\]]+)\]\([^)]+\)", lambda m: m.group(1) if m.group(1) else "", s)
    return re.sub(r"\s+", " ", s).strip()


def extract_skill_summary(sid: str, md: str) -> str:
    """Extract a clean, complete 1-2 sentence description from SKILL.md without raw bullets or cutoffs."""
    if sid == "skill-mattpocock":
        return "按 engineering / productivity / in-progress 目录规范组织与维护 Agent Skills 仓库。"
    m_desc = re.search(r"(?mi)^description:\s*(.+)$", md)
    if m_desc:
        cand = clean_md_line(m_desc.group(1).strip('"\''))
        if len(cand) >= 16:
            return cand[:180]
    m_when = re.search(r"(?mi)^#{1,3}\s*(?:when to use|何时用)\s*\n+([^\n#`\-*]+)", md)
    if m_when:
        cand = clean_md_line(m_when.group(1))
        if len(cand) >= 8:
            return cand[:180]

    paras = [p.strip() for p in re.split(r"\n\s*\n", md) if p.strip()]
    best = ""
    take_next = False
    for p in paras:
        low = p.lower()
        if p.startswith("---"):
            continue
        if re.match(r"^#{1,3}\s+(overview|when to use|何时用|简介)", low):
            take_next = True
            continue
        if p.startswith(("#", "```", "-", "*")):
            take_next = False
            continue
        txt = clean_md_line(p.replace("\n", " "))
        if len(txt) < 18 or txt.endswith(":"):
            continue
        if take_next:
            best = txt
            break
        if not best:
            best = txt
    if not best:
        return "可直接挂载到 Agent / Claude Code / Codex 工作流。"
    if len(best) <= 165:
        return best
    cut = best[:165]
    m_end = max(cut.rfind("。"), cut.rfind(". "), cut.rfind("；"))
    if m_end >= 60:
        return cut[: m_end + 1].strip()
    return cut.rsplit(" ", 1)[0].rstrip(" ,，、") + "…"


# Parse Skills
SKILL_TITLE_FIX = {
    "skill-mattpocock": "Matt Pocock · Agent Skills 组织与规划规范",
}
SKILLS = []
for sid, raw in SKILLS_RAW.items():
    if isinstance(raw, dict):
        md = str(raw.get("body") or raw.get("skill_md") or "").strip()
        repo_url = str(raw.get("repo_url") or raw.get("source_url") or "").strip()
        refs = raw.get("references") or []
    else:
        md = str(raw or "").strip()
        repo_url = ""
        refs = []

    title = SKILL_TITLE_FIX.get(sid, sid)
    for l in md.splitlines():
        ls = l.strip()
        if ls.startswith("# ") and title == sid:
            title = clean_md_line(ls[2:])
            break
    when = extract_skill_summary(sid, md)
    if not repo_url:
        m_url = re.search(r"https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", md)
        if m_url:
            repo_url = m_url.group(0)

    non_empty_lines = len([l for l in md.splitlines() if l.strip()])
    is_full = len(md) >= 800
    cat = "workflow"
    low = (sid + " " + title + " " + when).lower()
    if any(k in low for k in ("policy", "audit", "cite", "eval", "guard", "review", "verify")):
        cat = "audit"
    elif any(k in low for k in ("memory", "context", "compact", "handoff")):
        cat = "context"
    elif any(k in low for k in ("code", "tdd", "debug", "git", "plan", "react", "frontend", "claude")):
        cat = "coding"

    SKILLS.append({
        "id": sid,
        "title": title,
        "when": when,
        "cat": cat,
        "body": md,
        "chars": len(md),
        "lines": non_empty_lines,
        "is_full": is_full,
        "repo_url": repo_url,
        "references": refs,
    })

SKILLS.sort(key=lambda x: (1 if x["is_full"] else 0, x["chars"]), reverse=True)

# Label dictionaries
DOM_LABEL = {"ai": "AI", "money": "搞钱", "growth": "成长"}
SCENE_LABEL = {
    "agent_system": "Agent 系统提示",
    "coding_audit": "编码与审计",
    "workflow_sop": "工作流 SOP",
    "info_distill": "信息提炼",
    "thinking": "思考框架",
    "thinking_frame": "思考框架",
}
SKILL_CAT_LABEL = {
    "coding": "编码工作流",
    "context": "上下文管理",
    "audit": "质量与门禁",
    "workflow": "Agent 协作",
}
REPO_TAG_LABEL = {
    "agent": "Agent",
    "coding": "编码代理",
    "mcp": "MCP/插件",
    "infra": "基础设施",
    "ops": "管理工具",
    "fun": "好玩",
}


def parse_source_label(src_ref: str) -> str:
    s = str(src_ref or "").strip()
    m_gh = re.match(r"https?://github\.com/([^/]+/[^/?#]+)", s)
    if m_gh:
        return m_gh.group(1)
    m_x = re.match(r"https?://(?:x|twitter)\.com/([^/?#]+)", s)
    if m_x:
        return "@" + m_x.group(1)
    return ""


def build_clean_candidates():
    """Transform noisy candidate titles (11x 'AGENTS.md', '从x抽取的候选规格') into distinct, scannable entries."""
    out = []
    generic = {"AGENTS.md", "CLAUDE.md", "Agent instructions", "从github_file抽取的候选规格", "从x抽取的候选规格"}
    for pr in PROMPTS_C:
        raw_t = str(pr.get("title") or "").strip()
        src_ref = str(pr.get("source_ref") or "").strip()
        src_lbl = parse_source_label(src_ref)
        body = str(pr.get("body") or "").strip()
        scene = str(pr.get("scene") or "workflow_sop")

        if raw_t in generic or not raw_t:
            clean_body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
            snippet = ""
            for ln in clean_body.splitlines():
                ls = clean_md_line(ln.lstrip("#-* ").strip())
                if ls.startswith(("---", "```")) or "<!--" in ls or "-->" in ls:
                    continue
                if len(ls) >= 12 and ls.lower() not in ("agents.md", "claude.md"):
                    if len(ls) <= 44:
                        snippet = ls
                    else:
                        cut = ls[:44]
                        snippet = (cut.rsplit(" ", 1)[0] if " " in cut else cut).rstrip(" ,，、:：") + "…"
                    break
            if raw_t in ("AGENTS.md", "CLAUDE.md") and src_lbl:
                disp = f"{src_lbl.split('/')[-1]} · {raw_t}"
            elif src_lbl and snippet:
                disp = f"{src_lbl} · {snippet}"
            elif snippet:
                disp = snippet
            else:
                disp = raw_t or "未命名规格"
        else:
            disp = raw_t

        item = dict(pr)
        item["display_title"] = disp
        item["source_label"] = src_lbl
        item["scene_label"] = SCENE_LABEL.get(scene, scene)
        out.append(item)
    return out


CANDIDATES_V3 = build_clean_candidates()
PROMPT_LOOKUP = {}
for pr in PROMPTS_V:
    if pr.get("id"):
        PROMPT_LOOKUP[str(pr["id"])] = {"title": pr.get("title", ""), "body": pr.get("body", "")}
for pr in CANDIDATES_V3:
    if pr.get("id"):
        PROMPT_LOOKUP[str(pr["id"])] = {"title": pr.get("display_title", pr.get("title", "")), "body": pr.get("body", "")}


# Auto-generate structured weekly reports for data/weekly/*.json weeks without a hand-written report
_WEEKLY_DOM_ORDER = [
    ("company", "顶级公司与官方动态"),
    ("ai", "AI 工程、模型与研究"),
    ("money", "创业、产品与商业化"),
    ("growth", "个人成长与思考方法"),
]
for _wf in sorted(glob.glob(str(ROOT / "data/weekly/*.json"))):
    _wd = load_json(os.path.relpath(_wf, ROOT), {})
    _wslug = str(_wd.get("week") or Path(_wf).stem).strip()
    if not _wslug:
        continue
    _target = ROOT / "deep/reports" / _wslug / "index.html"
    if _target.exists() and "data-auto-weekly" not in _target.read_text(encoding="utf-8", errors="ignore"):
        continue
    _ppl = _wd.get("people") or {}
    if not isinstance(_ppl, dict) or not _ppl:
        continue
    _groups = {k: [] for k, _ in _WEEKLY_DOM_ORDER}
    for _u, _info in sorted(_ppl.items()):
        _buls = _info.get("bullets") if isinstance(_info, dict) else []
        if not _buls:
            continue
        _acc = ACCS.get(_u.lower()) or {}
        _doms = _acc.get("domains") or []
        _grps = _acc.get("groups") or []
        _dom = "company" if "官方机构" in _grps else (_doms[0] if _doms else "ai")
        if _dom not in _groups:
            _dom = "ai"
        _groups[_dom].append((_u.lower(), _acc.get("name") or _u, _buls))
    _secs = []
    _top_names = []
    for _dk, _dlbl in _WEEKLY_DOM_ORDER:
        _items = _groups[_dk]
        if not _items:
            continue
        _lis = []
        for _u, _nm, _buls in _items:
            if len(_top_names) < 6:
                _top_names.append(_nm)
            _p_link = f'<a href="../../../p/{esc(_u)}.html"><strong>{esc(_nm)}</strong></a> (<code>@{esc(_u)}</code>)' if _u in ACCS else f'<strong>{esc(_nm)}</strong> (<code>@{esc(_u)}</code>)'
            _btxt = "；".join(esc(str(b).strip().rstrip("。")) for b in _buls if str(b).strip())
            _lis.append(f"<li>{_p_link}：{_btxt}。</li>")
        _secs.append(f"<h2>{esc(_dlbl)}（{len(_items)} 位）</h2><ul>{''.join(_lis)}</ul>")
    _lead = f"本期汇总 {_wslug} 最活跃的 {len(_ppl)} 位核心信源（含 {'、'.join(_top_names[:5])} 等）在一周内的关键观点与产品动态，按领域归类并可直达人物主页查阅原帖。"
    _raw_doc = (
        f"<!doctype html><html><head><title>{esc(_wslug)} 核心人物周报 · XHOT</title></head><body>"
        f'<article class="prose" data-v2-prose data-auto-weekly="1">'
        f"<h1>{esc(_wslug)} 核心人物周报：本周 {len(_ppl)} 位高频信源要点</h1>"
        f'<p class="meta">weekly_digest · {esc(_wslug)} · 覆盖 {len(_ppl)} 位核心人物</p>'
        f'<p class="lede">{esc(_lead)}</p>'
        f'{"".join(_secs)}'
        f"</article></body></html>"
    )
    _target.parent.mkdir(parents=True, exist_ok=True)
    _target.write_text(_raw_doc, encoding="utf-8")

# Discover Deep Reports (extract desc strictly from article body, never from header/nav chrome)
REPORTS = []
for rf in sorted(glob.glob(str(ROOT / "deep/reports/*/index.html")), reverse=True):
    slug = Path(rf).parent.name
    txt = Path(rf).read_text(encoding="utf-8", errors="ignore")
    m_prose = re.search(r'<article class="prose"[^>]*>(.*?)</article>', txt, re.S)
    scope = m_prose.group(1) if m_prose else txt
    scope_clean = re.sub(r"<(nav|header|footer|script|style)\b[^>]*>.*?</\1>", " ", scope, flags=re.S | re.I)
    m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", scope_clean, re.S)
    m_t = re.search(r"<title>(.*?)</title>", txt, re.S)
    title = re.sub(r"<[^>]+>", "", (m_h1.group(1) if m_h1 else (m_t.group(1) if m_t else slug))).strip()
    desc = ""
    for mp in re.finditer(r"<p[^>]*>(.*?)</p>", scope_clean, re.S):
        cand = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", mp.group(1))).strip()
        if len(cand) >= 18 and "⌘K" not in cand and "返回深解" not in cand:
            desc = cand[:140]
            break
    kind = "一线实战" if "practice" in slug else "深度周报"
    REPORTS.append({
        "slug": slug,
        "title": title,
        "desc": desc,
        "kind": kind,
        "href": f"deep/reports/{slug}/index.html",
        "path": Path(rf),
    })

PREPAINT_JS = (
    "(function(){var d=document.documentElement,t,f;"
    "try{t=localStorage.getItem('xhot-theme');f=localStorage.getItem('xhot-font')}catch(e){}"
    "t=(t==='light'||t==='dark')?t:'auto';d.setAttribute('data-pref',t);"
    "d.setAttribute('data-theme',t==='auto'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t);"
    "if(f==='lg')d.setAttribute('data-font','lg')})();"
)

SEARCH_SVG = '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
THEME_INIT_SVG = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 3v18a9 9 0 0 0 0-18z" fill="currentColor" stroke="none" opacity=".35"/></svg>'

ICONS = {
    "home": '<svg viewBox="0 0 24 24"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/></svg>',
    "weapons": '<svg viewBox="0 0 24 24"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
    "radar": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 12 17 7"/><circle cx="12" cy="12" r="2"/></svg>',
    "deep": '<svg viewBox="0 0 24 24"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>',
}

def _insp_auto_items() -> list:
    """定时自动收录的启发条目（collections 中 origin=auto），按新增日、发布时间倒序。"""
    out = []
    for c in INSPIRE.get("collections") or []:
        for it in c.get("items") or []:
            if it.get("origin") == "auto":
                out.append(it)
    out.sort(key=lambda it: (inspire_new_day(it), str(it.get("created_bj") or "")), reverse=True)
    return out


def _insp_recent_items() -> list:
    return [it for it in _insp_auto_items() if in_recent(inspire_new_day(it))]


def _insp_today_count() -> int:
    """今天新增或发布的启发条目数（与「今天」标记同一口径，按条目去重）。"""
    seen = set()
    n = 0
    def chk(it):
        nonlocal n
        k = str(it.get("id") or it.get("post_id") or id(it))
        if k in seen:
            return
        seen.add(k)
        if inspire_is_today(it):
            n += 1
    if INSPIRE.get("pinned"):
        pin = INSPIRE["pinned"]
        if inspire_is_today(pin) or inspire_is_today(pin.get("source") or {}):
            seen.add(str(pin.get("id")))
            n += 1
    for v in INSPIRE.get("variants") or []:
        chk(v)
    for m in INSPIRE.get("methods") or []:
        chk(m)
    for c in INSPIRE.get("collections") or []:
        for it in c.get("items") or []:
            chk(it)
            for v in it.get("variants") or []:
                chk(v)
    return n


INSP_TODAY_N = _insp_today_count() if INSPIRE else 0
RADAR_TODAY_N = sum(1 for r in (ENT.get("repos") or []) if repo_added_day(r) == TODAY_BJ)
REPORT_DAYS = {r["slug"]: report_day(r["slug"]) for r in REPORTS}
DEEP_RECENT = any(in_recent(d) for d in REPORT_DAYS.values())


def nav_badge(k: str) -> str:
    if k == "weapons" and INSP_TODAY_N:
        return f'<span class="nav-delta" title="启发今天新增 {INSP_TODAY_N} 条">+{INSP_TODAY_N}</span>'
    if k == "radar" and RADAR_TODAY_N:
        return f'<span class="nav-delta" title="开源雷达今天新增 {RADAR_TODAY_N} 个项目">+{RADAR_TODAY_N}</span>'
    if k == "deep" and DEEP_RECENT:
        return '<span class="nav-delta nav-new" title="近 7 天有新的深解报告">新</span>'
    return ""


NAVS = [
    ("home", "首页", "index.html"),
    ("weapons", "武器库", "prompts/index.html"),
    ("radar", "开源雷达", "radar/index.html"),
    ("deep", "深解", "deep/index.html"),
]


def avatar_html(u: str, name: str, pref: str, size: str = "") -> str:
    u_l = u.lower()
    fname = AV_LG.get(u_l) if size == "lg" else (AV_SM.get(u_l) or AV_LG.get(u_l))
    ch = esc((name or u or "?")[:1].upper())
    dim = 46 if size == "lg" else (34 if size == "md" else 24)
    img = f'<img src="{pref}assets/av/{fname}" alt="" width="{dim}" height="{dim}" loading="lazy" decoding="async">' if fname else ""
    cls = f"av {size}".strip()
    return f'<span class="{cls}" style="--h:{hue(u_l)}" aria-hidden="true">{ch}{img}</span>'


def page_shell(title: str, body: str, active: str, pref: str = "", desc: str = "") -> str:
    d_nav = "".join(
        f'<a href="{pref}{href}"' + (' aria-current="page"' if k == active else "") + f">{label}{nav_badge(k)}</a>"
        for k, label, href in NAVS
    )
    m_nav = "".join(
        f'<a href="{pref}{href}"' + (' aria-current="page"' if k == active else "") + f">{ICONS[k]}<span>{label}{nav_badge(k)}</span></a>"
        for k, label, href in NAVS
    )
    return (
        f'<!doctype html><html lang="zh-CN" data-prefix="{pref}"><head>'
        f'<meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f'<meta name="color-scheme" content="light dark">'
        f'<meta name="description" content="{esc(desc or "XHOT · 大佬观点、Agent Skills 与开源雷达")}">'
        f'<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22%3E%3Crect width=%22100%22 height=%22100%22 rx=%2222%22 fill=%22%230f172a%22/%3E%3Ctext x=%2250%22 y=%2268%22 text-anchor=%22middle%22 font-size=%2256%22 fill=%22%23fff%22 font-family=%22sans-serif%22 font-weight=%22700%22%3EX%3C/text%3E%3C/svg%3E">'
        f"<title>{esc(title)}</title>"
        f"<script>{PREPAINT_JS}</script>"
        f'<link rel="stylesheet" href="{pref}assets/xhot.min.css?v={CSS_HASH}">'
        f'<script src="{pref}assets/xhot.js?v={JS_HASH}" defer></script>'
        f"</head><body>"
        f'<header class="topbar"><div class="topbar-in">'
        f'<a class="brand" href="{pref}index.html"><span class="brand-mark">X</span><span>XHOT</span><span class="brand-sub">AI · 开源 · 观点</span></a>'
        f'<nav class="desk-nav" aria-label="主导航">{d_nav}</nav>'
        f'<span class="spacer"></span>'
        f'<div class="top-actions">'
        f'<button type="button" class="icon-btn" id="searchBtn" aria-label="全局搜索">{SEARCH_SVG}<span>搜索</span><kbd class="kbd">⌘K</kbd></button>'
        f'<button type="button" class="icon-btn" id="fontBtn" title="切换字号" aria-label="切换字号">A+</button>'
        f'<button type="button" class="icon-btn" id="themeBtn" title="切换主题" aria-label="切换浅色或深色主题">{THEME_INIT_SVG}</button>'
        f"</div></div></header>"
        f'<main class="wrap">{body}</main>'
        f'<footer class="site-foot">'
        f'<span>XHOT · 开源静态情报站 · 更新于 {esc(SITE_DATE)} · 英文原帖保留原文，译文与要点仅供参考</span>'
        f'<span><a href="{pref}history/index.html">时间归档 ({len(DAILIES)} 期)</a> · <a href="{pref}people/index.html">{len(ACCS)} 位信源</a> · <a href="{pref}about.html">关于与免责声明</a> · <a href="https://github.com/88daxiong/xhot" target="_blank" rel="noopener noreferrer">GitHub ↗</a></span>'
        f"</footer>"
        f'<nav class="tabbar" aria-label="底部导航">{m_nav}</nav>'
        f'<div class="modal modal-search" id="searchModal" hidden><div class="modal-box" role="dialog" aria-modal="true" aria-label="全站搜索">'
        f'<div class="modal-head"><input id="modalInput" type="search" placeholder="搜索大佬、公司、Skill、Prompt、开源项目…" autocomplete="off"><span class="kbd">ESC</span><button type="button" class="btn sm" data-search-close>关闭</button></div>'
        f'<div class="modal-res" id="modalRes"><div class="empty">加载索引中…</div></div>'
        f"</div></div>"
        f'<div class="modal" id="readerModal" hidden><div class="modal-box reader" role="dialog" aria-modal="true" aria-labelledby="readerTitle">'
        f'<div class="modal-head"><h2 class="reader-title" id="readerTitle"></h2>'
        f'<div class="actions"><button type="button" class="btn accent" id="readerCopy">复制全文</button>'
        f'<button type="button" class="btn" data-reader-close>关闭</button></div></div>'
        f'<div class="reader-body" id="readerBody"></div>'
        f"</div></div>"
        f"</body></html>"
    )


def dom_badges(doms, is_co: bool = False) -> str:
    out = '<span class="badge co">官方</span>' if is_co else ""
    out += "".join(
        f'<span class="badge {esc(d)}">{esc(DOM_LABEL.get(d, d))}</span>'
        for d in (doms or [])[:2]
    )
    return out


def render_orig_box(uid: str, orig_text: str, orig_is_en: bool, zh_trans: str = "", full_id: str = "", full_url: str = "") -> str:
    orig_text = str(orig_text or "").strip()
    zh_trans = str(zh_trans or "").strip()
    if full_id:
        orig_text = post_full_text(str(full_id), orig_text)
    local_full = LOCAL_FULL.get(str(full_id or ""), "") or LOCAL_FULL.get(str(full_url or ""), "")
    if not orig_text and not local_full:
        return ""
    if not orig_text and local_full:
        orig_text = local_full[:220]
    zh_need_clamp = bool(zh_trans) and (len(zh_trans) > 150 or zh_trans.count("\n") >= 4)
    need_clamp = len(orig_text) > 220 or orig_text.count("\n") >= 4 or zh_need_clamp
    clamp_cls = " clamp" if need_clamp else ""
    unclamp_btn = f'<button type="button" class="btn subtle sm" data-unclamp="{uid}" aria-expanded="false">展开全部</button>' if need_clamp else ""
    if local_full:
        tpl_id = f"lf-{uid}"
        meta = LOCAL_META.get(str(full_id or "")) or LOCAL_META.get(str(full_url or "")) or {}
        bkt = str(meta.get("bucket") or "").strip()
        x_only = bool(meta.get("x_only_paywall") or meta.get("paywalled"))
        bkt_lbl = (f" · {bkt}" if bkt else "") + (" · 仅 X 原文" if x_only else "")
        paras = meta.get("paragraphs") if isinstance(meta.get("paragraphs"), list) else []
        if paras:
            blocks = []
            for seg in paras:
                if not isinstance(seg, dict):
                    continue
                en_s = str(seg.get("en") or "").strip()
                zh_s = str(seg.get("zh") or "").strip()
                if x_only and "## 外链长文原文" in en_s:
                    continue
                if en_s.startswith("## "):
                    blocks.append(f'<h4>{esc(en_s[3:].strip())}</h4>')
                    continue
                if en_s.startswith("> "):
                    blocks.append(f'<blockquote>{esc(en_s[2:].strip())}</blockquote>')
                    continue
                if en_s:
                    blocks.append(f'<p class="bi-en" lang="en">{esc(en_s)}</p>')
                if zh_s:
                    blocks.append(f'<p class="bi-zh" lang="zh-CN">{esc(zh_s)}</p>')
            reader_inner = "".join(blocks) or esc(local_full)
        else:
            reader_inner = esc(local_full)
        unclamp_btn += (
            f'<button type="button" class="btn subtle sm" data-read-id="{tpl_id}" data-read-title="双语全文精读{esc(bkt_lbl)}">阅读本地全文{esc(bkt_lbl)}</button>'
            f'<template id="{tpl_id}"><div class="orig-full-reader">{reader_inner}</div></template>'
        )

    if orig_is_en and zh_trans and zh_trans != orig_text:
        return (
            f'<div class="orig-box">'
            f'<div class="orig-head"><span>EN 原文 · 可切中文译文</span>'
            f'<div class="actions"><div class="seg sm">'
            f'<button type="button" class="on" data-lang-btn="en">EN 原文</button>'
            f'<button type="button" data-lang-btn="zh">中文译文</button>'
            f'</div>{unclamp_btn}</div></div>'
            f'<p class="orig-txt{clamp_cls}" id="{uid}" lang="en" data-lang-pane="en">{esc(orig_text)}</p>'
            f'<p class="orig-txt{clamp_cls}" lang="zh-CN" data-lang-pane="zh" hidden>{esc(zh_trans)}</p>'
            f"</div>"
        )
    label = "EN 原文" if orig_is_en else "中文原文"
    lang_attr = ' lang="en"' if orig_is_en else ' lang="zh-CN"'
    return (
        f'<div class="orig-box">'
        f'<div class="orig-head"><span>{label}</span>{unclamp_btn}</div>'
        f'<p class="orig-txt{clamp_cls}" id="{uid}"{lang_attr}>{esc(orig_text)}</p>'
        f"</div>"
    )


def metric_bar_html(likes: int, bms: int = 0, bmr: float = 0.0, rts: int = 0, views: int = 0) -> str:
    parts = []
    if bms > 0:
        bm_txt = f"收藏 {fmt_num(bms)}" + (f" ({bmr:.1f}%)" if bmr >= 0.4 else "")
        parts.append(f'<span class="m-bm">{bm_txt}</span>')
    parts.append(f"<span>赞 {fmt_num(likes)}</span>")
    if rts > 0:
        parts.append(f"<span>转 {fmt_num(rts)}</span>")
    if views > 0:
        parts.append(f"<span>阅 {fmt_num(views)}</span>")
    return "".join(parts)



def zh_gist_from_text(text: str, limit: int = 72) -> str:
    """从中文原文抽一句要点；英文原文不在这里硬翻。"""
    t = re.sub(r"https?://\S+", "", str(text or "")).strip()
    t = re.sub(r"\s+", " ", t)
    if not t or not re.search(r"[一-鿿]", t):
        return ""
    parts = re.split(r"(?<=[。！？!?；;])\s*", t)
    cand = next((x.strip() for x in parts if len(x.strip()) >= 8), t)
    cand = re.sub(r"^[@#]\S+\s*", "", cand).strip()
    if len(cand) > limit:
        cut = cand[:limit]
        sp = max(cut.rfind("，"), cut.rfind("。"), cut.rfind("；"), cut.rfind(" "))
        cand = (cut[:sp] if sp >= 24 else cut).rstrip("，,;；、 ") + "…"
    return cand


def post_is_rt(excerpt: str) -> bool:
    return str(excerpt or "").lstrip().startswith("RT @")


def topic_keywords(title: str, stance: str = "") -> list[str]:
    blob = f"{title} {stance}"
    words = re.findall(r"[A-Za-z][A-Za-z0-9_+-]{2,}|[一-鿿]{2,}", blob)
    stop = {"the", "and", "for", "with", "that", "this", "from", "are", "agent", "agents"}
    out = []
    for w in words:
        wl = w.lower()
        if wl in stop:
            continue
        if w not in out:
            out.append(w)
    return out[:12]


def post_matches_topic(excerpt: str, gist: str, keys: list[str]) -> bool:
    if not keys:
        return True
    blob = f"{excerpt} {gist}".lower()
    return any(k.lower() in blob for k in keys)


def build_home() -> str:
    summary = LATEST_DAILY.get("summary_zh") or []
    brief_html = ""
    if summary:
        lis = "".join(f"<li>{esc(s)}</li>" for s in summary[:3])
        brief_html = (
            f'<section class="sheet-box">'
            f'<h2 class="sec-label"><span>今日 30 秒速览 · {esc(SITE_DATE)}</span>'
            f'<a href="deep/index.html">深度周报 →</a></h2>'
            f'<ol class="brief-list">{lis}</ol></section>'
        )

    cards_html = []
    used_ids = set()
    active_handles = []
    ord_seq = 0

    sig_by_url = {s.get("url"): s for s in ENT.get("signals", [])}
    hls = LATEST_DAILY.get("highlights") or []
    for idx, h in enumerate(hls):
        u = str(h.get("handle", "")).lower()
        pid = str(h.get("post_id", "") or f"hl-{idx}")
        used_ids.add(pid)
        active_handles.append(u)
        acc = ACCS.get(u, {"handle": h.get("handle", u), "name": h.get("name", u), "domains": ["ai"]})
        url = h.get("url") or f"https://x.com/{x_username(acc, u)}/status/{pid}"
        sig = sig_by_url.get(url, {})
        why = str(sig.get("why_it_matters") or "").strip()
        takeaway = str(h.get("text_zh") or "").strip()
        # 与卡片要点完全相同或高度复述时不再重复「为什么重要」
        if why and takeaway and (why == takeaway or why in takeaway or takeaway in why):
            why = ""
        ex_orig = str(h.get("excerpt") or "").strip()
        ex_zh = str(h.get("excerpt_zh") or ZH_TRANS.get(pid) or "").strip()
        orig_en = is_english(ex_orig)
        doms = acc.get("domains") or ["ai"]
        is_co = u in COMPANIES
        tm = TWEET_METRICS.get(pid, {})
        likes = int(tm.get("like") or h.get("likes") or 0)
        bms = int(tm.get("bookmark") or 0)
        views = int(tm.get("impression") or 0)
        rts = int(tm.get("retweet") or 0)
        bmr = round((bms / views) * 100, 2) if views >= 500 and bms > 0 else 0.0
        bm_badge = '<span class="badge bm">高收藏率</span>' if (bms >= 100 and bmr >= 0.8) else ""

        orig_block = render_orig_box(f"hl-orig-{idx}", ex_orig, orig_en, ex_zh, full_id=pid, full_url=url)
        copy_text = f"{h.get('text_zh','')}\n\n{ex_orig}\n{url}"
        q_blob = f"{acc.get('name','')} {acc.get('handle','')} {h.get('text_zh','')} {why} {ex_orig}".lower()
        ord_seq += 1

        cards_html.append(
            f'<article class="feed-row" data-ord="{ord_seq}" data-ts="{esc(SITE_DATE)}T23:59:59+08:00" data-bm="{bms}" data-bmr="{bmr}" '
            f'data-dom="{" ".join(doms)}" data-person="{esc(u)}" data-core="1" data-co="{"1" if is_co else "0"}" data-q="{esc(q_blob)}">'
            f'<div class="card-head">{avatar_html(u, acc.get("name", u), "")}'
            f'<div class="who"><a class="who-name" href="p/{esc(u)}.html">{esc(acc.get("name", u))} <span class="badge pick">今日必看</span>{today_tag(SITE_DATE == TODAY_BJ)}{bm_badge}</a>'
            f'<span class="who-sub">@{esc(x_username(acc, u))} · {esc(SITE_DATE)}</span></div>'
            f'<div class="card-meta">{dom_badges(doms, is_co)}</div></div>'
            f'<p class="card-takeaway">{esc(h.get("text_zh", ""))}</p>'
            f"{orig_block}"
            + (f'<p class="card-why"><strong>为什么重要：</strong>{esc(why)}</p>' if why else "")
            + f'<div class="card-foot"><div class="metrics">{metric_bar_html(likes, bms, bmr, rts, views)}</div>'
            f'<div class="actions">'
            f'<button type="button" class="btn" data-copy="{esc(copy_text)}">复制要点</button>'
            f'<a class="btn subtle" href="{safe_url(url)}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a>'
            f"</div></div></article>"
        )

    def feed_rank(p):
        u = p["u"]
        ep = ENT_PEOPLE.get(u, {})
        is_core = (u in CORE_VIP) or (ep.get("tier") == "core")
        is_co = u in COMPANIES
        has_gist = 1 if p["gist"] else 0
        bm_boost = min(30, int(p["bmr"] * 12)) if p["bm"] >= 50 else 0
        recency = 15 if p["ts"][:10] >= "2026-12-10" else (8 if p["ts"][:10] >= "2026-12-01" else 0)
        return (has_gist * 35 + bm_boost + (26 if is_core else 0) + (22 if is_co else 0) + recency + p["score"], p["ts"])

    ranked_feed = sorted([p for p in FEED_POSTS if p["id"] not in used_ids], key=feed_rank, reverse=True)
    per_author = {}
    selected_feed = []
    marquee = ["elonmusk", "thedankoe", "openai", "anthropicai", "google", "sama", "paulg", "karpathy", "darioamodei", "naval"]
    for mu in marquee:
        for p in [x for x in ranked_feed if x["u"] == mu][:3]:
            if p["id"] not in used_ids:
                used_ids.add(p["id"])
                per_author[mu] = per_author.get(mu, 0) + 1
                selected_feed.append(p)
    for p in ranked_feed:
        if p["id"] in used_ids:
            continue
        u = p["u"]
        cap = 4 if (u in CORE_VIP or u in COMPANIES) else 2
        if per_author.get(u, 0) >= cap:
            continue
        used_ids.add(p["id"])
        per_author[u] = per_author.get(u, 0) + 1
        selected_feed.append(p)
        if len(selected_feed) >= 60:
            break

    # 默认今天优先：先按北京日新旧，再按时间；高收藏旧帖单独成块，不占默认前排
    def _day_rank(p):
        d = bj_day(p["ts"])
        if d == TODAY_BJ:
            return 2
        if d == YESTERDAY_BJ:
            return 1
        return 0

    selected_feed.sort(key=lambda p: (_day_rank(p), p["ts"]), reverse=True)
    recent_feed = [p for p in selected_feed if _day_rank(p) > 0]
    older_feed = [p for p in selected_feed if _day_rank(p) == 0]
    high_bm_old = [
        p for p in older_feed
        if (p["bm"] >= 100 and p["bmr"] >= 0.8) or (p["bm"] >= 200 and p["bmr"] >= 0.5)
    ][:12]
    high_bm_ids = {p["id"] for p in high_bm_old}
    # 主列表：今天/昨天 + 其余非高收藏旧帖（仍可供「精选/高收藏率」切换）
    main_feed = recent_feed + [p for p in older_feed if p["id"] not in high_bm_ids]

    for idx, p in enumerate(main_feed):
        u = p["u"]
        active_handles.append(u)
        acc = ACCS.get(u, {"handle": u, "name": u, "domains": ["ai"]})
        ep = ENT_PEOPLE.get(u, {})
        is_core = (u in CORE_VIP) or (ep.get("tier") == "core")
        is_co = u in COMPANIES
        doms = acc.get("domains") or ["ai"]
        url = f"https://x.com/{x_username(acc, u)}/status/{p['id']}"
        headline = p["gist"] if p["gist"] else ""
        date_short = bj_day(p["ts"])[5:10]
        is_today = bj_day(p["ts"]) == TODAY_BJ
        bm_badge = '<span class="badge bm">高收藏率</span>' if (p["bm"] >= 100 and p["bmr"] >= 0.8) else ""
        copy_txt = f"{acc.get('name', u)} (@{x_username(acc, u)}): {headline or p['excerpt']}\n{url}"
        q_blob = f"{acc.get('name','')} {acc.get('handle','')} {headline} {p['excerpt']}".lower()
        ord_seq += 1

        orig_block = render_orig_box(f"fd-orig-{idx}", p["excerpt"], p["is_en"], p["zh_trans"], full_id=str(p["id"]), full_url=url)
        cards_html.append(
            f'<article class="feed-row" data-ord="{ord_seq}" data-ts="{esc(p["ts"])}" data-bm="{p["bm"]}" data-bmr="{p["bmr"]}" '
            f'data-dom="{" ".join(doms)}" data-person="{esc(u)}" data-core="{"1" if is_core else "0"}" data-co="{"1" if is_co else "0"}" data-q="{esc(q_blob)}">'
            f'<div class="card-head">{avatar_html(u, acc.get("name", u), "")}'
            f'<div class="who"><a class="who-name" href="p/{esc(u)}.html">{esc(acc.get("name", u))}{today_tag(is_today)}{bm_badge}</a>'
            f'<span class="who-sub">@{esc(x_username(acc, u))} · {esc(date_short)}</span></div>'
            f'<div class="card-meta">{dom_badges(doms, is_co)}</div></div>'
            + (f'<p class="card-takeaway">{esc(headline)}</p>' if headline else "")
            + orig_block
            + f'<div class="card-foot"><div class="metrics">{metric_bar_html(p["like"], p["bm"], p["bmr"], p["rt"], p["view"])}</div>'
            f'<div class="actions">'
            f'<a class="btn" href="p/{esc(u)}.html">站内主页</a>'
            f'<button type="button" class="btn" data-copy="{esc(copy_txt)}">复制</button>'
            f'<a class="btn subtle" href="{safe_url(url)}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a>'
            f"</div></div></article>"
        )

    # 近期高收藏（昨天以前）：单独区块，避免挤占今天默认视野
    bm_section_html = ""
    if high_bm_old:
        bm_cards = []
        for idx, p in enumerate(high_bm_old):
            u = p["u"]
            active_handles.append(u)
            acc = ACCS.get(u, {"handle": u, "name": u, "domains": ["ai"]})
            ep = ENT_PEOPLE.get(u, {})
            is_core = (u in CORE_VIP) or (ep.get("tier") == "core")
            is_co = u in COMPANIES
            doms = acc.get("domains") or ["ai"]
            url = f"https://x.com/{x_username(acc, u)}/status/{p['id']}"
            headline = p["gist"] if p["gist"] else ""
            date_short = bj_day(p["ts"])[5:10]
            bm_badge = '<span class="badge bm">高收藏率</span>' if (p["bm"] >= 100 and p["bmr"] >= 0.8) else ""
            copy_txt = f"{acc.get('name', u)} (@{x_username(acc, u)}): {headline or p['excerpt']}\n{url}"
            q_blob = f"{acc.get('name','')} {acc.get('handle','')} {headline} {p['excerpt']}".lower()
            orig_block = render_orig_box(f"bm-orig-{idx}", p["excerpt"], p["is_en"], p["zh_trans"], full_id=str(p["id"]), full_url=url)
            bm_cards.append(
                f'<article class="feed-row" data-ord="{1000 + idx}" data-ts="{esc(p["ts"])}" data-bm="{p["bm"]}" data-bmr="{p["bmr"]}" '
                f'data-dom="{" ".join(doms)}" data-person="{esc(u)}" data-core="{"1" if is_core else "0"}" data-co="{"1" if is_co else "0"}" data-q="{esc(q_blob)}">'
                f'<div class="card-head">{avatar_html(u, acc.get("name", u), "")}'
                f'<div class="who"><a class="who-name" href="p/{esc(u)}.html">{esc(acc.get("name", u))}{bm_badge}</a>'
                f'<span class="who-sub">@{esc(x_username(acc, u))} · {esc(date_short)}</span></div>'
                f'<div class="card-meta">{dom_badges(doms, is_co)}</div></div>'
                + (f'<p class="card-takeaway">{esc(headline)}</p>' if headline else "")
                + orig_block
                + f'<div class="card-foot"><div class="metrics">{metric_bar_html(p["like"], p["bm"], p["bmr"], p["rt"], p["view"])}</div>'
                f'<div class="actions">'
                f'<a class="btn" href="p/{esc(u)}.html">站内主页</a>'
                f'<button type="button" class="btn" data-copy="{esc(copy_txt)}">复制</button>'
                f'<a class="btn subtle" href="{safe_url(url)}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a>'
                f"</div></div></article>"
            )
        bm_section_html = (
            f'<details class="bm-archive" open>'
            f'<summary><span>近期高收藏</span><small>昨天以前 · {len(high_bm_old)} 条 · 不占今天默认前排</small></summary>'
            f'<div class="sheet" id="bmList">{"".join(bm_cards)}</div></details>'
        )

    present_set = set(active_handles)
    vip_order = ["elonmusk", "thedankoe", "openai", "anthropicai", "google", "sama", "paulg", "karpathy", "darioamodei", "naval", "trq212", "aravsrinivas", "goan999999", "alexhormozi"]
    strip_people = [u for u in vip_order if u in present_set]
    for u in active_handles:
        if u not in strip_people and len(strip_people) < 16:
            strip_people.append(u)
    pchips = ['<button type="button" class="pchip all-btn on" data-person="all">全部人物/公司</button>']
    for u in strip_people:
        acc = ACCS.get(u, {"name": u, "handle": u})
        pchips.append(
            f'<button type="button" class="pchip" data-person="{esc(u)}">'
            f'{avatar_html(u, acc.get("name", u), "")}<span>{esc(acc.get("name", u))}</span></button>'
        )
    people_strip = f'<div class="people-strip" id="peopleStrip" aria-label="按人物或公司快筛">{"".join(pchips)}</div>'

    repos = ENT.get("repos", [])
    _by_prev = sorted(repos, key=lambda r: (1 if r.get("has_anatomy") else 0), reverse=True)
    _today_repos = [r for r in reversed(repos) if repo_added_day(r) == TODAY_BJ]
    _today_ids = {id(r) for r in _today_repos}
    top_repos = (_today_repos + [r for r in _by_prev if id(r) not in _today_ids])[:6]
    oss_items = []
    for r in top_repos:
        name = r.get("name", "")
        gh_url = f"https://github.com/{name}"
        ana_link = f'<a class="btn accent sm" href="{esc(r["anatomy_url"].lstrip("/"))}">源码剖析</a>' if (r.get("has_anatomy") and r.get("anatomy_url")) else ""
        oss_items.append(
            f'<div class="rail-row">'
            f'<div class="rail-title"><span>{esc(name.split("/")[-1])}{today_tag(repo_added_day(r) == TODAY_BJ)}</span>'
            f'<span class="lr-owner">{esc(name.split("/")[0])}</span></div>'
            f'<p class="rail-desc">{esc(r.get("diff_one_liner", ""))}</p>'
            f'<div class="rail-act">{ana_link}'
            f'<a class="btn subtle sm" href="{safe_url(gh_url)}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></div></div>'
        )

    skill_items = []
    for idx, sk in enumerate(SKILLS[:6]):
        skill_items.append(
            f'<div class="rail-row">'
            f'<div class="rail-title"><span>{esc(sk["title"])}</span><span class="lr-owner">{sk["lines"]}行</span></div>'
            f'<p class="rail-desc">{esc(sk["when"])}</p>'
            f'<div class="rail-act">'
            f'<button type="button" class="btn sm" data-skill-key="{esc(sk["id"])}" data-read-slug="{esc(sk["id"])}" data-read-stage="{esc(_classify_skill_stage(sk))}" data-read-title="{esc(sk["title"])}">使用 / 阅读</button>'
            f'<button type="button" class="btn accent sm" data-skill-key="{esc(sk["id"])}" data-copy-skill>复制 SKILL.md</button></div></div>'
        )

    body = (
        f'<div class="page-head"><div><h1 class="page-title">今日情报</h1>'
        f'<p class="page-desc">大佬与顶级公司精选观点、高收藏率信号、开源雷达与工程级 Skill。</p></div>'
        f'<span class="meta-pill">更新于 {esc(SITE_DATE)} · <a href="history/index.html" class="arch-link">时间归档 ({len(DAILIES)} 期) →</a></span></div>'

        f'<div class="home-grid">'
        f'<div id="homeMain">'
        f"{brief_html}"
        f'<h2 class="sec-label"><span>大佬与顶级公司动态</span><a href="people/index.html">全部 {len(ACCS)} 位信源 →</a></h2>'
        f"{people_strip}"
        f'<div class="toolbar">'
        f'<div class="seg" id="domFilter" role="group" aria-label="维度筛选">'
        f'<button type="button" class="on" data-dom="all">全部</button>'
        f'<button type="button" data-dom="core">核心大佬</button>'
        f'<button type="button" data-dom="company">顶级公司</button>'
        f'<button type="button" data-dom="ai">AI</button>'
        f'<button type="button" data-dom="money">搞钱</button>'
        f'<button type="button" data-dom="growth">成长</button></div>'
        f'<div class="seg" id="feedSort" role="group" aria-label="排序方式">'
        f'<button type="button" class="on" data-sort="new">最新</button>'
        f'<button type="button" data-sort="curated">精选</button>'
        f'<button type="button" data-sort="bm">高收藏率</button></div>'
        f'<input type="search" id="feedSearch" class="search-in" placeholder="过滤观点、人名、公司、关键词…" autocomplete="off">'
        f"</div>"
        f'<div class="sheet" id="feedList">{"".join(cards_html)}</div>'
        f'<div class="empty" id="feedEmpty" hidden>当前筛选条件下没有观点，试试切回「全部」。</div>'
        f"{bm_section_html}"
        f"</div>"
        f'<aside class="side-rail" id="homeRail" aria-label="开源与 Skill 速查">'
        f'<section class="rail-box" id="railOss">'
        f'<h2 class="sec-label"><span>开源雷达</span><a href="radar/index.html">全部 {len(repos)} →</a></h2>'
        f'<div class="rail-list">{"".join(oss_items)}</div></section>'
        f'<section class="rail-box" id="railSkills">'
        f'<h2 class="sec-label"><span>工程级 Skill</span><a href="prompts/index.html">全部 {len(SKILLS)} →</a></h2>'
        f'<div class="rail-list">{"".join(skill_items)}</div></section>'
        f"</aside></div>"
    )
    return page_shell(f"XHOT · 观点与工具雷达 ({SITE_DATE})", body, "home", pref="")


def _classify_skill_stage(sk: dict) -> str:
    _probe = f"{sk.get('id','')} {sk.get('title','')}".lower()
    if any(k in _probe for k in ("clarif", "brain", "plan", "spec", "prd", "leader", "hv", "mattpocock", "需求", "规划", "澄清", "任务书", "研究")):
        return "需求澄清与规划"
    if any(k in _probe for k in ("memory", "context", "handoff", "icm", "rag", "recall", "记忆", "上下文", "交接")):
        return "记忆与上下文"
    if any(k in _probe for k in ("review", "policy", "eval", "cite", "audit", "guard", "debug", "verify", "tdd", "审查", "门禁", "评测", "校验", "调试")):
        return "代码审查与门禁"
    return "编码实现"


def _eh(s) -> str:
    """原样转义：不合并空格，保证收录的原文逐字不变。"""
    return _h.escape(str(s or ""), quote=True)


def _inspire_count() -> int:
    if not INSPIRE:
        return 0
    extra = sum(len(c.get("items") or []) for c in (INSPIRE.get("collections") or []))
    extra += sum(len(i.get("variants") or []) for c in (INSPIRE.get("collections") or []) for i in (c.get("items") or []))
    return (1 if INSPIRE.get("pinned") else 0) + len(INSPIRE.get("frames") or []) + len(INSPIRE.get("methods") or []) + extra


def _insp_variants(variants: list, label: str = "同类变体") -> str:
    if not variants:
        return ""
    lis = []
    for v in variants:
        who = f'{_eh(v.get("author_name") or v.get("handle"))} @{_eh(v.get("handle"))}'
        lis.append(
            f'<li class="insp-var" data-item data-tab="inspire" data-q="{_eh((str(v.get("author_name","")) + " " + str(v.get("handle","")) + " " + str(v.get("changed","")) + " " + str(v.get("text",""))).lower())}">'
            f'<div class="insp-var-top"><b>{who}</b>{today_tag(inspire_is_today(v))}<span class="insp-date">{_eh(v.get("created_bj",""))}</span></div>'
            f'<p class="insp-changed">{_eh(v.get("changed",""))}</p>'
            f'<details class="insp-full"><summary>看该作者原帖全文</summary>'
            f'<pre class="excerpt insp-text">{_eh(v.get("text",""))}</pre>'
            f'<p class="insp-links"><a href="{safe_url(v.get("url"))}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a></p>'
            f"</details></li>"
        )
    return (
        f'<details class="insp-variants"><summary>{_eh(label)} <small>{len(variants)}</small>'
        f'<span class="insp-note">同一玩法的其他改写，各自回到该作者的原帖</span></summary>'
        f'<ul class="insp-var-list">{"".join(lis)}</ul></details>'
    )


def _insp_row(it: dict, show_added: bool = False) -> str:
    """扩充收录里的单条启发（与原渲染一致）。show_added 时附上收录日期。"""
    text = str(it.get("text") or "")
    q = " ".join(str(it.get(k, "")) for k in ("title", "insight", "author_name", "handle", "topic")) + " " + text
    copy = (
        f'<div class="insp-act"><button type="button" class="btn" data-copy="{_eh(text)}">复制全文</button></div>'
        if str(it.get("type", "")).startswith("提示词") else ""
    )
    added = inspire_added_day(it) if show_added else ""
    added_html = f' · 收录 {_eh(added)}' if added else ""
    topic_html = f' · {_eh(it.get("topic", ""))}' if show_added and it.get("topic") else ""
    return (
        f'<div class="list-row insp-method insp-extra" id="{_eh(it.get("id",""))}" data-item data-tab="inspire" data-q="{_eh(q.lower())}">'
        f'<div class="lr-main"><div class="lr-top"><span class="lr-title">{_eh(it.get("title",""))}</span>{today_tag(inspire_is_today(it))}<span class="badge">{_eh(it.get("type",""))}</span></div>'
        f'<p class="lr-desc">{_eh(it.get("insight",""))}</p>'
        f'<p class="lr-sub insp-src">来源：{_eh(it.get("author_name",""))} @{_eh(it.get("handle",""))} · {_eh(it.get("created_bj",""))} 北京时间{added_html}{topic_html} · '
        f'<a href="{safe_url(it.get("url"))}" target="_blank" rel="noopener noreferrer">原文 ↗</a></p>'
        f'<details class="insp-full"><summary>看全文</summary><pre class="excerpt insp-text">{_eh(text)}</pre>{copy}</details>'
        f'{_insp_variants(it.get("variants") or [])}'
        "</div></div>"
    )


def _insp_collection(group: str, skip_auto: bool = False) -> str:
    """扩充收录：按主题分组，主题与条目都默认折叠。skip_auto 时略过定时自动收录（它们改放到最近新增 / 往期存档）。"""
    cols = []
    for c in INSPIRE.get("collections") or []:
        if c.get("group") != group:
            continue
        its = [it for it in (c.get("items") or []) if not (skip_auto and it.get("origin") == "auto")]
        if its:
            cols.append({**c, "items": its})
    if not cols:
        return ""
    blocks = []
    total = sum(len(c["items"]) for c in cols)
    for c in cols:
        rows = []
        for it in c["items"]:
            rows.append(_insp_row(it))
        blocks.append(
            f'<details class="insp-topic"><summary>{_eh(c.get("topic",""))} <small>{len(c["items"])}</small></summary>'
            f'<div class="list-sheet">{ "".join(rows) }</div></details>'
        )
    return (
        f'<details class="insp-more"><summary>扩充收录 <small>{total} 条</small>'
        f'<span class="insp-note">2026-09 至 12 月 · 按主题分组，点开再看</span></summary>'
        f'{"".join(blocks)}</details>'
    )


def build_inspire_pane() -> str:
    """武器库「启发」标签：自我审视 / 思考框架 / 长文与方法。"""
    if not INSPIRE:
        return ""
    pin = INSPIRE.get("pinned") or {}
    src = pin.get("source") or {}
    art = pin.get("article") or {}
    variants = INSPIRE.get("variants") or []
    frames = INSPIRE.get("frames") or []
    methods = INSPIRE.get("methods") or []
    prompt = str(pin.get("prompt") or "")

    var_html = ""
    if variants:
        lis = []
        for v in variants:
            who = f'{_eh(v.get("author_name") or v.get("handle"))} @{_eh(v.get("handle"))}'
            site = (
                f'<a href="{_eh(v["site_url"])}">站内人物页</a> · ' if v.get("site_url") else ""
            )
            lis.append(
                f'<li class="insp-var" data-item data-tab="inspire" data-q="{_eh((str(v.get("author_name","")) + " " + str(v.get("handle","")) + " " + str(v.get("changed","")) + " " + str(v.get("text",""))).lower())}">'
                f'<div class="insp-var-top"><b>{who}</b>{today_tag(inspire_is_today(v))}<span class="insp-date">{_eh(v.get("created_bj",""))}</span></div>'
                f'<p class="insp-changed">{_eh(v.get("changed",""))}</p>'
                f'<details class="insp-full"><summary>看该作者原帖全文</summary>'
                f'<pre class="excerpt insp-text">{_eh(v.get("text",""))}</pre>'
                f'<p class="insp-links">{site}<a href="{safe_url(v.get("url"))}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a></p>'
                f"</details></li>"
            )
        var_html = (
            f'<details class="insp-variants"><summary>同类变体 <small>{len(variants)}</small>'
            f'<span class="insp-note">同一篇文章的其他改写，各自回到该作者的原帖</span></summary>'
            f'<ul class="insp-var-list">{"".join(lis)}</ul></details>'
        )

    pin_q = " ".join([str(pin.get("title","")), prompt, str(src.get("handle","")), str(art.get("title",""))]).lower()
    pinned_html = (
        f'<article class="insp-card insp-pinned" data-item data-tab="inspire" data-q="{_eh(pin_q)}">'
        f'<div class="lr-top"><span class="badge insp-pin">置顶</span><span class="lr-title">{_eh(pin.get("title",""))}</span>{today_tag(inspire_is_today(pin) or inspire_is_today(src))}'
        f'<span class="badge">{_eh(pin.get("kind","提示词"))}</span></div>'
        f'<pre class="excerpt code insp-prompt">{_eh(prompt)}</pre>'
        f'<div class="insp-meta">'
        f'<span>来源帖：{_eh(src.get("name",""))} @{_eh(src.get("handle",""))} · {_eh(src.get("created_bj",""))} 北京时间 · '
        f'<a href="{safe_url(src.get("url"))}" target="_blank" rel="noopener noreferrer">原帖 ↗</a></span>'
        f'<span>配套文章：{_eh(art.get("author_name",""))} @{_eh(art.get("handle",""))} · '
        f'<a href="{safe_url(art.get("url"))}" target="_blank" rel="noopener noreferrer">{_eh(art.get("title",""))} ↗</a></span>'
        f"</div>"
        f'<div class="insp-act"><button type="button" class="btn accent" data-copy="{_eh(prompt)}">复制提示词</button>'
        f'<details class="insp-full"><summary>看来源帖全文</summary><pre class="excerpt insp-text">{_eh(src.get("post_text",""))}</pre></details></div>'
        f"{var_html}</article>"
    )

    frame_rows = []
    vmap = {str(pr.get("id")): pr for pr in PROMPTS_V}
    for f in frames:
        pid = str(f.get("prompt_id"))
        pr = vmap.get(pid, {})
        title = pr.get("title") or f.get("title", "")
        frame_rows.append(
            f'<div class="list-row insp-frame" data-item data-tab="inspire" data-q="{_eh((title + " " + str(pr.get("mechanism",""))).lower())}">'
            f'<div class="lr-main"><div class="lr-top"><span class="lr-title">{_eh(title)}</span><span class="badge">思考框架</span></div>'
            f'<p class="lr-desc">{_eh(pr.get("mechanism",""))}</p></div>'
            f'<div class="lr-act"><a class="btn" href="index.html#{_eh(pid)}" data-goto-tab="verified" data-goto-id="{_eh(pid)}">在主力 Verified 中查看 →</a></div></div>'
        )

    m_rows = []
    for m in methods:
        text = str(m.get("text") or "")
        if m.get("skill_id"):
            raw = SKILLS_RAW.get(m["skill_id"])
            text = str((raw.get("body") or raw.get("skill_md") or "") if isinstance(raw, dict) else (raw or "")).strip()
        rel = m.get("related") or {}
        rel_html = (
            f' · <a href="{safe_url(rel.get("url"))}" target="_blank" rel="noopener noreferrer">{_eh(rel.get("label",""))} ↗</a>' if rel else ""
        )
        skill_html = (
            f' · <a href="index.html#{_eh(m["skill_id"])}" data-goto-tab="skills" data-goto-id="{_eh(m["skill_id"])}">在 Skills 中查看</a>'
            if m.get("skill_id") else ""
        )
        date = f' · {_eh(m["created_bj"])}' if m.get("created_bj") else ""
        m_rows.append(
            f'<div class="list-row insp-method" data-item data-tab="inspire" data-q="{_eh((str(m.get("title","")) + " " + str(m.get("insight","")) + " " + str(m.get("source_label",""))).lower())}">'
            f'<div class="lr-main"><div class="lr-top"><span class="lr-title">{_eh(m.get("title",""))}</span>{today_tag(inspire_is_today(m))}<span class="badge">{_eh(m.get("type",""))}</span></div>'
            f'<p class="lr-desc">{_eh(m.get("insight",""))}</p>'
            f'<p class="lr-sub insp-src">来源：{_eh(m.get("source_label",""))}{date} · <a href="{safe_url(m.get("url"))}" target="_blank" rel="noopener noreferrer">原文 ↗</a>{rel_html}{skill_html}</p>'
            + (f'<details class="insp-full"><summary>看全文</summary><pre class="excerpt insp-text">{_eh(text)}</pre></details>' if text else "")
            + "</div></div>"
        )

    n = _inspire_count()
    auto_items = _insp_auto_items()
    recent = [it for it in auto_items if in_recent(inspire_new_day(it))]
    older = [it for it in auto_items if not in_recent(inspire_new_day(it))]
    today_n = INSP_TODAY_N
    if recent:
        recent_html = f'<div class="list-sheet insp-recent-list">{"".join(_insp_row(it, show_added=True) for it in recent)}</div>'
    else:
        recent_html = '<p class="insp-none">近 7 天没有新确认上页的启发；自动识别的条目在候选池，确认前不展示。下面是精华区。</p>'
    arch_html = ""
    if older:
        by_month = {}
        for it in older:
            by_month.setdefault(inspire_new_day(it)[:7] or "日期未知", []).append(it)
        months = []
        for ym in sorted(by_month, reverse=True):
            rows = "".join(_insp_row(it, show_added=True) for it in by_month[ym])
            months.append(
                f'<details class="insp-topic insp-arch-month"><summary>{_eh(ym)} <small>{len(by_month[ym])} 条</small></summary>'
                f'<div class="list-sheet">{rows}</div></details>'
            )
        arch_html = (
            f'<details class="insp-more insp-archive"><summary>往期存档 <small>{len(older)} 条</small>'
            f'<span class="insp-note">人工确认后上页、且收录超过 7 天的条目，按月份分组</span></summary>'
            f'{"".join(months)}</details>'
        )
    else:
        arch_html = (
            '<details class="insp-more insp-archive"><summary>往期存档 <small>0 条</small>'
            '<span class="insp-note">确认上页的条目超过 7 天后会归档到这里；自动候选不在此展示</span></summary></details>'
        )
    today_hint = f" · 今天 +{today_n}" if today_n else ""
    return (
        f'<section class="insp-pane" data-tab-pane="inspire" hidden>'
        f'<p class="insp-criteria">「启发」每天早上随刷新识别候选（只收原作者原帖），确认后再上页。页面上的精华区仍是人工整理；自动结果默认不直接展示。</p>'
        f'<h2 class="sec-label insp-sec insp-layer" id="inspire-recent"><span>最近新增</span><small>近 7 天（{_eh(RECENT_FROM_BJ)} 起）· {len(recent)} 条{today_hint} · 按收录时间倒序</small></h2>'
        f'{recent_html}'
        f'<h2 class="sec-label insp-sec insp-layer" id="inspire-picks"><span>精华区</span><small>长期复用 · 人工整理</small></h2>'
        f'<h3 class="insp-sub"><span>自我审视</span></h3>{pinned_html}'
        f'{_insp_collection("self", skip_auto=True)}'
        f'<h3 class="insp-sub"><span>思考框架</span><small>武器库已有条目，只做链接</small></h3>'
        f'<div class="list-sheet">{"".join(frame_rows)}</div>'
        f'{_insp_collection("frames", skip_auto=True)}'
        f'<h3 class="insp-sub"><span>长文与方法</span><small>{len(methods)} 条 · 全文点开再看</small></h3>'
        f'<div class="list-sheet">{"".join(m_rows)}</div>'
        f'{_insp_collection("methods", skip_auto=True)}'
        f'<h2 class="sec-label insp-sec insp-layer" id="inspire-archive"><span>往期存档</span><small>超过 7 天的定时收录 · {len(older)} 条</small></h2>'
        f'{arch_html}'
        f'<div class="empty" data-insp-empty hidden>没有匹配的启发条目。</div>'
        f"</section>"
    )


def build_weapons() -> str:
    rows = []
    full_cnt = sum(1 for s in SKILLS if s["is_full"])

    for i, sk in enumerate(SKILLS):
        tid = f"tpl-sk-{i}"
        sk_stage = _classify_skill_stage(sk)
        q = f"{sk['title']} {sk['id']} {sk['when']} {sk['body'][:300]}".lower()
        size_lbl = f"{sk['lines']} 行 · {sk['chars']/1000:.1f}k 字" if sk["chars"] >= 1000 else f"{sk['lines']} 行 · 极简规则"
        repo_btn = (
            f'<a class="btn subtle" href="{safe_url(sk["repo_url"])}" target="_blank" rel="noopener noreferrer">源仓库 ↗</a>'
            if sk["repo_url"] else ""
        )
        if sk["references"]:
            ftabs = ['<button type="button" class="file-tab on" data-file-tab="0">SKILL.md</button>']
            fpanes = [f'<pre class="excerpt code" data-file-pane="0">{esc(sk["body"])}</pre>']
            for ri, ref in enumerate(sk["references"], 1):
                rname = ref.get("name") or f"reference-{ri}.md"
                ftabs.append(f'<button type="button" class="file-tab" data-file-tab="{ri}">{esc(rname)}</button>')
                fpanes.append(f'<pre class="excerpt code" data-file-pane="{ri}" hidden>{esc(ref.get("content",""))}</pre>')
            tpl_inner = f'<div class="file-tabs">{"".join(ftabs)}</div>{"".join(fpanes)}'
            act_html = (
                f'<button type="button" class="btn" data-read-id="{tid}" data-read-slug="{esc(sk["id"])}" data-read-stage="{esc(sk_stage)}" data-read-title="{esc(sk["title"])}">使用 / 阅读</button>'
                f'<button type="button" class="btn accent" data-copy-id="{tid}">复制</button>'
            )
            tpl_html = f'<template id="{tid}">{tpl_inner}</template>'
        else:
            act_html = (
                f'<button type="button" class="btn" data-skill-key="{esc(sk["id"])}" data-read-slug="{esc(sk["id"])}" data-read-stage="{esc(sk_stage)}" data-read-title="{esc(sk["title"])}">使用 / 阅读</button>'
                f'<button type="button" class="btn accent" data-skill-key="{esc(sk["id"])}" data-copy-skill>复制</button>'
            )
            tpl_html = ""

        rows.append(
            f'<div class="list-row" id="{esc(sk["id"])}" data-item data-tab="skills" data-tags="{esc(sk["cat"])} {esc(sk_stage)}" data-q="{esc(q)}">'
            f'<div class="lr-main"><div class="lr-top">'
            f'<span class="lr-title">{esc(sk["title"])}</span>'
            f'<span class="badge">{esc(sk_stage)}</span>'
            f'<span class="lr-owner">{size_lbl}</span></div>'
            f'<p class="lr-desc">{esc(sk["when"])}</p></div>'
            f'<div class="lr-act">{repo_btn}{act_html}</div>'
            f'{tpl_html}</div>'
        )

    for i, pr in enumerate(PROMPTS_V):
        tid = f"tpl-pv-{i}"
        scene = "thinking_frame" if pr.get("scene") == "thinking" else (pr.get("scene") or "workflow_sop")
        q = f"{pr.get('title','')} {pr.get('mechanism','')} {pr.get('trigger','')} {pr.get('body','')[:200]}".lower()
        meta_notes = ""
        if pr.get("trigger"):
            meta_notes += f'<p class="kv-note"><b>何时用：</b>{esc(pr["trigger"])}</p>'
        if pr.get("pitfall"):
            meta_notes += f'<p class="kv-note"><b>常见踩坑：</b>{esc(pr["pitfall"])}</p>'
        rows.append(
            f'<div class="list-row" id="{esc(pr.get("id") or f"prompt-v-{i}")}" data-item data-tab="verified" data-tags="{esc(scene)}" data-q="{esc(q)}">'
            f'<div class="lr-main"><div class="lr-top">'
            f'<span class="lr-title">{esc(pr.get("title",""))}</span>'
            f'<span class="badge">{esc(SCENE_LABEL.get(scene, scene))}</span></div>'
            f'<p class="lr-desc">{esc(pr.get("mechanism",""))}</p>'
            + (f'<p class="lr-sub">何时用：{esc(pr.get("trigger",""))}</p>' if pr.get("trigger") else "")
            + f'</div><div class="lr-act">'
            f'<button type="button" class="btn" data-read-id="{tid}" data-read-slug="{esc(pr.get("id") or f"prompt-v-{i}")}" data-read-stage="{esc(SCENE_LABEL.get(scene, scene))}" data-read-title="{esc(pr.get("title",""))}">使用 / 阅读</button>'
            f'<button type="button" class="btn accent" data-copy-id="{tid}">复制</button></div>'
            f'<template id="{tid}">{meta_notes}<pre class="excerpt code">{esc(pr.get("body",""))}</pre></template></div>'
        )

    chips = (
        '<button type="button" class="chip on" data-tag="all">全部环节</button>'
        '<button type="button" class="chip" data-tag="需求澄清与规划" data-for-tab="skills">需求澄清与规划</button>'
        '<button type="button" class="chip" data-tag="编码实现" data-for-tab="skills">编码实现</button>'
        '<button type="button" class="chip" data-tag="代码审查与门禁" data-for-tab="skills">代码审查与门禁</button>'
        '<button type="button" class="chip" data-tag="记忆与上下文" data-for-tab="skills">记忆与上下文</button>'
        '<button type="button" class="chip" data-tag="coding_audit" data-for-tab="verified candidate">编码审计</button>'
        '<button type="button" class="chip" data-tag="agent_system" data-for-tab="verified candidate">系统提示</button>'
        '<button type="button" class="chip" data-tag="workflow_sop" data-for-tab="verified candidate">工作流 SOP</button>'
        '<button type="button" class="chip" data-tag="thinking_frame" data-for-tab="verified candidate">思考框架</button>'
        '<button type="button" class="chip" data-tag="info_distill" data-for-tab="verified candidate">信息提炼</button>'
    )

    body = (
        f'<div class="page-head"><div><h1 class="page-title">武器库</h1>'
        f'<p class="page-desc">共 {len(SKILLS)} 个 Skill，其中 {full_cnt} 个全文置顶；点「使用 / 阅读」可切换 Claude Code / Codex / Cursor 落盘路径并一键复制终端写入命令。</p></div>'
        f'<span class="meta-pill">{len(SKILLS)} Skills · {len(PROMPTS_V)} Verified · {len(CANDIDATES_V3)} 候选 · <a href="../history/index.html" class="arch-link">时间归档 ({len(DAILIES)} 期) →</a></span></div>'
        f'<div data-filter-root data-default-tab="skills" data-cand-src="../assets/prompts_candidate_v3.json">'
        f'<div class="toolbar">'
        f'<div class="seg" data-tabs role="tablist">'
        f'<button type="button" class="on" data-tab="skills">Skills <small>{len(SKILLS)}</small></button>'
        f'<button type="button" data-tab="verified">主力 Verified <small>{len(PROMPTS_V)}</small></button>'
        f'<button type="button" data-tab="candidate">候选库 <small>{len(CANDIDATES_V3)}</small></button>'
        + (f'<button type="button" data-tab="inspire" title="每日更新区：每天早上自动收录">启发 <small>{_inspire_count()}</small>{("<em class=\"tab-delta\">今日 +" + str(INSP_TODAY_N) + "</em>") if INSP_TODAY_N else "<em class=\"tab-delta tab-daily\">每日更新</em>"}</button>' if INSPIRE else "")
        + f"</div>"
        f'<input type="search" class="search-in" data-search placeholder="搜索 Skill、Prompt、仓库、机制…" autocomplete="off">'
        f"</div>"
        f'<div class="chips" data-chips>{chips}</div>'
        f'<div class="list-sheet">{"".join(rows)}</div>'
        f'<div class="empty" data-empty hidden>当前筛选条件下没有匹配的武器，试试点「全部类别」。</div>'
        + build_inspire_pane()
        + f"</div>"
    )
    return page_shell("武器库 · Skills 与 Prompt · XHOT", body, "weapons", pref="../")


def build_radar() -> str:
    repos = ENT.get("repos", [])
    _prev_order = sorted(
        repos,
        key=lambda r: (1 if r.get("has_anatomy") else 0, 1 if (r.get("prompt_ids") or []) else 0),
        reverse=True,
    )
    # 按收录日期（北京时间）倒序：当天新增在最前，最近加入的在前；没有收录日期的早期项目保持原顺序排在最后
    _dated = [(i, r) for i, r in enumerate(repos) if repo_added_day(r)]
    _dated.sort(key=lambda ir: ir[0], reverse=True)  # 同一天内，后加入的在前
    _dated.sort(key=lambda ir: repo_added_day(ir[1]), reverse=True)
    _dated_ids = {id(r) for _, r in _dated}
    repos_sorted = [r for _, r in _dated] + [r for r in _prev_order if id(r) not in _dated_ids]
    tag_counts = {}
    ana_cnt = 0
    rows = []
    tpl_seq = 0
    for r in repos_sorted:
        name = r.get("name", "")
        owner, repo_name = (name.split("/", 1) + [""])[:2]
        tags = list(r.get("tags") or [])
        has_ana = bool(r.get("has_anatomy"))
        if has_ana:
            ana_cnt += 1
            tags.append("anatomy")
        for t in tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1
        gh_url = f"https://github.com/{name}"
        ana_btn = (
            f'<a class="btn accent" href="../{esc(r["anatomy_url"].lstrip("/"))}">源码剖析 →</a>'
            if (has_ana and r.get("anatomy_url")) else ""
        )
        # Cross-link related Prompt/Skill directly inside Reader Modal
        spec_btn = ""
        spec_tpl = ""
        for pid in r.get("prompt_ids") or []:
            if str(pid) in PROMPT_LOOKUP:
                tpl_seq += 1
                tid = f"repo-spec-{tpl_seq}"
                sp = PROMPT_LOOKUP[str(pid)]
                spec_btn = f'<button type="button" class="btn" data-read-id="{tid}" data-read-title="{esc(sp["title"])}">关联规格</button>'
                spec_tpl = f'<template id="{tid}"><pre class="excerpt code">{esc(sp["body"])}</pre></template>'
                break
        tbadges = "".join(
            f'<span class="badge">{esc(REPO_TAG_LABEL.get(t, t))}</span>'
            for t in (r.get("tags") or [])[:2]
        )
        q = f"{name} {r.get('diff_one_liner','')} {' '.join(tags)}".lower()
        rows.append(
            f'<div class="list-row" data-item data-tab="all" data-tags="{" ".join(tags)}" data-q="{esc(q)}">'
            f'<div class="lr-main"><div class="lr-top">'
            f'<span class="lr-title">{esc(repo_name or name)}</span>{today_tag(repo_added_day(r) == TODAY_BJ)}'
            f'<span class="lr-owner">{esc(owner)}</span>{tbadges}</div>'
            f'<p class="lr-desc">{esc(r.get("diff_one_liner") or "暂无一句话摘要")}</p></div>'
            f'<div class="lr-act">{ana_btn}{spec_btn}'
            f'<a class="btn" href="{safe_url(gh_url)}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>'
            f'<button type="button" class="btn subtle" data-copy="{safe_url(gh_url)}">复制</button></div>{spec_tpl}</div>'
        )

    chips = [f'<button type="button" class="chip on" data-tag="all">全部 <small>{len(repos)}</small></button>']
    if ana_cnt:
        chips.append(f'<button type="button" class="chip" data-tag="anatomy">有源码剖析 <small>{ana_cnt}</small></button>')
    for k, label in REPO_TAG_LABEL.items():
        if tag_counts.get(k):
            chips.append(f'<button type="button" class="chip" data-tag="{k}">{label} <small>{tag_counts[k]}</small></button>')

    body = (
        f'<div class="page-head"><div><h1 class="page-title">开源雷达</h1>'
        f'<p class="page-desc">右栏对齐的极简清单，直连站内源码剖析与关联 Agent 规格，无需跳出站外即可深读。</p></div>'
        f'<span class="meta-pill">{len(repos)} 个项目 · {ana_cnt} 篇源码剖析 · <a href="../history/index.html" class="arch-link">时间归档 ({len(DAILIES)} 期) →</a></span></div>'
        f'<div data-filter-root data-default-tab="all" data-page-size="30">'
        f'<div class="toolbar"><input type="search" class="search-in" data-search placeholder="搜索仓库名、用途、标签…" autocomplete="off"></div>'
        f'<div class="chips" data-chips>{"".join(chips)}</div>'
        f'<div class="list-sheet">{"".join(rows)}</div>'
        f'<div class="empty" data-empty hidden>没有匹配的开源项目。</div>'
        f"</div>"
    )
    return page_shell("开源雷达 · GitHub 热门与源码剖析 · XHOT", body, "radar", pref="../")


def people_cards_html(pref: str) -> str:
    def p_sort(u):
        ep = ENT_PEOPLE.get(u, {})
        acc = ACCS[u]
        tier = 2 if (u in CORE_VIP or u in COMPANIES) else (1 if ep.get("tier") == "core" else 0)
        return (-tier, -int(acc.get("followers") or 0))

    cards = []
    for u in sorted(ACCS.keys(), key=p_sort):
        acc = ACCS[u]
        ep = ENT_PEOPLE.get(u, {})
        bullets = ep.get("week_bullets") or (WEEKLY_PEOPLE.get(u, {}).get("bullets") or [])
        doms = acc.get("domains") or ["ai"]
        is_co = u in COMPANIES
        p_cnt = sum(1 for p in FEED_POSTS if p["u"] == u)
        desc_txt = bullets[0] if bullets else f"近 30 天收录 {p_cnt} 条本地动态，点击进入站内完整时间线。"
        q = f"{acc.get('name','')} {acc.get('handle','')} {' '.join(bullets)}".lower()
        cards.append(
            f'<div class="list-row" data-item data-tab="people" data-tags="{" ".join(doms)}{" company" if is_co else ""}" data-q="{esc(q)}">'
            f'<div class="lr-main"><div class="lr-top">{avatar_html(u, acc.get("name", u), pref)}'
            f'<a class="lr-title" href="{pref}p/{esc(u)}.html">{esc(acc.get("name", u))}</a>'
            f'<span class="lr-owner">@{esc(x_username(acc, u))} · {fmt_num(acc.get("followers", 0))} 粉丝' + (f' · <span class="delta-up">+{fmt_num(FOLLOWER_DELTA[u])}</span>' if FOLLOWER_DELTA.get(u, 0) >= 100 else '') + f' · {p_cnt} 帖</span>'
            f'{dom_badges(doms, is_co)}</div>'
            f'<p class="lr-desc">{esc(desc_txt)}</p></div>'
            f'<div class="lr-act"><a class="btn" href="{pref}p/{esc(u)}.html">站内动态 →</a></div></div>'
        )
    return "".join(cards)


def _report_row(r: dict, extra_badge: str = "") -> str:
    day = REPORT_DAYS.get(r["slug"], "")
    return (
        f'<div class="list-row">'
        f'<div class="lr-main"><div class="lr-top">'
        f'<a class="lr-title" href="../{esc(r["href"])}">{esc(r["title"])}</a>'
        f'<span class="badge pick">{esc(r["kind"])}</span>{extra_badge}'
        f'<span class="lr-owner">{esc(r["slug"])}{" · " + esc(day) if day and not re.fullmatch(r"\d{4}-W\d{2}", r["slug"]) else ""}</span></div>'
        + (f'<p class="lr-desc">{esc(r["desc"])}</p>' if r["desc"] else "")
        + f'</div><div class="lr-act">'
        f'<a class="btn accent" href="../{esc(r["href"])}">站内阅读全文 →</a></div></div>'
    )


def _reports_by_date() -> list:
    return sorted(REPORTS, key=lambda r: (REPORT_DAYS.get(r["slug"], ""), r["slug"]), reverse=True)


def build_deep() -> str:
    ordered = _reports_by_date()
    latest = ordered[0] if ordered else None
    past = ordered[1:]
    latest_html = ""
    if latest:
        lday = REPORT_DAYS.get(latest["slug"], "")
        fresh = '<span class="badge today-tag deep-fresh">本周新</span>' if in_recent(lday) else ""
        latest_html = (
            f'<div class="deep-latest"><div class="deep-latest-label"><span>最新一期</span>'
            f'<small>{esc(latest["slug"])}{" · " + esc(lday) if lday else ""}</small></div>'
            f'<div class="list-sheet">{_report_row(latest, fresh)}</div></div>'
        )
    quarters = {}
    for r in past:
        quarters.setdefault(quarter_label(REPORT_DAYS.get(r["slug"], "")), []).append(r)
    q_blocks = []
    for q in sorted(quarters, reverse=True):
        rows = "".join(_report_row(r) for r in quarters[q])
        q_blocks.append(
            f'<details class="deep-quarter"><summary>往期报告存档 · {_eh(q)} <small>{len(quarters[q])} 篇</small></summary>'
            f'<div class="list-sheet">{rows}</div></details>'
        )
    rep_html = latest_html + "".join(q_blocks)

    topic_infos = []
    for t in ENT.get("topics", []):
        handles = []
        for d in t.get("debates") or []:
            u = str(d.get("handle", "")).lower()
            if u and u not in handles:
                handles.append(u)
        recent_posts = [
            p for p in FEED_POSTS
            if p["u"] in handles and in_recent(bj_day(p["ts"])) and not str(p["excerpt"]).startswith("RT @")
        ]
        latest_day = max((bj_day(p["ts"]) for p in FEED_POSTS if p["u"] in handles), default="")
        topic_infos.append({"t": t, "recent": len(recent_posts), "latest": latest_day})
    TOPICS_ACTIVE_N = sum(1 for x in topic_infos if x["recent"])
    topic_infos.sort(key=lambda x: (x["recent"], x["latest"]), reverse=True)
    topic_sheets = []
    ev_seq = 0
    for info in topic_infos:
        t = info["t"]
        deb_rows = []
        for d in t.get("debates") or []:
            ev_seq += 1
            did = f"deb-ev-{ev_seq}"
            h = str(d.get("handle", ""))
            u = h.lower()
            src_url = d.get("source_url", "")
            ep = ENT_PEOPLE.get(u, {})
            bullets = ep.get("week_bullets") or (WEEKLY_PEOPLE.get(u, {}).get("bullets") or [])
            src_pid = ""
            m_src = re.search(r"/status/(\d+)", str(src_url or ""))
            if m_src:
                src_pid = m_src.group(1)
            keys = topic_keywords(str(t.get("topic_title") or ""), str(d.get("stance") or ""))
            cand_posts = [p for p in FEED_POSTS if p["u"] == u and not post_is_rt(p["excerpt"])]
            # 优先：议题原帖 > 命中议题词的原帖 > 最近原帖；转发与无关帖不进依据
            ranked = []
            for p in cand_posts:
                score = 0
                if src_pid and p["id"] == src_pid:
                    score += 100
                if post_matches_topic(p["excerpt"], p.get("gist") or "", keys):
                    score += 10
                if score <= 0 and src_pid:
                    continue  # 有明确原帖时，不拿无关发言充数
                if score <= 0:
                    # 无明确原帖时，只留最近且尽量短列表
                    score = 1
                ranked.append((score, p["ts"], p))
            ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
            local_posts = [p for _, __, p in ranked[:3]]
            # 若过滤后为空，不强行塞转发/无关帖

            ev_parts = []
            if bullets:
                ev_parts.append(
                    f'<div class="local-ev-item"><div class="local-ev-meta"><span>站内本周核心观点</span></div>'
                    f'<ul class="person-bullets">{"".join(f"<li>{esc(b)}</li>" for b in bullets)}</ul></div>'
                )
            for lp in local_posts:
                lang_lbl = "EN 原文" if lp["is_en"] else "中文原文"
                lang_attr = ' lang="en"' if lp["is_en"] else ' lang="zh-CN"'
                bm_lbl = f"收藏 {fmt_num(lp['bm'])} · " if lp["bm"] > 0 else ""
                ev_parts.append(
                    f'<div class="local-ev-item"><div class="local-ev-meta"><span>{esc(lp["ts"][:10])} · {lang_lbl}</span><span>{bm_lbl}赞 {fmt_num(lp["like"])}</span></div>'
                    + (f'<p class="local-ev-gist">{esc(lp["gist"])}</p>' if lp["gist"] else "")
                    + f'<p class="orig-txt"{lang_attr}>{esc(post_full_text(str(lp["id"]), lp["excerpt"]))}</p></div>'
                )
            if not ev_parts:
                ev_parts.append('<div class="local-ev-item">站内近期未抓到与该议题相关的独立原帖（已排除转发与无关帖），可直接查看其站内档案或前往 X 原帖。</div>')

            ev_parts.append(
                f'<div class="actions ev-foot">'
                f'<a class="btn sm" href="../p/{esc(u)}.html">查看 @{esc(h)} 全部站内动态 →</a>'
                + (f'<a class="btn subtle sm" href="{safe_url(src_url)}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a>' if src_url else "")
                + "</div>"
            )

            deb_rows.append(
                f'<div class="debate-row"><div class="debate-top">'
                f'<div class="debate-who"><a class="handle" href="../p/{esc(u)}.html">@{esc(h)}</a>'
                f'<span class="debate-stance">{esc(d.get("stance",""))}</span></div>'
                f'<div class="debate-act">'
                f'<button type="button" class="btn" data-toggle="{did}" data-open="收起依据" data-close="站内看依据" aria-expanded="false">站内看依据</button>'
                f'</div></div>'
                f'<div class="drawer" id="{did}"><div class="drawer-in"><div class="drawer-body"><div class="local-ev">{"".join(ev_parts)}</div></div></div></div>'
                f"</div>"
            )

        topic_sheets.append(
            f'<article class="sheet{" topic-active" if info["recent"] else ""}">'
            f'<div class="topic-head"><h2 class="topic-title">{esc(t.get("topic_title",""))}'
            + (f'<span class="badge topic-recent" title="该议题涉及的人物在近 7 天（北京时间）发布的原帖数">近 7 天有 {info["recent"]} 条新发言</span>' if info["recent"] else '<span class="badge topic-quiet">近 7 天无新发言</span>')
            + (f'<span class="topic-latest">最新发言 {esc(info["latest"])}</span>' if info["latest"] else "")
            + f'</h2>'
            f'<p class="topic-judge">{esc(t.get("judgment",""))}</p>'
            f'<p class="topic-cons"><strong>主流共识：</strong>{esc(t.get("consensus",""))}</p></div>'
            f'{"".join(deb_rows)}</article>'
        )

    dr_banner = (
        '<aside class="dr-banner" aria-label="深度阅读入口">'
        '<div class="dr-banner-main"><strong>深度阅读</strong>'
        '<span>卡兹克等作者的长文目录、中文整理与可复制提示词</span></div>'
        '<a class="btn accent" href="../people/read/index.html">进入深度阅读 →</a>'
        '</aside>'
    )
    body = (
        f'<div class="page-head"><div><h1 class="page-title">深解</h1>'
        f'<p class="page-desc">深度周报、一线实战与核心议题交锋——全部支持站内直接阅读依据与原文，非必要不跳出站外。</p></div>'
        f'<span class="meta-pill">{len(REPORTS)} 篇报告 · {len(ENT.get("topics",[]))} 个议题 · <a href="../history/index.html" class="arch-link">时间归档 ({len(DAILIES)} 期) →</a> · <a href="../people/read/index.html" class="arch-link">深度阅读 →</a></span></div>'
        f"{dr_banner}"
        f'<div data-filter-root data-default-tab="reports">'
        f'<div class="toolbar"><div class="seg" data-tabs role="tablist">'
        f'<button type="button" class="on" data-tab="reports">深度报告 <small>{len(REPORTS)}</small>{("<em class=\"tab-delta\">最新 " + esc(latest["slug"]) + "</em>") if latest else ""}{("<em class=\"tab-delta\">本周新</em>") if latest and in_recent(REPORT_DAYS.get(latest["slug"], "")) else ""}</button>'
        f'<button type="button" data-tab="topics">议题交锋 <small>{len(ENT.get("topics",[]))}</small>{("<em class=\"tab-delta\">近 7 天 " + str(TOPICS_ACTIVE_N) + " 个有新发言</em>") if TOPICS_ACTIVE_N else ""}</button>'
        f'<button type="button" data-tab="people">人物与公司 <small>{len(ACCS)}</small></button>'
        f"</div></div>"
        f'<section data-tab-pane="reports">{rep_html}</section>'
        f'<section data-tab-pane="topics" hidden><div class="topic-stack">{"".join(topic_sheets)}</div></section>'
        f'<section data-tab-pane="people" hidden>'
        f'<div class="toolbar"><input type="search" class="search-in" data-search placeholder="搜索大佬、公司、@handle 或本周观点…" autocomplete="off"></div>'
        f'<div class="list-sheet">{people_cards_html("../")}</div>'
        f'<div class="empty" data-empty hidden>没有找到匹配的人物。</div></section>'
        f"</div>"
    )
    return page_shell("深解 · 报告、议题与人物 · XHOT", body, "deep", pref="../")


def build_people_index() -> str:
    body = (
        f'<div class="page-head"><div><h1 class="page-title">人物与公司雷达</h1>'
        f'<p class="page-desc">追踪的 AI、创业搞钱与个人成长领域核心人物及顶级公司，点击进入站内完整时间线。</p></div>'
        f'<span class="meta-pill">共 {len(ACCS)} 位信源</span></div>'
        f'<div data-filter-root data-default-tab="people" data-page-size="30">'
        f'<div class="toolbar"><input type="search" class="search-in" data-search placeholder="搜索大佬、公司或 @handle…" autocomplete="off"></div>'
        f'<div class="chips" data-chips>'
        f'<button type="button" class="chip on" data-tag="all">全部</button>'
        f'<button type="button" class="chip" data-tag="company">顶级公司</button>'
        f'<button type="button" class="chip" data-tag="ai">AI</button>'
        f'<button type="button" class="chip" data-tag="money">搞钱</button>'
        f'<button type="button" class="chip" data-tag="growth">成长</button></div>'
        f'<div class="list-sheet">{people_cards_html("../")}</div>'
        f'<div class="empty" data-empty hidden>没有匹配的人物。</div></div>'
    )
    body = '<div class="prose-back"><a class="btn" href="../deep/index.html">← 返回深解</a></div>' + deepread.section_html("../") + body
    return page_shell("人物与公司雷达 · XHOT", body, "deep", pref="../")


def build_person_page(u: str) -> str:
    acc = ACCS[u]
    ep = ENT_PEOPLE.get(u, {})
    bullets = ep.get("week_bullets") or (WEEKLY_PEOPLE.get(u, {}).get("bullets") or [])
    doms = acc.get("domains") or ["ai"]
    is_co = u in COMPANIES
    posts = [p for p in FEED_POSTS if p["u"] == u]
    posts.sort(key=lambda x: x["ts"], reverse=True)
    low_note = ""
    if len(posts) <= 2:
        low_note = (
            f'<p class="person-low">近 30 天站内收录很少（{len(posts)} 条）。可能发帖少、改名未对齐，或暂未抓到原创发言。</p>'
        )

    b_html = ""
    if bullets:
        b_html = (
            f'<section class="sheet-box"><h2 class="sec-label"><span>本周核心要点</span></h2>'
            f'<ul class="brief-list">{"".join(f"<li>{esc(b)}</li>" for b in bullets)}</ul></section>'
        )

    sys.path.insert(0, str(ROOT / "src"))
    from account_ids import DEFAULT_CURRENT, STABLE_IDS

    x_handle = acc.get("current_handle") or (
        DEFAULT_CURRENT[u] if u in STABLE_IDS and acc.get("user_id") == STABLE_IDS[u] else None
    ) or acc.get("handle", u)
    p_rows = []
    for idx, p in enumerate(posts[:40]):
        url = f"https://x.com/{x_handle}/status/{p['id']}"
        headline = p["gist"] if p["gist"] else ""
        if not headline and not p["is_en"]:
            headline = zh_gist_from_text(post_full_text(str(p["id"]), p["excerpt"]))
        elif not headline and p.get("zh_trans"):
            headline = zh_gist_from_text(p["zh_trans"])
        orig_block = render_orig_box(f"p-orig-{idx}", p["excerpt"], p["is_en"], p["zh_trans"], full_id=str(p["id"]), full_url=url)
        bm_badge = '<span class="badge bm">高收藏率</span>' if (p["bm"] >= 100 and p["bmr"] >= 0.8) else ""
        p_rows.append(
            f'<article class="feed-row">'
            f'<div class="card-head"><div class="who"><span class="who-sub">{(lambda d: f"{d:%Y-%m-%d} · {d:%H:%M} 北京时间" if d else esc(p["ts"][:10]))(bj_dt(p["ts"])) }</span></div>'
            f'<div class="card-meta">{bm_badge}</div></div>'
            + (f'<p class="card-takeaway">{esc(headline)}</p>' if headline else "")
            + orig_block
            + f'<div class="card-foot"><div class="metrics">{metric_bar_html(p["like"], p["bm"], p["bmr"], p["rt"], p["view"])}</div>'
            f'<div class="actions">'
            f'<button type="button" class="btn" data-copy="{esc(post_full_text(str(p["id"]), p["excerpt"]))}">复制原文</button>'
            f'<a class="btn subtle" href="{safe_url(url)}" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a>'
            f"</div></div></article>"
        )
    if not p_rows:
        p_rows.append('<div class="empty">近 30 天暂无抓取到的原创发言，可前往 X 主页查看历史动态。</div>')

    body = (
        f'<div class="page-head">'
        f'<div class="page-head-main">{avatar_html(u, acc.get("name", u), "../", "lg")}'
        f'<div><h1 class="page-title">{esc(acc.get("name", u))}</h1>'
        f'<p class="page-desc">@{esc(x_handle)} · {fmt_num(acc.get("followers", 0))} 粉丝' + (f' (<span class="delta-up">+{fmt_num(FOLLOWER_DELTA[u])} 近期净增</span>)' if FOLLOWER_DELTA.get(u, 0) >= 100 else '') + f' · 近 30 天收录 {len(posts)} 条</p></div></div>'
        f'<div class="actions">{dom_badges(doms, is_co)}'
        f'<a class="btn" href="https://x.com/{esc(x_handle)}" target="_blank" rel="noopener noreferrer">X 主页 ↗</a></div></div>'
        f"{low_note}{b_html}"
        f'<h2 class="sec-label"><span>近 30 天站内观点流（共 {len(posts)} 条）</span><a class="btn" href="../people/index.html">← 返回人物与公司</a></h2>'
        f'<div class="sheet">{"".join(p_rows)}</div>'
    )
    return page_shell(f"{acc.get('name', u)} (@{x_handle}) · XHOT", body, "deep", pref="../")


def split_report_paragraphs(inner: str) -> str:
    """Split raw double-newline text inside <p> tags into proper separate <p> elements (skipping <pre>)."""
    parts = re.split(r"(<pre\b[^>]*>.*?</pre>)", inner, flags=re.S)
    for i in range(0, len(parts), 2):
        def _split_p(m):
            attrs, content = m.group(1), m.group(2)
            if "\n\n" not in content:
                return m.group(0)
            chunks = [c.strip() for c in re.split(r"\n\s*\n", content) if c.strip()]
            return "".join(f"<p{attrs}>{c}</p>" for c in chunks)
        parts[i] = re.sub(r"<p([^>]*)>(.*?)</p>", _split_p, parts[i], flags=re.S)
    return "".join(parts)


def rewrap_article_html(path: Path, active: str, pref: str, back_href: str, back_label: str, prev_item=None, next_item=None):
    raw = path.read_text(encoding="utf-8", errors="ignore")
    m_t = re.search(r"<title>(.*?)</title>", raw, re.S)
    title = re.sub(r"<[^>]+>", "", m_t.group(1)).strip() if m_t else path.stem

    m_prose = re.search(r'<article class="prose" data-v2-prose>(.*?)</article>', raw, re.S)
    if m_prose:
        inner = m_prose.group(1)
    else:
        m_main = re.search(r"<main[^>]*>(.*?)</main>", raw, re.S)
        inner = m_main.group(1) if m_main else raw
        inner = re.sub(r'<footer class="ft".*?</footer>', "", inner, flags=re.S)
        inner = re.sub(r'<i id="rdy"[^>]*></i>', "", inner)
    inner = re.sub(r'<nav class="crumb"[^>]*>.*?</nav>', "", inner, flags=re.S)
    inner = re.sub(r'<p class="foot"[^>]*>.*?</p>', "", inner, flags=re.S)
    inner = inner.replace('href="../prompts/"', 'href="../prompts/index.html"')
    inner = split_report_paragraphs(inner)
    sec_links = []
    sec_i = 0

    def _add_h2_id(m):
        nonlocal sec_i
        attrs, htxt = m.group(1), m.group(2)
        plain = re.sub(r"<[^>]+>", "", htxt).strip()
        if not plain or len(sec_links) >= 10:
            return m.group(0)
        sec_i += 1
        sid = f"sec-{sec_i}"
        short = plain if len(plain) <= 18 else plain[:17] + "…"
        mid = re.search(r'id="([^"]+)"', attrs)
        if mid:
            sec_links.append(f'<a href="#{esc(mid.group(1))}">{esc(short)}</a>')
            return m.group(0)
        sec_links.append(f'<a href="#{sid}">{esc(short)}</a>')
        return f'<h2{attrs} id="{sid}">{htxt}</h2>'

    inner = re.sub(r"<h2([^>]*)>(.*?)</h2>", _add_h2_id, inner, flags=re.S)
    toc_html = f'<nav class="toc-strip" aria-label="章节直达">{"".join(sec_links)}</nav>' if len(sec_links) >= 3 else ""
    anat_bar = ""
    if active == "radar":
        m_steal = re.search(r"<h3>可偷师模式</h3>\s*<p>(.*?)</p>", inner, re.S)
        steal_txt = re.sub(r"<[^>]+>", "", m_steal.group(1)).strip() if m_steal else ""
        if steal_txt:
            prompt_snippet = f"请参考「{title.split('·')[0].strip()}」的工程模式改造当前模块：\n{steal_txt}\n约束：先给出最小只读验证命令，再修改文件。"
            anat_bar = f'<div class="anat-act"><button type="button" class="btn accent" data-copy="{esc(prompt_snippet)}">复制偷师规则为 Prompt</button><a class="btn" href="../prompts/index.html">去武器库挂载 Skill →</a></div>'

    chain_parts = []
    if prev_item:
        chain_parts.append(f'<a class="btn" href="{esc(prev_item[0])}">← 上一篇：{esc(prev_item[1][:22])}</a>')
    chain_parts.append(f'<a class="btn subtle" href="{esc(back_href)}">{esc(back_label)}</a>')
    if next_item:
        chain_parts.append(f'<a class="btn accent" href="{esc(next_item[0])}">下一篇：{esc(next_item[1][:22])} →</a>')
    chain_html = f'<nav class="chain-nav" aria-label="上下篇导航">{"".join(chain_parts)}</nav>' if (prev_item or next_item) else ""
    auto_attr = ' data-auto-weekly="1"' if 'data-auto-weekly="1"' in raw else ""
    body = (
        f'<div class="prose-wrap"><div class="prose-back"><a class="btn" href="{esc(back_href)}">← {esc(back_label)}</a></div>'
        f'{toc_html}{anat_bar}'
        f'<article class="prose" data-v2-prose{auto_attr}>{inner.strip()}</article>{chain_html}</div>'
    )
    path.write_text(page_shell(title, body, active, pref=pref), encoding="utf-8")


def build_anatomy_index() -> str:
    repos = [r for r in ENT.get("repos", []) if r.get("has_anatomy") and r.get("anatomy_url")]
    rows = []
    for r in repos:
        name = r.get("name", "")
        owner, repo_name = (name.split("/", 1) + [""])[:2]
        slug = r["anatomy_url"].rstrip("/").split("/")[-1]
        gh_url = f"https://github.com/{name}"
        tbadges = "".join(
            f'<span class="badge">{esc(REPO_TAG_LABEL.get(t, t))}</span>'
            for t in (r.get("tags") or [])[:2]
        )
        rows.append(
            f'<div class="list-row">'
            f'<div class="lr-main"><div class="lr-top">'
            f'<a class="lr-title" href="{esc(slug)}">{esc(repo_name or name)}</a>'
            f'<span class="lr-owner">{esc(owner)}</span>{tbadges}</div>'
            f'<p class="lr-desc">{esc(r.get("diff_one_liner") or "")}</p></div>'
            f'<div class="lr-act">'
            f'<a class="btn accent" href="{esc(slug)}">阅读剖析 →</a>'
            f'<a class="btn" href="{safe_url(gh_url)}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></div></div>'
        )
    body = (
        f'<div class="page-head"><div><h1 class="page-title">源码剖析目录</h1>'
        f'<p class="page-desc">用白话拆解热门 Agent 开源库的核心机制、关键取舍与失效边界，直达源码证据。</p></div>'
        f'<span class="meta-pill">共 {len(rows)} 篇剖析</span></div>'
        f'<div class="list-sheet">{"".join(rows)}</div>'
    )
    body = '<div class="prose-back"><a class="btn" href="../radar/index.html">← 返回开源雷达</a></div>' + body
    return page_shell("源码剖析目录 · 开源雷达 · XHOT", body, "radar", pref="../")


def build_about() -> str:
    body = (
        f'<div class="page-head"><div><h1 class="page-title">关于 XHOT</h1>'
        f'<p class="page-desc">纯静态开源情报与工具站：汇聚 X 核心大佬与顶级公司观点、Agent Skills、Prompt 规范与开源雷达项目。</p></div></div>'
        f'<div class="sheet">'
        f'<section class="feed-row"><h2 class="topic-title">信噪比与语言原则</h2>'
        f'<p class="kv-note">以收藏数与收藏率（bookmarks / impressions）过滤廉价点赞噪音；英文原帖始终保留英文原文，仅在存在真实译文时提供切换。深解、议题交锋、关联规格与人物动态均优先在站内完整阅读。</p></section>'
        f'<section class="feed-row"><h2 class="topic-title">版权与免责声明</h2>'
        f'<p class="kv-note">普通动态展示短摘录与要点；每日双维精选（通用高热 Top 3～5、Agent/AI 高热 Top 5～10，单作者每日限 2 条）在本地收录全文与段落双语精读（付费外链仅保留 X 原文），原文版权归原作者所有。如需撤下内容，请提交 GitHub Issue。</p></section>'
        f"</div>"
    )
    body = '<div class="prose-back"><a class="btn" href="index.html">← 返回首页</a></div>' + body
    return page_shell("关于 · XHOT", body, "home", pref="")


def build_404() -> str:
    body = (
        '<div class="empty">'
        '<h1 class="page-title">404 · 页面不存在</h1>'
        '<p class="page-desc">这个链接可能已归档或移动。</p>'
        '<a class="btn accent" href="index.html">返回首页</a></div>'
    )
    return page_shell("404 · XHOT", body, "home", pref="")


def build_search_index():
    idx = []
    for u, acc in ACCS.items():
        idx.append({
            "t": f"{acc.get('name', u)} (@{x_username(acc, u)})",
            "k": "公司" if u in COMPANIES else "人物",
            "u": f"p/{u}.html",
            "q": f"{acc.get('name','')} {acc.get('handle','')} {u}".lower(),
        })
    for sk in SKILLS:
        idx.append({
            "t": f"{sk['title']} ({sk['lines']}行)",
            "k": "Skill",
            "u": "prompts/index.html",
            "q": f"{sk['title']} {sk['id']} {sk['when']}".lower(),
        })
    for pr in PROMPTS_V:
        idx.append({
            "t": pr.get("title", ""),
            "k": "Prompt",
            "u": "prompts/index.html",
            "q": f"{pr.get('title','')} {pr.get('mechanism','')}".lower(),
        })
    for pr in CANDIDATES_V3:
        t = pr.get("display_title") or pr.get("title") or ""
        idx.append({
            "t": t,
            "k": "候选规格",
            "u": "prompts/index.html#candidate",
            "q": f"{t} {pr.get('mechanism','')} {pr.get('source_label','')}".lower(),
        })
    for rep in REPORTS:
        idx.append({
            "t": rep["title"],
            "k": rep["kind"],
            "u": rep["href"],
            "q": f"{rep['title']} {rep['desc']} {rep['slug']}".lower(),
        })
    for tp in ENT.get("topics", []):
        tt = tp.get("topic_title", "")
        idx.append({
            "t": tt,
            "k": "议题交锋",
            "u": "deep/index.html#topics",
            "q": f"{tt} {tp.get('judgment','')} {tp.get('consensus','')}".lower(),
        })
    for r in ENT.get("repos", []):
        name = r.get("name", "")
        idx.append({
            "t": f"{name} — {r.get('diff_one_liner','')[:40]}",
            "k": "开源",
            "u": r["anatomy_url"].lstrip("/") if r.get("has_anatomy") and r.get("anatomy_url") else f"https://github.com/{name}",
            "q": f"{name} {r.get('diff_one_liner','')} {' '.join(r.get('tags') or [])}".lower(),
        })
    for d in sorted(DAILIES, key=lambda x: str(x.get("date") or ""), reverse=True):
        dt = str(d.get("date") or "").strip()
        if dt:
            idx.append({
                "t": f"收录历史 · {dt} ({len(d.get('highlights') or [])} 条)",
                "k": "历史",
                "u": f"history/index.html#{dt}",
                "q": f"{dt} 历史 归档 {str(d.get('summary_zh') or '')[:120]}".lower(),
            })
    # 深度阅读
    idx.append({
        "t": "深度阅读 · 作者长文目录与中文整理",
        "k": "深度阅读",
        "u": "people/read/index.html",
        "q": "深度阅读 deepread 长文 卡兹克 khazix dan koe 整理 提示词",
    })
    try:
        dr_people = deepread.load_people()
    except Exception:
        dr_people = []
    for person in dr_people or []:
        slug = person.get("slug") or ""
        name = person.get("name") or slug
        idx.append({
            "t": f"深度阅读 · {name}",
            "k": "深度阅读",
            "u": f"people/read/{slug}/index.html",
            "q": f"深度阅读 {name} {slug} {person.get('handle','')} {person.get('one_liner','')}".lower(),
        })
        for art in (person.get("articles") or [])[:80]:
            title = art.get("title_zh") or art.get("title") or ""
            if not title:
                continue
            idx.append({
                "t": f"{title}",
                "k": "深度阅读",
                "u": f"people/read/{slug}/{art.get('id')}.html",
                "q": f"深度阅读 {name} {title} {art.get('title','')}".lower(),
            })
    # 启发（仅已上页的人工整理 / 非待补充自动条目）
    idx.append({
        "t": "武器库 · 启发",
        "k": "启发",
        "u": "prompts/index.html#inspire-picks",
        "q": "启发 inspire 提示词 方法 思考框架 武器库",
    })
    if INSPIRE:
        pin = INSPIRE.get("pinned") or {}
        if pin.get("title"):
            idx.append({
                "t": f"启发置顶 · {pin.get('title')}",
                "k": "启发",
                "u": "prompts/index.html#inspire-picks",
                "q": f"启发 {pin.get('title')} {pin.get('prompt','')[:80]}".lower(),
            })
        for m in INSPIRE.get("methods") or []:
            if m.get("origin") == "auto" and "说明待人工补充" in str(m.get("insight") or ""):
                continue
            title = m.get("title") or ""
            if title:
                iid = m.get("id") or ""
                idx.append({
                    "t": f"启发 · {title}",
                    "k": "启发",
                    "u": f"prompts/index.html#{iid}" if iid else "prompts/index.html#inspire-picks",
                    "q": f"启发 {title} {m.get('insight','')} {m.get('source_label','')}".lower(),
                })
        for fr in INSPIRE.get("frames") or []:
            title = fr.get("title") or fr.get("name") or ""
            if title:
                idx.append({
                    "t": f"启发框架 · {title}",
                    "k": "启发",
                    "u": "prompts/index.html#inspire-picks",
                    "q": f"启发 框架 {title} {fr.get('mechanism','')}".lower(),
                })
        for c in INSPIRE.get("collections") or []:
            for it in c.get("items") or []:
                if it.get("origin") == "auto" and "说明待人工补充" in str(it.get("insight") or ""):
                    continue
                title = it.get("title") or ""
                if not title:
                    continue
                iid = it.get("id") or ""
                idx.append({
                    "t": f"启发 · {title}",
                    "k": "启发",
                    "u": f"prompts/index.html#{iid}" if iid else "prompts/index.html#inspire-picks",
                    "q": f"启发 {title} {it.get('insight','')} {c.get('topic','')}".lower(),
                })
    return idx



def build_history_assets_and_page() -> tuple[str, int, int]:
    """统一时间归档：按月分片，每一天聚合 每日必看 / 新增开源项目 / 新增启发 / 当周深解报告。"""
    months: dict[str, list[dict]] = {}
    total_hl = 0
    days_map: dict[str, dict] = {}

    def day_rec(dt: str) -> dict:
        return days_map.setdefault(dt, {"date": dt, "summary": "", "highlights": [], "repos": [], "inspire": [], "reports": []})

    for d in DAILIES:
        dt = str(d.get("date") or "").strip()
        if not dt or len(dt) < 7:
            continue
        rec = day_rec(dt)
        hls = []
        for h in (d.get("highlights") or []):
            hls.append({
                "name": str(h.get("name") or h.get("handle") or ""),
                "handle": str(h.get("handle") or ""),
                "likes": str(h.get("likes") or ""),
                "text_zh": str(h.get("text_zh") or ""),
                "excerpt": str(h.get("excerpt") or "")[:240],
                "url": str(h.get("url") or ""),
            })
        total_hl += len(hls)
        rec["summary"] = str(d.get("summary_zh") or "").strip()
        rec["highlights"] = hls

    # 当天新增开源项目（data/added_dates.json 的收录日期）
    for r in ENT.get("repos", []) or []:
        day = repo_added_day(r)
        if not day:
            continue
        name = str(r.get("name") or "")
        href = str(r.get("anatomy_url") or "").lstrip("/") if r.get("has_anatomy") and r.get("anatomy_url") else "radar/index.html"
        day_rec(day)["repos"].append({
            "name": name,
            "desc": str(r.get("diff_one_liner") or "")[:120],
            "href": href,
            "ana": bool(r.get("has_anatomy") and r.get("anatomy_url")),
        })

    # 当天新增启发（按收录日期；含置顶、同类变体、长文与方法、扩充收录）
    def add_insp(it: dict, title: str, insight: str, iid: str) -> None:
        day = inspire_added_day(it) or str(it.get("created_bj") or "")[:10]
        if not day:
            return
        day_rec(day)["inspire"].append({"id": iid if iid.startswith("insp-") else "", "title": title[:90], "insight": insight[:120]})

    if INSPIRE:
        pin = INSPIRE.get("pinned") or {}
        if pin:
            add_insp(pin, str(pin.get("title") or ""), "置顶 · 自我审视", str(pin.get("id") or ""))
        for v in INSPIRE.get("variants") or []:
            add_insp(v, f'{v.get("author_name") or v.get("handle")}：置顶提示词的同类变体', str(v.get("changed") or ""), "")
        for m in INSPIRE.get("methods") or []:
            add_insp(m, str(m.get("title") or ""), str(m.get("insight") or ""), str(m.get("id") or ""))
        for c in INSPIRE.get("collections") or []:
            for it in c.get("items") or []:
                add_insp(it, str(it.get("title") or ""), str(it.get("insight") or ""), str(it.get("id") or ""))
                for v in it.get("variants") or []:
                    add_insp(v, f'{v.get("author_name") or v.get("handle")}：同类变体', str(v.get("changed") or ""), "")

    # 当周深解报告：放在报告日期当天（周报为该 ISO 周周一）
    for r in REPORTS:
        day = REPORT_DAYS.get(r["slug"], "")
        if day:
            day_rec(day)["reports"].append({
                "slug": r["slug"], "title": r["title"], "kind": r["kind"], "href": r["href"],
            })

    for dt in sorted(days_map, reverse=True):
        rec = days_map[dt]
        if not (rec["highlights"] or rec["summary"] or rec["repos"] or rec["inspire"] or rec["reports"]):
            continue
        months.setdefault(dt[:7], []).append(rec)

    manifest = []
    for ym in sorted(months.keys(), reverse=True):
        days = months[ym]
        write_file(
            f"assets/history/{ym}.json",
            json.dumps({"month": ym, "days": days}, ensure_ascii=False, separators=(",", ":")),
        )
        manifest.append({
            "month": ym, "days": len(days), "highlights": sum(len(x["highlights"]) for x in days),
            "repos": sum(len(x.get("repos") or []) for x in days),
            "inspire": sum(len(x.get("inspire") or []) for x in days),
            "reports": sum(len(x.get("reports") or []) for x in days),
        })
    write_file("assets/history/index.json", json.dumps({"months": manifest}, ensure_ascii=False, separators=(",", ":")))

    default_ym = manifest[0]["month"] if manifest else ""
    m_btns = "".join(
        f'<button type="button" class="{"on" if i == 0 else ""}" data-month="{esc(m["month"])}">{esc(m["month"])} <small>{m["days"]}天</small></button>'
        for i, m in enumerate(manifest)
    )
    body = (
        '<div class="prose-back"><a class="btn" href="../deep/index.html">← 返回深解</a>'
        ' <a class="btn subtle" href="../index.html">首页</a></div>'
        '<div class="page-head"><div><h1 class="page-title">时间归档</h1>'
        f'<p class="page-desc">按天回溯：每一天把当天的每日必看、新增开源项目、新增启发和当周深解报告放在一起。按月分片按需加载，共 {len(days_map)} 天、{len(DAILIES)} 期每日情报、{total_hl} 条精选观点、{sum(len(x["repos"]) for x in days_map.values())} 个新增开源项目、{sum(len(x["inspire"]) for x in days_map.values())} 条新增启发、{sum(len(x["reports"]) for x in days_map.values())} 篇深解报告。</p></div>'
        f'<span class="meta-pill">{len(days_map)} 天 · {len(manifest)} 个月</span></div>'
        f'<div data-history-root data-default-month="{esc(default_ym)}">'
        '<div class="toolbar">'
        f'<div class="seg" data-hist-months role="group" aria-label="归档月份">{m_btns}</div>'
        '<input class="search-in" type="search" data-hist-search placeholder="在当前月份中筛选日期、作者或关键词…">'
        '</div>'
        '<div class="sheet" data-hist-list><div class="empty">加载归档中…</div></div>'
        '<div class="empty" data-hist-empty hidden>当前月份没有匹配的归档记录。</div>'
        '</div>'
    )
    return page_shell("时间归档 · 按天回溯各板块新增 · XHOT", body, "deep", pref="../"), len(manifest), total_hl


def verify_build(pub_files: list[str]) -> None:
    """Built-in post-build stability & consistency gate."""
    assert CSS_MIN.count("{") == CSS_MIN.count("}"), "CSS brace mismatch!"
    assert (ROOT / "assets/xhot.min.css").exists(), "Missing assets/xhot.min.css!"
    pub_set = set(pub_files)
    broken = []
    attr_re = re.compile(r'(?:href|src)="([^"#?]+)')
    for rel in pub_files:
        txt = (ROOT / rel).read_text(encoding="utf-8")
        assert f"assets/xhot.min.css?v={CSS_HASH}" in txt, f"CSS hash mismatch in {rel}"
        assert f"assets/xhot.js?v={JS_HASH}" in txt, f"JS hash mismatch in {rel}"
        tpls = set(re.findall(r'<template[^>]+id="([^"]+)"', txt))
        for tid in re.findall(r'data-(?:read|copy)-id="([^"]+)"', txt):
            assert tid in tpls, f"Dangling template {tid} in {rel}"
        base = os.path.dirname(rel)
        for raw in attr_re.findall(txt):
            if raw.startswith(("http://", "https://", "mailto:", "data:", "javascript:", "/")):
                continue
            cand = os.path.normpath(os.path.join(base, raw))
            if cand.endswith("/") or raw.endswith("/"):
                cand = os.path.normpath(os.path.join(cand, "index.html"))
            if not (ROOT / cand).exists() and cand not in pub_set:
                broken.append((rel, raw, cand))
    assert not broken, f"Broken local links detected: {broken[:5]}"


def write_file(rel: str, content: str):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main():
    write_file("assets/xhot.min.css", CSS_MIN)
    write_file("assets/prompts_candidate_v3.json", json.dumps(CANDIDATES_V3, ensure_ascii=False, separators=(",", ":")))
    pub_files = [
        "index.html", "prompts/index.html", "radar/index.html", "deep/index.html",
        "people/index.html", "anatomy/index.html", "history/index.html", "about.html", "404.html",
    ]
    write_file("index.html", build_home())
    write_file("prompts/index.html", build_weapons())
    write_file("radar/index.html", build_radar())
    write_file("deep/index.html", build_deep())
    write_file("people/index.html", build_people_index())

    def _dr_write(rel: str, html_text: str) -> None:
        (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
        write_file(rel, html_text)
    pub_files.extend(deepread.build_all(page_shell, _dr_write))
    write_file("anatomy/index.html", build_anatomy_index())
    hist_html, hist_months, hist_hl = build_history_assets_and_page()
    write_file("history/index.html", hist_html)
    write_file("about.html", build_about())
    write_file("404.html", build_404())

    for u in ACCS:
        rel = f"p/{u}.html"
        write_file(rel, build_person_page(u))
        pub_files.append(rel)

    for idx_r, r in enumerate(REPORTS):
        prev_r = (f"../{REPORTS[idx_r - 1]['slug']}/index.html", REPORTS[idx_r - 1]["title"]) if idx_r > 0 else None
        next_r = (f"../{REPORTS[idx_r + 1]['slug']}/index.html", REPORTS[idx_r + 1]["title"]) if idx_r + 1 < len(REPORTS) else None
        rewrap_article_html(r["path"], active="deep", pref="../../../", back_href="../../index.html", back_label="返回深解", prev_item=prev_r, next_item=next_r)
        pub_files.append(os.path.relpath(r["path"], ROOT))
    ana_files = [Path(af) for af in sorted(glob.glob(str(ROOT / "anatomy/*.html"))) if Path(af).name != "index.html"]
    ana_cnt = len(ana_files)
    for idx_a, p in enumerate(ana_files):
        prev_a = (ana_files[idx_a - 1].name, ana_files[idx_a - 1].stem) if idx_a > 0 else None
        next_a = (ana_files[idx_a + 1].name, ana_files[idx_a + 1].stem) if idx_a + 1 < ana_cnt else None
        rewrap_article_html(p, active="radar", pref="../", back_href="../radar/index.html", back_label="返回开源雷达", prev_item=prev_a, next_item=next_a)
        pub_files.append(os.path.relpath(p, ROOT))

    sidx = build_search_index()
    write_file("assets/search_v2.json", json.dumps(sidx, ensure_ascii=False, separators=(",", ":")))
    verify_build(pub_files)

    sz = {k: round((ROOT / k).stat().st_size / 1024, 1) for k in ("index.html", "prompts/index.html", "radar/index.html", "deep/index.html", "history/index.html")}
    print(
        f"Built XHOT v5.2 successfully! CSS ext={len(CSS_MIN)}B (v={CSS_HASH}) | JS v={JS_HASH} | "
        f"pages={len(pub_files)} | reports={len(REPORTS)} | anatomy={ana_cnt} | history={len(DAILIES)}d/{hist_months}m/{hist_hl}hl | sizes_KB={sz}"
    )


if __name__ == "__main__":
    main()
