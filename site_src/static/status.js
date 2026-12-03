/* Status of a claim or submission: site data (refreshed every few minutes) plus the issue's live labels from GitHub. */
(function(){
  var form=document.getElementById('status-form');if(!form)return;
  var inp=document.getElementById('sid'),out=document.getElementById('status-out');
  var REPO='yy5652-hash/tachyon-atlas';
  function get(u){return fetch(u,{cache:'no-store'}).then(function(r){return r.ok?r.json():null}).catch(function(){return null});}
  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]});}
  function step(label,state,note){return '<li class="tl-'+state+'"'+(state==='now'?' aria-current="step"':'')+'><b>'+esc(label)+'</b><span class="sr"> ('+({done:'done',now:'current step',bad:'problem',todo:'not yet'}[state])+')</span>'+(note?'<span>'+note+'</span>':'')+'</li>';}
  function render(html){out.innerHTML='<div class="status-card">'+html+'</div>';}
  function cap(x){return x.charAt(0).toUpperCase()+x.slice(1);}
  function show(raw){
    var v=(raw||'').trim().toUpperCase().replace(/^#/,'');if(!v){out.innerHTML='';return;}
    out.innerHTML='<p class="muted small">Checking status…</p>';
    Promise.all([get('api/submissions.json'),get('api/claims.json'),get('api/records.json')]).then(function(d){
      var subs=(d[0]&&d[0].submissions)||[],cls=(d[1]&&d[1].claims)||[],recs=(d[2]&&d[2].records)||[],siteOk=!!(d[0]&&d[1]);
      var num=/^\d+$/.test(v)?parseInt(v,10):null;
      var s=subs.filter(function(x){return x.id===v||x.issue===num})[0],c=cls.filter(function(x){return x.id===v||x.issue===num})[0];
      var issue=s?s.issue:c?c.issue:num;
      var live=issue?fetch('https://api.github.com/repos/'+REPO+'/issues/'+issue,{headers:{Accept:'application/vnd.github+json'}})
        .then(function(r){return r.ok?r.json():(r.status===404?null:{_err:r.status})}).catch(function(){return {_err:'network'}}):Promise.resolve(null);
      live.then(function(g){
        var ghErr=g&&g._err;if(ghErr)g=null;
        var labels=g&&g.labels?g.labels.map(function(l){return l.name}):[];
        function lab(pre){var x=labels.filter(function(l){return l.indexOf(pre)===0});return x;}
        var warn=ghErr?'<p class="muted small">GitHub did not answer ('+esc(ghErr)+'), so this shows the site data from the last refresh.</p>':'';
        var link=issue?' <a rel="noopener" href="https://github.com/'+REPO+'/issues/'+issue+'">issue #'+issue+'</a>':'';
        var title=(g&&g.title||'').toLowerCase();
        var isSub=s||labels.indexOf('submission')>-1||title.indexOf('[submission]')===0,isClaim=c||labels.indexOf('claim')>-1||title.indexOf('[claim]')===0;
        var mins=g&&g.created_at?Math.round((Date.now()-Date.parse(g.created_at))/60000):0;
        var noId=g&&!labels.some(function(l){return l.indexOf('id:')===0});
        if(noId&&(isSub||isClaim)){warn+='<p class="pending">Waiting for the intake bot: opened '+mins+' min ago, not registered yet.'+(mins>=10?' GitHub may be running late; check <a rel="noopener" href="https://www.githubstatus.com/">githubstatus.com</a>. The bot also re-checks every hour, so nothing is lost.':' This usually takes 1 to 5 minutes.')+'</p>';}
        var sid=(s&&s.id)||(c&&c.id)||((lab('id:')[0]||'').slice(3)),prob=(s&&s.problem)||(c&&c.problem)||((lab('problem:')[0]||'').slice(8));
        var probLink=prob?' · <a href="problems/'+esc(prob)+'.html">'+esc(prob)+'</a>':'';
        var need=labels.indexOf('needs:fields')>-1,dup=labels.indexOf('duplicate')>-1;
        if(isSub){
          var sts=g?lab('status:').map(function(l){return l.slice(7)}):[s.status];
          var st=sts.length===1?sts[0]:sts.length>1?'under_review':(s?s.status:'received');
          var conflict=sts.length>1||(!g&&s&&s.status_conflict);
          var rs=recs.filter(function(r){return sid&&r.submission_id===sid}).sort(function(a,b){return a.id<b.id?1:-1});
          var rec=rs[0];
          var verdict={check_passed:'Check passed',check_failed:'Check failed',rejected:'Rejected',withdrawn:'Withdrawn'}[st]||null;
          if(conflict)verdict=null;
          var recNote=rec?('<a href="r/'+esc(rec.id)+'.html">'+esc(rec.id)+'</a>: '+esc(rec.verdict)+(rec.revoked?' (revoked: '+esc(rec.revoked.reason||'')+')':'')):'Written once a maintainer labels the result.';
          var h='<p class="status-k">Submission '+esc(sid)+link+probLink+'</p>'+warn+'<ol class="timeline">'
            +step('Received','done',s?esc(s.date):'')
            +(dup?step('Marked as a duplicate','bad','Not counted. Close the older issue or ask a maintainer.')
                 :step(need?'Fields need fixing':'Fields complete',need?'bad':'done',need?'Edit the issue; the bot re-checks it.':''))
            +step('Under review',verdict?'done':(dup||need?'todo':'now'),verdict?'':(conflict?'Conflicting status labels; a maintainer will settle it.':'A maintainer checks it; automatic checks run on the pull request.'))
            +step(verdict||'Result',verdict?(st==='check_passed'?'done':'bad'):'todo','')
            +step(rec?'Record':'Record',rec?(rec.revoked||rec.verdict!=='pass'?'bad':'done'):'todo',recNote)
            +'</ol>';
          render(h);return;
        }
        if(isClaim){
          var ls=lab('lease:').map(function(l){return l.slice(6)});
          var cs=(need||dup)?'invalid':ls.length>1?'conflict':ls.length?ls[0]:(c?c.status:'pending');
          var exp=c?c.expires:(g?new Date(Date.parse(g.created_at)+7*864e5).toISOString():'');
          var msg={active:'Active until '+esc((exp||'').replace('T',' ').slice(0,16))+' UTC. Comment /heartbeat on the issue to renew it.',
                   pending:'Waiting for the lease bot to confirm the lease (usually under a minute). Do not start before it shows Active.',
                   invalid:need?'No lease yet: some fields are missing. Edit the issue.':'No lease: marked as a duplicate of another open claim.',
                   expired:'Expired: no heartbeat for 7 days. The problem is open to others again.',
                   released:'Released'+(c&&c.release_reason?' ('+esc(c.release_reason)+')':'')+'.',
                   conflict:'The issue carries conflicting lease labels; the lease bot settles it on its next run.',
                   rejected:'No lease: this account already held 10 active claims. Submit or release one, then open a new claim.'}[cs]||esc(cs);
          render('<p class="status-k">Claim '+esc(sid)+link+probLink+'</p>'+warn+'<p class="status-big st-'+esc(cs)+'">'+esc(cap(cs))+'</p><p>'+msg+'</p>');return;
        }
        if(g&&g.html_url){render('<p>Issue #'+issue+' is not a claim or a submission'+link+'.</p>');return;}
        render(warn+'<p>Nothing found for <b>'+esc(raw)+'</b>. '+(siteOk?'':'The site data did not load; try again. ')+'Use the issue number or the SUB-/CLM- ID from the bot\'s first comment. A new ID can take a few minutes to appear here; the issue number works at once.</p>');
      });
    });
    try{history.replaceState(null,'','?id='+encodeURIComponent(raw.trim()))}catch(e){}
  }
  form.addEventListener('submit',function(){show(inp.value)});
  var q=null;try{q=new URLSearchParams(location.search).get('id')}catch(e){}
  if(q){inp.value=q;show(q);}
})();
