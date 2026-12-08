/* FINAL prompts: Spec / Skills / Candidate 独立容器 + 请求版本号防覆盖 */
(function(){
  var root=document.getElementById('prompts');
  if(!root)return;
  var state={kind:'prompts', status:'verified', scene:'all', skill:'all', req:0};
  var lists={
    prompts: root.querySelector('[data-kind="prompts"]'),
    skills: root.querySelector('[data-kind="skills"]'),
    cand: root.querySelector('[data-kind="prompts-cand"]')
  };
  var candUrl=root.getAttribute('data-cand-url');
  var candLoaded=false, candLoading=false;

  function esc(s){return String(s||'').replace(/[&<>"']/g,function(c){return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]})}

  function card(pr){
    var st=pr.status||'candidate', sc=pr.scene||'agent_system', body=pr.body||'';
    var trig=pr.trigger?('<p class="trig"><b>何时用</b> · '+esc(pr.trigger)+'</p>'):'';
    var pit=pr.pitfall?('<p class="pit"><b>常见踩坑</b> · '+esc(pr.pitfall)+'</p>'):'';
    return '<article class="prm" data-status="'+esc(st)+'" data-scene="'+esc(sc)+'" data-id="'+esc(pr.id||'')+'" tabindex="-1">'
      +'<button class="btn cpb cpy-corner" type="button" data-copy="'+esc(body)+'" data-l="复制">复制</button>'
      +'<div class="prm-top"><h3>'+esc(pr.title||pr.id||'')+'</h3></div>'
      +'<p class="mech">'+esc(pr.mechanism||'')+'</p>'+trig+pit
      +'<div class="prm-pre-wrap"><pre>'+esc(body)+'</pre></div>'
      +'<div class="act"><button class="btn" type="button" data-prm-toggle aria-expanded="false">展开</button></div>'
      +'<div class="meta">'+esc(sc)+' · '+esc(st)+'</div></article>';
  }

  function showList(which){
    Object.keys(lists).forEach(function(k){
      var el=lists[k]; if(!el)return;
      el.hidden = (k!==which);
      if(k!==which) el.setAttribute('hidden',''); else el.removeAttribute('hidden');
    });
  }

  function filterVisible(){
    if(state.status==='all' && state.kind==='prompts'){
      if(lists.prompts){lists.prompts.hidden=false;lists.prompts.removeAttribute('hidden')}
      if(lists.cand){lists.cand.hidden=false;lists.cand.removeAttribute('hidden')}
      if(lists.skills){lists.skills.hidden=true;lists.skills.setAttribute('hidden','')}
    } else {
      showList(state.kind==='skills'?'skills':(state.status==='candidate'?'cand':'prompts'));
    }
    var n=0;
    var nodes=[];
    if(state.kind==='skills'){
      nodes=root.querySelectorAll('[data-kind="skills"] .prm, [data-kind="skills"] .sk-card, [data-kind="skills"] article');
    } else if(state.status==='candidate'){
      nodes=root.querySelectorAll('[data-kind="prompts-cand"] .prm');
    } else if(state.status==='all'){
      nodes=root.querySelectorAll('[data-kind="prompts"] .prm, [data-kind="prompts-cand"] .prm');
    } else {
      nodes=root.querySelectorAll('[data-kind="prompts"] .prm');
    }
    nodes.forEach(function(el){
      var ok=true;
      if(state.kind==='skills'){
        var tag=el.getAttribute('data-skill')||el.dataset.skill||'';
        ok=(state.skill==='all'||tag===state.skill||!tag);
      } else if(state.status==='verified' || state.status==='candidate'){
        ok=(el.dataset.status===state.status || (state.status==='verified' && (el.dataset.status||'verified')==='verified'));
        if(ok && state.scene!=='all') ok=(el.dataset.scene===state.scene);
      } else {
        if(state.scene!=='all') ok=(el.dataset.scene===state.scene);
      }
      el.hidden=!ok;
      if(ok) n++;
    });
    var c=document.getElementById('prm-cnt'); if(c)c.textContent=n+' 条';
    var empty=document.getElementById('prm-empty'); if(empty)empty.hidden=n>0;
  }

  function setSeg(sel, attr, val){
    root.querySelectorAll(sel).forEach(function(b){
      var on=(b.getAttribute(attr)===val);
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on?'true':'false');
    });
  }

  function syncFiltersUI(){
    var sc=root.querySelector('[data-scene-filter]');
    var sk=root.querySelector('[data-skill-filter]');
    if(sc) sc.hidden = (state.kind!=='prompts');
    if(sk) sk.hidden = (state.kind!=='skills');
    root.querySelectorAll('[data-pstatus]').forEach(function(b){
      b.disabled = (state.kind==='skills');
      b.style.opacity = state.kind==='skills' ? 0.4 : 1;
    });
  }

  function ensureCand(cb){
    var my=++state.req;
    if(candLoaded){ if(my===state.req) cb(); return; }
    if(!lists.cand || !candUrl){ cb(); return; }
    if(candLoading){ var t=setInterval(function(){ if(candLoaded||!candLoading){ clearInterval(t); if(my===state.req) cb(); } },40); return; }
    candLoading=true;
    lists.cand.innerHTML='<p class="mu">候选加载中…</p>';
    lists.cand.hidden=false;
    fetch(candUrl).then(function(r){return r.json()}).then(function(arr){
      if(my!==state.req){ candLoading=false; return; }
      lists.cand.innerHTML=(arr||[]).map(card).join('')||'<p class="empty">候选池为空。</p>';
      candLoaded=true; candLoading=false; cb();
    }).catch(function(){
      if(my!==state.req){ candLoading=false; return; }
      lists.cand.innerHTML='<p class="empty">候选加载失败。</p>';
      candLoading=false; cb();
    });
  }

  function apply(){
    syncFiltersUI();
    setSeg('[data-pkind]','data-pkind', state.kind);
    if(state.kind==='prompts'){
      setSeg('[data-pstatus]','data-pstatus', state.status);
      setSeg('[data-pscene]','data-pscene', state.scene);
      if(state.status==='candidate' || state.status==='all'){
        ensureCand(function(){ if(state.kind==='prompts') filterVisible(); });
      } else {
        filterVisible();
      }
    } else {
      setSeg('[data-pskill]','data-pskill', state.skill);
      filterVisible();
    }
  }

  root.querySelectorAll('[data-pkind]').forEach(function(b){
    b.addEventListener('click', function(){
      state.kind=b.getAttribute('data-pkind')||'prompts';
      if(state.kind==='skills'){ state.status='verified'; }
      apply();
    });
  });
  root.querySelectorAll('[data-pstatus]').forEach(function(b){
    b.addEventListener('click', function(){
      if(state.kind!=='prompts') return;
      state.status=b.getAttribute('data-pstatus')||'verified';
      apply();
    });
  });
  root.querySelectorAll('[data-pscene]').forEach(function(b){
    b.addEventListener('click', function(){
      state.scene=b.getAttribute('data-pscene')||'all';
      apply();
    });
  });
  root.querySelectorAll('[data-pskill]').forEach(function(b){
    b.addEventListener('click', function(){
      state.skill=b.getAttribute('data-pskill')||'all';
      apply();
    });
  });
  root.addEventListener('click', function(ev){
    var t=ev.target.closest('[data-prm-toggle]');
    if(!t) return;
    var card=t.closest('.prm, article'); if(!card) return;
    card.classList.toggle('open');
    var open=card.classList.contains('open');
    t.setAttribute('aria-expanded', open?'true':'false');
    t.textContent=open?'收起':'展开';
  });

  if(location.hash==='#skills'){ state.kind='skills'; }
  apply();
})();

(function(){
  var map=null, loading=null;
  function loadMap(){
    if(map) return Promise.resolve(map);
    if(loading) return loading;
    var root=document.getElementById('prompts');
    var base=(root && root.getAttribute('data-cand-url')||'assets/prompts_candidate.json').replace('prompts_candidate','prompts_verified');
    loading=fetch(base).then(function(r){return r.json()}).then(function(arr){
      map={}; (arr||[]).forEach(function(x){ if(x && x.id) map[x.id]=x.body||''; });
      return map;
    }).catch(function(){ map={}; return map; });
    return loading;
  }
  document.addEventListener('click', function(ev){
    var b=ev.target.closest && ev.target.closest('.cpb[data-full-id]');
    if(!b) return;
    var id=b.getAttribute('data-full-id');
    if(!id) return;
    ev.preventDefault();
    loadMap().then(function(m){
      var full=m[id] || b.getAttribute('data-copy') || '';
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(full).then(function(){
          var old=b.textContent; b.textContent='已复制'; setTimeout(function(){b.textContent=old},1200);
        });
      }
    });
  });
})();
