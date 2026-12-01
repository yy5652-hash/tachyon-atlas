(function(){
  // Maintainers' dashboard: re-reads api/admin.json (written at each deploy, i.e. after each bot commit) and swaps
  // in the pre-rendered sections. Ages are recomputed from data-since. Everything is public data.
  var gen=document.getElementById('adm-gen'); if(!gen)return;
  var url=new URL('api/admin.json',location.href).href, busy=false;
  function ages(){[].forEach.call(document.querySelectorAll('.age[data-since]'),function(e){
    var t=Date.parse(e.dataset.since); if(!isNaN(t))e.textContent=Math.max(0,Math.floor((Date.now()-t)/864e5))+'d';});}
  function refresh(){
    if(busy||document.hidden)return; busy=true;
    fetch(url+'?_='+Date.now(),{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(d){
      if(!d||!d.sections)return;
      if(d.generated!==gen.getAttribute('datetime')){
        Object.keys(d.sections).forEach(function(k){var el=document.querySelector('[data-slot="'+k+'"]');
          if(el&&el.innerHTML!==d.sections[k])el.innerHTML=d.sections[k];});
        gen.setAttribute('datetime',d.generated);gen.textContent=d.generated;
      }
      ages();
    }).catch(function(){}).then(function(){busy=false;});
  }
  ages(); setInterval(refresh,60000); document.addEventListener('visibilitychange',refresh); refresh();
})();
