/* Scroll-driven vortex: home hero only. Original canvas drawing. */
(function(){
  var cv=document.getElementById('vortex'),hero=document.getElementById('hero');
  if(!cv||!hero)return;
  if(window.__reduce||document.documentElement.classList.contains('rm'))return; /* static gradient instead */
  var ctx=cv.getContext('2d'); if(!ctx)return;
  var W=0,H=0,dpr=1,visible=true,queued=false;
  function size(){dpr=Math.min(window.devicePixelRatio||1,2);
    W=hero.clientWidth;H=hero.clientHeight;cv.width=W*dpr;cv.height=H*dpr;draw();}
  function draw(){
    queued=false; if(!visible)return;
    var rgb=getComputedStyle(document.documentElement).getPropertyValue('--vx').trim()||'10,110,140';
    var p=Math.max(0,Math.min(1,window.scrollY/Math.max(1,hero.offsetHeight)));
    var t=window.scrollY/260;
    var cx=W*(W>700?.7:.5),cy=H*.42,R=Math.hypot(W,H);
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);ctx.lineWidth=1;
    var arms=5;
    for(var a=0;a<arms;a++){
      ctx.beginPath();
      for(var i=0;i<=140;i++){
        var f=i/140,r=(0.02+f)*R*(0.55+0.5*p)*0.8;
        var th=a*2*Math.PI/arms+f*5.5+t*(1.1+p);
        var x=cx+r*Math.cos(th),y=cy+r*Math.sin(th)*0.8;
        i?ctx.lineTo(x,y):ctx.moveTo(x,y);
      }
      ctx.strokeStyle='rgba('+rgb+','+(0.30-0.12*p).toFixed(3)+')';ctx.stroke();
    }
    for(var k=1;k<=9;k++){
      var rr=((k+t*0.35)%9)/9*R*0.6;
      ctx.beginPath();ctx.ellipse(cx,cy,rr,rr*0.8,t*0.2,0,Math.PI*2);
      ctx.strokeStyle='rgba('+rgb+','+(0.16*(1-rr/(R*0.6))).toFixed(3)+')';ctx.stroke();
    }
  }
  function req(){if(!queued){queued=true;requestAnimationFrame(draw);}}
  addEventListener('scroll',req,{passive:true});
  addEventListener('resize',size);
  if('IntersectionObserver' in window){new IntersectionObserver(function(e){visible=e[0].isIntersecting;if(visible)req();}).observe(hero);}
  new MutationObserver(req).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  size();
})();
