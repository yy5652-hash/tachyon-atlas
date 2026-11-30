/* Home hero: a crisp, monochrome particle-detector "event display" on Canvas 2D (no WebGL).
   Intro (~1.5 s, once per session): vertex flash, straight tracks at constant speed, hits tick on, labels type in; then the scene is still.
   Skippable. Reduced motion: no intro, no parallax, the finished scene is drawn once. */
(function(){
  var hero=document.getElementById('hero'),cv=document.getElementById('ev');
  if(!hero||!cv)return;
  var root=document.documentElement,ctx=cv.getContext('2d');
  if(!ctx)return;
  var reduce=!!(window.__reduce||root.classList.contains('rm'));
  var small=false;
  var MONO='"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace';
  var W=0,H=0,dpr=1,T=1,scene=null;

  /* ---- deterministic event ---- */
  function rng(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;var t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
  function build(){
    var R=rng(40),U=small?Math.min(H*.26,W*.4):Math.min(H*.5,W*.3);
    var cx=small?W*.5:W*.74,cy=small?H*.8:H*.52;
    var n=small?11:16,tr=[],k;
    for(k=0;k<n;k++){
      var th=(k+R()*.8)/n*Math.PI*2,hard=R()<.6;            /* hard = near-straight, high momentum */
      var p=hard?30+R()*90:2+R()*9;                          /* GeV */
      var q=R()<.5?-1:1,kap=q*(hard?.0005:.0016)*(1+R()*1.2); /* curvature per px */
      var L=U*(hard?1.0+R()*.55:.45+R()*.5),pts=[],x=cx,y=cy,ph=th,s;
      for(s=0;s<=L;s+=2){pts.push(x,y);ph+=kap*2;x+=Math.cos(ph)*2;y+=Math.sin(ph)*2;}
      tr.push({pts:pts,L:L,p:p,hard:hard,ang:th,id:k+1,hit:11+Math.floor(R()*9)});
    }
    return {U:U,cx:cx,cy:cy,tr:tr,Rc:U*.92,maxL:U*1.55};
  }

  function dark(){var t=root.getAttribute('data-theme');return t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;}
  function clamp(v,a,b){return v<a?a:v>b?b:v;}

  function draw(t){
    if(!scene)return;
    var d=dark(),ink=d?'242,244,248':'11,13,18',acc=d?'255,255,255':'7,145,179';
    var S=scene,cx=S.cx,cy=S.cy,U=S.U,x,y,k;
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
    ctx.lineCap='butt';ctx.lineJoin='round';ctx.lineWidth=1;
    /* fine grid */
    var ga=clamp(t/.3,0,1),g=32;
    for(x=cx%g;x<W;x+=g){var maj=Math.round((x-cx)/g)%4===0;ctx.strokeStyle='rgba('+ink+','+((maj?.10:.045)*ga)+')';ctx.beginPath();ctx.moveTo(Math.round(x)+.5,0);ctx.lineTo(Math.round(x)+.5,H);ctx.stroke();}
    for(y=cy%g;y<H;y+=g){var maj2=Math.round((y-cy)/g)%4===0;ctx.strokeStyle='rgba('+ink+','+((maj2?.10:.045)*ga)+')';ctx.beginPath();ctx.moveTo(0,Math.round(y)+.5);ctx.lineTo(W,Math.round(y)+.5);ctx.stroke();}
    /* axes with ticks through the vertex */
    ctx.strokeStyle='rgba('+ink+','+(.35*ga)+')';ctx.beginPath();
    ctx.moveTo(cx-U*1.7,Math.round(cy)+.5);ctx.lineTo(cx+U*1.7,Math.round(cy)+.5);ctx.moveTo(Math.round(cx)+.5,cy-U*1.3);ctx.lineTo(Math.round(cx)+.5,cy+U*1.3);ctx.stroke();
    ctx.beginPath();
    for(var a=-1.7*U;a<=1.7*U;a+=16){var tl=Math.round(a/16)%5===0?7:3;ctx.moveTo(Math.round(cx+a)+.5,cy-tl);ctx.lineTo(Math.round(cx+a)+.5,cy+tl);}
    for(var b=-1.3*U;b<=1.3*U;b+=16){var tl2=Math.round(b/16)%5===0?7:3;ctx.moveTo(cx-tl2,Math.round(cy+b)+.5);ctx.lineTo(cx+tl2,Math.round(cy+b)+.5);}
    ctx.stroke();
    /* calorimeter tick marks (radial dashes, no continuous line) */
    var ca=clamp((t-.4)/.35,0,1);
    if(ca>0){ctx.strokeStyle='rgba('+ink+','+(.32*ca)+')';ctx.beginPath();
      for(k=0;k<120;k++){var an=k*Math.PI/60,len=k%5===0?10:4,r0=S.Rc+8;
        ctx.moveTo(cx+Math.cos(an)*r0,cy+Math.sin(an)*r0);ctx.lineTo(cx+Math.cos(an)*(r0+len),cy+Math.sin(an)*(r0+len));}
      ctx.stroke();}
    /* tracks: constant head speed (px per unit t), straight or gently curved */
    var head=Math.max(0,t-.1)/.6*S.maxL;
    S.tr.forEach(function(tk){
      var n=Math.min(tk.pts.length/2-1,Math.floor(head/2));if(n<1)return;
      ctx.strokeStyle='rgba('+ink+',.78)';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(tk.pts[0],tk.pts[1]);
      for(var i=1;i<=n;i++)ctx.lineTo(tk.pts[i*2],tk.pts[i*2+1]);ctx.stroke();
      /* hit marks along the path */
      ctx.beginPath();
      for(var j=15;j<=n;j+=Math.round(tk.hit/2)){
        var px=tk.pts[j*2],py=tk.pts[j*2+1],qx=tk.pts[j*2-2],qy=tk.pts[j*2-1],dx=px-qx,dy=py-qy,m=Math.hypot(dx,dy)||1,nx=-dy/m*3,ny=dx/m*3;
        ctx.moveTo(px-nx,py-ny);ctx.lineTo(px+nx,py+ny);}
      ctx.stroke();
      /* calorimeter deposit bar where the track crosses Rc */
      var ic=Math.floor(S.Rc/2);
      if(n>=ic&&ic<tk.pts.length/2){var ex=tk.pts[ic*2],ey=tk.pts[ic*2+1],ux=(ex-cx)/S.Rc,uy=(ey-cy)/S.Rc,bl=Math.min(34,tk.p*.45+4);
        ctx.strokeStyle='rgba('+ink+',.9)';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(ex,ey);ctx.lineTo(ex+ux*bl,ey+uy*bl);ctx.stroke();ctx.lineWidth=1;}
      /* bright head while the track is still travelling */
      if(head<tk.L&&n>2){var h0=Math.max(0,n-14);ctx.strokeStyle='rgba('+acc+',1)';ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(tk.pts[h0*2],tk.pts[h0*2+1]);
        for(var m2=h0+1;m2<=n;m2++)ctx.lineTo(tk.pts[m2*2],tk.pts[m2*2+1]);ctx.stroke();ctx.lineWidth=1;}
    });
    /* vertex marker + flash */
    ctx.fillStyle='rgba('+ink+',1)';ctx.fillRect(Math.round(cx)-2,Math.round(cy)-2,5,5);
    var f=t<.2?Math.sin(clamp(t/.2,0,1)*Math.PI):0;
    if(f>0){var fl=14+90*f;ctx.strokeStyle='rgba('+acc+','+f+')';ctx.lineWidth=1.5;ctx.beginPath();
      ctx.moveTo(cx-fl,cy);ctx.lineTo(cx+fl,cy);ctx.moveTo(cx,cy-fl);ctx.lineTo(cx,cy+fl);
      ctx.moveTo(cx-fl*.6,cy-fl*.6);ctx.lineTo(cx+fl*.6,cy+fl*.6);ctx.moveTo(cx-fl*.6,cy+fl*.6);ctx.lineTo(cx+fl*.6,cy-fl*.6);ctx.stroke();ctx.lineWidth=1;}
    /* HUD labels type in */
    var la=clamp((t-.5)/.45,0,1);
    function lab(txt,x0,y0,al,right){var c=Math.floor(txt.length*la);if(c<=0)return;ctx.fillStyle='rgba('+ink+','+al+')';ctx.font='400 11px '+MONO;ctx.textAlign=right?'right':'left';ctx.fillText(txt.slice(0,c),x0,y0);}
    ctx.textBaseline='alphabetic';
    lab('V0  0.00  0.00  0.00',cx+10,cy+22,.75,false);
    S.tr.filter(function(q){return q.hard;}).slice(0,small?0:5).forEach(function(q){
      var i=q.pts.length/2-1,right=Math.cos(q.ang)<0;
      lab('TRK '+(q.id<10?'0':'')+q.id+'  '+q.p.toFixed(1)+' GeV',q.pts[i*2]+(right?-6:6),q.pts[i*2+1]+(Math.sin(q.ang)>=0?12:-5),.7,right);});
    var rx=W-16,ty=small?30:72;
    lab('EVT 0040',rx,ty,.9,true);lab('RUN 261130  LS 118',rx,ty+16,.6,true);lab('√s 13.6 TeV',rx,ty+32,.6,true);
    if(!small){lab('B 3.8 T   η ±2.4',rx,H-54,.6,true);lab('|————| 10 cm',rx,H-38,.6,true);}
    /* fade the scene under the text column */
    ctx.globalCompositeOperation='destination-out';
    var gr=small?ctx.createLinearGradient(0,0,0,H*.6):ctx.createLinearGradient(0,0,W*.6,0);
    gr.addColorStop(0,'rgba(0,0,0,.92)');gr.addColorStop(small?.9:.78,'rgba(0,0,0,.4)');gr.addColorStop(1,'rgba(0,0,0,0)');
    ctx.fillStyle=gr;
    if(small)ctx.fillRect(0,0,W,H*.6);else ctx.fillRect(0,0,W*.6,H);
    ctx.globalCompositeOperation='source-over';
  }

  function size(){
    W=hero.clientWidth;H=hero.clientHeight;small=W<900;dpr=Math.min(window.devicePixelRatio||1,2);
    cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);scene=build();draw(T);
  }
  var lastW=hero.clientWidth;
  addEventListener('resize',function(){if(hero.clientWidth!==lastW){lastW=hero.clientWidth;size();}});
  new MutationObserver(function(){draw(T);}).observe(root,{attributes:true,attributeFilter:['data-theme']});
  try{matchMedia('(prefers-color-scheme: dark)').addEventListener('change',function(){draw(T);});}catch(e){}
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){draw(T);});

  /* ---- intro ---- */
  var introOn=root.classList.contains('intro')&&!reduce&&window.gsap&&performance.now()<1800;
  if(root.classList.contains('intro')&&!introOn)root.classList.remove('intro');
  if(!introOn){T=1;size();}
  else{
    try{sessionStorage.setItem('ta_intro','1');}catch(e){}
    T=0;size();
    var h1=hero.querySelector('h1'),eb=hero.querySelector('.eyebrow'),ld=hero.querySelector('.lede');
    var btns=[].slice.call(hero.querySelectorAll('.cta .btn')),words=[];
    [].slice.call(h1.childNodes).forEach(function(n){
      if(n.nodeType!==3)return;
      n.textContent.split(/(\s+)/).forEach(function(t){
        if(!t)return;
        if(/^\s+$/.test(t)){h1.insertBefore(document.createTextNode(' '),n);return;}
        var sp=document.createElement('span');sp.className='iw';sp.textContent=t;h1.insertBefore(sp,n);words.push(sp);
      });
      h1.removeChild(n);
    });
    gsap.set(words,{opacity:0,y:24});gsap.set([eb,ld].concat(btns),{opacity:0,y:12});
    root.classList.add('intro-go');
    gsap.ticker.lagSmoothing(0);
    var st={t:0},skipped=false,cap=0;
    var tl=gsap.timeline({onComplete:done});
    tl.to(st,{t:1,duration:1.5,ease:'none',onUpdate:function(){T=st.t;draw(T);}},0)
      .to(eb,{opacity:1,y:0,duration:.4,ease:'power2.out'},.05)
      .to(words,{opacity:1,y:0,duration:.55,stagger:.07,ease:'power3.out'},.12)
      .to(ld,{opacity:1,y:0,duration:.45,ease:'power2.out'},.8)
      .to(btns,{opacity:1,y:0,duration:.4,stagger:.08,ease:'power2.out'},.95);
    var evs=['pointerdown','keydown','wheel','touchstart','scroll'];
    cap=setTimeout(skip,2500);
    evs.forEach(function(ev){addEventListener(ev,skip,{passive:true});});
    function skip(){if(skipped)return;skipped=true;tl.progress(1);}
    function done(){
      clearTimeout(cap);gsap.ticker.lagSmoothing(500,33);
      evs.forEach(function(ev){removeEventListener(ev,skip);});
      gsap.set(words.concat([eb,ld],btns),{clearProps:'opacity,transform'});
      root.classList.remove('intro','intro-go');T=1;draw(1);
    }
  }

  /* very slow parallax on scroll (off under reduced motion) */
  if(!reduce){
    var q=false;
    addEventListener('scroll',function(){if(q)return;q=true;requestAnimationFrame(function(){q=false;cv.style.transform='translate3d(0,'+(Math.min(scrollY,H)*.06).toFixed(1)+'px,0)';});},{passive:true});
  }
})();
