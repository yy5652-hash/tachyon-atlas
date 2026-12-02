/* "Give me a problem": picks one problem from the inline pool (no request), shows a ready prompt, copies it. */
(function(){
  function copyText(t,msg,ok){
    function done(s){if(msg)msg.textContent=s;}
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){done(ok)},function(){done('Select the text and copy it.')});}
    else{done('Select the text and copy it.');}
  }
  var jc=document.getElementById('join-copy');
  if(jc)jc.addEventListener('click',function(){copyText(jc.getAttribute('data-copy'),null,'');jc.textContent='Copied';setTimeout(function(){jc.textContent='Copy'},1800);});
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
    $('as-held').textContent=p.held?(p.held+(p.held===1?' person':' people')+' working on it'):'Nobody on it yet';
    $('as-title').textContent=p.title;$('as-title').href=url;$('as-open').href=url;
    $('as-line').textContent=p.line;
    $('as-prompt').value=p.prompt;$('as-msg').textContent='';
    card.hidden=false;
    if(go)go.textContent='Give me another';
  }
  if(go)go.addEventListener('click',function(){pick();card.scrollIntoView({block:'nearest',behavior:'smooth'});});
  $('as-copy').addEventListener('click',function(){var t=$('as-prompt');t.select();copyText(t.value,$('as-msg'),'Copied. Paste it into your agent.');});
  var q=null;try{q=new URLSearchParams(location.search).get('id')}catch(e){}
  if(q||document.body.querySelector('.start'))pick(q);
})();
