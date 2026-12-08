/* XHOT v15 core：主题/密度 · 工具 · 相对时间 · 日期控件 · 复制/展开/译文 · 过滤 · ⌘K 搜索 · 新/已读（仅本机 localStorage） */
(function(){var d=document.documentElement,mq=matchMedia('(prefers-color-scheme: dark)');
var $=function(s,r){return(r||document).querySelector(s)},$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var P=d.dataset.p||'',LS={get:function(k){try{return localStorage.getItem(k)}catch(e){return null}},set:function(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
function sync(){$$('[data-set-theme]').forEach(function(b){var on=b.dataset.setTheme===d.dataset.pref;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)})}
function theme(){var p=d.dataset.pref;d.dataset.theme=p==='auto'?(mq.matches?'dark':'light'):p}
$$('[data-set-theme]').forEach(function(b){b.addEventListener('click',function(){d.dataset.pref=b.dataset.setTheme;LS.set('xhot-theme',b.dataset.setTheme);theme();sync()})});
(mq.addEventListener?mq.addEventListener('change',theme):mq.addListener(theme));sync();
var db=$('button[data-density]');if(db){var dsy=function(){var c=d.dataset.density==='compact';db.textContent=c?'舒适':'紧凑';db.setAttribute('aria-pressed',c)};dsy();db.addEventListener('click',function(){var c=d.dataset.density==='compact';if(c)d.removeAttribute('data-density');else d.dataset.density='compact';LS.set('xhot-density',c?'comfortable':'compact');dsy()})}
var hxb=$('.hxb'),hx=$('#hx');if(hxb){hxb.addEventListener('click',function(ev){ev.stopPropagation();var o=hx.classList.toggle('open');hxb.setAttribute('aria-expanded',o)});document.addEventListener('click',function(ev){if(hx.classList.contains('open')&&!hx.contains(ev.target)){hx.classList.remove('open');hxb.setAttribute('aria-expanded','false')}})}
function seg(attr,v){$$('['+attr+']').forEach(function(x){var on=x.getAttribute(attr)===v;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)})}
function hget(){var o={};location.hash.slice(1).split('&').forEach(function(kv){var p=kv.split('=');if(p[0])o[p[0]]=decodeURIComponent(p[1]||'')});return o}
function keep(el){var r=el.getBoundingClientRect(),h=innerHeight;if(r.bottom>h-8||r.top<64)el.scrollIntoView({block:r.height>h-160?'start':'nearest',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
/* 共享展开组件：高度动画（0→auto）、hidden/aria 同步、展开后滚入视口、减少动效时直接切换 */
function keepH(el,h){var r=el.getBoundingClientRect(),vh=innerHeight,b=r.top+h,sm=matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth';if(h>vh-160){if(r.top<72||r.top>vh*.4)scrollBy({top:r.top-72,behavior:sm})}else if(r.top>vh*.72)scrollBy({top:Math.round(r.top-vh*.4),behavior:sm});else if(b>vh-16)scrollBy({top:Math.min(b-vh+16,Math.max(0,r.top-72)),behavior:sm});else if(r.top<64)scrollBy({top:r.top-72,behavior:sm})}
function xp(pn,on,done){var rm=matchMedia('(prefers-reduced-motion:reduce)').matches;if(pn.classList.contains('clp'))return xpc(pn,on,rm,done);if(pn._xt){clearTimeout(pn._xt);pn._xt=0;pn.style.cssText=pn._xs||''}
if(rm){pn.hidden=!on;if(on)keep(pn);done&&done();return}
pn._xs=pn.getAttribute('style')||'';
if(on){pn.hidden=false;var h=pn.scrollHeight;pn.style.overflow='hidden';pn.style.height='0';pn.style.opacity='0';pn.offsetHeight;pn.style.transition='height .22s cubic-bezier(.2,.7,.2,1),opacity .18s';pn.style.height=h+'px';pn.style.opacity='1';keepH(pn,h);pn._xt=setTimeout(function(){pn._xt=0;pn.style.cssText=pn._xs;keep(pn);done&&done()},240)}
else{var h0=pn.offsetHeight;pn.style.overflow='hidden';pn.style.height=h0+'px';pn.offsetHeight;pn.style.transition='height .2s cubic-bezier(.2,.7,.2,1),opacity .15s';pn.style.height='0';pn.style.opacity='0';pn._xt=setTimeout(function(){pn._xt=0;pn.hidden=true;pn.style.cssText=pn._xs;done&&done()},220)}}
/* 摘录折叠（.pt.clp：CSS 限 6 行 + 渐隐）：同一个 xp()，从当前高度动画到展开/折叠后的高度 */
/* 帖子卡片展开（全站唯一入口）：长摘录解除 6 行折叠 + 展开详情 .pxd（发布时间、互动数据、说明），详情首次展开时由 data-m / data-ts 生成，只用 textContent */
var TZF=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false});
function pxfill(pc,dx){dx.dataset.ok=1;var m=(pc.dataset.m||'').split(',').map(Number),L=[],dl=document.createElement('dl');if(pc.dataset.ts)L.push(['发布时间',TZF.format(new Date(pc.dataset.ts))+' 北京时间']);if(m.length>=6)[['点赞',0],['转发',1],['评论',2],['引用',3],['浏览',4],['热度',5]].forEach(function(x){if(!isNaN(m[x[1]]))L.push([x[0],m[x[1]].toLocaleString('en-US')])});
L.forEach(function(x){var w=document.createElement('div'),a=document.createElement('dt'),b=document.createElement('dd');a.textContent=x[0];b.textContent=x[1];w.appendChild(a);w.appendChild(b);dl.appendChild(w)});var n=document.createElement('p');n.textContent='摘录自原帖，全文、图片与评论请点「在 X 打开」。';dx.appendChild(dl);dx.appendChild(n)}
function pexp(pc,on){var pt=pc.querySelector('.pt.clp'),dx=pc.querySelector('.pxd'),b=pc.querySelector('.ex2');if(dx&&on&&!dx.dataset.ok)pxfill(pc,dx);
if(pt)xp(pt,on);else{pc.classList.toggle('open',on);if(b){b.textContent=on?'收起':'展开';b.setAttribute('aria-expanded',on)}}if(dx)xp(dx,on)}
function xpc(t,on,rm,done){var c=t.closest('.post'),b=c&&c.querySelector('.ex2');if(t._xt){clearTimeout(t._xt);t._xt=0;t.style.height='';t.style.transition=''}
var h0=t.offsetHeight;c.classList.toggle('open',on);if(b){b.textContent=on?'收起':'展开';b.setAttribute('aria-expanded',on)}
if(rm){done&&done();return}var h1=t.offsetHeight;if(h0===h1){done&&done();return}t.style.height=h0+'px';t.offsetHeight;t.style.transition='height .22s cubic-bezier(.2,.7,.2,1)';t.style.height=h1+'px';
t._xt=setTimeout(function(){t._xt=0;t.style.height='';t.style.transition='';done&&done()},240)}
function hset(o){var s=Object.keys(o).filter(function(k){return o[k]&&o[k]!=='all'&&!(k==='sort'&&o[k]===o._def)&&k[0]!=='_'}).map(function(k){return k+'='+encodeURIComponent(o[k])}).join('&');history.replaceState(null,'',s?'#'+s:location.pathname+location.search)}
function fmt(n){if(n>=1e8)return(n/1e8).toFixed(2)+'亿';if(n>=1e4)return(n/1e4).toFixed(1)+'万';return n.toLocaleString('en-US')}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function safeUrl(u){u=String(u==null?'':u).trim();return /^https?:\/\//i.test(u)?esc(u):'#'}
function lnk(s){return esc(s).replace(/https?:\/\/[^\s<&"']+/g,function(u){return '<a href="'+u+'" target="_blank" rel="noopener noreferrer">'+u.replace(/^https?:\/\//,'')+'</a>'})}
var df=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',hour:'2-digit',minute:'2-digit',hour12:false}),dkf=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}),WD='日一二三四五六';
function dkey(s){return dkf.format(new Date(s))}
function hm(s){return df.format(new Date(s)).replace(/^24/,'00')}
function dsub(k){return (+k.slice(5,7))+'月'+(+k.slice(8))+'日 周'+WD[new Date(k+'T12:00:00+08:00').getUTCDay()]}
function dlab(k){return k===dkey(Date.now())?'今天':k===dkey(Date.now()-864e5)?'昨天':(+k.slice(5,7))+'月'+(+k.slice(8))+'日'}
function dchip(k){return dlab(k)+' · '+dsub(k).split(' ')[1]}
function dfull(k){var l=dlab(k);return (l==='今天'||l==='昨天')?l+' · '+(+k.slice(5,7))+'月'+(+k.slice(8))+'日':dsub(k)}
function rel(s){var m=(Date.now()-new Date(s))/6e4;if(m<1)return '刚刚';if(m<60)return Math.floor(m)+' 分钟前';if(m<1440)return Math.floor(m/60)+' 小时前';var k=dkey(s);return k===dkey(Date.now()-864e5)?'昨天':k.slice(5)}
function tmh(s){return '<time class="tm" datetime="'+esc(s)+'"><b>'+hm(s)+'</b><span class="rl">'+rel(s)+'</span></time>'}
function sep(k){var l=dlab(k),sb=dsub(k);if(l!=='今天'&&l!=='昨天')sb=sb.split(' ')[1];return '<div class="dsep" data-d="'+esc(k)+'"><b>'+l+'</b><span>'+sb+'</span></div>'}
function relabel(root){$$('details.fr[data-t]',root).forEach(function(x){var h=(Date.now()-Date.parse(x.dataset.t))/36e5,c=h>48?'bad':h>26?'warn':'ok';x.classList.remove('ok','warn','bad');x.classList.add(c)});$$('.dtag[data-d]',root).forEach(function(x){x.textContent=dchip(x.dataset.d)});$$('.dsep[data-d]',root).forEach(function(x){var b=$('b',x);if(b)b.textContent=dlab(x.dataset.d)});$$('.ddl[data-d]',root).forEach(function(x){x.textContent=dfull(x.dataset.d)});$$('time.tm[datetime]',root).forEach(function(t){var r=$('.rl',t);if(r)r.textContent=rel(t.getAttribute('datetime'))})}
document.addEventListener('error',function(ev){var t=ev.target;if(t&&t.tagName==='IMG'&&t.parentNode&&t.parentNode.classList&&t.parentNode.classList.contains('av'))t.remove()},true);
function toph(){var t=$('.top');if(t)d.style.setProperty('--toph',t.offsetHeight+'px')}toph();addEventListener('resize',toph);
document.addEventListener('toggle',function(ev){var x=ev.target;if(!x||!x.matches||!x.matches('details.fr')||!x.open)return;var b=$('.hsl',x);if(!b||b.dataset.ok)return;b.dataset.ok=1;fetch(P+b.dataset.src).then(function(r){return r.text()}).then(function(h){b.innerHTML=h;relabel(b)}).catch(function(){b.dataset.ok='';b.textContent='数据状态暂时无法加载'})},true);
document.addEventListener('click',function(ev){$$('details.fr[open]').forEach(function(x){if(!x.contains(ev.target))x.open=false})});
/* 悬停预取同站页面 */
var pf={};['mouseover','touchstart','focusin'].forEach(function(e){document.addEventListener(e,function(ev){var a=ev.target.closest&&ev.target.closest('a[href]');if(!a)return;var h=a.getAttribute('href');if(!h||pf[h]||/^https?:/.test(h)||!/\.html/.test(h))return;pf[h]=1;var l=document.createElement('link');l.rel='prefetch';l.href=h;document.head.appendChild(l)},{passive:true})});
/* 复制 */
function fb(t){var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.cssText='position:fixed;top:-1000px;opacity:0';document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand('copy')}catch(e){}document.body.removeChild(a);return ok}
function copy(b,t){function done(ok){b.textContent=ok?'已复制 ✓':'复制失败';b.classList.toggle('ok',ok);clearTimeout(b._t);b._t=setTimeout(function(){b.textContent=b.dataset.l||'复制摘录';b.classList.remove('ok')},1600)}
if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(fb(t))})}else done(fb(t))}
/* 一键复制 [data-copy]：图标按钮（.cpy，浮出「已复制」）或文字按钮（.cpb，就地换字）；捕获阶段处理并阻止冒泡，不会触发卡片打开 / 展开 */ var LIV=null;function say(t){if(!LIV){LIV=document.createElement('span');LIV.className='srl';LIV.setAttribute('aria-live','polite');document.body.appendChild(LIV)}LIV.textContent='';setTimeout(function(){LIV.textContent=t},40)} function cpy(b){var t=b.dataset.copy||'';function done(ok){b.classList.toggle('ok',ok);b.classList.toggle('bad',!ok);b.dataset.tip=ok?'已复制':'复制失败';if(b.classList.contains('cpb')){if(!b.dataset.l)b.dataset.l=b.textContent;b.textContent=ok?'已复制 ✓':'复制失败'}say(ok?'已复制':'复制失败');clearTimeout(b._t);b._t=setTimeout(function(){b.classList.remove('ok','bad');if(b.dataset.l&&b.classList.contains('cpb'))b.textContent=b.dataset.l},1600)} if(!t)return done(false);if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){done(true)},function(){done(fb(t))})}else done(fb(t))} document.addEventListener('click',function(ev){var b=ev.target.closest&&ev.target.closest('[data-copy],[data-copy-pre]');if(!b)return;ev.preventDefault();ev.stopPropagation();if(b.hasAttribute('data-copy-pre')&&!b.getAttribute('data-copy')){var pre=(b.closest('.prm,article')||document).querySelector('pre');if(pre)b.setAttribute('data-copy',pre.textContent||'')}cpy(b)},true); function rawt(pt){var c=pt.cloneNode(true);$$('a',c).forEach(function(a){a.replaceWith(a.getAttribute('href')||a.textContent)});return c.textContent}
function ctext(p){var op=$('.op',p),u=op?op.href:'';
if(p.classList.contains('dh')){var hn=$('.hh b',p),hs=$('.hh small',p);return rawt($('.dor .pt:not([hidden])',p))+'\n— '+(hn?hn.textContent:'')+' ('+(hs?hs.textContent:'')+')\n'+u}
var w=$('.who a',p),h=$('.who small',p),t=$('.pt',p),M=window.XM;var who=w?w.textContent+' ('+h.textContent+')':(M?M.name+' (@'+M.handle+')':$('.trh b',p)?$('.trh b',p).textContent+' ('+$('.trh small',p).textContent+')':'');return rawt(t)+'\n— '+who+'\n'+u}
/* 已读（仅本机） */
var RD={};try{(JSON.parse(LS.get('xhot-read')||'[]')).forEach(function(k){RD[k]=1})}catch(e){}
function markRead(el){var fi=el.closest&&el.closest('.fi[data-k]');if(!fi)return;var k=fi.dataset.k;if(RD[k])return;RD[k]=1;fi.classList.add('rd');var a=Object.keys(RD).slice(-400);LS.set('xhot-read',JSON.stringify(a))}
function applyRead(root){$$('.fi[data-k]',root).forEach(function(x){if(RD[x.dataset.k])x.classList.add('rd')})}
document.addEventListener('click',function(ev){var t=ev.target;
var b=t.closest('.cp');if(b){copy(b,ctext(b.closest('.post,.dh,.trw')));markRead(b);return}
var ol=t.closest('[data-ol]');if(ol){var q=ol.closest('.bf,.dh,.dir-card,.slot,.local-read')||ol.parentElement,v=ol.dataset.ol;$$('[data-ol]',q).forEach(function(z){var on=z.dataset.ol===v;z.classList.toggle('on',on);z.setAttribute('aria-pressed',on?'true':'false')});var box=ol.closest('.bf,.local-read')||q;var z=$('.ptz',box)||$('.ptz',q),o=$('.pto',box)||$('.pto',q);if(z){z.hidden=v!=='zh';if(v==='zh')z.removeAttribute('hidden')}if(o){o.hidden=v!=='en';if(v==='en')o.removeAttribute('hidden')}var cb=$('.cp',q);if(cb){cb.dataset.l=v==='zh'?'复制译文':'复制摘录';cb.textContent=cb.dataset.l}return}var sb=t.closest('[data-src-toggle]');if(sb){var box=sb.closest('.src-i');var pv=box&&$('.src-pv',box);if(pv){var open=sb.getAttribute('aria-expanded')==='true';sb.setAttribute('aria-expanded',open?'false':'true');pv.hidden=open}return}
var eb=t.closest('.ex2'),pc=eb?eb.closest('.post'):(!t.closest('a,button,input,label,summary,.who,.pxd')&&t.closest('.post'));if(pc&&(eb||!(getSelection&&String(getSelection()).length>2))){pexp(pc,!pc.classList.contains('open'));return}
var x=t.closest('.ex');if(x){var p=x.closest('.dh,.slot,.bf')||x.parentElement;if(!p)return;var o=!p.classList.contains('open');p.classList.toggle('open',o);x.textContent=o?(x.classList.contains('slot-ex')?'收起完整中英对照':'收起'):(x.classList.contains('slot-ex')?'展开完整中英对照':'展开');x.setAttribute('aria-expanded',o);var dr=$('.dor',p)||(document.getElementById(x.getAttribute('aria-controls')||''));if(dr){if(o){dr.hidden=false;dr.removeAttribute('hidden')}else{dr.hidden=true}xp(dr,o)}markRead(x);return}
var sm=t.closest('.tl30 summary,.dtl summary');if(sm){var d=sm.parentNode,xx=$('.trx',d);if(xx&&d.tagName==='DETAILS'&&!matchMedia('(prefers-reduced-motion:reduce)').matches){ev.preventDefault();if(d.open){xp(xx,false,function(){d.open=false;xx.hidden=false})}else{d.open=true;xx.hidden=false;xp(xx,true)}markRead(sm);return}}
if(t.closest('.op,summary,.who a,.hh,.wkh'))markRead(t)});
/* ===== 日期控件：‹ [日期 ▾] ›；state = 页内筛选（空 = 「全部」文案由 data-all 指定），nav = 跳转 ===== */
var DRE=/^\d{4}-\d\d-\d\d$/;
function dinit(el,cb){var days=(el.dataset.days||'').split(',').filter(function(x){return DRE.test(x)}),nav=el.dataset.mode==='nav',cur=DRE.test(el.dataset.cur||'')?el.dataset.cur:'',alll=el.dataset.all||'全部日期',lab=$('.dcl',el),bp=$('.dcp',el),bn=$('.dcn',el),bm=$('.dcm',el),pop=null,vm='';
function z(n){return n<10?'0'+n:''+n}
function show(){lab.textContent=cur?dfull(cur):(nav?'选择日期':alll);if(!nav){var i=days.indexOf(cur);bp.disabled=cur?i<0||i>=days.length-1:!days.length;bn.disabled=!cur}}
function close(){if(pop){pop.remove();pop=null;bm.setAttribute('aria-expanded','false')}}
function go(k){if(nav){if(k&&k!==cur&&days.indexOf(k)>=0)location.href=el.dataset.href.replace('{d}',k);return}cur=k;show();close();if(cb)cb(k)}
function render(){var y=+vm.slice(0,4),m=+vm.slice(5),wd=(new Date(Date.UTC(y,m-1,1)).getUTCDay()+6)%7,n=new Date(Date.UTC(y,m,0)).getUTCDate(),t=dkey(Date.now()),lo=days.length?days[days.length-1].slice(0,7):vm,hi=days.length?days[0].slice(0,7):vm;
var h='<div class="dch"><button type="button" class="dcb" data-m="-1" aria-label="上个月"'+(vm<=lo?' disabled':'')+'>‹</button><b>'+y+'年'+m+'月</b><button type="button" class="dcb" data-m="1" aria-label="下个月"'+(vm>=hi?' disabled':'')+'>›</button></div><div class="dcg">'+'一二三四五六日'.split('').map(function(c){return '<span>'+c+'</span>'}).join('');
for(var i=0;i<wd;i++)h+='<i></i>';
for(var dd=1;dd<=n;dd++){var k=y+'-'+z(m)+'-'+z(dd),has=days.indexOf(k)>=0;h+='<button type="button" class="dcd'+(has?'':' off')+(k===cur?' on':'')+(k===t?' td':'')+'" data-d="'+k+'"'+(has?'':' disabled')+'>'+dd+'</button>'}
h+='</div>'+(nav?'':'<div class="dcf"><button type="button" class="btn dcall">'+esc(alll)+'</button></div>');pop.innerHTML=h}
bm.addEventListener('click',function(){if(pop)return close();pop=document.createElement('div');pop.className='dcpop';pop.setAttribute('role','dialog');pop.setAttribute('aria-label','选择日期');el.appendChild(pop);vm=(cur||days[0]||dkey(Date.now())).slice(0,7);render();bm.setAttribute('aria-expanded','true');
pop.addEventListener('click',function(ev){var x=ev.target.closest('.dcd');if(x){go(x.dataset.d);return}var m=ev.target.closest('[data-m]');if(m){var y=+vm.slice(0,4),mo=+vm.slice(5)+(+m.dataset.m);if(mo<1){mo=12;y--}if(mo>12){mo=1;y++}vm=y+'-'+z(mo);render();return}if(ev.target.closest('.dcall'))go('')})});
document.addEventListener('click',function(ev){if(pop&&!el.contains(ev.target))close()});
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&pop){close();bm.focus()}});
if(!nav){bp.addEventListener('click',function(){var i=days.indexOf(cur);go(cur?days[i+1]:days[0])});bn.addEventListener('click',function(){var i=days.indexOf(cur);go(i>0?days[i-1]:'')})}
show();return{set:function(k){cur=DRE.test(k||'')&&days.indexOf(k)>=0?k:'';show()}}}
var DCT=$('.dctl');if(DCT&&DCT.dataset.mode==='nav')dinit(DCT,null);
/* ===== 通用过滤：[data-fl] 容器里的 .fi，按 领域按钮 [data-dom]、标签按钮 [data-ftag]；人物目录 data-fl="p" 另有排序与搜索 ===== */
function oneOf(v,a,dv){return a.indexOf(v)>=0?v:dv}
$$('[data-fl]').forEach(function(F){var p=F.dataset.fl==='p',sc=p?document:F.closest('section')||document,st={dom:'all',tag:'all',sort:p?'f':'',q:''},kids=$$('.fi',F),empty=$('.empty',F.parentNode),aq=$('#aq'),ac=$('#acnt');
function run(){seg('data-dom',st.dom);if(!p)$$('[data-ftag]',sc).forEach(function(b){var on=b.dataset.ftag===st.tag;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});
if(p){seg('data-asort',st.sort);var k=st.sort;var fr=document.createDocumentFragment();kids.slice().sort(function(a,b){return b.dataset[k]-a.dataset[k]}).forEach(function(x){fr.appendChild(x)});F.appendChild(fr)}
var n=0;kids.forEach(function(x){var ok=(st.dom==='all'||(x.dataset.dom||'').split(' ').indexOf(st.dom)>=0)&&(st.tag==='all'||(x.dataset.tags||'').split(' ').indexOf(st.tag)>=0)&&(!st.q||(x.dataset.q||'').indexOf(st.q)>=0);x.hidden=!ok;if(ok)n++});
if(empty)empty.hidden=n>0;if(p){if(ac)ac.textContent=n+' 人';$$('.wkg .fi').forEach(function(x){x.hidden=st.dom!=='all'&&(x.dataset.dom||'').split(' ').indexOf(st.dom)<0});hset({dom:st.dom,sort:st.sort,_def:'f'})}else hset({dom:p?st.dom:'',tag:st.tag==='all'?'':st.tag})}
$$('button[data-dom]',sc).forEach(function(b){b.addEventListener('click',function(){st.dom=b.dataset.dom;run()})});
$$('[data-ftag]',sc).forEach(function(b){b.addEventListener('click',function(){st.tag=b.dataset.ftag;run()})});
if(p){$$('[data-asort]').forEach(function(b){b.addEventListener('click',function(){st.sort=b.dataset.asort;run()})});if(aq)aq.addEventListener('input',function(){st.q=aq.value.trim().toLowerCase();run()})}
var h0=hget();if(p){if(h0.dom||h0.sort){st.dom=oneOf(h0.dom,['all','ai','money','growth'],'all');st.sort=oneOf(h0.sort,['f','w','d'],'f');run()}}else if(h0.tag&&sc.querySelector('[data-ftag="'+h0.tag.replace(/[^a-z]/g,'')+'"]')){st.tag=h0.tag.replace(/[^a-z]/g,'');run()}});
/* ===== 新 / 已读：只存在本机 localStorage，没有任何上报 ===== */
(function(){var prev=0;try{var s=sessionStorage.getItem('xhot-prev');if(s===null){s=LS.get('xhot-last')||'0';sessionStorage.setItem('xhot-prev',s)}prev=+s}catch(e){}
if(prev){var n=0;$$('.fi[data-ts]').forEach(function(x){if(new Date(x.dataset.ts).getTime()>prev){x.classList.add('isnew');if(x.closest('#daily'))n++}});var nc=$('#newc');if(nc&&n){nc.textContent='· 自上次访问新增 '+n+' 条（标「新」）';nc.hidden=false}}
setTimeout(function(){LS.set('xhot-last',String(Date.now()))},4000);applyRead(document)})();
relabel(document);
document.addEventListener('toggle',function(ev){var d=ev.target;if(d&&d.matches&&d.matches('.tl30 details')&&d.open){var x=$('.trx',d);if(x)keep(x)}},true);
/* 同页内只改 #hash 的跳转（如 ⌘K 选了当前页的日期 / 标签）：重新载入以应用；筛选自己用 replaceState，不会触发 */
addEventListener('hashchange',function(){if(/^#(day|tag|dom|sort)=/.test(location.hash))location.reload()});
/* ===== ⌘K 搜索 ===== */
var SJ=null,SJP=null;
/* DESKTOP_REWRITE_S1_SEARCH_LAZY: search.json only on first ⌘K */
function people(){if(SJP)return SJP;return SJP=fetch(P+'assets/'+d.dataset.sj).then(function(r){return r.json()}).then(function(j){SJ=j;j.M={};j.p.forEach(function(x){j.M[x[0]]=x});return j})}
var kp=null,kpi,kpl,items=[],act=0,lastF=null,pq=0;
var PAGES=[['今日','index.html','高密度晨报'],['武器库','prompts/index.html','Prompt Spec · Skills'],['深解','deep/index.html','报告 · 解剖 · 雷达'],['风向','people/index.html','议题交锋 · Tier1'],['全站存档','archive/index.html','按月/周/类型']];
function hl(t,q){if(!q)return esc(t);var i=t.toLowerCase().indexOf(q.toLowerCase());if(i<0)return esc(t);return esc(t.slice(0,i))+'<mark>'+esc(t.slice(i,i+q.length))+'</mark>'+esc(t.slice(i+q.length))}
function row(t,s,h,ext,k){return {t:t,s:s,h:h,ext:ext,k:k||''}}
function build(){kp=document.createElement('div');kp.className='kov';kp.hidden=true;kp.innerHTML='<div class="kpb" role="dialog" aria-modal="true" aria-label="搜索"><input class="kpq" type="search" placeholder="搜索人物、标签、话题、日期，或在帖子摘录里查找…" aria-label="搜索" autocomplete="off" spellcheck="false"><ul class="kpl" role="listbox" aria-label="结果"></ul><div class="kpf"><span><kbd>↑</kbd><kbd>↓</kbd> 选择</span><span><kbd>↵</kbd> 打开</span><span><kbd>Esc</kbd> 关闭</span></div></div>';document.body.appendChild(kp);kpi=$('.kpq',kp);kpl=$('.kpl',kp);
kp.addEventListener('mousedown',function(ev){if(ev.target===kp)kclose()});kpl.addEventListener('click',function(ev){var li=ev.target.closest('li[data-i]');if(li)pick(+li.dataset.i)});kpl.addEventListener('mousemove',function(ev){var li=ev.target.closest('li[data-i]');if(li&&+li.dataset.i!==act){act=+li.dataset.i;mark()}});
var comp=false;kpi.addEventListener('compositionstart',function(){comp=true});kpi.addEventListener('compositionend',function(){comp=false;act=0;query(kpi.value.trim())});
kpi.addEventListener('input',function(){if(comp)return;act=0;query(kpi.value.trim())});
kpi.addEventListener('keydown',function(ev){if(ev.isComposing||ev.keyCode===229)return;if(ev.key==='ArrowDown'){ev.preventDefault();act=Math.min(items.length-1,act+1);mark()}else if(ev.key==='ArrowUp'){ev.preventDefault();act=Math.max(0,act-1);mark()}else if(ev.key==='Enter'){ev.preventDefault();pick(act)}else if(ev.key==='Escape'){kclose()}else if(ev.key==='Tab'){ev.preventDefault()}})}
function mark(){$$('li[data-i]',kpl).forEach(function(li){var on=+li.dataset.i===act;li.classList.toggle('on',on);li.setAttribute('aria-selected',on);if(on)li.scrollIntoView({block:'nearest'})})}
function paint(q,note){var h='',g='',i=0;items.forEach(function(it){if(it.g&&it.g!==g){g=it.g;h+='<li class="kg" role="presentation">'+esc(g)+'</li>'}h+='<li role="option" data-i="'+i+'" aria-selected="false"><b>'+it.t+'</b><span>'+it.s+'</span><i>'+(it.ext?'↗':'↵')+'</i></li>';i++});
if(note)h+='<li class="kn" role="presentation">'+note+'</li>';kpl.innerHTML=h||'<li class="kn" role="presentation">没有匹配项</li>';mark()}
function mk(arr,g){arr.forEach(function(x){x.g=g});return arr}
function nz(t){return String(t).toLowerCase().normalize('NFKC')}
function query(q){var ql=nz(q),TS=ql.split(/\s+/).filter(Boolean);function hit(h){h=nz(h);return TS.every(function(t){return h.indexOf(t)>=0})}if(!SJ){people().then(function(){query(kpi.value.trim())});if(!q){items=mk(PAGES.map(function(p){return row(esc(p[0]),esc(p[2]),P+p[1])}),'前往');paint('')}return}
items=[];var pp=[],tg=[],tp=[],dy=[],pg=[];
if(!q){items=mk(PAGES.map(function(p){return row(esc(p[0]),esc(p[2]),P+p[1])}),'前往');items=items.concat(mk(SJ.p.slice().sort(function(a,b){return b[7]-a[7]}).slice(0,5).map(function(x){return row(esc(x[2]),'@'+esc(x[1])+' · @'+esc(x[1]),P+'p/'+x[0]+'.html')}),'核心大脑'));paint('');return}
SJ.p.forEach(function(x){var n=nz(x[2]),h=nz(x[1]),sc=n===ql||h===ql?0:n.indexOf(ql)===0||h.indexOf(ql)===0?1:n.indexOf(ql)>=0||h.indexOf(ql)>=0?2:hit(x[2]+' '+x[1]+' '+(x[9]||''))?3:9;if(sc<9)pp.push([sc,-x[7],x])});pp.sort(function(a,b){return a[0]-b[0]||a[1]-b[1]});
items=mk(pp.slice(0,6).map(function(z){var x=z[2];return row(hl(x[2],q),'@'+hl(x[1],q),P+'p/'+x[0]+'.html')}),'人物');
/* FINAL: no legacy domain/trends shortcuts */
var m=q.match(/^(\d{4}-)?(\d{1,2})[-\/.月](\d{1,2})日?$/);if(m){var y=m[1]?m[1].slice(0,4):String(new Date().getFullYear()),k=y+'-'+('0'+m[2]).slice(-2)+'-'+('0'+m[3]).slice(-2);if((SJ.dy||[]).indexOf(k)>=0)dy.push(row(esc(dfull(k)),'当日日报',P+'day/'+k+'.html'));else if(SJ.d.some(function(x){return x[0]===k}))dy.push(row(esc(dfull(k)),'当日全部归档（按重要度）',P+'d/all.html#day='+k))}items=items.concat(mk(dy,'日期'));
var gr=[];(SJ.gr||[]).forEach(function(x){if(gr.length<5&&hit(x[0]+' '+x[1]))gr.push({t:hl(x[0],TS[0]),s:esc(x[2])+(x[1]?' · '+esc(x[1]):''),h:'https://github.com/'+x[0].split('/').map(encodeURIComponent).join('/'),ext:1})});items=items.concat(mk(gr,'Agent 项目'));
PAGES.forEach(function(p){if(hit(p[0]))pg.push(row(hl(p[0],q),esc(p[2]),P+p[1]))});items=items.concat(mk(pg,'页面'));
var gz=[];(SJ.g||[]).forEach(function(x){var u=SJ.M[x[1]]||null;if(u&&hit(x[2]+' '+u[2]+' '+u[1])&&gz.length<5)gz.push({t:hl(x[2].length>46?x[2].slice(0,46)+'…':x[2],TS[0]),s:esc(u[2])+' · '+esc(x[3])+' 日报要点',h:'https://x.com/'+encodeURIComponent(u[1])+'/status/'+encodeURIComponent(x[0]),ext:1})});items=items.concat(mk(gz,'日报要点'));
if(q.length>=2)items.push({g:'帖子',t:'在帖子摘录中搜索「'+esc(q)+'」',s:'按需读取最近 '+SJ.d.length+' 天分片，只搜摘录',h:'',k:'posts',q:q});
paint(q)}
function pick(i){var it=items[i];if(!it)return;if(it.k==='posts'){psearch(it.q);return}if(it.ext){window.open(it.h.replace(/&amp;/g,'&'),'_blank','noopener');return}kclose();location.href=it.h}
function psearch(q){var id=++pq,ql=q.toLowerCase(),days=SJ.d.slice(),hits=[],i=0;items=[];paint(q,'正在搜索帖子摘录… 0 / '+days.length);
(function next(){if(id!==pq)return;if(i>=days.length||hits.length>=30){items=mk(hits.slice(0,30),'帖子');paint(q,hits.length?'共找到 '+hits.length+(hits.length>=30?'+':'')+' 条 · 点击在 X 打开':'最近 '+days.length+' 天的摘录里没有「'+esc(q)+'」');return}
var dd=days[i++];fetch(P+'feed/'+dd[0]+'.json?v='+dd[1]).then(function(r){return r.json()}).then(function(rows){rows.forEach(function(r){var u=SJ.M[r[10]];if(!u)return;if((r[2]+' '+u[2]+' '+u[1]).toLowerCase().indexOf(ql)>=0){var k=r[2].toLowerCase().indexOf(ql),s=Math.max(0,k-18);hits.push({t:esc(u[2])+' <small>'+dfull(dkey(r[1]))+'</small>',s:k>=0?(s?'…':'')+hl(r[2].slice(s,s+90),q):esc(r[2].slice(0,90)),h:'https://x.com/'+u[1]+'/status/'+r[0],ext:1})}});items=mk(hits.slice(0,30),'帖子');paint(q,'正在搜索… '+i+' / '+days.length);setTimeout(next,0)},function(){setTimeout(next,0)})})()}
function kopen(){if(!kp)build();lastF=document.activeElement;kp.hidden=false;document.body.classList.add('kpo');kpi.value='';act=0;query('');kpi.focus()}
function kclose(){if(!kp||kp.hidden)return;pq++;kp.hidden=true;document.body.classList.remove('kpo');if(lastF&&lastF.focus)lastF.focus()}
$$('[data-kp]').forEach(function(b){b.addEventListener('click',kopen)});
var mac=/Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent);$$('.kb kbd').forEach(function(k){k.textContent=mac?'⌘K':'Ctrl K'});
document.addEventListener('keydown',function(ev){var t=ev.target,typing=t&&(t.tagName==='INPUT'||t.tagName==='TEXTAREA'||t.isContentEditable);if((ev.metaKey||ev.ctrlKey)&&ev.key.toLowerCase()==='k'){ev.preventDefault();kp&&!kp.hidden?kclose():kopen()}else if(ev.key==='/'&&!typing&&!ev.metaKey&&!ev.ctrlKey){ev.preventDefault();kopen()}else if(ev.key==='Escape'&&kp&&!kp.hidden)kclose()});

/* UX local-read drawer: scroll-lock · Esc · mobile full */
(function(){
  var drawer=null, lastF=null;
  function ensure(){
    if(drawer) return drawer;
    drawer=document.createElement('div');
    drawer.className='local-drawer'; drawer.hidden=true; drawer.setAttribute('hidden','');
    drawer.innerHTML='<div class="panel" role="dialog" aria-modal="true" aria-label="站内全文"><header><b>站内阅读全文</b><span class="sp"></span><button type="button" class="btn" data-ld-close aria-label="关闭">关闭</button></header><div class="ld-body"></div><p class="ext"></p></div>';
    document.body.appendChild(drawer);
    drawer.addEventListener('click', function(ev){ if(ev.target===drawer) close(); });
    drawer.querySelector('[data-ld-close]').addEventListener('click', close);
    return drawer;
  }
  function close(){
    if(!drawer||drawer.hidden) return;
    drawer.hidden=true; drawer.setAttribute('hidden','');
    document.body.classList.remove('ld-open');
    if(lastF&&lastF.focus) try{lastF.focus()}catch(e){}
  }
  function openFrom(bf, url, trigger){
    var d=ensure();
    lastF=trigger||document.activeElement;
    var body=d.querySelector('.ld-body');
    body.innerHTML='';
    var clone=bf.cloneNode(true);
    clone.hidden=false; clone.removeAttribute('hidden');
    clone.querySelectorAll('.act').forEach(function(a){a.remove()});
    var z=clone.querySelector('.ptz'), o=clone.querySelector('.pto');
    if(z){z.hidden=false;z.removeAttribute('hidden')}
    if(o){o.hidden=true}
    clone.querySelectorAll('[data-ol]').forEach(function(b){
      var on=b.getAttribute('data-ol')==='zh';
      b.classList.toggle('on',on); b.setAttribute('aria-pressed',on?'true':'false');
    });
    body.appendChild(clone);
    var ext=d.querySelector('.ext');
    if(url){ ext.innerHTML=''; var a=document.createElement('a'); a.href=url; a.target='_blank'; a.rel='noopener noreferrer'; a.className='ext'; a.textContent='原始出处 ↗'; ext.appendChild(a);} else ext.textContent='';
    d.hidden=false; d.removeAttribute('hidden');
    document.body.classList.add('ld-open');
    var closeBtn=d.querySelector('[data-ld-close]'); if(closeBtn) closeBtn.focus();
  }
  document.addEventListener('click', function(ev){
    var b=ev.target.closest && ev.target.closest('[data-local-read]');
    if(!b) return;
    ev.preventDefault();
    ev.stopPropagation();
    var id=b.getAttribute('data-local-read')||'';
    var host=b.closest('.slot,.topic-card,.hi-card,.bf,.sec,.prm')||document;
    var bf=null;
    if(id){
      var box=document.getElementById(id);
      if(box){ bf=box.matches('.bf')?box:box.querySelector('.bf.local-read, .bf[data-full], .bf'); }
    }
    if(!bf) bf=host.querySelector('.bf.local-read, .bf[data-full], .bf');
    if(!bf) return;
    openFrom(bf, b.getAttribute('data-src')||'', b);
  });
  document.addEventListener('keydown', function(ev){ if(ev.key==='Escape') close(); });
  window.XH=window.XH||{}; window.XH.closeLocalDrawer=close;
})();

/* UX: 全局展开 Spec/Skills（含报告内嵌卡） */
(function(){
  document.addEventListener('click', function(ev){
    var t=ev.target.closest && ev.target.closest('[data-prm-toggle]');
    if(!t) return;
    ev.preventDefault();
    var card=t.closest('.prm, article.skill, article'); if(!card) return;
    var open=!card.classList.contains('open');
    card.classList.toggle('open', open);
    t.setAttribute('aria-expanded', open?'true':'false');
    t.textContent=open?'收起':'展开';
  });
})();

/* UX: Skill 全文懒加载（assets/skills_full.json） */
(function(){
  var map=null, loading=null, P=(document.documentElement.dataset.p||'');
  function load(){
    if(map) return Promise.resolve(map);
    if(loading) return loading;
    loading=fetch(P+'assets/skills_full.json').then(function(r){return r.json()}).then(function(j){map=j||{}; return map}).catch(function(){map={}; return map});
    return loading;
  }
  function fillPre(card, text){
    var pre=card.querySelector('pre');
    if(pre && text){ pre.textContent=text; card.dataset.fullReady='1'; }
  }
  function fb(text){
    var a=document.createElement('textarea'); a.value=text; a.setAttribute('readonly',''); a.style.cssText='position:fixed;top:-1000px;opacity:0'; document.body.appendChild(a); a.select(); var ok=false; try{ok=document.execCommand('copy')}catch(e){} document.body.removeChild(a); return ok;
  }
  function copyText(btn, full){
    var t=btn.getAttribute('data-l')||'复制全文';
    function done(ok){
      btn.textContent=ok?'已复制 ✓':'复制失败';
      btn.classList.toggle('ok', !!ok);
      clearTimeout(btn._t);
      btn._t=setTimeout(function(){ btn.textContent=t; btn.classList.remove('ok'); }, 1600);
    }
    if(navigator.clipboard&&window.isSecureContext){
      navigator.clipboard.writeText(full).then(function(){done(true)}, function(){done(fb(full))});
    } else done(fb(full));
  }
  document.addEventListener('click', function(ev){
    var copyBtn=ev.target.closest && ev.target.closest('[data-skill-full]');
    if(copyBtn){
      ev.preventDefault(); ev.stopPropagation();
      var id=copyBtn.getAttribute('data-skill-full');
      var card=copyBtn.closest('.prm,article');
      load().then(function(m){
        var full=(m&&m[id])|| (card&&card.querySelector('pre')&&card.querySelector('pre').textContent) || '';
        if(card) fillPre(card, full);
        copyBtn.setAttribute('data-copy', full);
        copyText(copyBtn, full);
      });
      return;
    }
    var ex=ev.target.closest && ev.target.closest('[data-skill-expand]');
    if(ex){
      var id=ex.getAttribute('data-skill-expand');
      var card=ex.closest('.prm,article');
      if(!card || !id) return;
      var willOpen=!card.classList.contains('open');
      if(willOpen){
        load().then(function(m){ if(m&&m[id]) fillPre(card, m[id]); });
      }
    }
  }, true);
})();

/* UX: 风向本周 / 往期议题归档 */
(function(){
  function show(v){
    var week=document.getElementById('wind-week');
    var arch=document.getElementById('wind-archive');
    if(!week&&!arch) return;
    document.querySelectorAll('[data-wind-period]').forEach(function(b){
      var on=b.getAttribute('data-wind-period')===v;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on?'true':'false');
    });
    if(week){ week.hidden = (v!=='week'); if(v==='week') week.removeAttribute('hidden'); else week.setAttribute('hidden',''); }
    if(arch){ arch.hidden = (v!=='archive'); if(v==='archive') arch.removeAttribute('hidden'); else arch.setAttribute('hidden',''); }
    if(v==='archive' && arch){ try{ arch.scrollIntoView({block:'start',behavior:'smooth'}); }catch(e){} }
  }
  document.addEventListener('click', function(ev){
    var b=ev.target.closest && ev.target.closest('[data-wind-period]');
    if(!b) return;
    show(b.getAttribute('data-wind-period')||'week');
  });
})();

/* UX: c 复制当前聚焦武器卡；hash 锚点滚入 */
(function(){
  document.addEventListener('keydown', function(ev){
    var t=ev.target;
    if(!t) return;
    if(t.tagName==='INPUT'||t.tagName==='TEXTAREA'||t.isContentEditable) return;
    if(ev.metaKey||ev.ctrlKey||ev.altKey) return;
    if(ev.key!=='c'&&ev.key!=='C') return;
    var card=(document.activeElement&&document.activeElement.closest)&&document.activeElement.closest('.prm,.skill,.hi-card');
    if(!card) card=document.querySelector('.prm.kbd-on, .prm:focus, .skill:focus');
    if(!card) return;
    var b=card.querySelector('[data-copy],[data-copy-pre]');
    if(!b) return;
    ev.preventDefault();
    b.click();
  });
  function jumpHash(){
    var id=(location.hash||'').replace(/^#/,'');
    if(!id || /[=&]/.test(id)) return;
    var el=document.getElementById(id);
    if(!el) return;
    try{ el.scrollIntoView({block:'start',behavior:'smooth'}); }catch(e){ el.scrollIntoView(true); }
  }
  addEventListener('hashchange', jumpHash);
  if(location.hash) setTimeout(jumpHash, 40);
})();


window.XH={xp:xp,keep:keep,$:$,$$:$$,esc:esc,safeUrl:safeUrl,lnk:lnk,fmt:fmt,dkey:dkey,dlab:dlab,dchip:dchip,dsub:dsub,dfull:dfull,hm:hm,rel:rel,tmh:tmh,sep:sep,relabel:relabel,dinit:dinit,seg:seg,hget:hget,hset:hset,people:people,DRE:DRE,oneOf:oneOf,applyRead:applyRead,P:P,DCT:DCT};
/* <details> 展开行（Top30、Agent 列表行）：拦截原生开合，走同一个 xp() 高度动画；键盘 Enter / Space 触发的也是 click */
document.addEventListener('click',function(ev){var sm=ev.target.closest&&ev.target.closest('summary');if(!sm||ev.target.closest('[data-copy]'))return;var d=sm.parentNode,x=d&&d.querySelector(':scope>.trx');if(!x)return;if(!d.open){d._xa=1;return}ev.preventDefault();if(x._xt)return;xp(x,false,function(){d.open=false;x.hidden=false})});
document.addEventListener('toggle',function(ev){var d=ev.target;if(!d||!d._xa||!d.open)return;d._xa=0;var x=d.querySelector(':scope>.trx');if(x){x.hidden=true;xp(x,true)}},true);   /* 打开走原生开合（WebKit 对 summary 的 preventDefault 不可靠），随后用 xp() 补高度动画 */
/* GitHub 条目（趋势页）：整行按钮展开，详情首次展开时读 assets/gh.json（README 摘要缓存，与 agents.json 同源），只用 textContent */
var GJ=null;function ghfill(g,x){if(x.dataset.ok)return;x.dataset.ok=1;var ul=g.closest('[data-gj]');if(!ul)return;(GJ=GJ||fetch(P+'assets/'+ul.dataset.gj).then(function(r){return r.json()})).then(function(J){var v=J[g.dataset.repo],a=$('.act',x);if(!v)return;function el(t,c,tx){var e=document.createElement(t);e.className=c;e.textContent=tx;x.insertBefore(e,a);return e}
if(v[1])el('p','gzh',v[1]);if(v[0]){el('span','dlab','README 摘要');el('p','grd',v[0])}var mt=[v[3]?'语言 '+v[3]:'','★ '+Number(v[4]||0).toLocaleString('en-US'),'今日 +'+Number(v[5]||0).toLocaleString('en-US'),v[6]!=null?'本周 +'+Number(v[6]).toLocaleString('en-US'):''].filter(Boolean).join(' · ');el('p','gmt',mt);var s=$('.gsum',x);if(s&&(v[1]||v[0])&&!v[2])s.remove()}).catch(function(){x.dataset.ok='';GJ=null})}
document.addEventListener('click',function(ev){var g=ev.target.closest&&ev.target.closest('button.grow');if(!g)return;var li=g.parentNode,x=$('.gxd',li);if(!x||x._xt)return;var on=g.getAttribute('aria-expanded')!=='true';g.setAttribute('aria-expanded',on);li.classList.toggle('open',on);if(on)ghfill(g,x);xp(x,on)});
})();

/* person archive: month filter (moved out of inline <script>, which CSP script-src blocks) */
document.addEventListener('click',function(ev){var b=ev.target.closest&&ev.target.closest('[data-pmonth]');if(!b)return;var feed=document.getElementById('hi-feed');if(!feed)return;var m=b.getAttribute('data-pmonth');document.querySelectorAll('[data-pmonth]').forEach(function(x){var on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on?'true':'false')});feed.querySelectorAll('.hi-card').forEach(function(c){var dm=c.getAttribute('data-month')||'';c.hidden=!(m==='all'||(dm&&dm===m))})});
