(function(){
  var doc = document.documentElement;
  var pref = doc.getAttribute('data-prefix') || '';

  var THEME_SVG = {
    light: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>',
    dark: '<svg viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
    auto: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 3v18a9 9 0 0 0 0-18z" fill="currentColor" stroke="none" opacity=".35"/></svg>'
  };

  function esc(s){
    return String(s||'').replace(/[&<>"]/g,function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];
    });
  }

  // Apple-style floating Toast (zero button-width jitter on copy)
  var toastEl = null, toastTimer = null;
  function showToast(msg){
    if(!toastEl){
      toastEl = document.createElement('div');
      toastEl.className = 'toast';
      toastEl.setAttribute('role', 'status');
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function(){ toastEl.classList.remove('show'); }, 1500);
  }

  // Lightweight safe Markdown renderer (supports tables, blockquotes, links, lists, code)
  function inlineMd(s){
    return esc(s)
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  }
  function splitRow(ln){
    return ln.replace(/^\|/, '').replace(/\|$/, '').split('|').map(function(c){ return c.trim(); });
  }
  function renderMd(md){
    var lines = String(md||'').replace(/\r\n/g,'\n').split('\n');
    var out = [], inCode = false, codeBuf = [], listTag = '';
    function closeList(){ if(listTag){ out.push('</'+listTag+'>'); listTag = ''; } }
    for(var i=0;i<lines.length;i++){
      var ln = lines[i];
      if(/^```/.test(ln.trim())){
        closeList();
        if(!inCode){ inCode = true; codeBuf = []; }
        else { out.push('<pre><code>'+esc(codeBuf.join('\n'))+'</code></pre>'); inCode = false; }
        continue;
      }
      if(inCode){ codeBuf.push(ln); continue; }
      var t = ln.trim();
      if(!t || t === '---'){ closeList(); continue; }
      if(t.indexOf('|') >= 0 && i + 1 < lines.length && /^\|?[\s:-]+\|[\s|:-]+$/.test(lines[i+1].trim())){
        closeList();
        var ths = splitRow(t).map(function(c){ return '<th>'+inlineMd(c)+'</th>'; }).join('');
        var rows = [];
        i += 2;
        while(i < lines.length && lines[i].trim().indexOf('|') >= 0){
          rows.push('<tr>'+splitRow(lines[i].trim()).map(function(c){ return '<td>'+inlineMd(c)+'</td>'; }).join('')+'</tr>');
          i++;
        }
        i--;
        out.push('<table><thead><tr>'+ths+'</tr></thead><tbody>'+rows.join('')+'</tbody></table>');
        continue;
      }
      if(/^>\s?/.test(t)){ closeList(); out.push('<blockquote>'+inlineMd(t.replace(/^>\s?/,''))+'</blockquote>'); continue; }
      var mh = t.match(/^(#{1,3})\s+(.+)$/);
      if(mh){ closeList(); var lv = mh[1].length; out.push('<h'+lv+'>'+inlineMd(mh[2])+'</h'+lv+'>'); continue; }
      var mu = t.match(/^[-*]\s+(.+)$/);
      if(mu){ if(listTag !== 'ul'){ closeList(); out.push('<ul>'); listTag = 'ul'; } out.push('<li>'+inlineMd(mu[1])+'</li>'); continue; }
      var mo = t.match(/^\d+[.)]\s+(.+)$/);
      if(mo){ if(listTag !== 'ol'){ closeList(); out.push('<ol>'); listTag = 'ol'; } out.push('<li>'+inlineMd(mo[1])+'</li>'); continue; }
      closeList();
      out.push('<p>'+inlineMd(t)+'</p>');
    }
    if(inCode) out.push('<pre><code>'+esc(codeBuf.join('\n'))+'</code></pre>');
    closeList();
    return out.join('');
  }

  // 1. Theme & Font controls
  function applyTheme(mode){
    try{ localStorage.setItem('xhot-theme', mode); }catch(e){}
    doc.setAttribute('data-pref', mode);
    var actual = mode === 'auto' ? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : mode;
    doc.setAttribute('data-theme', actual);
    var btn = document.getElementById('themeBtn');
    if(btn){
      btn.innerHTML = THEME_SVG[mode] || THEME_SVG.auto;
      btn.setAttribute('title', '主题：' + (mode==='light'?'浅色':mode==='dark'?'深色':'跟随系统'));
    }
  }
  function applyFont(sz){
    try{ localStorage.setItem('xhot-font', sz); }catch(e){}
    if(sz === 'lg') doc.setAttribute('data-font','lg'); else doc.removeAttribute('data-font');
    var btn = document.getElementById('fontBtn');
    if(btn) btn.textContent = sz === 'lg' ? 'A-' : 'A+';
  }
  var themeBtn = document.getElementById('themeBtn');
  if(themeBtn){
    applyTheme(doc.getAttribute('data-pref') || 'auto');
    themeBtn.addEventListener('click', function(){
      var order = ['light','dark','auto'];
      applyTheme(order[(order.indexOf(doc.getAttribute('data-pref')||'auto')+1)%3]);
    });
  }
  var fontBtn = document.getElementById('fontBtn');
  if(fontBtn){
    fontBtn.textContent = doc.getAttribute('data-font') === 'lg' ? 'A-' : 'A+';
    fontBtn.addEventListener('click', function(){
      applyFont(doc.getAttribute('data-font') === 'lg' ? 'md' : 'lg');
    });
  }

  // Reading progress hairline on prose pages + Back-to-top button
  var proseEl = document.querySelector('.prose');
  var bar = null;
  if(proseEl){
    bar = document.createElement('div');
    bar.className = 'read-bar';
    document.body.appendChild(bar);
  }
  var topBtn = document.createElement('button');
  topBtn.type = 'button';
  topBtn.className = 'to-top';
  topBtn.setAttribute('aria-label', '返回顶部');
  topBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 15-6-6-6 6"/></svg>';
  topBtn.addEventListener('click', function(){ window.scrollTo({ top: 0, behavior: 'smooth' }); });
  document.body.appendChild(topBtn);
  var scrollTick = false;
  window.addEventListener('scroll', function(){
    if(scrollTick) return;
    scrollTick = true;
    requestAnimationFrame(function(){
      scrollTick = false;
      var y = window.scrollY || 0;
      if(bar){
        var max = document.documentElement.scrollHeight - window.innerHeight;
        var ratio = max > 40 ? Math.min(1, Math.max(0, y / max)) : 0;
        bar.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
      }
      topBtn.classList.toggle('show', y > 480);
    });
  }, { passive: true });

  // Reader modal with [排版阅读 | 原始 Markdown] switcher
  var skillOpenSeq = 0;
  var readerModal = document.getElementById('readerModal');
  var readerTitle = document.getElementById('readerTitle');
  var readerBody = document.getElementById('readerBody');
  var readerCopy = document.getElementById('readerCopy');
  var activeRawText = '';
  var activeSlug = 'skill';
  var activeStage = '';
  var activeHost = 'claude';
  var savedScrollY = 0;
  var scrollLocked = false;
  function lockScroll(){
    if(scrollLocked) return;
    scrollLocked = true;
    savedScrollY = window.scrollY || 0;
    document.body.classList.add('modal-open');
    document.body.style.top = (-savedScrollY) + 'px';
  }
  function unlockScroll(){
    if(!scrollLocked) return;
    if((readerModal && !readerModal.hidden) || (modal && !modal.hidden)) return;
    scrollLocked = false;
    document.body.classList.remove('modal-open');
    document.body.style.top = '';
    window.scrollTo(0, savedScrollY);
  }
  function hostPath(host, slug){
    var s = String(slug || 'custom-skill').toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^-|-$/g, '') || 'custom-skill';
    if(host === 'codex') return '.codex/skills/' + s + '/SKILL.md';
    if(host === 'cursor') return '.cursor/rules/' + s + '.mdc';
    return '.claude/skills/' + s + '/SKILL.md';
  }
  function splitSkillUsage(md, slug, host, explicitStage){
    var sections = {};
    var cur = 'overview';
    sections[cur] = [];
    String(md || '').split('\n').forEach(function(line){
      var m = line.match(/^#{1,3}\s+(.+)$/);
      if(m){
        cur = m[1].trim().toLowerCase();
        if(!sections[cur]) sections[cur] = [];
      } else {
        sections[cur].push(line);
      }
    });
    function pick(kws){
      var keys = Object.keys(sections);
      for(var i = 0; i < keys.length; i++){
        for(var j = 0; j < kws.length; j++){
          if(keys[i].indexOf(kws[j]) >= 0){
            var txt = sections[keys[i]].join('\n').trim();
            if(txt) return txt;
          }
        }
      }
      return '';
    }
    var trigger = pick(['when to use', 'trigger', '适用', '触发', '场景']) || '当任务涉及该规范对应的工程决策、代码审查或长程上下文约束时显式调用。';
    var prereq = pick(['input', 'prereq', 'context', '依赖', '输入', '前置', '约束', 'policy']) || ('目标宿主：' + host.toUpperCase() + '；目录可写（' + hostPath(host, slug) + '）；提供当前仓库路径与验收标准。');
    var refs = [];
    var seen = {};
    (String(md || '').match(/(?:references|scripts|assets|templates)\/[\w.\-\/]+|[\w.\-]+\.(?:md|mdc|py|sh|json)/gi) || []).forEach(function(f){
      var k = f.trim();
      if(k && !seen[k] && refs.length < 16){ seen[k] = 1; refs.push(k); }
    });
    var tree = [hostPath(host, slug)].concat(refs.filter(function(r){ return r !== 'SKILL.md'; }));
    var stage = explicitStage || (
      /clarif|brain|plan|spec|prd|leader|hv|mattpocock|需求|规划|澄清|任务书|研究/i.test(slug)
        ? '需求澄清与规划'
        : (/memory|context|handoff|icm|rag|recall|记忆|上下文|交接/i.test(slug)
          ? '记忆与上下文'
          : (/review|policy|eval|cite|audit|guard|debug|verify|tdd|审查|门禁|评测|校验|调试/i.test(slug)
            ? '代码审查与门禁'
            : '编码实现'))
    );
    var minCall = '请按 `' + hostPath(host, slug) + '` 执行当前任务：先输出触发判定与前置检查，再给出最小改动方案与验证命令。';
    return { stage: stage, trigger: trigger, prereq: prereq, minCall: minCall, tree: tree };
  }
  function openReader(title, tplEl, slug, stage){
    if(!readerModal || !tplEl) return;
    activeSlug = slug || title || 'custom-skill';
    activeStage = stage || '';
    if(readerTitle) readerTitle.textContent = title || '详情';
    var rawPres = tplEl.content ? Array.from(tplEl.content.querySelectorAll('pre')) : [];
    var hasMulti = tplEl.content && tplEl.content.querySelector('.file-tabs');
    if(!hasMulti && rawPres.length === 1){
      activeRawText = rawPres[0].textContent || '';
      var metaHtml = '';
      Array.from(tplEl.content.children).forEach(function(ch){
        if(ch.tagName !== 'PRE') metaHtml += ch.outerHTML;
      });
      var hp = hostPath(activeHost, activeSlug);
      var parsed = splitSkillUsage(activeRawText, activeSlug, activeHost, activeStage);
      var treeHtml = parsed.tree.map(function(item){ return '<li><code>' + esc(item) + '</code></li>'; }).join('');
      readerBody.innerHTML =
        '<div class="use-bar">'
        + '<div class="actions">'
        + '<div class="seg sm">'
        + '<button type="button" class="on" data-md-mode="rich">按使用查看</button>'
        + '<button type="button" data-md-mode="raw">原始 Markdown</button>'
        + '</div>'
        + '<div class="seg sm" aria-label="目标工具">'
        + '<button type="button"'+(activeHost==='claude'?' class="on"':'')+' data-host-btn="claude">Claude Code</button>'
        + '<button type="button"'+(activeHost==='codex'?' class="on"':'')+' data-host-btn="codex">Codex</button>'
        + '<button type="button"'+(activeHost==='cursor'?' class="on"':'')+' data-host-btn="cursor">Cursor</button>'
        + '</div></div>'
        + '<div class="actions"><span>使用环节：<code>' + esc(parsed.stage) + '</code> · 落盘：<code id="hostPathLbl">' + esc(hp) + '</code></span>'
        + '<button type="button" class="btn accent sm" data-copy-install>复制写入命令</button></div>'
        + '</div>'
        + metaHtml
        + '<div class="md-view" data-md-pane="rich">'
        + '<h3>1. 触发场景</h3><p>' + esc(parsed.trigger) + '</p>'
        + '<h3>2. 输入 / 前置条件</h3><p id="prereqTxt">' + esc(parsed.prereq) + '</p>'
        + '<h3>3. 最小调用示例</h3><pre class="excerpt code" id="minCallPre">' + esc(parsed.minCall) + '</pre>'
        + '<h3>4. 完整 SKILL.md 与 reference 文件树</h3><ul>'
        + parsed.tree.map(function(item, idx){ return '<li><code' + (idx === 0 ? ' id="treeRootLbl"' : '') + '>' + esc(item) + '</code></li>'; }).join('')
        + '</ul>'
        + '<details class="deep" data-lazy-md="1"><summary>展开完整 SKILL.md 原文</summary><div class="deep-body"></div></details>'
        + '</div>'
        + '<pre class="excerpt code" data-md-pane="raw" data-lazy-raw="1" hidden></pre>';
    } else {
      readerBody.innerHTML = tplEl.innerHTML;
      var firstPre = readerBody.querySelector('pre');
      activeRawText = firstPre ? firstPre.textContent : readerBody.textContent;
    }
    readerBody.scrollTop = 0;
    readerModal.hidden = false;
    lockScroll();
  }
  function closeReader(){
    if(!readerModal || readerModal.hidden) return;
    skillOpenSeq++;
    readerModal.hidden = true;
    unlockScroll();
  }
  if(readerModal){
    readerModal.addEventListener('click', function(e){
      if(e.target === readerModal || e.target.closest('[data-reader-close]')) closeReader();
    });
  }
  if(readerCopy){
    readerCopy.addEventListener('click', function(){
      var visRaw = readerBody ? Array.from(readerBody.querySelectorAll('pre[data-file-pane]')).find(function(p){ return !p.hidden; }) : null;
      var txt = visRaw ? visRaw.textContent : activeRawText;
      if(txt && navigator.clipboard){
        navigator.clipboard.writeText(txt).then(function(){
          readerCopy.classList.add('copied');
          showToast('已复制全文到剪贴板');
          setTimeout(function(){ readerCopy.classList.remove('copied'); }, 1200);
        }).catch(function(){});
      }
    });
  }

  // 阅读层里「展开完整 SKILL.md 原文」首次展开时才渲染 Markdown，避免打开阅读层时提前渲染整篇
  document.addEventListener('toggle', function(e){
    var d = e.target;
    if(!d || !d.matches || !d.matches('details.deep[data-lazy-md]') || !d.open) return;
    var body = d.querySelector('.deep-body');
    if(body) body.innerHTML = renderMd(activeRawText);
    d.removeAttribute('data-lazy-md');
  }, true);

  // 页面空闲时预取 Skill 全文，首次点「使用 / 阅读」不必等网络
  if(document.querySelector('[data-skill-key]')){
    var prefetchSkills = function(){
      if(window.__xhotSkillsFull) return;
      fetch(pref + 'assets/skills_full.json').then(function(r){ return r.json(); }).then(function(d){
        if(!window.__xhotSkillsFull) window.__xhotSkillsFull = d || {};
      }).catch(function(){});
    };
    if(window.requestIdleCallback) requestIdleCallback(prefetchSkills, { timeout: 2500 });
    else setTimeout(prefetchSkills, 800);
  }

  // 2. Unified Click Delegation
  document.addEventListener('click', function(e){
    var mdBtn = e.target.closest('[data-md-mode]');
    if(mdBtn && readerBody){
      var mode = mdBtn.getAttribute('data-md-mode');
      readerBody.querySelectorAll('[data-md-mode]').forEach(function(b){ b.classList.toggle('on', b === mdBtn); });
      readerBody.querySelectorAll('[data-md-pane]').forEach(function(p){
        if(mode === 'raw' && p.getAttribute('data-md-pane') === 'raw' && p.hasAttribute('data-lazy-raw')){
          p.textContent = activeRawText;
          p.removeAttribute('data-lazy-raw');
        }
        p.hidden = p.getAttribute('data-md-pane') !== mode;
      });
      return;
    }
    var hBtn = e.target.closest('[data-host-btn]');
    if(hBtn && readerBody){
      activeHost = hBtn.getAttribute('data-host-btn');
      readerBody.querySelectorAll('[data-host-btn]').forEach(function(b){ b.classList.toggle('on', b === hBtn); });
      var nextHp = hostPath(activeHost, activeSlug);
      var lbl = document.getElementById('hostPathLbl');
      if(lbl) lbl.textContent = nextHp;
      var treeRoot = document.getElementById('treeRootLbl');
      if(treeRoot) treeRoot.textContent = nextHp;
      var refreshed = splitSkillUsage(activeRawText, activeSlug, activeHost, activeStage);
      var callPre = document.getElementById('minCallPre');
      if(callPre) callPre.textContent = refreshed.minCall;
      var preTxt = document.getElementById('prereqTxt');
      if(preTxt) preTxt.textContent = refreshed.prereq;
      return;
    }
    var instBtn = e.target.closest('[data-copy-install]');
    if(instBtn && activeRawText && navigator.clipboard){
      var targetPath = hostPath(activeHost, activeSlug);
      var dir = targetPath.slice(0, targetPath.lastIndexOf('/'));
      var cmd = "mkdir -p " + dir + " && cat <<'XHOT_EOF' > " + targetPath + "\n" + activeRawText.trim() + "\nXHOT_EOF";
      navigator.clipboard.writeText(cmd).then(function(){
        showToast('已复制写入命令 → ' + targetPath);
      }).catch(function(){});
      return;
    }
    var skillsFullCache = window.__xhotSkillsFull || null;
    function withSkillsFull(cb){
      if(skillsFullCache){ cb(skillsFullCache); return; }
      var pref = document.documentElement.getAttribute('data-prefix') || '';
      fetch(pref + 'assets/skills_full.json').then(function(r){ return r.json(); }).then(function(d){
        skillsFullCache = window.__xhotSkillsFull = d || {};
        cb(skillsFullCache);
      }).catch(function(){ showToast('加载全文失败，请重试'); });
    }
    var rdrSkill = e.target.closest('[data-skill-key]');
    if(rdrSkill){
      var skKey = rdrSkill.getAttribute('data-skill-key');
      if(rdrSkill.hasAttribute('data-copy-skill')){
        withSkillsFull(function(map){
          var txt = map[skKey] || '';
          if(txt && navigator.clipboard){
            navigator.clipboard.writeText(txt).then(function(){ showToast('已复制完整 SKILL.md'); }).catch(function(){});
          }
        });
        return;
      }
      var skTitle = rdrSkill.getAttribute('data-read-title') || skKey;
      var skSlug = rdrSkill.getAttribute('data-read-slug') || skKey;
      var skStage = rdrSkill.getAttribute('data-read-stage') || '';
      var fillSkill = function(map){
        var txt = map[skKey] || '';
        var fakeTpl = document.createElement('template');
        fakeTpl.innerHTML = '<pre class="excerpt code">' + esc(txt) + '</pre>';
        openReader(skTitle, fakeTpl, skSlug, skStage);
      };
      var cachedSkills = window.__xhotSkillsFull;
      if(cachedSkills){
        fillSkill(cachedSkills);
      } else {
        // 全文还没到：先立刻打开阅读层并提示加载，到达后再填入，避免点击后看起来没反应
        skillOpenSeq++;
        var mySeq = skillOpenSeq;
        if(readerModal && readerBody){
          if(readerTitle) readerTitle.textContent = skTitle;
          readerBody.innerHTML = '<p class="kv-note" data-skill-loading>正在加载全文…</p>';
          readerBody.scrollTop = 0;
          readerModal.hidden = false;
          lockScroll();
        }
        withSkillsFull(function(map){
          if(mySeq !== skillOpenSeq) return;
          if(readerModal && readerModal.hidden) return;
          fillSkill(map);
        });
      }
      return;
    }
    var rdr = e.target.closest('[data-read-id]');
    if(rdr){
      var tpl = document.getElementById(rdr.getAttribute('data-read-id'));
      openReader(rdr.getAttribute('data-read-title') || '完整内容', tpl, rdr.getAttribute('data-read-slug') || '', rdr.getAttribute('data-read-stage') || '');
      return;
    }
    var tgl = e.target.closest('[data-toggle]');
    if(tgl){
      var el = document.getElementById(tgl.getAttribute('data-toggle'));
      if(el){
        var open = el.classList.toggle('open');
        tgl.setAttribute('aria-expanded', open ? 'true' : 'false');
        tgl.textContent = open ? (tgl.getAttribute('data-open') || '收起') : (tgl.getAttribute('data-close') || '展开');
      }
      return;
    }
    var clp = e.target.closest('[data-unclamp]');
    if(clp){
      var box = clp.closest('.orig-box');
      var target = document.getElementById(clp.getAttribute('data-unclamp'));
      var panes = box ? Array.from(box.querySelectorAll('.orig-txt')) : (target ? [target] : []);
      if(panes.length){
        var isExpanded = clp.getAttribute('aria-expanded') === 'true' || !panes[0].classList.contains('clamp');
        var nextExpanded = !isExpanded;
        panes.forEach(function(p){ p.classList.toggle('clamp', !nextExpanded); });
        clp.setAttribute('aria-expanded', nextExpanded ? 'true' : 'false');
        clp.textContent = nextExpanded ? '收起' : '展开全部';
      }
      return;
    }
    var lb = e.target.closest('[data-lang-btn]');
    if(lb){
      var box = lb.closest('.orig-box') || lb.closest('.quote-block') || lb.closest('.drawer-body') || lb.closest('.feed-row');
      var lang = lb.getAttribute('data-lang-btn');
      if(box){
        box.querySelectorAll('[data-lang-btn]').forEach(function(b){ b.classList.toggle('on', b === lb); });
        box.querySelectorAll('[data-lang-pane]').forEach(function(p){ p.hidden = p.getAttribute('data-lang-pane') !== lang; });
      }
      return;
    }
    var prmTgl = e.target.closest('[data-prm-toggle]');
    if(prmTgl){
      var card = prmTgl.closest('.prm');
      if(card){
        var isOpen = card.classList.toggle('open');
        prmTgl.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        prmTgl.textContent = isOpen ? '收起' : '展开';
      }
      return;
    }
    var srcTgl = e.target.closest('[data-src-toggle]');
    if(srcTgl){
      var cid = srcTgl.getAttribute('aria-controls');
      var pv = cid ? document.getElementById(cid) : null;
      if(pv){
        var show = pv.hidden;
        pv.hidden = !show;
        srcTgl.setAttribute('aria-expanded', show ? 'true' : 'false');
      }
      return;
    }
    var anat = e.target.closest('[data-anat-view]');
    if(anat){
      var amode = anat.getAttribute('data-anat-view');
      document.querySelectorAll('[data-anat-view]').forEach(function(b){
        var on = b === anat;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      var deepEl = document.getElementById('deep');
      if(deepEl){
        if(amode === 'deep'){
          deepEl.setAttribute('open', '');
          deepEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        } else {
          deepEl.removeAttribute('open');
        }
      }
      return;
    }
    var ftab = e.target.closest('[data-file-tab]');
    if(ftab){
      var wrap = ftab.closest('.reader-body') || ftab.closest('.drawer-body');
      var idx = ftab.getAttribute('data-file-tab');
      if(wrap){
        wrap.querySelectorAll('[data-file-tab]').forEach(function(b){ b.classList.toggle('on', b === ftab); });
        wrap.querySelectorAll('[data-file-pane]').forEach(function(p){ p.hidden = p.getAttribute('data-file-pane') !== idx; });
      }
      return;
    }
    var cp = e.target.closest('[data-copy],[data-copy-id]');
    if(cp){
      var txt = cp.getAttribute('data-copy');
      if(!txt){
        var src = document.getElementById(cp.getAttribute('data-copy-id'));
        txt = src ? (src.content && src.content.querySelector('pre') ? src.content.querySelector('pre').textContent : src.textContent) : '';
      }
      if(txt && navigator.clipboard){
        navigator.clipboard.writeText(txt).then(function(){
          cp.classList.add('copied');
          showToast('已复制到剪贴板');
          setTimeout(function(){ cp.classList.remove('copied'); }, 1200);
        }).catch(function(){});
      }
      return;
    }
  });

  // 3. Mobile navigation uses the single bottom tabbar

  // Sync <details id="deep"> native toggle with [data-anat-view] switcher
  var deepDetails = document.getElementById('deep');
  if(deepDetails){
    deepDetails.addEventListener('toggle', function(){
      var isOpen = deepDetails.hasAttribute('open');
      document.querySelectorAll('[data-anat-view]').forEach(function(b){
        var on = (b.getAttribute('data-anat-view') === 'deep') === isOpen;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    });
  }

  // 4. Homepage Feed filter + Musk signal sorter (curated / bookmark rate / newest)
  var feedList = document.getElementById('feedList');
  if(feedList){
    var state = { dom: 'all', person: 'all', sort: 'curated', q: '', limit: 20 };
    var lastSort = 'curated';
    var domBar = document.getElementById('domFilter');
    var pplBar = document.getElementById('peopleStrip');
    var sortBar = document.getElementById('feedSort');
    var feedQ = document.getElementById('feedSearch');
    var empty = document.getElementById('feedEmpty');
    function filterFeed(){
      var cards = Array.from(feedList.querySelectorAll('.feed-row,.card'));
      if(state.sort !== lastSort){
        cards.sort(function(a, b){
          if(state.sort === 'bm'){
            return (parseFloat(b.getAttribute('data-bmr')||'0') - parseFloat(a.getAttribute('data-bmr')||'0'))
                || (parseInt(b.getAttribute('data-bm')||'0',10) - parseInt(a.getAttribute('data-bm')||'0',10));
          }
          if(state.sort === 'new'){
            return (b.getAttribute('data-ts')||'').localeCompare(a.getAttribute('data-ts')||'');
          }
          return parseInt(a.getAttribute('data-ord')||'0',10) - parseInt(b.getAttribute('data-ord')||'0',10);
        });
        var frag = document.createDocumentFragment();
        cards.forEach(function(c){ frag.appendChild(c); });
        feedList.appendChild(frag);
        lastSort = state.sort;
      }
      var shown = 0;
      var matched = [];
      cards.forEach(function(c){
        var cDom = (c.getAttribute('data-dom') || '').split(' ');
        var cPer = c.getAttribute('data-person') || '';
        var cCore = c.getAttribute('data-core') === '1';
        var cCo = c.getAttribute('data-co') === '1';
        var cTxt = (c.getAttribute('data-q') || '').toLowerCase();
        var okDom = state.dom === 'all'
          || (state.dom === 'core' ? cCore : state.dom === 'company' ? cCo : cDom.indexOf(state.dom) >= 0);
        var okPer = state.person === 'all' || cPer === state.person;
        var okQ = !state.q || cTxt.indexOf(state.q) >= 0;
        if(okDom && okPer && okQ){ matched.push(c); }
        else { c.hidden = true; }
      });
      var cap = state.q ? 9999 : (state.limit || 20);
      matched.forEach(function(c, idx){
        c.hidden = idx >= cap;
        if(idx < cap) shown++;
      });
      var moreBar = document.getElementById('feedMoreBar');
      if(!moreBar){
        moreBar = document.createElement('div');
        moreBar.id = 'feedMoreBar';
        moreBar.className = 'load-more-bar';
        feedList.appendChild(moreBar);
      } else if(moreBar.nextSibling){
        feedList.appendChild(moreBar);
      }
      if(matched.length > cap){
        moreBar.hidden = false;
        moreBar.innerHTML = '<button type="button" class="btn accent" data-feed-more>展开更多（已显 ' + shown + ' / 共 ' + matched.length + ' 条）</button>';
      } else {
        moreBar.hidden = true;
      }
      feedList.hidden = matched.length === 0;
      if(empty) empty.hidden = matched.length > 0;
    }
    feedList.addEventListener('click', function(e){
      if(e.target.closest('[data-feed-more]')){
        state.limit = (state.limit || 20) + 25;
        filterFeed();
      }
    });
    filterFeed();
    if(domBar){
      domBar.addEventListener('click', function(e){
        var b = e.target.closest('button[data-dom]');
        if(!b) return;
        state.dom = b.getAttribute('data-dom'); state.limit = 20;
        domBar.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x === b); });
        filterFeed();
      });
    }
    if(pplBar){
      pplBar.addEventListener('click', function(e){
        var b = e.target.closest('button[data-person]');
        if(!b) return;
        state.person = b.getAttribute('data-person'); state.limit = 20;
        pplBar.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x === b); });
        filterFeed();
      });
    }
    if(sortBar){
      sortBar.addEventListener('click', function(e){
        var b = e.target.closest('button[data-sort]');
        if(!b) return;
        state.sort = b.getAttribute('data-sort'); state.limit = 20;
        sortBar.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x === b); });
        filterFeed();
      });
    }
    if(feedQ){
      feedQ.addEventListener('input', function(){ state.q = feedQ.value.trim().toLowerCase(); state.limit = 20; filterFeed(); });
    }
  }

  // 5. Generic tabbed & chip filter pages (Weapons / Radar / Deep / People)
  document.querySelectorAll('[data-filter-root]').forEach(function(root){
    var st = { tab: root.getAttribute('data-default-tab') || 'all', tag: 'all', q: '' };
    var tabs = root.querySelector('[data-tabs]');
    var chips = root.querySelector('[data-chips]');
    var search = root.querySelector('[data-search]');
    var empty = root.querySelector('[data-empty]');
    function syncChips(){
      if(!chips) return;
      chips.querySelectorAll('button[data-for-tab]').forEach(function(b){
        var allow = (b.getAttribute('data-for-tab') || '').split(/\s+/);
        b.hidden = st.tab !== 'all' && allow.indexOf(st.tab) < 0;
      });
    }
    var pageCap = parseInt(root.getAttribute('data-page-size') || '0', 10);
    st.limit = pageCap || 9999;
    function runInspire(){
      var pane = root.querySelector('[data-tab-pane="inspire"]');
      if(!pane) return;
      if(chips) chips.hidden = st.tab === 'inspire';
      root.querySelectorAll('.list-sheet').forEach(function(sh){
        if(!pane.contains(sh) && st.tab === 'inspire') sh.hidden = true;
      });
      if(st.tab !== 'inspire') return;
      var shown = 0;
      pane.querySelectorAll('[data-item]').forEach(function(el){
        var ok = !st.q || (el.getAttribute('data-q') || '').toLowerCase().indexOf(st.q) >= 0;
        el.hidden = !ok;
        if(ok) shown++;
      });
      pane.querySelectorAll('.list-sheet').forEach(function(sh){
        sh.hidden = !Array.from(sh.querySelectorAll('[data-item]')).some(function(el){ return !el.hidden; });
      });
      pane.querySelectorAll('details.insp-more, details.insp-topic, details.insp-variants').forEach(function(dt){
        if(st.q){
          var hit = Array.from(dt.querySelectorAll('[data-item]')).some(function(el){ return !el.hidden; });
          if(hit && !dt.open){ dt.open = true; dt.setAttribute('data-auto-open', '1'); }
          if(!hit) dt.hidden = true;
        } else {
          dt.hidden = false;
          if(dt.getAttribute('data-auto-open')){ dt.open = false; dt.removeAttribute('data-auto-open'); }
        }
      });
      var ie = pane.querySelector('[data-insp-empty]');
      if(ie) ie.hidden = shown > 0;
      if(empty) empty.hidden = true;
    }
    function run(){
      syncChips();
      var matched = [];
      root.querySelectorAll('[data-item]').forEach(function(el){
        var itTab = el.getAttribute('data-tab') || 'all';
        var itTags = (el.getAttribute('data-tags') || '').split(' ');
        var itQ = (el.getAttribute('data-q') || '').toLowerCase();
        var okTab = st.tab === 'all' || itTab === st.tab;
        var okTag = st.tag === 'all' || itTags.indexOf(st.tag) >= 0;
        var okQ = !st.q || itQ.indexOf(st.q) >= 0;
        if(okTab && okTag && okQ){ matched.push(el); }
        else { el.hidden = true; }
      });
      var cap = (pageCap && !st.q) ? st.limit : 9999;
      matched.forEach(function(el, idx){ el.hidden = idx >= cap; });
      root.querySelectorAll('.list-sheet').forEach(function(sh){
        var items = sh.querySelectorAll('[data-item]');
        if(items.length){
          var vis = Array.from(items).some(function(el){ return !el.hidden; });
          sh.hidden = !vis;
        }
      });
      if(pageCap){
        var moreBar = root.querySelector('.load-more-bar');
        var hostSheet = root.querySelector('.list-sheet:not([hidden])') || root;
        if(!moreBar){
          moreBar = document.createElement('div');
          moreBar.className = 'load-more-bar';
        }
        if(moreBar.parentNode !== hostSheet || moreBar.nextSibling){
          hostSheet.appendChild(moreBar);
        }
        var shownCnt = Math.min(cap, matched.length);
        if(matched.length > cap){
          moreBar.hidden = false;
          moreBar.innerHTML = '<button type="button" class="btn accent" data-list-more>展开更多（已显 ' + shownCnt + ' / 共 ' + matched.length + ' 条）</button>';
        } else {
          moreBar.hidden = true;
        }
      }
      if(empty) empty.hidden = matched.length > 0;
      runInspire();
    }
    root.addEventListener('click', function(e){
      if(e.target.closest('[data-list-more]')){
        st.limit += (pageCap || 30);
        run();
      }
    });
    if(tabs){
      function activateTab(tabName, updateHash){
        var b = tabs.querySelector('button[data-tab="'+tabName+'"]');
        if(!b) return;
        st.tab = tabName;
        st.tag = 'all';
        st.limit = pageCap || 9999;
        if(chips){
          chips.querySelectorAll('button[data-tag]').forEach(function(c){
            c.classList.toggle('on', c.getAttribute('data-tag') === 'all');
          });
        }
        tabs.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x === b); });
        root.querySelectorAll('[data-tab-pane]').forEach(function(p){
          p.hidden = p.getAttribute('data-tab-pane') !== st.tab;
        });
        if(updateHash && history.replaceState){
          try{ history.replaceState(null, '', '#' + st.tab); }catch(err){}
        }
        if(st.tab === 'candidate' && root.getAttribute('data-cand-src') && !root.getAttribute('data-cand-loaded')){
          loadCandidates();
        }
        run();
      }
      function loadCandidates(){
        root.setAttribute('data-cand-loaded','1');
        var sheet = root.querySelector('.list-sheet');
        fetch(root.getAttribute('data-cand-src')).then(function(r){ return r.json(); }).then(function(list){
          if(!sheet || !Array.isArray(list)) return;
          var html = list.map(function(pr, i){
            var tid = 'tpl-cand-'+i;
            var q = ((pr.display_title||pr.title||'')+' '+(pr.mechanism||'')+' '+(pr.trigger||'')+' '+(pr.source_label||'')).toLowerCase();
            var srcBtn = pr.source_ref ? '<a class="btn subtle" href="'+esc(pr.source_ref)+'" target="_blank" rel="noopener noreferrer">来源 ↗</a>' : '';
            return '<div class="list-row" data-item data-tab="candidate" data-tags="'+esc(pr.scene||'')+'" data-q="'+esc(q)+'">'
              +'<div class="lr-main"><div class="lr-top"><span class="lr-title">'+esc(pr.display_title||pr.title||'')+'</span>'
              +(pr.source_label?'<span class="lr-owner">'+esc(pr.source_label)+'</span>':'')
              +'<span class="badge">'+esc(pr.scene_label||pr.scene||'候选')+'</span></div>'
              +'<p class="lr-desc">'+esc(pr.mechanism||'')+'</p>'
              +(pr.trigger?'<p class="lr-sub">何时用：'+esc(pr.trigger)+'</p>':'')+'</div>'
              +'<div class="lr-act">'+srcBtn
              +'<button type="button" class="btn" data-read-id="'+tid+'" data-read-slug="'+esc(pr.id||('prompt-c-'+i))+'" data-read-stage="'+esc(pr.scene_label||pr.scene||'候选规范')+'" data-read-title="'+esc(pr.display_title||pr.title||'')+'">使用 / 阅读</button>'
              +'<button type="button" class="btn accent" data-copy-id="'+tid+'">复制</button></div>'
              +'<template id="'+tid+'"><pre class="excerpt code">'+esc(pr.body||'')+'</pre></template></div>';
          }).join('');
          sheet.insertAdjacentHTML('beforeend', html);
          run();
        }).catch(function(){});
      }
      tabs.addEventListener('click', function(e){
        var b = e.target.closest('button[data-tab]');
        if(!b) return;
        activateTab(b.getAttribute('data-tab'), true);
      });
      var initHash = (location.hash || '').replace(/^#/, '');
      if(initHash && tabs.querySelector('button[data-tab="'+initHash+'"]')){
        activateTab(initHash, false);
      }
      function gotoEntry(h){
        if(!h) return false;
        var el = document.getElementById(h);
        if(!el) return false;
        var row = el.closest('[data-item]') || el;
        var t = row.getAttribute('data-tab');
        if(t && tabs.querySelector('button[data-tab="'+t+'"]')) activateTab(t, false);
        row.hidden = false;
        try{ row.scrollIntoView({block:'center'}); }catch(err){}
        row.classList.add('goto-hl');
        setTimeout(function(){ row.classList.remove('goto-hl'); }, 1800);
        return true;
      }
      window.addEventListener('hashchange', function(){
        var h = (location.hash || '').replace(/^#/, '');
        if(h && tabs.querySelector('button[data-tab="'+h+'"]')) activateTab(h, false);
        else gotoEntry(h);
      });
      var initEntry = (location.hash || '').replace(/^#/, '');
      if(initEntry && !tabs.querySelector('button[data-tab="'+initEntry+'"]')) gotoEntry(initEntry);
      root.addEventListener('click', function(e){
        var g = e.target.closest('[data-goto-id]');
        if(!g) return;
        var id = g.getAttribute('data-goto-id');
        e.preventDefault();
        if(history.replaceState){ try{ history.replaceState(null, '', '#' + id); }catch(err){} }
        else location.hash = id;
        gotoEntry(id);
      });
    }
    if(chips){
      chips.addEventListener('click', function(e){
        var b = e.target.closest('button[data-tag]');
        if(!b) return;
        st.tag = b.getAttribute('data-tag');
        st.limit = pageCap || 9999;
        chips.querySelectorAll('button').forEach(function(x){ x.classList.toggle('on', x === b); });
        run();
      });
    }
    if(search){
      search.addEventListener('input', function(){ st.q = search.value.trim().toLowerCase(); run(); });
    }
    if(tabs || chips || search) run();
  });

  // 6. Global Cmd+K search modal
  var modal = document.getElementById('searchModal');
  var modalIn = document.getElementById('modalInput');
  var modalRes = document.getElementById('modalRes');
  var idxCache = null;
  function renderSearch(q){
    if(!idxCache || !modalRes) return;
    q = (q||'').trim().toLowerCase();
    var hits = idxCache.filter(function(x){ return !q || x.q.indexOf(q) >= 0; }).slice(0, 24);
    if(!hits.length){ modalRes.innerHTML = '<div class="empty">没有找到匹配项</div>'; return; }
    modalRes.innerHTML = hits.map(function(x){
      var href = /^https?:\/\//.test(x.u) ? x.u : (pref + x.u);
      var ext = /^https?:\/\//.test(x.u) ? ' target="_blank" rel="noopener noreferrer"' : '';
      return '<a class="m-item" href="'+esc(href)+'"'+ext+'><span>'+esc(x.t)+'</span><small>'+esc(x.k)+'</small></a>';
    }).join('');
  }
  function openSearch(){
    if(!modal) return;
    modal.hidden = false;
    lockScroll();
    if(modalIn){ modalIn.value = ''; modalIn.focus(); }
    if(!idxCache){
      fetch(pref + 'assets/search_v2.json').then(function(r){ return r.json(); }).then(function(d){
        idxCache = d; renderSearch('');
      }).catch(function(){ if(modalRes) modalRes.innerHTML = '<div class="empty">搜索索引加载失败</div>'; });
    } else renderSearch('');
  }
  function closeSearch(){
    if(!modal || modal.hidden) return;
    modal.hidden = true;
    unlockScroll();
  }
  var openBtn = document.getElementById('searchBtn');
  if(openBtn) openBtn.addEventListener('click', openSearch);
  if(modal){
    modal.addEventListener('click', function(e){
      if(e.target === modal || e.target.closest('[data-search-close]')) closeSearch();
    });
    if(modalIn) modalIn.addEventListener('input', function(){ renderSearch(modalIn.value); });
  }
  document.addEventListener('keydown', function(e){
    if((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k'){ e.preventDefault(); openSearch(); }
    else if(e.key === '/' && !/INPUT|TEXTAREA/.test((document.activeElement||{}).tagName||'')){ e.preventDefault(); openSearch(); }
    else if(e.key === 'Escape'){ closeSearch(); closeReader(); }
  });

  // 7. History Archive monthly shard loader (history/index.html)
  var histRoot = document.querySelector('[data-history-root]');
  if(histRoot){
    var hMonths = histRoot.querySelector('[data-hist-months]');
    var hSearch = histRoot.querySelector('[data-hist-search]');
    var hList = histRoot.querySelector('[data-hist-list]');
    var hEmpty = histRoot.querySelector('[data-hist-empty]');
    var hCache = {};
    var hCurMonth = histRoot.getAttribute('data-default-month') || '';
    var hQ = '';
    var pref0 = document.documentElement.getAttribute('data-prefix') || '';
    function renderHistDays(days){
      if(!hList) return;
      var q = hQ.trim().toLowerCase();
      var out = [];
      (days || []).forEach(function(d){
        var hls = (d.highlights || []).filter(function(h){
          if(!q) return true;
          var blob = ((d.date||'') + ' ' + (d.summary||'') + ' ' + (h.name||'') + ' ' + (h.handle||'') + ' ' + (h.text_zh||'') + ' ' + (h.excerpt||'')).toLowerCase();
          return blob.indexOf(q) >= 0;
        });
        var dayMatch = !q || ((d.date||'') + ' ' + (d.summary||'')).toLowerCase().indexOf(q) >= 0;
        var hit = function(blob){ return !q || String(blob || '').toLowerCase().indexOf(q) >= 0; };
        var repos = q ? (d.repos || []).filter(function(r){ return dayMatch || hit((r.name||'') + ' ' + (r.desc||'')); }) : (d.repos || []);
        var insps = q ? (d.inspire || []).filter(function(x){ return dayMatch || hit((x.title||'') + ' ' + (x.insight||'')); }) : (d.inspire || []);
        var reps = q ? (d.reports || []).filter(function(x){ return dayMatch || hit((x.title||'') + ' ' + (x.slug||'') + ' ' + (x.kind||'')); }) : (d.reports || []);
        if(!dayMatch && !hls.length && !repos.length && !insps.length && !reps.length) return;
        var hlHtml = (hls.length ? hls : (d.highlights || [])).map(function(h){
          var url = h.url ? '<a class="btn subtle sm" href="' + esc(h.url) + '" target="_blank" rel="noopener noreferrer">X 原帖 ↗</a>' : '';
          var pLink = h.handle ? '<a class="hist-hl-who" href="../p/' + esc(String(h.handle).toLowerCase()) + '.html">' + esc(h.name || h.handle) + '</a>' : '<span class="hist-hl-who">' + esc(h.name || '') + '</span>';
          return '<li class="hist-hl"><div class="hist-hl-top"><span>' + pLink + (h.handle ? ' · @' + esc(h.handle) : '') + '</span><span>' + (h.likes ? '赞 ' + esc(h.likes) + ' ' : '') + url + '</span></div>'
            + '<p class="hist-hl-txt">' + esc(h.text_zh || h.excerpt || '') + '</p></li>';
        }).join('');
        out.push('<section class="hist-day" id="d-' + esc(d.date) + '">'
          + '<div class="hist-head"><span class="hist-date">' + esc(d.date) + '</span>'
          + ((d.highlights||[]).length ? '<span class="badge">' + esc((d.highlights||[]).length) + ' 条精选</span>' : '')
          + (reps.length ? '<span class="badge hist-b-rep">深解 ' + reps.length + '</span>' : '')
          + (repos.length ? '<span class="badge hist-b-repo">开源 +' + repos.length + '</span>' : '')
          + (insps.length ? '<span class="badge hist-b-insp">启发 +' + insps.length + '</span>' : '')
          + '</div>'
          + (reps.length ? '<div class="hist-sec hist-reps"><div class="hist-sec-h">深解报告</div>' + reps.map(function(x){
              return '<a class="hist-rep" href="' + pref0 + esc(x.href || '') + '"><span class="badge pick">' + esc(x.kind || '') + '</span><span>' + esc(x.title || x.slug || '') + '</span><small>' + esc(x.slug || '') + ' · 站内阅读 →</small></a>';
            }).join('') + '</div>' : '')
          + ((d.highlights||[]).length || d.summary ? '<div class="hist-sec"><div class="hist-sec-h">每日必看 · 情报要点</div>' : '')
          + (d.summary ? '<p class="hist-summary">' + esc(d.summary) + '</p>' : '')
          + (hlHtml ? '<ul class="hist-hl-list">' + hlHtml + '</ul>' : '')
          + ((d.highlights||[]).length || d.summary ? '</div>' : '')
          + (repos.length ? '<details class="hist-sec hist-fold"' + (q ? ' open' : '') + '><summary class="hist-sec-h">新增开源项目 <small>' + repos.length + '</small></summary><ul class="hist-mini-list">' + repos.map(function(r){
              var nm = String(r.name || '');
              var short = nm.indexOf('/') >= 0 ? nm.split('/')[1] : nm;
              return '<li><a class="hist-mini-t" href="' + pref0 + esc(r.href || 'radar/index.html') + '">' + esc(short) + '</a>'
                + (nm.indexOf('/') >= 0 ? '<span class="hist-mini-o">' + esc(nm.split('/')[0]) + '</span>' : '')
                + (r.ana ? '<span class="badge">源码剖析</span>' : '')
                + (r.desc ? '<span class="hist-mini-d">' + esc(r.desc) + '</span>' : '') + '</li>';
            }).join('') + '</ul></details>' : '')
          + (insps.length ? '<details class="hist-sec hist-fold"' + (q ? ' open' : '') + '><summary class="hist-sec-h">新增启发 <small>' + insps.length + '</small></summary><ul class="hist-mini-list">' + insps.map(function(x){
              var href = pref0 + 'prompts/index.html#' + (x.id ? encodeURIComponent(x.id) : 'inspire');
              return '<li><a class="hist-mini-t" href="' + href + '">' + esc(x.title || '') + '</a>'
                + (x.insight ? '<span class="hist-mini-d">' + esc(x.insight) + '</span>' : '') + '</li>';
            }).join('') + '</ul></details>' : '')
          + '</section>');
      });
      hList.innerHTML = out.join('');
      hList.hidden = out.length === 0;
      if(hEmpty) hEmpty.hidden = out.length > 0;
    }
    function loadMonth(ym){
      if(!ym) return;
      hCurMonth = ym;
      if(hMonths){
        hMonths.querySelectorAll('button[data-month]').forEach(function(b){
          b.classList.toggle('on', b.getAttribute('data-month') === ym);
        });
      }
      if(hCache[ym]){ renderHistDays(hCache[ym]); return; }
      if(hList) hList.innerHTML = '<div class="empty">加载 ' + esc(ym) + ' 归档中…</div>';
      var pref = document.documentElement.getAttribute('data-prefix') || '';
      fetch(pref + 'assets/history/' + encodeURIComponent(ym) + '.json').then(function(r){ return r.json(); }).then(function(d){
        hCache[ym] = Array.isArray(d) ? d : (d.days || []);
        renderHistDays(hCache[ym]);
        var hash = (location.hash || '').replace(/^#/, '');
        if(hash){
          var el = document.getElementById('d-' + hash) || document.getElementById(hash);
          if(el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }).catch(function(){
        if(hList) hList.innerHTML = '<div class="empty">归档分片加载失败</div>';
      });
    }
    if(hMonths){
      hMonths.addEventListener('click', function(e){
        var b = e.target.closest('button[data-month]');
        if(b) loadMonth(b.getAttribute('data-month'));
      });
    }
    if(hSearch){
      hSearch.addEventListener('input', function(){
        hQ = hSearch.value || '';
        renderHistDays(hCache[hCurMonth] || []);
      });
    }
    var initHashDate = (location.hash || '').replace(/^#d?-?/, '');
    if(/^\d{4}-\d{2}/.test(initHashDate)) hCurMonth = initHashDate.slice(0, 7);
    loadMonth(hCurMonth);
  }
})();
