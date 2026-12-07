/* prompts page: status×scene filter, expand, copy via [data-copy] */
(function(){
  var root=document.getElementById('prompts');
  if(!root)return;
  var status='verified', scene='all';
  function apply(){
    var n=0;
    root.querySelectorAll('.prm').forEach(function(el){
      var ok=(status==='all'||el.dataset.status===status)&&(scene==='all'||el.dataset.scene===scene);
      el.hidden=!ok; if(ok)n++;
    });
    var c=document.getElementById('prm-cnt'); if(c)c.textContent=n+' 条';
    var empty=document.getElementById('prm-empty'); if(empty)empty.hidden=n>0;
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
    t.textContent=card.classList.contains('open')?'收起':'展开';
  });
  apply();
})();
