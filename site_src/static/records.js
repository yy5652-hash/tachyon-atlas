(function(){
  var tb=document.getElementById('rtable'); if(!tb)return;
  var rows=[].slice.call(tb.tBodies[0].rows),sv=document.getElementById('r-verdict'),sel=document.getElementById('r-problem'),
      out=document.getElementById('r-count'),none=document.getElementById('r-none');
  try{var sp=new URLSearchParams(location.search);if(sp.get('verdict'))sv.value=sp.get('verdict');if(sp.get('problem'))sel.value=sp.get('problem');}catch(e){}
  function apply(){var n=0;
    rows.forEach(function(r){var ok=(!sv.value||r.dataset.verdict===sv.value)&&(!sel.value||r.dataset.problem===sel.value);r.hidden=!ok;if(ok)n++;});
    out.textContent='Showing '+n+' of '+rows.length;none.hidden=n>0;
    try{var p=new URLSearchParams();if(sv.value)p.set('verdict',sv.value);if(sel.value)p.set('problem',sel.value);
      history.replaceState(null,'',location.pathname+(p.toString()?'?'+p:'')+location.hash);}catch(e){}}
  sv.addEventListener('change',apply);sel.addEventListener('change',apply);apply();
  if(location.hash){var t=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(t){if(t.hidden){sv.value='';sel.value='';apply();}t.classList.add('hit');t.scrollIntoView({block:'center'});}}
})();
