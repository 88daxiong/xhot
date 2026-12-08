/* prompts page: status×scene filter, expand, copy via [data-copy] */
(function(){
  var root=document.getElementById('prompts');
  if(!root)return;
  var status='verified', scene='all', kind='prompts';
  function apply(){
    var n=0;
    root.querySelectorAll('.prm-list').forEach(function(list){
      var show=(list.getAttribute('data-kind')||'prompts')===kind;
      list.hidden=!show;
    });
    var sc=root.querySelector('[data-pscene]')&&root.querySelector('.prm-tools .seg:last-child');
    // scene seg only for prompts
    root.querySelectorAll('[data-pscene]').forEach(function(b){b.disabled=(kind==='skills'); b.style.opacity=kind==='skills'?0.45:1});
    root.querySelectorAll('.prm-list:not([hidden]) .prm').forEach(function(el){
      var ok;
      if(kind==='skills'){
        ok=(status==='all'||el.dataset.status===status);
      }else{
        ok=(status==='all'||el.dataset.status===status)&&(scene==='all'||el.dataset.scene===scene);
      }
      el.hidden=!ok; if(ok)n++;
    });
    var c=document.getElementById('prm-cnt'); if(c)c.textContent=n+' 条';
    var empty=document.getElementById('prm-empty'); if(empty)empty.hidden=n>0;
  }
  root.querySelectorAll('[data-pkind]').forEach(function(b){
    b.addEventListener('click',function(){
      kind=b.dataset.pkind;
      root.querySelectorAll('[data-pkind]').forEach(function(x){x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b?'true':'false')});
      if(location.hash==='#skills'&&kind!=='skills'){/* keep */}
      apply();
    });
  });
  if(location.hash==='#skills'){
    kind='skills';
    root.querySelectorAll('[data-pkind]').forEach(function(x){var on=x.dataset.pkind==='skills';x.classList.toggle('on',on);x.setAttribute('aria-pressed',on?'true':'false')});
  }
  root.querySelectorAll('[data-pstatus]').forEach(function(b){
    b.addEventListener('click',function(){
      status=b.dataset.pstatus;
      root.querySelectorAll('[data-pstatus]').forEach(function(x){x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b?'true':'false')});
      apply();
    });
  });
  root.querySelectorAll('[data-pscene]').forEach(function(b){
    b.addEventListener('click',function(){
      scene=b.dataset.pscene;
      root.querySelectorAll('[data-pscene]').forEach(function(x){x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b?'true':'false')});
      apply();
    });
  });
  root.addEventListener('click',function(ev){
    var t=ev.target.closest('[data-prm-toggle]');
    if(!t)return;
    var card=t.closest('.prm'); if(!card)return;
    card.classList.toggle('open');
    t.setAttribute('aria-expanded', card.classList.contains('open')?'true':'false');
    t.textContent=card.classList.contains('open')?'收起':'展开全文';
  });
  apply();
})();

/* V2: Candidate 异步加载 */
(function(){
  var root=document.getElementById('prompts');
  if(!root)return;
  var url=root.getAttribute('data-cand-url');
  var box=root.querySelector('[data-kind="prompts-cand"]');
  var loaded=false, loading=false;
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
  function ensure(cb){
    if(loaded){cb();return}
    if(loading)return;
    if(!url||!box){cb();return}
    loading=true; box.innerHTML='<p class="mu">候选加载中…</p>'; box.hidden=false;
    fetch(url).then(function(r){return r.json()}).then(function(arr){
      box.innerHTML=(arr||[]).map(card).join('')||'<p class="empty">候选池为空。</p>';
      loaded=true; loading=false; cb();
    }).catch(function(){ box.innerHTML='<p class="empty">候选加载失败。</p>'; loading=false; });
  }
  root.addEventListener('click',function(ev){
    var b=ev.target.closest('[data-pstatus]');
    if(!b)return;
    var st=b.getAttribute('data-pstatus');
    if(st==='candidate'||st==='all'){
      ensure(function(){
        var main=root.querySelector('[data-kind="prompts"]');
        if(st==='candidate'){ if(main)main.hidden=true; box.hidden=false; }
        if(st==='all'){ if(main)main.hidden=false; box.hidden=false; }
      });
    } else {
      var main=root.querySelector('[data-kind="prompts"]');
      if(main)main.hidden=false; if(box)box.hidden=true;
    }
  });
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
        navigator.clipboard.writeText(full).then(function(){ b.classList.add('ok'); b.textContent='已复制'; setTimeout(function(){ b.classList.remove('ok'); b.textContent='复制'; }, 1200); });
      }
    });
  }, true);
})();

/* DESKTOP_REWRITE_S2 */
(function(){
  var root=document.getElementById('prompts'); if(!root) return;
  var sc=root.querySelector('[data-scene-filter]');
  var skf=root.querySelector('[data-skill-filter]');
  function kind(k){
    if(sc) sc.hidden = (k==='skills');
    if(skf) skf.hidden = (k!=='skills');
    var st=root.querySelector('.seg[aria-label="状态"]');
    if(st) st.hidden = (k==='skills');
  }
  root.querySelectorAll('[data-pkind]').forEach(function(b){
    b.addEventListener('click', function(){ kind(b.getAttribute('data-pkind')); });
  });
  function skillTag(tag){
    root.querySelectorAll('[data-kind="skills"] .prm.skill').forEach(function(card){
      var t=card.getAttribute('data-skill-tag')||'coding';
      card.hidden = !(tag==='all' || t===tag);
    });
  }
  root.querySelectorAll('[data-pskill]').forEach(function(b){
    b.addEventListener('click', function(){
      root.querySelectorAll('[data-pskill]').forEach(function(x){
        var on=x===b; x.classList.toggle('on',on); x.setAttribute('aria-pressed',on);
      });
      skillTag(b.getAttribute('data-pskill'));
    });
  });
})();
