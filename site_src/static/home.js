/* Home hero: "light through a gravitational field", v6. Canvas 2D, precomputed once, theme-aware.
   Dark: deep-space sky (same colour as the page). Light: a star chart on paper (ink dots by magnitude, graphite lines).
   Physics: blackbody star colours, power-law magnitudes, thin point-mass lens (beta = theta - thetaE^2/theta),
   a few evenly spaced rays bending toward the mass (weak-field alpha ~ 1/b, exaggerated, order preserved).
   Intro v7 (home.js): fly-in streaks, aperture zoom, hard cut; once per session (skippable); then still. Parallax <= 6 px (scroll/pointer), off for reduced motion. */
(function(){
  var hero=document.getElementById('hero'),cv=document.getElementById('ev');
  if(!hero||!cv)return;
  var root=document.documentElement,ctx0=cv.getContext('2d');
  if(!ctx0)return;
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

  function draw(t,c2,m){
    if(!S)return;
    var ctx=c2||ctx0;
    var dark=isDark(),lx=S.lx,ly=S.ly,E=S.E,rd=S.rd,k;
    var INK=dark?[236,242,250]:[22,30,42];
    function ink(a){return 'rgba('+INK[0]+','+INK[1]+','+INK[2]+','+a+')';}
    ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,ctx.canvas.width,ctx.canvas.height);
    if(m)ctx.setTransform(m[0],0,0,m[0],m[1],m[2]);else ctx.setTransform(dpr,0,0,dpr,0,0);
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
    /* phones: no labels (they collide with the stat tiles and are too small to read) */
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

  /* ---- intro (v7): fly-in, aperture zoom, hard cut. Scene time 2.2 s played at SPEED (about 0.9 s real), then text; once per session ---- */
  var qs=location.search,forceI=/[?&]intro=1/.test(qs),tm=/[?&]introT=([0-9.]+)/.exec(qs),FIX=tm?parseFloat(tm[1]):null;
  var CUT=2.2,SPEED=2.4,introOn=root.classList.contains('intro')&&!reduce&&window.gsap&&(performance.now()<1800||FIX!==null)&&scrollY<40;
  if(root.classList.contains('intro')&&!introOn)root.classList.remove('intro');
  if(!introOn){T=1;size();}
  else{
    if(FIX===null){try{sessionStorage.setItem('ta_intro','1');}catch(e){}}
    T=1;size();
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
    var tx=words.concat([eb,ld],btns);
    var oc=document.createElement('canvas');oc.setAttribute('aria-hidden','true');
    oc.style.cssText='position:fixed;left:0;top:0;width:100%;height:100%;z-index:30;pointer-events:none';
    document.body.appendChild(oc);
    var o2=oc.getContext('2d'),sc=document.createElement('canvas'),s2=sc.getContext('2d');
    var VW=innerWidth||root.clientWidth||1,VH=innerHeight||root.clientHeight||1,od=Math.min(window.devicePixelRatio||1,VW<900?1.25:2),dk=isDark();
    oc.style.width=VW+'px';oc.style.height=VH+'px';
    oc.width=sc.width=Math.max(2,Math.round(VW*od));oc.height=sc.height=Math.max(2,Math.round(VH*od));
    var bgc=getComputedStyle(document.body).backgroundColor||(dk?'#05070b':'#f4f6f9');
    var IK=dk?[242,246,252]:[22,30,42];
    function ik(a){return 'rgba('+IK[0]+','+IK[1]+','+IK[2]+','+a.toFixed(3)+')';}
    var Vx=VW*.47,Vy=VH*.45,dg=Math.hypot(VW,VH),R2=rng(7),NS=VW<700?44:180,K=dg*.26,st2=[],i2;
    for(i2=0;i2<NS;i2++)st2.push({a:R2()*6.2832,r:.05+Math.pow(R2(),.8)*.95,z:.05+R2()*.95,b:.55+.45*R2()});
    var hr0=hero.getBoundingClientRect().top+scrollY,LV={x:S.lx,y:hr0+S.ly};
    function eio(x){return x<.5?2*x*x:1-Math.pow(-2*x+2,2)/2;}
    function eio3(x){return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}
    var FLY=1.25,DMAX=3.2;
    function Dz(t){return DMAX*eio(clamp(t/FLY,0,1));}
    function tachZ(t){var u=clamp((t-.1)/.95,0,1);return 1.7*(1-Math.pow(u,2.3))+.025;}
    function frame(t){
      o2.setTransform(od,0,0,od,0,0);o2.globalAlpha=1;o2.fillStyle=bgc;o2.fillRect(0,0,VW,VH);
      /* 1. fly-in: perspective streaks, brightness ~ 1/z, speed eases in then out */
      var fa=1-clamp((t-1.05)/.3,0,1);
      if(fa>0){
        var D=Dz(t),v=(Dz(t+.01)-Dz(t-.01))/.02;o2.lineWidth=1;o2.lineCap='butt';
        st2.forEach(function(s){
          var z=(((s.z-D)%1)+1)%1;if(z<.04)return;
          var zt=Math.min(1.2,z+Math.max(v,0)*.05),x1=Vx+Math.cos(s.a)*K*s.r/z,y1=Vy+Math.sin(s.a)*K*s.r/z;
          if(x1<-40||x1>VW+40||y1<-40||y1>VH+40)return;
          var x0=Vx+Math.cos(s.a)*K*s.r/zt,y0=Vy+Math.sin(s.a)*K*s.r/zt,al=clamp((.1/z+.1)*s.b,.06,1)*fa;
          o2.strokeStyle=ik(al);o2.beginPath();
          if(Math.hypot(x1-x0,y1-y0)<1.2){o2.fillStyle=ik(al);o2.fillRect(Math.round(x1),Math.round(y1),1,1);}
          else{o2.moveTo(x0,y0);o2.lineTo(x1,y1);o2.stroke();}
        });
        /* the tachyon: one bright streak straight at the camera, passing just off-screen */
        if(t>.1&&t<1.25){
          var za=tachZ(t),zb=tachZ(t-.07),ta=Math.atan2(.36,.62),tr=dg*.2,
              hx=Vx+Math.cos(ta)*tr/za,hy=Vy+Math.sin(ta)*tr/za,tx0=Vx+Math.cos(ta)*tr/zb,ty0=Vy+Math.sin(ta)*tr/zb;
          if(Math.abs(hx-Vx)<VW*3){
            var g=o2.createLinearGradient(tx0,ty0,hx,hy);g.addColorStop(0,ik(0));g.addColorStop(1,ik(1));
            o2.strokeStyle=g;o2.lineWidth=2;o2.beginPath();o2.moveTo(tx0,ty0);o2.lineTo(hx,hy);o2.stroke();o2.lineWidth=1;
          }
        }
      }
      /* 2. aperture: hairline circle at the vanishing point, zooming past the viewport edges */
      var ap=clamp((t-.95)/.3,0,1);
      if(ap>0){
        var e=eio3(clamp((t-1.15)/1.05,0,1)),r0=Math.min(VW,VH)*.17,Re=dg*.62,R=r0*Math.pow(Re/r0,e);
        var s=1+.3*e,pe=e*e,px=Vx+(LV.x-Vx)*pe,py=Vy+(LV.y-Vy)*pe;
        /* the real scene, redrawn as vectors at magnification s, visible only inside the circle */
        s2.setTransform(1,0,0,1,0,0);s2.clearRect(0,0,sc.width,sc.height);
        draw(1,s2,[od*s,od*(px-LV.x*s),od*(py-LV.y*s)]);
        o2.save();o2.beginPath();o2.arc(Vx,Vy,R*ap,0,6.2832);o2.clip();
        o2.setTransform(1,0,0,1,0,0);o2.drawImage(sc,0,0);o2.restore();
        o2.setTransform(od,0,0,od,0,0);o2.lineWidth=1;o2.lineCap='butt';
        var Rr=R*ap,cx=Math.round(Vx)+.5,cy=Math.round(Vy)+.5,j2;
        o2.strokeStyle=ik(.9);o2.beginPath();o2.arc(cx,cy,Rr,0,6.2832);o2.stroke();
        o2.strokeStyle=ik(.3);o2.beginPath();o2.arc(cx,cy,Rr*.72,0,6.2832);o2.stroke();
        o2.strokeStyle=ik(.7);o2.beginPath();
        for(j2=0;j2<120;j2++){var an=j2/120*6.2832,L=j2%10===0?14:j2%5===0?9:5,ca=Math.cos(an),sa=Math.sin(an);
          o2.moveTo(cx+ca*Rr,cy+sa*Rr);o2.lineTo(cx+ca*(Rr-L),cy+sa*(Rr-L));}
        o2.stroke();
        o2.strokeStyle=ik(.55);o2.beginPath();
        var gp=Math.min(16,Rr*.1),en=Rr*.7;
        o2.moveTo(cx-en,cy);o2.lineTo(cx-gp,cy);o2.moveTo(cx+gp,cy);o2.lineTo(cx+en,cy);
        o2.moveTo(cx,cy-en);o2.lineTo(cx,cy-gp);o2.moveTo(cx,cy+gp);o2.lineTo(cx,cy+en);
        for(j2=-3;j2<=3;j2++){if(!j2)continue;var q2=j2*Rr*.2;
          o2.moveTo(cx+q2,cy-4);o2.lineTo(cx+q2,cy+4);o2.moveTo(cx-4,cy+q2);o2.lineTo(cx+4,cy+q2);}
        o2.stroke();
        o2.fillStyle=ik(.85*ap);o2.font='400 11px '+MONO;o2.textBaseline='middle';
        o2.textAlign='left';o2.fillText('FOV 0.42°',cx+Rr+10,cy-8);o2.fillText('RA 04h 12m',cx+Rr+10,cy+8);
        o2.textAlign='right';o2.fillText('f/8',cx-Rr-10,cy-8);o2.fillText('DEC −18°',cx-Rr-10,cy+8);
      }
    }
    var gone=false;
    function reveal(){
      gsap.set(tx,{opacity:0,y:12});
      root.classList.add('intro-go');
      gsap.to(eb,{opacity:1,y:0,duration:.2,ease:'power2.out'});
      gsap.to(words,{opacity:1,y:0,duration:.22,stagger:.035,ease:'power3.out'});
      gsap.to([ld].concat(btns),{opacity:1,y:0,duration:.2,stagger:.04,delay:.14,ease:'power2.out',onComplete:function(){gsap.set(tx,{clearProps:'opacity,transform'});}});
    }
    function end(instant){
      if(gone)return;gone=true;
      evs.forEach(function(ev){removeEventListener(ev,skip);});
      if(oc.parentNode)oc.parentNode.removeChild(oc);
      root.classList.remove('intro');T=1;draw(1);
      if(instant){root.classList.add('intro-go');gsap.killTweensOf(tx);gsap.set(tx,{clearProps:'opacity,transform'});}
      else reveal();
    }
    var evs=['pointerdown','keydown','wheel','touchstart','scroll'];
    function skip(){end(true);}
    if(FIX!==null){
      if(FIX>=CUT){end(true);}
      else{root.classList.add('intro-static');gsap.set(tx,{opacity:0});frame(FIX);}
    }else{
      root.classList.add('intro-go');gsap.set(tx,{opacity:0,y:12});
      evs.forEach(function(ev){addEventListener(ev,skip,{passive:true});});
      var t0=null;
      (function loop(now){
        if(gone)return;if(t0===null)t0=now;
        var t=(now-t0)/1000*SPEED;
        if(t>=CUT){end(false);return;}
        try{frame(t);}catch(e){end(true);return;}
        requestAnimationFrame(loop);
      })(performance.now());
      setTimeout(function(){end(false);},1300);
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
