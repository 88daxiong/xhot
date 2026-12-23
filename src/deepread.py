"""人物「深度阅读」页面生成：由根目录 build.py 调用。

数据：assets/deepread/index.json（收录哪些人）+ assets/deepread/<slug>.json（每人的目录、整理与提示词）。
页面：people/read/index.html、people/read/<slug>/index.html、people/read/<slug>/<article>.html
内容为中文深度整理，不收录他人文章全文；提示词与方法原文摘录并注明来源。
"""
import html as _h
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DR_DIR = ROOT / "assets" / "deepread"


def _load(p: Path, default):
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def load_people() -> list[dict]:
    idx = _load(DR_DIR / "index.json", {}) or {}
    out = []
    for meta in idx.get("people", []):
        data = _load(DR_DIR / f"{meta['slug']}.json", None)
        if not data:
            continue
        d = dict(meta)
        d.update(data)
        out.append(d)
    return out


def planned_people() -> list[str]:
    idx = _load(DR_DIR / "index.json", {}) or {}
    return list(idx.get("planned", []))


def E(s) -> str:
    return _h.escape(str(s if s is not None else ""), quote=True)


def U(u: str) -> str:
    u = str(u or "").strip()
    return E(u) if re.match(r"^https?://", u, re.I) else "#"


def rich(s: str) -> str:
    """Escape, then allow **bold** and [[精华]] markers."""
    t = E(s)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return t


def _paras(items) -> str:
    out = []
    for it in items or []:
        if isinstance(it, dict):
            if it.get("h"):
                out.append(f'<h3 class="dr-h">{rich(it["h"])}</h3>')
            for p in it.get("p", []) or []:
                out.append(f"<p>{rich(p)}</p>")
            if it.get("ul"):
                out.append("<ul>" + "".join(f"<li>{rich(x)}</li>" for x in it["ul"]) + "</ul>")
        else:
            out.append(f"<p>{rich(it)}</p>")
    return "".join(out)


def _links(urls) -> str:
    return " · ".join(
        f'<a href="{U(x.get("url"))}" target="_blank" rel="noopener noreferrer">{E(x.get("label", "原文"))} ↗</a>'
        for x in urls or []
    )


def prompt_block(pr: dict, pid: str) -> str:
    text = str(pr.get("text") or "").strip()
    meta = []
    if pr.get("scene"):
        meta.append(f'<div><b>适用场景</b>{rich(pr["scene"])}</div>')
    if pr.get("how"):
        meta.append(f'<div><b>怎么用</b>{rich(pr["how"])}</div>')
    if pr.get("pitfall"):
        meta.append(f'<div><b>容易踩的坑</b>{rich(pr["pitfall"])}</div>')
    src = f'<span class="dr-src">来源：{rich(pr["source"])}</span>' if pr.get("source") else ""
    body = ""
    if text:
        body = (
            f'<pre class="excerpt code insp-prompt dr-prompt-text">{E(text)}</pre>'
            f'<template id="{E(pid)}"><pre>{E(text)}</pre></template>'
            f'<div class="insp-act"><button type="button" class="btn accent sm" data-copy-id="{E(pid)}">复制{E(pr.get("kind", "提示词"))}</button>{src}</div>'
        )
    elif src:
        body = f'<div class="insp-act">{src}</div>'
    note = f'<p class="dr-note">{rich(pr["note"])}</p>' if pr.get("note") else ""
    return (
        f'<div class="dr-prompt" id="{E(pid)}-box">'
        f'<div class="dr-prompt-top"><span class="badge dr-kind">{E(pr.get("kind", "提示词"))}</span>'
        f'<span class="dr-prompt-title">{E(pr.get("name", ""))}</span></div>'
        f"{note}{body}"
        + (f'<div class="dr-use">{''.join(meta)}</div>' if meta else "")
        + "</div>"
    )


def article_href(slug: str, aid: str) -> str:
    return f"{aid}.html"


def person_stats(p: dict) -> tuple[int, int, str, str]:
    arts = p.get("articles", [])
    deep = sum(1 for a in arts if a.get("level") == "deep")
    ds = sorted(a.get("date", "") for a in arts if a.get("date"))
    return len(arts), deep, (ds[0] if ds else ""), (ds[-1] if ds else "")


