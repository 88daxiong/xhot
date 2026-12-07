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
