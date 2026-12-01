(function(){
  var ul=document.getElementById('cards'); if(!ul)return;
  var cards=[].slice.call(ul.children),total=cards.length;
  var q=document.getElementById('q'),fF=document.getElementById('f-field'),fO=document.getElementById('f-sort'),
      out=document.getElementById('result-count'),none=document.getElementById('none'),reset=document.getElementById('reset');
  var preset=false,presetBtn=document.getElementById('preset-rec');
  var segs={};[].forEach.call(document.querySelectorAll('.seg'),function(g){segs[g.dataset.key]={el:g,v:''};});
  function setSeg(k,v){var s=segs[k];if(!s)return;
    var ok=[].some.call(s.el.children,function(b){return b.dataset.v===v;});s.v=ok?v:'';
    [].forEach.call(s.el.children,function(b){b.setAttribute('aria-pressed',b.dataset.v===s.v?'true':'false');});}
  try{var sp=new URLSearchParams(location.search);
    if(sp.get('field'))fF.value=sp.get('field');
    if(sp.get('q'))q.value=sp.get('q');
    if(sp.get('sort')&&fO.querySelector('[value="'+sp.get('sort')+'"]'))fO.value=sp.get('sort');
    preset=sp.get('preset')==='recommended';
    setSeg('status',sp.get('status')||'');setSeg('tier',sp.get('tier')||'');setSeg('ready',sp.get('ready')||'');}catch(e){}
  var sorters={
    'diff-asc':function(a,b){return a.dataset.diff-b.dataset.diff||a.dataset.title.localeCompare(b.dataset.title)},
    'diff-desc':function(a,b){return b.dataset.diff-a.dataset.diff||a.dataset.title.localeCompare(b.dataset.title)},
    'points-desc':function(a,b){return b.dataset.points-a.dataset.points||a.dataset.title.localeCompare(b.dataset.title)},
    'added-desc':function(a,b){return a.dataset.added<b.dataset.added?1:a.dataset.added>b.dataset.added?-1:a.dataset.title.localeCompare(b.dataset.title)}
  };
  function paintPreset(){if(presetBtn)presetBtn.setAttribute('aria-pressed',preset?'true':'false');}
  function apply(){
    var t=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean),n=0,st=segs.status.v,ti=segs.tier.v,rd=segs.ready?segs.ready.v:'';
    cards.forEach(function(c){
      var d=c.dataset,ok=(!fF.value||d.field===fF.value)&&(!ti||d.tier===ti)&&(!st||d.status===st)&&(!rd||d.ready===rd)&&(!preset||d.rec==='1')
        &&t.every(function(w){return d.hay.indexOf(w)>-1});
      c.hidden=!ok; if(ok)n++;
    });
    cards.slice().sort(sorters[fO.value]).forEach(function(c){ul.appendChild(c)});
    out.textContent='Showing '+n+' of '+total;
    none.hidden=n>0;
    reset.hidden=!(t.length||fF.value||st||ti||rd||preset);
    paintPreset();
    try{var p=new URLSearchParams();if(q.value.trim())p.set('q',q.value.trim());if(fF.value)p.set('field',fF.value);
      if(st)p.set('status',st);if(ti)p.set('tier',ti);if(rd)p.set('ready',rd);if(preset)p.set('preset','recommended');if(fO.value!=='diff-asc')p.set('sort',fO.value);
      history.replaceState(null,'',location.pathname+(p.toString()?'?'+p:''));}catch(e){}
  }
  Object.keys(segs).forEach(function(k){segs[k].el.addEventListener('click',function(e){
    var b=e.target.closest('button');if(!b)return;setSeg(k,b.dataset.v);apply();});});
  if(presetBtn)presetBtn.addEventListener('click',function(){preset=!preset;apply();});
  reset.addEventListener('click',function(){preset=false;q.value='';fF.value='';setSeg('status','');setSeg('tier','');setSeg('ready','');apply();q.focus();});
  [q,fF,fO].forEach(function(e){e.addEventListener('input',apply);e.addEventListener('change',apply)});
  apply();
})();
