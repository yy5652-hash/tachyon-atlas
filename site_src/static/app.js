(function(){
  var menu=document.getElementById('menu');
  if(menu){
    var wide=matchMedia('(min-width:900px)');
    var sum=menu.querySelector('summary');
    function sync(){if(wide.matches){menu.open=true;}else if(menu.dataset.wide==='1'){menu.open=false;}
      menu.dataset.wide=wide.matches?'1':'0';}
    sync();
    (wide.addEventListener?wide.addEventListener('change',sync):wide.addListener(sync));
    menu.addEventListener('toggle',function(){sum.setAttribute('aria-expanded',menu.open?'true':'false');});
    sum.setAttribute('aria-expanded',menu.open?'true':'false');
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!wide.matches&&menu.open){menu.open=false;sum.focus();}});
    document.addEventListener('click',function(e){if(!wide.matches&&menu.open&&!menu.contains(e.target))menu.open=false;});
  }
  var root=document.documentElement;
  var tg=document.getElementById('theme-toggle');
  if(tg){tg.addEventListener('click',function(){
    var cur=root.getAttribute('data-theme');
    if(!cur){cur=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}
    var next=cur==='dark'?'light':'dark';
    root.setAttribute('data-theme',next);
    try{if(window.TAConsent&&TAConsent.has('preferences')){localStorage.setItem('theme',next)}else{sessionStorage.setItem('theme',next)}}catch(e){}
  });}
  var btn=document.getElementById('copy'),ta=document.getElementById('prompt'),msg=document.getElementById('copied');
  if(btn&&ta){btn.addEventListener('click',function(){
    function done(t){if(msg)msg.textContent=t;}
    var fail='Copy did not work here: the text is selected, press Ctrl+C or Cmd+C.';
    function legacy(){try{done(document.execCommand('copy')?'Copied.':fail)}catch(e){done(fail)}}
    ta.select();
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(ta.value).then(function(){done('Copied.')},legacy);}
    else{legacy();}
  });}
})();
