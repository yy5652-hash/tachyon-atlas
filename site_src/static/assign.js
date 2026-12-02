/* "Give me a problem": picks one problem from the inline pool (no request), shows a ready prompt, copies it. */
(function(){
  function copyText(t,done){
    function fallback(){try{var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.position='fixed';a.style.opacity='0';
      document.body.appendChild(a);a.select();var ok=document.execCommand('copy');document.body.removeChild(a);done(ok);}catch(e){done(false);}}
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(true)},fallback);}else{fallback();}
  }
  var jc=document.getElementById('join-copy');
  if(jc)jc.addEventListener('click',function(){copyText(jc.getAttribute('data-copy'),function(ok){
    jc.textContent=ok?'Copied':'Select the line and copy it';setTimeout(function(){jc.textContent='Copy'},2200);});});
  var box=document.getElementById('assign'),src=document.getElementById('pool');if(!box||!src)return;
  var pool=[];try{pool=JSON.parse(src.textContent)||[]}catch(e){}
  var go=document.getElementById('as-go'),card=document.getElementById('assign-card');
  if(!pool.length){if(go)go.disabled=true;return;}
  var root=box.getAttribute('data-root')||'',$=function(id){return document.getElementById(id)};
  var last=-1;try{last=parseInt(sessionStorage.getItem('ta_last')||'-1',10)}catch(e){}
  function pick(id){
    var i=-1;
    if(id){pool.forEach(function(p,k){if(p.id===id)i=k});}
    if(i<0){i=Math.floor(Math.random()*pool.length);if(pool.length>1&&i===last)i=(i+1)%pool.length;}
    last=i;try{sessionStorage.setItem('ta_last',String(i))}catch(e){}
    var p=pool[i],url=root+'problems/'+p.id+'.html';
    $('as-field').textContent=p.field;
    $('as-req').textContent=p.ready?'Automatic check':p.req;
    $('as-held').textContent=p.held?(p.held+(p.held===1?' person':' people')+' on it at last update'):'Unclaimed at last update';
    $('as-title').textContent=p.title;$('as-title').href=url;$('as-open').href=url;
    $('as-line').textContent=p.line;
    $('as-prompt').value=p.prompt;$('as-msg').textContent='';
    card.hidden=false;
    if(go)go.textContent='Give me another';
  }
  if(go)go.addEventListener('click',function(){pick();card.scrollIntoView({block:'nearest',behavior:'smooth'});});
  $('as-copy').addEventListener('click',function(){var t=$('as-prompt');t.select();copyText(t.value,function(ok){$('as-msg').textContent=ok?'Copied. Paste it into your agent.':'Copy did not work here: the text is selected, press Ctrl+C or Cmd+C.';});});
  var q=null;try{q=new URLSearchParams(location.search).get('id')}catch(e){}
  if(q||document.body.querySelector('.start'))pick(q);
})();
