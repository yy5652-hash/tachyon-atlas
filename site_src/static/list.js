(function(){
  var ul=document.getElementById('cards'); if(!ul)return;
  var cards=[].slice.call(ul.children);
  var q=document.getElementById('q'),fF=document.getElementById('f-field'),fT=document.getElementById('f-tier'),
      fS=document.getElementById('f-status'),fO=document.getElementById('f-sort'),
      out=document.getElementById('result-count'),none=document.getElementById('none');
  try{var sp=new URLSearchParams(location.search);
    if(sp.get('field'))fF.value=sp.get('field');
    if(sp.get('tier'))fT.value=sp.get('tier');
    if(sp.get('status'))fS.value=sp.get('status');
    if(sp.get('q'))q.value=sp.get('q');}catch(e){}
  var sorters={
    'diff-asc':function(a,b){return a.dataset.diff-b.dataset.diff||a.dataset.title.localeCompare(b.dataset.title)},
    'diff-desc':function(a,b){return b.dataset.diff-a.dataset.diff||a.dataset.title.localeCompare(b.dataset.title)},
    'points-desc':function(a,b){return b.dataset.points-a.dataset.points||a.dataset.title.localeCompare(b.dataset.title)},
    'added-desc':function(a,b){return a.dataset.added<b.dataset.added?1:a.dataset.added>b.dataset.added?-1:a.dataset.title.localeCompare(b.dataset.title)}
  };
  function apply(){
    var t=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean),n=0;
    cards.forEach(function(c){
      var d=c.dataset,ok=(!fF.value||d.field===fF.value)&&(!fT.value||d.tier===fT.value)&&(!fS.value||d.status===fS.value)
        &&t.every(function(w){return d.hay.indexOf(w)>-1});
      c.hidden=!ok; if(ok)n++;
    });
    cards.slice().sort(sorters[fO.value]).forEach(function(c){ul.appendChild(c)});
    out.textContent=n+(n===1?' problem':' problems');
    none.hidden=n>0;
  }
  [q,fF,fT,fS,fO].forEach(function(e){e.addEventListener('input',apply);e.addEventListener('change',apply)});
  apply();
})();