def section_html(pref: str) -> str:
    """「人物」页顶部的深度阅读区。"""
    people = load_people()
    if not people:
        return ""
    cards = []
    for p in people:
        n, deep, d0, d1 = person_stats(p)
        cards.append(
            f'<a class="dr-person" href="{pref}people/read/{E(p["slug"])}/index.html">'
            f'<div class="dr-person-top"><span class="dr-person-name">{E(p.get("name"))}</span>'
            f'<span class="dr-person-handle">{E(p.get("handle_label", ""))}</span></div>'
            f'<div class="dr-person-desc">{E(p.get("tagline", ""))}</div>'
            f'<div class="dr-person-meta">收录 {n} 篇 · 深度整理 {deep} 篇' + (f" · {E(d0[:7])} 至 {E(d1[:7])}" if d0 else "") + " →</div>"
            f"</a>"
        )
    planned = planned_people()
    plan = (
        f'<div class="dr-planned">后续计划收录：{E("、".join(planned))}</div>' if planned else ""
    )
    return (
        '<section class="dr-sec" id="deepread">'
        '<h2 class="sec-label"><span>深度阅读</span>'
        f'<a href="{pref}people/read/index.html">深度阅读首页 →</a></h2>'
        '<p class="dr-lead">挑选值得反复读的作者，尽量收全其文章目录；每篇给出中文导读与深度整理，标出精华，提示词和方法可直接复制使用。</p>'
        f'<div class="dr-people">{''.join(cards)}</div>{plan}'
        "</section>"
    )


def hub_page(page_shell) -> str:
    people = load_people()
    body = (
        '<div class="prose-back"><a class="btn" href="../../people/index.html">← 返回人物与公司</a></div>'
        '<div class="page-head"><div><h1 class="page-title">深度阅读</h1>'
        '<p class="page-desc">值得反复读的作者与文章：完整目录、中文深度整理、精华标注，以及可直接复制的提示词和方法。</p></div>'
        f'<span class="meta-pill">{len(people)} 位作者</span></div>'
        + section_html("../../").replace('<section class="dr-sec" id="deepread">', '<section class="dr-sec" id="deepread">', 1)
    )
    return page_shell("深度阅读 · 人物 · XHOT", body, "deep", pref="../../")


def _year(d: str) -> str:
    return str(d or "")[:4] or "日期不详"


