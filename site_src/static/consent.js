/* Cookie consent: banner (Accept all / Reject all / Customize), settings dialog, footer re-open.
   The choice is kept in one first-party cookie, ta_consent (180 days). Optional storage today is only
   "preferences" (remembering the light/dark theme across visits). Global Privacy Control = Reject all.
   Other scripts can ask window.TAConsent.has('preferences') or listen for the 'ta:consent' event. */
(function(){
  var NAME='ta_consent', VER='1', MAXAGE=180*24*3600;
  var root=document.documentElement;
  var gpc=navigator.globalPrivacyControl===true;

  function read(){
    var m=document.cookie.match(/(?:^|;\s*)ta_consent=([^;]+)/);
    if(!m)return null;
    var v=decodeURIComponent(m[1]).split('.');      // VER.p<0|1>.<source>.<yyyymmdd>
    if(v[0]!==VER)return null;                      // policy changed: ask again
    return {preferences:v[1]==='p1', source:v[2]||'u'};
  }
  function write(c,src){
    var d=new Date(),ymd=''+d.getUTCFullYear()+('0'+(d.getUTCMonth()+1)).slice(-2)+('0'+d.getUTCDate()).slice(-2);
    document.cookie=NAME+'='+[VER,c.preferences?'p1':'p0',src,ymd].join('.')+';Max-Age='+MAXAGE+';Path=/;SameSite=Lax'+(location.protocol==='https:'?';Secure':'');
  }
  var state=read();

  function apply(c){
    // preferences off: forget the remembered theme, keep the current one for this tab only
    try{
      if(!c.preferences){
        var t=localStorage.getItem('theme');
        if(t){sessionStorage.setItem('theme',t);localStorage.removeItem('theme');}
      }else{
        var s=sessionStorage.getItem('theme');
        if(s){localStorage.setItem('theme',s);}
      }
    }catch(e){}
    try{document.dispatchEvent(new CustomEvent('ta:consent',{detail:c}))}catch(e){}
  }
  function save(c,src){
    state={preferences:!!c.preferences,source:src};
    write(state,src);apply(state);
    var wasAsk=root.classList.contains('cc-ask');
    root.classList.remove('cc-ask');
    // the banner just disappeared under the keyboard focus: move it to the page content
    if(wasAsk&&banner&&banner.contains(document.activeElement)){var m=document.getElementById('main');if(m)m.focus({preventScroll:true});}
  }

  window.TAConsent={
    get:function(){return state},
    has:function(k){return !!(state&&state[k])},
    open:openDialog
  };

  // GPC with no stored choice: treat as Reject all, no banner
  if(!state&&gpc){save({preferences:false},'g');}
  if(!state){root.classList.add('cc-ask');}

  var banner=document.getElementById('cc');
  var dlg=document.getElementById('ccd');
  var sw=dlg&&dlg.querySelector('input[name="preferences"]');
  var opener=null;

  function openDialog(){
    if(!dlg)return;
    opener=document.activeElement;
    if(sw)sw.checked=!!(state&&state.preferences);
    var note=dlg.querySelector('.cc-gpc');if(note)note.hidden=!gpc;
    if(dlg.showModal){dlg.showModal();}else{dlg.setAttribute('open','');}
    var first=dlg.querySelector('input,button');if(first)first.focus();
  }
  function closeDialog(){
    if(!dlg)return;
    if(dlg.close){dlg.close();}else{dlg.removeAttribute('open');}
  }
  if(dlg){
    dlg.addEventListener('close',function(){
      if(root.classList.contains('cc-ask')){var b=banner&&banner.querySelector('button');if(b){b.focus();return;}}
      if(opener&&opener.focus&&opener.offsetParent!==null){opener.focus();return;}
      var m=document.getElementById('main');if(m)m.focus({preventScroll:true});
    });
  }

  // a link to #cookie-settings opens the dialog
  function hash(){if(location.hash==='#cookie-settings')openDialog();}
  hash();window.addEventListener('hashchange',hash);

  document.addEventListener('click',function(e){
    var t=e.target.closest&&e.target.closest('[data-cc]');
    if(!t)return;
    var a=t.getAttribute('data-cc');
    if(a==='accept'){save({preferences:true},'u');closeDialog();}
    else if(a==='reject'){save({preferences:false},'u');closeDialog();}
    else if(a==='save'){save({preferences:!!(sw&&sw.checked)},'u');closeDialog();}
    else if(a==='open'){e.preventDefault();openDialog();}
  });
})();
