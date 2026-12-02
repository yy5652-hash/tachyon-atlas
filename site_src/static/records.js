(function(){
  var tb=document.getElementById('rtable'); if(!tb)return;
  var rows=[].slice.call(tb.tBodies[0].rows),seg=document.getElementById('r-verdict'),sel=document.getElementById('r-problem'),
      out=document.getElementById('r-count'),none=document.getElementById('r-none'),v='';
  function setV(x){var ok=[].some.call(seg.children,function(b){return b.dataset.v===x});v=ok?x:'';
    [].forEach.call(seg.children,function(b){b.setAttribute('aria-pressed',b.dataset.v===v?'true':'false')});}
  try{var sp=new URLSearchParams(location.search);setV(sp.get('verdict')||'');if(sp.get('problem'))sel.value=sp.get('problem');}catch(e){}
  function apply(){var n=0;
    rows.forEach(function(r){var ok=(!v||r.dataset.verdict===v)&&(!sel.value||r.dataset.problem===sel.value);r.hidden=!ok;if(ok)n++;});
    out.textContent='Showing '+n+' of '+rows.length;none.hidden=n>0;
    try{var p=new URLSearchParams();if(v)p.set('verdict',v);if(sel.value)p.set('problem',sel.value);
      history.replaceState(null,'',location.pathname+(p.toString()?'?'+p:'')+location.hash);}catch(e){}}
  seg.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;setV(b.dataset.v);apply();});
  sel.addEventListener('change',apply);apply();
  if(location.hash){var t=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(t){if(t.hidden){setV('');sel.value='';apply();}t.classList.add('hit');t.scrollIntoView({block:'center'});}}
})();
