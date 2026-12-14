#!/usr/bin/env python3
"""v15 日报素材：python3 daily_draft_v15.py [YYYY-MM-DD] > /tmp/daily_draft.json
= generate_v15.py 的规则评分 Top 40 候选（XHOT_DRAFT）+ daily_draft_v14.py 的话题涨跌 / 粉丝变化 + 候选的本地全文（只在本机 stdout，不进仓库）。
候选字段：id handle name url likes heat score domain tags is_english created_at excerpt(公开摘录) text_full(本地全文，供 agent 读懂/翻译) has_gist。
输出里的全文只给 agent 读，写进 daily/<日期>.json 的只能是 excerpt / excerpt_zh / text_zh / gists 等短字段。"""
import sys,os,json,subprocess,sqlite3,datetime,html
D=os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
TZ=datetime.timezone(datetime.timedelta(hours=8))
day=sys.argv[1] if len(sys.argv)>1 else datetime.datetime.now(TZ).strftime('%Y-%m-%d')
_o=subprocess.run([sys.executable,'generate_v15.py'],env=dict(os.environ,XHOT_DRAFT=day),capture_output=True,text=True,check=True).stdout
cand=json.loads(_o[_o.index('\n[')+1:] if not _o.lstrip().startswith('[') else _o)  # WARN 行也会打到 stdout，跳过
old=json.loads(subprocess.run([sys.executable,'daily_draft_v14.py',day],capture_output=True,text=True,check=True).stdout)
db=sqlite3.connect('xhot.db')
import re as _re
_AGENT_KW=_re.compile(r'\b(agent|agents|agentic|skill|skills|mcp|claude|codex|cursor|harness|context|prompt|prompts|eval|evals|llm|llms|reasoning|workflow|subagent|multi-agent)\b|(智能体|提示词|上下文|工作流|多智能体|代码审查|工具调用|评测|大模型|推理)',_re.I)
_g_top=max(3,min(5,int(os.environ.get('XHOT_DAILY_GENERAL_TOP','5'))))
_a_top=max(5,min(10,int(os.environ.get('XHOT_DAILY_AGENT_TOP','10'))))
for c in cand:
    r=db.execute('select text from tweets where id=?',(c['id'],)).fetchone()
    c['text_full']=html.unescape(r[0]) if r else c['excerpt']
_ranked=sorted(cand,key=lambda x:(-int(x.get('heat') or 0),-int(x.get('score') or 0),str(x.get('id') or '')))
_picked={}; _acnt={}; _author_cap=2
for _r in _ranked:
    if len(_picked)>=_g_top: break
    _hu=str(_r.get('handle') or '').lower()
    if _acnt.get(_hu,0)>=_author_cap: continue
    _picked[str(_r['id'])]=f'通用高热 Top {len(_picked)+1}'; _acnt[_hu]=_acnt.get(_hu,0)+1
_ac=0
for _r in _ranked:
    if _ac>=_a_top: break
    _pid=str(_r['id']); _hu=str(_r.get('handle') or '').lower()
    if _pid in _picked or _acnt.get(_hu,0)>=_author_cap: continue
    if str(_r.get('domain') or '').lower()=='ai' or _AGENT_KW.search(str(_r.get('text_full') or '')):
        _ac+=1; _picked[_pid]=f'Agent·AI 高热 Top {_ac}'; _acnt[_hu]=_acnt.get(_hu,0)+1
_hf_p=os.path.join(os.path.dirname(D),'local_originals','hot_full.json')
os.makedirs(os.path.dirname(_hf_p),exist_ok=True)
_hf_map=json.load(open(_hf_p,encoding='utf-8')) if os.path.exists(_hf_p) else {}
for c in cand:
    _pid=str(c['id'])
    if _pid in _picked:
        _txt=_re.sub(r'\s*https://t\.co/\w+','',c['text_full']).strip()
        _paras=[dict(en=seg.strip(),zh='') for seg in _re.split(r'\n{2,}',_txt) if seg.strip()]
        _hf_map[_pid]=dict(id=_pid,date=day,author=str(c.get('handle') or '').lower(),bucket=_picked[_pid],bilingual_mode='interleaved',paragraphs=_paras,combined_text=_txt)
        c['excerpt']=_txt; c['full_bucket']=_picked[_pid]
json.dump(_hf_map,open(_hf_p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps(dict(date=day,window=old['window'],candidates=cand,topics=old['topics'],followers=old['followers'],
  howto='挑最多 3 条「今日最值得看」（highlights：优先 pin，再按重要度 score，不要按 likes 灌满；排除 hide）+ 写 summary_zh 三句话 + 给所有英文/非中文入选 Top30 帖写 gists；噪声帖放进 hide，必须置顶的放进 pin'),ensure_ascii=False,indent=1))
