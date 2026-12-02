/* Status of a claim or submission: site data (refreshed every few minutes) plus the issue's live labels from GitHub. */
(function(){
  var form=document.getElementById('status-form');if(!form)return;
  var inp=document.getElementById('sid'),out=document.getElementById('status-out');
  var REPO='yy5652-hash/tachyon-atlas',cache={};
  function get(u){if(!cache[u])cache[u]=fetch(u,{cache:'no-store'}).then(function(r){return r.ok?r.json():null}).catch(function(){return null});return cache[u];}
  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]});}
  function step(label,state,note){return '<li class="tl-'+state+'"><b>'+esc(label)+'</b>'+(note?'<span>'+note+'</span>':'')+'</li>';}
  function render(html){out.innerHTML='<div class="status-card">'+html+'</div>';}
  function show(raw){
    var v=(raw||'').trim().toUpperCase().replace(/^#/,'');if(!v){out.innerHTML='';return;}
    render('<p class="muted">Looking it up…</p>');
    Promise.all([get('api/submissions.json'),get('api/claims.json'),get('api/records.json')]).then(function(d){
      var subs=(d[0]&&d[0].submissions)||[],cls=(d[1]&&d[1].claims)||[],recs=(d[2]&&d[2].records)||[];
      var num=/^\d+$/.test(v)?parseInt(v,10):null;
      var s=subs.filter(function(x){return x.id===v||x.issue===num})[0],c=cls.filter(function(x){return x.id===v||x.issue===num})[0];
      var issue=s?s.issue:c?c.issue:num;
      var live=issue?fetch('https://api.github.com/repos/'+REPO+'/issues/'+issue,{headers:{Accept:'application/vnd.github+json'}}).then(function(r){return r.ok?r.json():null}).catch(function(){return null}):Promise.resolve(null);
      live.then(function(g){
        var labels=g&&g.labels?g.labels.map(function(l){return l.name}):[];
        function lab(pre){var x=labels.filter(function(l){return l.indexOf(pre)===0})[0];return x?x.slice(pre.length):'';}
        if(!s&&labels.indexOf('submission')>-1&&g)s={id:lab('id:'),issue:issue,problem:lab('problem:'),date:(g.created_at||'').slice(0,10),status:'received'};
        if(!c&&labels.indexOf('claim')>-1&&g){var e=new Date(Date.parse(g.created_at)+7*864e5).toISOString();c={id:lab('id:'),issue:issue,problem:lab('problem:'),expires:e,status:'active'};}
        var link=issue?' <a rel="noopener" href="https://github.com/'+REPO+'/issues/'+issue+'">issue #'+issue+'</a>':'';
        if(s||labels.indexOf('submission')>-1){
          var st=s?s.status:'received';
          labels.forEach(function(l){if(l.indexOf('status:')===0)st=l.slice(7)});
          var need=labels.indexOf('needs:fields')>-1,rec=s?recs.filter(function(r){return r.submission_id===s.id}).sort(function(a,b){return a.id<b.id?1:-1})[0]:null;
          var verdict=st==='check_passed'?'Check passed':st==='check_failed'?'Check failed':st==='rejected'?'Rejected':st==='withdrawn'?'Withdrawn':null;
          var h='<p class="status-k">Submission '+esc(s?s.id:'')+link+(s?' · <a href="problems/'+esc(s.problem)+'.html">'+esc(s.problem)+'</a>':'')+'</p><ol class="timeline">'
            +step('Received','done',s?esc(s.date):'')
            +step(need?'Fields need fixing':'Fields complete',need?'bad':'done',need?'Edit the issue; the bot re-checks it.':'')
            +step('Under review',verdict?'done':(st==='under_review'||!need?'now':'todo'),verdict?'':'A maintainer checks it; automatic checks run on the pull request.')
            +step(verdict||'Result',verdict?(st==='check_passed'?'done':'bad'):'todo','')
            +step(rec?('Record '+rec.id+': '+rec.verdict):'Record',rec?'done':'todo',rec?'<a href="records.html">verification log</a>':'Written once a maintainer labels the result.')
            +'</ol>';
          render(h);return;
        }
        if(c||labels.indexOf('claim')>-1){
          var cs=c?c.status:'active';labels.forEach(function(l){if(l.indexOf('lease:')===0)cs=l.slice(6)});
          var msg={active:'Active until '+(c?esc(c.expires.replace('T',' ').slice(0,16))+' UTC':'7 days after opening')+'. Comment /heartbeat on the issue to renew.',
                   expired:'Expired: no heartbeat for 7 days. The problem is open to others again.',released:'Released by the claimant.',
                   rejected:'No lease: the account already held 10 active claims.'}[cs]||esc(cs);
          render('<p class="status-k">Claim '+esc(c?c.id:'')+link+(c?' · <a href="problems/'+esc(c.problem)+'.html">'+esc(c.problem)+'</a>':'')+'</p><p class="status-big st-'+esc(cs)+'">'+esc(cs.charAt(0).toUpperCase()+cs.slice(1))+'</p><p>'+msg+'</p>');return;
        }
        if(g&&g.html_url){render('<p>Issue #'+issue+' is not a claim or a submission'+link+'.</p>');return;}
        render('<p>Nothing found for <b>'+esc(raw)+'</b>. Use the issue number or the SUB-/CLM- ID from the bot\'s first comment. A brand-new issue appears within a minute.</p>');
      });
    });
    try{history.replaceState(null,'','?id='+encodeURIComponent(raw.trim()))}catch(e){}
  }
  form.addEventListener('submit',function(){show(inp.value)});
  var q=null;try{q=new URLSearchParams(location.search).get('id')}catch(e){}
  if(q){inp.value=q;show(q);}
})();