def person_page(p: dict, page_shell) -> str:
    slug = p["slug"]
    arts = sorted(p.get("articles", []), key=lambda a: (a.get("date", ""), a.get("id", "")), reverse=True)
    by_id = {a["id"]: a for a in arts}
    n, deep, d0, d1 = person_stats(p)
    # toolkit
    tk = []
    for t in p.get("toolkit", []):
        a = by_id.get(t.get("article"))
        href = f'{t["article"]}.html' + (f'#{t["anchor"]}' if t.get("anchor") else "") if a else "#"
        src = f'<span class="dr-tk-src">{E(a.get("date", ""))} · {E(a.get("title_zh") or a.get("title", ""))}</span>' if a else ""
        tk.append(
            f'<li><a href="{E(href)}"><span class="badge dr-kind">{E(t.get("kind", "方法"))}</span>'
            f'<span class="dr-tk-title">{E(t.get("title"))}</span></a>'
            f'<span class="dr-tk-why">{E(t.get("why", ""))}</span>{src}</li>'
        )
    toolkit = (
        '<section class="sheet-box dr-toolkit" id="toolkit"><h2 class="sec-label"><span>这个人最值得反复用的方法和提示词</span>'
        f'<small>{len(tk)} 项</small></h2><ol class="dr-tk-list">{''.join(tk)}</ol></section>'
        if tk else ""
    )
    # catalog grouped by year; newest year open
    years: dict[str, list] = {}
    for a in arts:
        years.setdefault(_year(a.get("date")), []).append(a)
    groups = []
    for i, y in enumerate(sorted(years, reverse=True)):
        rows = []
        for a in years[y]:
            badges = []
            if a.get("level") == "deep":
                badges.append('<span class="badge dr-deep">深度整理</span>')
            if a.get("prompts"):
                badges.append(f'<span class="badge dr-hasp">{E(a.get("prompt_label", "含提示词/方法"))} {len(a["prompts"])}</span>')
            if a.get("paid"):
                badges.append('<span class="badge dr-paid">付费文章</span>')
            for b in a.get("badges", []) or []:
                badges.append(f'<span class="badge">{E(b)}</span>')
            title = a.get("title_zh") or a.get("title", "")
            orig = f'<span class="dr-orig-title">{E(a.get("title"))}</span>' if a.get("title_zh") and a.get("title_zh") != a.get("title") else ""
            gist = f'<span class="dr-gist">{E(a.get("gist", ""))}</span>' if a.get("gist") else ""
            rows.append(
                f'<li class="dr-row" data-dr-row data-q="{E((str(title) + " " + str(a.get("title", "")) + " " + str(a.get("gist", ""))).lower())}">'
                f'<span class="dr-date">{E(a.get("date", ""))}</span>'
                f'<a class="dr-title" href="{E(a["id"])}.html">{E(title)}</a>{orig}'
                f'<span class="dr-badges">{''.join(badges)}</span>{gist}</li>'
            )
        op = " open" if i == 0 else ""
        groups.append(
            f'<details class="dr-year"{op} data-dr-year><summary>{E(y)} 年 <small>{len(years[y])} 篇</small></summary>'
            f'<ul class="dr-list">{''.join(rows)}</ul></details>'
        )
    srcs = " · ".join(
        f'<a href="{U(s.get("url"))}" target="_blank" rel="noopener noreferrer">{E(s.get("label"))} ↗</a>'
        for s in p.get("sources", []) or []
    )
    cov = "".join(f"<li>{rich(x)}</li>" for x in p.get("coverage", []) or [])
    intro = "".join(f"<p>{rich(x)}</p>" for x in p.get("intro", []) or [])
    links_person = ""
    if p.get("person_page"):
        links_person = f'<a class="btn" href="../../../p/{E(p["person_page"])}">站内人物动态 →</a>'
    body = (
        '<div class="prose-back"><a class="btn" href="../../../people/index.html">← 返回人物与公司</a>'
        '<a class="btn" href="../index.html">深度阅读首页</a></div>'
        f'<div class="page-head"><div><h1 class="page-title">{E(p.get("name"))} · 深度阅读</h1>'
        f'<p class="page-desc">{E(p.get("tagline", ""))}</p></div>'
        f'<span class="meta-pill">收录 {n} 篇 · 深度整理 {deep} 篇</span></div>'
        f'<section class="sheet-box dr-intro">{intro}'
        + (f'<div class="dr-srcline">来源：{srcs} {links_person}</div>' if srcs else "")
        + (f'<details class="dr-cov"><summary>收录范围与缺口</summary><ul>{cov}</ul></details>' if cov else "")
        + "</section>"
        + toolkit
        + '<section class="dr-catalog" id="catalog"><h2 class="sec-label"><span>文章目录（按时间倒序）</span>'
        f'<small>{n} 篇</small></h2>'
        '<div class="toolbar"><input type="search" class="search-in" data-dr-search placeholder="在目录中筛选标题或关键词…" autocomplete="off"></div>'
        + "".join(groups)
        + '<div class="empty" data-dr-empty hidden>没有匹配的文章。</div></section>'
        + DR_JS
    )
    return page_shell(f"{p.get('name')} · 深度阅读 · XHOT", body, "deep", pref="../../../")


DR_JS = """<script>(function(){var i=document.querySelector('[data-dr-search]');if(!i)return;i.addEventListener('input',function(){var q=i.value.trim().toLowerCase();var any=false;document.querySelectorAll('[data-dr-year]').forEach(function(d){var hit=0;d.querySelectorAll('[data-dr-row]').forEach(function(r){var ok=!q||(r.getAttribute('data-q')||'').indexOf(q)>=0;r.hidden=!ok;if(ok)hit++;});d.hidden=hit===0;if(q&&hit)d.open=true;if(hit)any=true;});var e=document.querySelector('[data-dr-empty]');if(e)e.hidden=any;});})();</script>"""


