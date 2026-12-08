/* V2 深解 Tab + 风向议题键盘 */
(function(){
  function $(s,r){return (r||document).querySelector(s)}
  function $$(s,r){return [].slice.call((r||document).querySelectorAll(s))}
  var root=$('[data-deep-root]');
  if(root){
    var tabs=$$('[data-deep]',root);
    var panels=$$('[data-panel]',root);
    function show(name){
      tabs.forEach(function(b){var on=b.getAttribute('data-deep')===name;b.classList.toggle('on',on);b.setAttribute('aria-selected',on?'true':'false')});
      panels.forEach(function(p){p.hidden=p.getAttribute('data-panel')!==name});
      try{history.replaceState(null,'','#'+name)}catch(e){}
    }
    tabs.forEach(function(b){b.addEventListener('click',function(){show(b.getAttribute('data-deep'))})});
    var h=(location.hash||'').replace(/^#/,'');
    if(h==='anatomy'||h==='radar'||h==='reports')show(h);
    else show('reports');
  }
  // j/k focus for topic/deep cards
  var cards=$$('.topic-card, .deep-card, .brain-card, .slot, .prm');
  if(!cards.length)return;
  var i=-1;
  function mark(n){
    if(i>=0&&cards[i])cards[i].classList.remove('kbd-on');
    i=(n+cards.length)%cards.length;
    cards[i].classList.add('kbd-on');
    cards[i].focus({preventScroll:false});
    cards[i].scrollIntoView({block:'nearest'});
  }
  document.addEventListener('keydown',function(ev){
    if(ev.target && /input|textarea|select/i.test(ev.target.tagName))return;
    if(ev.key==='j'){ev.preventDefault();mark(i<0?0:i+1)}
    if(ev.key==='k'){ev.preventDefault();mark(i<0?0:i-1)}
  });
})();
