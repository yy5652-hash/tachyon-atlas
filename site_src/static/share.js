/* Share boxes: native share sheet where available, copy text+link, copy link. */
(function(){
  [].forEach.call(document.querySelectorAll('.sharebox'),function(b){
    var url=b.getAttribute('data-share-url'),text=b.getAttribute('data-share-text'),msg=b.querySelector('.share-msg');
    function say(t){if(msg)msg.textContent=t;}
    function copy(t,ok){
      function fb(){try{var a=document.createElement('textarea');a.value=t;a.style.position='fixed';a.style.opacity='0';document.body.appendChild(a);a.select();var r=document.execCommand('copy');document.body.removeChild(a);say(r?ok:'Copy did not work here; select the text above.');}catch(e){say('Copy did not work here; select the text above.');}}
      if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){say(ok)},fb);}else fb();
    }
    var nat=b.querySelector('.share-native');
    if(nat&&navigator.share){nat.hidden=false;nat.addEventListener('click',function(){navigator.share({title:document.title,text:text,url:url}).catch(function(){});});}
    var ct=b.querySelector('.share-copytext');if(ct)ct.addEventListener('click',function(){copy(text+' '+url,'Copied the text and the link.');});
    var cl=b.querySelector('.share-copylink');if(cl)cl.addEventListener('click',function(){copy(url,'Link copied.');});
  });
})();
