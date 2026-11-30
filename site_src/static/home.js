/* Home hero: "light through a gravitational field", v6. Canvas 2D, precomputed once, theme-aware.
   Dark: deep-space sky (same colour as the page). Light: a star chart on paper (ink dots by magnitude, graphite lines).
   Physics: blackbody star colours, power-law magnitudes, thin point-mass lens (beta = theta - thetaE^2/theta),
   a few evenly spaced rays bending toward the mass (weak-field alpha ~ 1/b, exaggerated, order preserved).
   Intro ~1.5 s once per session (skippable); then still. Parallax <= 6 px (scroll/pointer), off for reduced motion. */
(function(){
  var hero=document.getElementById('hero'),cv=document.getElementById('ev');
  if(!hero||!cv)return;
  var root=document.documentElement,ctx=cv.getContext('2d');
  if(!ctx)return;
  var reduce=!!(window.__reduce||root.classList.contains('rm'));
  var small=false,MONO='"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace';
  var W=0,H=0,dpr=1,T=1,S=null,par={px:0,py:0,sy:0};

  function rng(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;var t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
  function clamp(v,a,b){return v<a?a:v>b?b:v;}
  function isDark(){
    var a=root.getAttribute('data-theme');
    if(a==='dark')return true;if(a==='light')return false;
    return !!(window.matchMedia&&matchMedia('(prefers-color-scheme:dark)').matches);
  }
  /* blackbody temperature (K) -> sRGB (Tanner Helland fit, valid 1000-40000 K) */
  function bb(K){
    var t=K/100,r,g,b;
    r=t<=66?255:329.698727446*Math.pow(t-60,-0.1332047592);
    g=t<=66?99.4708025861*Math.log(t)-161.1195681661:288.1221695283*Math.pow(t-60,-0.0755148492);
    b=t>=66?255:(t<=19?0:138.5177312231*Math.log(t-10)-305.0447927307);
    return [clamp(r,0,255),clamp(g,0,255),clamp(b,0,255)];
  }
  /* mix blackbody colour toward a base colour (w = share of base), subtle tint */
  function tint(K,base,w,a){var c=bb(K);return 'rgba('+Math.round(c[0]+(base[0]-c[0])*w)+','+Math.round(c[1]+(base[1]-c[1])*w)+','+Math.round(c[2]+(base[2]-c[2])*w)+','+a.toFixed(3)+')';}

  /* Poisson-disk-like dart throwing: no clumps */
  function poisson(R,n,minD,x0,x1,y0,y1,avoid){
    var pts=[],tries=0,d=minD,i,ok,p;
    while(pts.length<n&&tries<n*400){
      tries++;
      p={x:x0+(x1-x0)*R(),y:y0+(y1-y0)*R()};
      if(avoid&&avoid(p))continue;
      ok=true;for(i=0;i<pts.length;i++){var dx=pts[i].x-p.x,dy=pts[i].y-p.y;if(dx*dx+dy*dy<d*d){ok=false;break;}}
      if(ok)pts.push(p);else if(tries%(n*40)===0)d*=.92;
    }
    return pts;
  }

  function build(){
    var R=rng(83),lx=small?W*.5:W*.72,ly=small?H*.84:H*.46;
    var E=small?Math.min(W,H)*.06:Math.min(H,W*.5)*.055,rd=E*.2;
    var n=small?clamp(Math.round(W*H/9000),30,48):clamp(Math.round(W*H/7000),60,110);
    var area=W*H*.84,minD=.72*Math.sqrt(area/n);
    var pts=poisson(R,n,minD,10,W-10,10,H*.84,function(p){return Math.hypot(p.x-lx,p.y-ly)<1.5*E;});
    var mmin=1,mmax=6.2,span=Math.pow(10,.6*(mmax-mmin))-1,st=[],i;
    pts.forEach(function(p){
      var m=mmin+Math.log10(1+R()*span)/.6,f=Math.pow(10,-.4*(m-mmin));
      st.push({x:p.x,y:p.y,m:m,f:f,K:3200*Math.pow(10,Math.pow(R(),1.6)),r:R(),lay:R()<.45?.4:.75,sz:clamp(.8+(mmax-m)*.24,.8,1.9)});
    });
    st.sort(function(a,b){return a.m-b.m;});
    var nc=small?3:5;for(i=0;i<nc&&i<st.length;i++){st[i].cross=true;st[i].sz=Math.max(st[i].sz,1.5);}
    /* 2-3 short lensed arcs of background galaxies right behind the lens, spread in angle */
    var ga=small?[.9,4.1]:[.55,2.35,4.3],arcs=ga.map(function(ph,k){return {ph:ph+R()*.3,d:E*(.5+.35*R()),sg:E*.1,r:.2+k*.1};});
    /* rays: evenly spaced impact parameters, smooth bend toward the mass, never crossing (y = b - c*f with c < b) */
    var g=small?1.4*E:2.1*E,bs=small?[-1,1].map(function(s){return [.5*g*s,1.5*g*s];}).reduce(function(a,b){return a.concat(b);}):[-2.5,-1.5,-.5,.5,1.5,2.5].map(function(k){return k*g;});
    var x0=small?W*.04:W*.4,wd=3.2*E,rays=[];
    function fs(s){return .5*(1+s/Math.sqrt(s*s+wd*wd));}
    bs.forEach(function(b){
      var ab=Math.abs(b),sg=b<0?-1:1,c=.5*Math.sqrt(E*ab)*1.0,pts=[],x,f0=fs(x0-lx);
      for(x=x0;x<=W+6;x+=4){pts.push(x,ly+b-sg*c*(fs(x-lx)-f0)/(1-f0));}
      rays.push(pts);
    });
    return {lx:lx,ly:ly,E:E,rd:rd,st:st,arcs:arcs,rays:rays,x0:x0,rw:small?W*.2:W*.16};
  }

  function draw(t){
    if(!S)return;
    var dark=isDark(),lx=S.lx,ly=S.ly,E=S.E,rd=S.rd,k;
    var INK=dark?[236,242,250]:[22,30,42];
    function ink(a){return 'rgba('+INK[0]+','+INK[1]+','+INK[2]+','+a+')';}
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
    ctx.globalAlpha=1;ctx.lineWidth=1;ctx.lineCap='butt';
    function off(f){return [f*6*clamp(par.px,-1,1),f*6*clamp(.6*par.sy+.4*par.py,-1,1)];}
    var o1=off(.4),o2=off(.75);
    function cross(X,Y,ar,c){ctx.strokeStyle=c;ctx.lineWidth=1;ctx.beginPath();
      ctx.moveTo(X-ar,Y+.5);ctx.lineTo(X+ar,Y+.5);ctx.moveTo(X+.5,Y-ar);ctx.lineTo(X+.5,Y+ar);ctx.stroke();}
    function dot(X,Y,r,c){ctx.fillStyle=c;ctx.beginPath();ctx.arc(X,Y,r,0,6.2832);ctx.fill();}
    /* stars; the few near the mass are displaced by the lens (both images when the second is visible) */
    S.st.forEach(function(s){
      var fa=clamp((t-s.r*.3)/.2,0,1);if(fa<=0)return;
      var o=s.lay===.4?o1:o2,bx=s.x+o[0]-lx,by=s.y+o[1]-ly,d=Math.hypot(bx,by)||1e-3;
      var a=dark?clamp(.55+.45*Math.pow(s.f,.25),0,1):clamp(.65+.35*Math.pow(s.f,.25),0,1);
      var c=dark?tint(s.K,[255,255,255],.55,a):tint(s.K,INK,.88,a),ux=bx/d,uy=by/d;
      ctx.globalAlpha=fa;
      if(d>6*E){
        var X=lx+bx,Y=ly+by;dot(X,Y,s.sz,c);
        if(s.cross)cross(Math.round(X),Math.round(Y),(6+12*s.f)|0,dark?tint(s.K,[255,255,255],.7,.45):ink(.5));
        return;
      }
      var q=Math.sqrt(d*d+4*E*E),th=[(d+q)/2,(d-q)/2];
      for(k=0;k<2;k++){
        var tt=th[k],at=Math.abs(tt);if(at<rd*2.2)continue;
        ctx.globalAlpha=fa*(k?.5:1);dot(lx+ux*tt,ly+uy*tt,s.sz*(k?.8:1),c);
      }
    });
    ctx.globalAlpha=1;
    var la=clamp((t-.3)/.2,0,1);
    /* at most two faint dashed contours, close to the mass */
    if(la>0){ctx.strokeStyle=ink(.2*la);ctx.setLineDash([2,6]);
      (small?[2.1]:[2.1,3.3]).forEach(function(m){ctx.beginPath();ctx.arc(lx,ly,m*E,0,6.2832);ctx.stroke();});ctx.setLineDash([]);}
    /* short lensed arcs (2-3), each well under a quarter turn */
    if(la>0){ctx.lineCap='round';ctx.strokeStyle=ink(.55*la);
      S.arcs.forEach(function(A){
        var ux=Math.cos(A.ph),uy=Math.sin(A.ph),th=(A.d+Math.sqrt(A.d*A.d+4*E*E))/2,an=Math.atan2(uy,ux),dl=clamp(A.sg*3/th,.12,.4);
        ctx.lineWidth=1.4;ctx.beginPath();ctx.arc(lx,ly,th,an-dl,an+dl);ctx.stroke();
      });ctx.lineWidth=1;ctx.lineCap='butt';}
    /* rays: straight in from the left, bending smoothly past the mass */
    var rp=clamp((t-.35)/.45,0,1);rp=1-Math.pow(1-rp,2);
    if(rp>0){
      var xl=S.x0+(W-S.x0)*rp+4;
      ctx.save();ctx.beginPath();ctx.rect(0,0,xl,H);ctx.clip();
      var gr=ctx.createLinearGradient(S.x0,0,S.x0+S.rw,0);
      gr.addColorStop(0,ink(0));gr.addColorStop(1,ink(dark?.26:.3));
      ctx.strokeStyle=gr;
      S.rays.forEach(function(pts){ctx.beginPath();ctx.moveTo(pts[0],pts[1]+.5);for(var j=2;j<pts.length;j+=2)ctx.lineTo(pts[j],pts[j+1]+.5);ctx.stroke();});
      ctx.restore();
    }
    /* the mass: a small solid dot (no halo) */
    if(la>0){ctx.globalAlpha=la;dot(lx,ly,Math.max(rd,2.2),ink(.95));ctx.globalAlpha=1;}
    /* three mono labels on one right margin */
    var ta=clamp((t-.78)/.22,0,1);
    function lab(txt,y0,al){var c=Math.round(txt.length*ta);if(c<=0)return;ctx.fillStyle=ink(al);ctx.font='400 '+(small?10:11)+'px '+MONO;ctx.textAlign='right';ctx.textBaseline='alphabetic';ctx.fillText(txt.slice(0,c),W-16,y0);}
    if(!small){lab('θ_E = 1.2″',28,.8);lab('α = 4GM/c²b',44,.65);lab('z = 0.83',60,.65);}
    else{var y1=ly+3.4*E;lab('θ_E = 1.2″',y1,.75);lab('z = 0.83',y1+15,.6);}
    /* soften the scene under the text column */
    ctx.globalCompositeOperation='destination-out';
    var gg=small?ctx.createLinearGradient(0,0,0,H*.5):ctx.createLinearGradient(0,0,W*.56,0);
    gg.addColorStop(0,'rgba(0,0,0,.8)');gg.addColorStop(small?.85:.7,'rgba(0,0,0,.45)');gg.addColorStop(1,'rgba(0,0,0,0)');
    ctx.fillStyle=gg;if(small)ctx.fillRect(0,0,W,H*.5);else ctx.fillRect(0,0,W*.56,H);
    ctx.globalCompositeOperation='source-over';
  }

  function size(){
    W=hero.clientWidth;H=hero.clientHeight;small=W<900;dpr=Math.min(window.devicePixelRatio||1,2);
    cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);S=build();draw(T);
  }
  var lastW=hero.clientWidth,lastH=hero.clientHeight;
  addEventListener('resize',function(){if(hero.clientWidth!==lastW||Math.abs(hero.clientHeight-lastH)>80){lastW=hero.clientWidth;lastH=hero.clientHeight;size();}});
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){draw(T);});
  /* theme switch (toggle button or system setting) redraws the canvas */
  try{new MutationObserver(function(){draw(T);}).observe(root,{attributes:true,attributeFilter:['data-theme','class']});}catch(e){}
  try{var mq=matchMedia('(prefers-color-scheme:dark)');(mq.addEventListener?mq.addEventListener('change',function(){draw(T);}):mq.addListener&&mq.addListener(function(){draw(T);}));}catch(e){}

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
    var stt={t:0},skipped=false,cap=0;
    var tl=gsap.timeline({onComplete:done});
    tl.to(stt,{t:1,duration:1.5,ease:'none',onUpdate:function(){T=stt.t;draw(T);}},0)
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

  /* parallax between star layers, at most 6 px; redraw only when scroll/pointer moves */
  if(!reduce){
    var q=false;
    function sched(){if(q)return;q=true;requestAnimationFrame(function(){q=false;if(T>=1)draw(1);});}
    addEventListener('scroll',function(){par.sy=clamp(scrollY/Math.max(H,1),0,1);sched();},{passive:true});
    if(matchMedia('(pointer:fine)').matches)hero.addEventListener('pointermove',function(e){var r=hero.getBoundingClientRect();par.px=(e.clientX-r.left)/r.width*2-1;par.py=(e.clientY-r.top)/r.height*2-1;sched();},{passive:true});
  }
})();
