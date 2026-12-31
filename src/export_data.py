#!/usr/bin/env python3
"""公开数据导出：python3 src/export_data.py [data目录]

写出 build.py 需要的 data/tweets（含 bookmark / impression）、accounts.json、followers_history.json。
不导出任何推文全文。daily/weekly 默认保留仓库里已有文件，不会因 src/ 下没有副本而被删光。

默认输出目录：仓库根 data/（可用参数覆盖）。
数据库：$XHOT_DB 或 src/xhot.db。
"""
import os,sys,json,sqlite3,glob
D=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(D)
OUT=sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'data')
db_path=os.environ.get('XHOT_DB') or os.path.join(D,'xhot.db')
if not os.path.exists(db_path):
    alt='/workspace/xhot/xhot.db'
    if os.path.exists(alt): db_path=alt
    else: raise SystemExit('ABORT: 找不到 xhot.db（试过 %s）' % db_path)
db=sqlite3.connect(db_path)
sys.path.insert(0,D)
from account_ids import STABLE_IDS, ID_TO_HANDLE
W=json.load(open(os.path.join(D,'watchlist.json'),encoding='utf-8'))
STRIP={'text_orig','text_orig_zh','text'}
def dump(p,o):
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True)
    s=json.dumps(o,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    if not os.path.exists(p) or open(p,encoding='utf-8').read()!=s: open(p,'w',encoding='utf-8').write(s)
def follower_rows():
    for ts,u,uid,name,f,fg,tw in db.execute('select ts,username,user_id,name,followers,following,tweets from followers order by username,ts'):
        if uid in ID_TO_HANDLE:
            u=ID_TO_HANDLE[uid]
        elif (u or '').lower() in STABLE_IDS:
            continue
        yield ts,u,uid,name,f,fg,tw
FOLLOWER_ROWS=list(follower_rows())
ids={u:i for u,i in db.execute('select username,user_id from followers')}
for k,uid in STABLE_IDS.items():
    if any(row[2]==uid for row in FOLLOWER_ROWS):
        ids[k]=uid
    else:
        ids.pop(k,None)
hist={}
stable_history={}
for ts,u,uid,name,f,fg,tw in FOLLOWER_ROWS:
    point={'ts':ts,'followers':f,'following':fg,'tweets':tw}
    if u in STABLE_IDS:
        stable_history.setdefault(u,{})[ts]=point
    else:
        hist.setdefault(u,[]).append(point)
for u,points in stable_history.items():
    hist[u]=[points[ts] for ts in sorted(points)]
hist={u:hist[u] for u in sorted(hist)}
acc={}
for dom,cfg in W.items():
    if dom.startswith('_'): continue
    grp={}
    for g,us in (cfg.get('groups') or {}).items():
        for u in us: grp.setdefault(u.lower(),g)
    for u in cfg.get('accounts',[])+cfg.get('accounts_zh',[])+[x for us in (cfg.get('groups') or {}).values() for x in us]:
        k=u.lower(); a=acc.setdefault(k,{'handle':k,'domains':[],'groups':[],'zh':False})
        if dom not in a['domains']: a['domains'].append(dom)
        if k in grp and grp[k] not in a['groups']: a['groups'].append(grp[k])
        if u in cfg.get('accounts_zh',[]): a['zh']=True
n=0
for k,a in acc.items():
    if k in STABLE_IDS:
        stable=db.execute('select ts,name,followers from followers where user_id=? order by ts desc, rowid desc limit 1',(STABLE_IDS[k],)).fetchone()
        r=stable
    else:
        r=db.execute('select ts,name,followers from followers where username=? order by ts desc limit 1',(k,)).fetchone()
    a.update(user_id=ids.get(k),name=r[1] if r else None,followers=r[2] if r else None,followers_ts=r[0] if r else None)
    uid=ids.get(k); tw=[]
    if uid:
        for x in db.execute('select id,created_at,lang,likes,rts,replies,quotes,views,bm,url from tweets where author_id=? order by created_at desc',(uid,)):
            tw.append({'id':x[0],'created_at':x[1],'lang':x[2],'metrics':{'like':x[3],'retweet':x[4],'reply':x[5],'quote':x[6],'impression':x[7],'bookmark':x[8]},'url':x[9]})
    a['tweets_stored']=len(tw); n+=len(tw)
    dump(os.path.join(OUT,'tweets',f'{k}.json'),{'handle':k,'user_id':uid,'tweets':tw})
dump(os.path.join(OUT,'accounts.json'),{'accounts':[acc[k] for k in sorted(acc)]})
dump(os.path.join(OUT,'followers_history.json'),{'history':{k:hist[k] for k in sorted(hist)}})
def scrub(o):
    if isinstance(o,dict): return {k:scrub(v) for k,v in o.items() if k not in STRIP}
    if isinstance(o,list): return [scrub(x) for x in o]
    return o
for sub in ('daily','weekly'):
    src_files=glob.glob(os.path.join(D,sub,'*.json'))
    if src_files:
        keep={os.path.basename(f) for f in src_files}
        for fp in src_files:
            dump(os.path.join(OUT,sub,os.path.basename(fp)),scrub(json.load(open(fp,encoding='utf-8'))))
        for old in glob.glob(os.path.join(OUT,sub,'*.json')):
            if os.path.basename(old) not in keep: os.remove(old)
    else:
        existing=glob.glob(os.path.join(OUT,sub,'*.json'))
        print('keep existing %s: %d (src/%s 无副本，跳过覆盖/删除)' % (sub, len(existing), sub))
None if os.path.exists(os.path.join(OUT,'README.md')) else open(os.path.join(OUT,'README.md'),'w',encoding='utf-8').write('''# XHOT 数据备份（仅 ID 与指标）

由 src/export_data.py 导出，每天刷新时更新。JSON 键排序固定、缩进 2。本目录不含任何推文全文；推文内容请点链接回 X 查看。

- accounts.json：关注列表账号元数据
- followers_history.json：粉丝时间序列
- tweets/<handle>.json：id、created_at、lang、指标（含 bookmark/impression）、url
- daily/ 与 weekly/：编辑撰写的日/周要点（本脚本在 src 无副本时保留仓库现有文件）

数据来源：X API。只做备份和展示，版权归原作者。
''')
# 有意公开全文的站内数据（「原文」区域与武器库「启发」），不属于备份数据，不参与全文泄漏检查。
# 按相对 OUT 的路径精确匹配，其他文件（accounts、followers、tweets、daily、weekly 等）照常检查。
FULLTEXT_PUBLIC={'inspire.json','post_full.json','post_archive.json'}
bad=[]
for f in glob.glob(os.path.join(OUT,'**','*.json'),recursive=True):
    if os.path.relpath(f,OUT).replace(os.sep,'/') in FULLTEXT_PUBLIC: continue
    def walk(o,p=''):
        if isinstance(o,dict):
            for k,v in o.items():
                if k in STRIP: bad.append('%s: key %s' % (f,k))
                walk(v,p+'/'+k)
        elif isinstance(o,list):
            for x in o: walk(x,p)
        elif isinstance(o,str) and len(o)>400: bad.append('%s: long string at %s (%d)' % (f,p,len(o)))
    walk(json.load(open(f,encoding='utf-8')))
if bad:
    print('FAIL 全文泄漏检查：')
    print('\n'.join(bad[:10]))
    sys.exit(1)
print('accounts',len(acc),'tweets(ids+metrics only)',n,'| out',OUT,'| db',db_path,'| 全文泄漏检查 OK')