def article_page(p: dict, a: dict, prev_a, next_a, page_shell) -> str:
    slug = p["slug"]
    title = a.get("title_zh") or a.get("title", "")
    level = a.get("level", "note")
    head_badges = [f'<span class="badge">{E(a.get("source", ""))}</span>'] if a.get("source") else []
    if level == "deep":
        head_badges.append('<span class="badge dr-deep">深度整理</span>')
    if a.get("paid"):
        head_badges.append('<span class="badge dr-paid">付费文章</span>')
    orig_title = ""
    if a.get("title_zh") and a.get("title") and a["title_zh"] != a["title"]:
        orig_title = f'<p class="dr-entitle">原标题：{E(a["title"])}</p>'
    parts = []
    if a.get("guide"):
        parts.append(f'<section class="dr-guide"><h2 class="dr-h2">导读</h2><p>{rich(a["guide"])}</p></section>')
    if a.get("summary"):
        label = "深度整理" if level == "deep" else "内容整理"
        parts.append(f'<section class="dr-summary"><h2 class="dr-h2">{label}</h2>{_paras(a["summary"])}</section>')
    if a.get("highlights"):
        lis = "".join(f'<li><span class="badge dr-hl">精华</span><span>{rich(x)}</span></li>' for x in a["highlights"])
        parts.append(f'<section class="dr-highlights"><h2 class="dr-h2">精华要点</h2><ul class="dr-hl-list">{lis}</ul></section>')
    if a.get("quotes"):
        qs = "".join(
            f'<blockquote class="dr-quote">{rich(q.get("text") if isinstance(q, dict) else q)}'
            + (f'<cite>{E(q.get("zh"))}</cite>' if isinstance(q, dict) and q.get("zh") else "")
            + "</blockquote>"
            for q in a["quotes"]
        )
        parts.append(f'<section><h2 class="dr-h2">原文短句</h2>{qs}</section>')
    if a.get("prompts"):
        blocks = "".join(prompt_block(pr, f'pr-{a["id"]}-{k+1}') for k, pr in enumerate(a["prompts"]))
        parts.append(f'<section class="dr-prompts" id="prompts"><h2 class="dr-h2">提示词与方法（可复制）</h2>{blocks}</section>')
    if a.get("takeaway"):
        parts.append(f'<section class="dr-take"><h2 class="dr-h2">可以怎么用</h2>{_paras(a["takeaway"] if isinstance(a["takeaway"], list) else [a["takeaway"]])}</section>')
    nav = []
    if next_a:
        nav.append(f'<a class="btn" href="{E(next_a["id"])}.html">← 更新一篇：{E((next_a.get("title_zh") or next_a.get("title", ""))[:28])}</a>')
    if prev_a:
        nav.append(f'<a class="btn" href="{E(prev_a["id"])}.html">更早一篇：{E((prev_a.get("title_zh") or prev_a.get("title", ""))[:28])} →</a>')
    body = (
        f'<div class="prose-back"><a class="btn" href="index.html">← 返回{E(p.get("name"))}深度阅读</a>'
        '<a class="btn" href="../../../people/index.html">人物与公司</a></div>'
        f'<article class="dr-article"><header class="dr-art-head"><div class="dr-badges">{''.join(head_badges)}</div>'
        f'<h1 class="page-title">{E(title)}</h1>{orig_title}'
        f'<div class="dr-art-meta"><span>{E(p.get("name"))}</span><span>{E(a.get("date", ""))}</span>'
        + (f'<span>{_links(a.get("urls"))}</span>' if a.get("urls") else "")
        + "</div></header>"
        + "".join(parts)
        + '<footer class="dr-art-foot"><div class="dr-srcline">原文：'
        + (_links(a.get("urls")) or "暂无公开链接")
        + '<span class="dr-note"> · 本页为 xhot 的中文整理，观点归原作者，完整原文请看链接。</span></div>'
        + f'<div class="actions dr-nav">{''.join(nav)}</div></footer></article>'
    )
    return page_shell(f"{title} · {p.get('name')} · 深度阅读 · XHOT", body, "deep", pref="../../../")


def build_all(page_shell, write_file) -> list[str]:
    people = load_people()
    if not people:
        return []
    files = []
    write_file("people/read/index.html", hub_page(page_shell))
    files.append("people/read/index.html")
    for p in people:
        slug = p["slug"]
        write_file(f"people/read/{slug}/index.html", person_page(p, page_shell))
        files.append(f"people/read/{slug}/index.html")
        arts = sorted(p.get("articles", []), key=lambda a: (a.get("date", ""), a.get("id", "")), reverse=True)
        for i, a in enumerate(arts):
            newer = arts[i - 1] if i > 0 else None
            older = arts[i + 1] if i + 1 < len(arts) else None
            rel = f"people/read/{slug}/{a['id']}.html"
            write_file(rel, article_page(p, a, older, newer, page_shell))
            files.append(rel)
    return files
