/* Home hero: "light through a gravitational field". Canvas 2D, always night-sky dark, precomputed once.
   Physics: blackbody star colours, power-law magnitudes, thin point-mass lens (beta = theta - thetaE^2/theta, both images),
   rays bent by alpha = 4GM/(c^2 b) (exaggerated) with the weak-field profile alpha/2*(1+s/sqrt(s^2+b^2)).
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
  /* blackbody temperature (K) -> sRGB (Tanner Helland fit, valid 1000-40000 K) */
  function bb(K){
    var t=K/100,r,g,b;
    r=t<=66?255:329.698727446*Math.pow(t-60,-0.1332047592);
    g=t<=66?99.4708025861*Math.log(t)-161.1195681661:288.1221695283*Math.pow(t-60,-0.0755148492);
    b=t>=66?255:(t<=19?0:138.5177312231*Math.log(t-10)-305.0447927307);
    return [clamp(r,0,255),clamp(g,0,255),clamp(b,0,255)];
  }
  function col(K,w,a){var c=bb(K);return 'rgba('+Math.round(c[0]+(255-c[0])*w)+','+Math.round(c[1]+(255-c[1])*w)+','+Math.round(c[2]+(255-c[2])*w)+','+a.toFixed(3)+')';}

  function build(){
    var R=rng(83),lx=small?W*.5:W*.72,ly=small?H*.8:H*.5;
    var E=small?Math.min(W,H)*.06:Math.min(H,W*.5)*.055,rd=E*.2;
    var st=[],i,n=Math.round(W*H/(small?800:380));
    var mmin=1,mmax=6.6,span=Math.pow(10,.6*(mmax-mmin))-1;
    for(i=0;i<n;i++){
      var m=mmin+Math.log10(1+R()*span)/.6;                  /* N(<m) ~ 10^(0.6 m) */
      var f=Math.pow(10,-.4*(m-mmin));
      var K=3000*Math.pow(10,Math.pow(R(),1.8));              /* 3000-30000 K, cool stars common */
      st.push({x:W*R(),y:H*R(),m:m,f:f,a:clamp(.32+.68*Math.pow(f,.3),0,1),K:K,r:R(),sg:1.2,gal:0,lay:R()<.45?.4:.75});
    }
    st.sort(function(a,b){return a.m-b.m;});
    var nc=small?3:7;for(i=0;i<nc;i++)st[i].cross=true;
    /* background galaxies right behind the lens: extended sources (sigma 3-6 px), surface brightness conserved */
    var ng=small?12:26;
    for(i=0;i<ng;i++){
      var d=E*(.14+Math.pow(R(),1.25)*1.7),ph=R()*6.2832;
      st.push({x:lx+d*Math.cos(ph),y:ly+d*Math.sin(ph),m:5,f:.02,a:.5,K:5000+R()*9000,r:R(),sg:E*(.07+R()*.07),gal:1,lay:0});
    }
    /* Milky-Way-like band: many dim points scattered about a tilted line */
    var mw=[],nm=small?1100:3600,tilt=-.34,ct=Math.cos(tilt),sn=Math.sin(tilt),L=Math.hypot(W,H);
    for(i=0;i<nm;i++){
      var u=(R()-.5)*L*1.1,v=((R()+R()+R()-1.5)*.5)*H*.3*(1+.5*Math.sin(u/L*5));
      var x=W*.5+u*ct-v*sn+W*.05,y=H*.46+u*sn+v*ct;
      if(x<0||x>W||y<0||y>H)continue;
      var warm=R();mw.push({x:x,y:y,r:R(),s:'rgba('+Math.round(205+warm*40)+','+Math.round(210+warm*25)+','+Math.round(235-warm*45)+','+(.14+R()*.34).toFixed(3)+')'});
    }
    /* rays: impact parameters in units of thetaE, both sides */
    var bs=small?[1.3,2.4,4.2]:[.95,1.6,2.4,3.5,5,7],rays=[],x0=small?W*.03:W*.37;
    bs.forEach(function(bk){[-1,1].forEach(function(sg){
      var b=bk*E,al=Math.min(.6,.42*E/b),y=ly+sg*b,pts=[],x;
      for(x=x0;x<=W+6;x+=3){
        var s=x-lx,ang=al/2*(1+s/Math.sqrt(s*s+b*b));
        pts.push(x,y);y-=sg*Math.tan(ang)*3;
      }
      rays.push(pts);
    });});
    return {lx:lx,ly:ly,E:E,rd:rd,st:st,mw:mw,rays:rays,x0:x0,rw:small?W*.2:W*.14};
  }

  function draw(t){
    if(!S)return;
    var lx=S.lx,ly=S.ly,E=S.E,rd=S.rd,i,k;
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
    ctx.globalAlpha=1;ctx.lineWidth=1;
    function off(f){return [f*6*clamp(par.px,-1,1),f*6*clamp(.6*par.sy+.4*par.py,-1,1)];}
    var o1=off(.4),o2=off(.75);
    /* band */
    var oa=clamp(t/.4,0,1);
    ctx.globalAlpha=oa;
    for(i=0;i<S.mw.length;i++){var p=S.mw[i];ctx.fillStyle=p.s;ctx.fillRect(Math.round(p.x+o1[0]),Math.round(p.y+o1[1]),1,1);}
    ctx.globalAlpha=1;
    /* stars (lensed through the point-mass lens) */
    ctx.lineCap='butt';
    S.st.forEach(function(s){
      var fa=clamp((t-s.r*.3)/.2,0,1);if(fa<=0)return;
      var o=s.lay===.4?o1:s.lay===.75?o2:[0,0],bx=s.x+o[0]-lx,by=s.y+o[1]-ly,d=Math.hypot(bx,by)||1e-3;
      var c=col(s.K,s.gal?.4:.3,s.a),ux=bx/d,uy=by/d;
      ctx.globalAlpha=fa;ctx.fillStyle=c;ctx.strokeStyle=c;
      if(d>9*E){
        var X=Math.round(lx+bx),Y=Math.round(ly+by),sz=s.m<2.3?2:1;
        ctx.fillRect(X,Y,sz,sz);
        if(s.cross){var ar=(7+14*s.f)|0,cc=col(s.K,.5,.4*fa);ctx.strokeStyle=cc;ctx.beginPath();
          ctx.moveTo(X-ar+.5,Y+.5);ctx.lineTo(X+ar+1.5,Y+.5);ctx.moveTo(X+.5,Y-ar+.5);ctx.lineTo(X+.5,Y+ar+1.5);ctx.stroke();}
        return;
      }
      /* thin lens: theta+- = (beta +- sqrt(beta^2+4E^2))/2 along beta */
      var q=Math.sqrt(d*d+4*E*E),th=[(d+q)/2,(d-q)/2],u=d/E,mag0=(u*u+2)/(2*u*Math.sqrt(u*u+4));
      for(k=0;k<2;k++){
        var tt=th[k],at=Math.abs(tt);if(at<rd*1.15)continue;
        var mu=k?Math.max(0,mag0-.5):mag0+.5,px=lx+ux*tt,py=ly+uy*tt;
        if(s.gal){
          var len=Math.min(s.sg*at/d,at*1.3),dl=Math.min(len*.5/at,1.2),an=Math.atan2(uy*tt,ux*tt);
          ctx.globalAlpha=fa*clamp(.5*(k?.65:1),0,1);ctx.lineWidth=clamp(s.sg*.5*(1+(k?0:.4)),1,2.4);
          ctx.beginPath();ctx.arc(lx,ly,at,an-dl,an+dl);ctx.stroke();ctx.lineWidth=1;
        }else{
          var len2=s.sg*at/d;ctx.globalAlpha=fa*clamp(s.a*Math.sqrt(mu),0,1);
          if(len2>2.2){var dl2=Math.min(len2*.5/at,1.2),an2=Math.atan2(uy*tt,ux*tt);ctx.beginPath();ctx.arc(lx,ly,at,an2-dl2,an2+dl2);ctx.stroke();}
          else ctx.fillRect(Math.round(px),Math.round(py),1,1);
        }
      }
      if(s.cross&&d>3*E){var ar2=(7+14*s.f)|0;ctx.globalAlpha=fa*.4;ctx.strokeStyle=col(s.K,.5,1);ctx.beginPath();
        var X2=Math.round(lx+ux*th[0]),Y2=Math.round(ly+uy*th[0]);
        ctx.moveTo(X2-ar2+.5,Y2+.5);ctx.lineTo(X2+ar2+1.5,Y2+.5);ctx.moveTo(X2+.5,Y2-ar2+.5);ctx.lineTo(X2+.5,Y2+ar2+1.5);ctx.stroke();}
    });
    ctx.globalAlpha=1;
    var la=clamp((t-.3)/.2,0,1);
    /* equipotentials: faint dashed hairlines */
    if(la>0){ctx.strokeStyle='rgba(150,205,235,'+(.16*la)+')';ctx.setLineDash([2,6]);
      [2.8,4.8,7.6].forEach(function(m){ctx.beginPath();ctx.arc(lx,ly,m*E,0,6.2832);ctx.stroke();});ctx.setLineDash([]);}
    /* rays: straight in from the left, bending past the mass */
    var rp=clamp((t-.35)/.45,0,1);rp=1-Math.pow(1-rp,2);
    if(rp>0){
      var xl=S.x0+(W-S.x0)*rp+4;
      ctx.save();ctx.beginPath();ctx.rect(0,0,xl,H);ctx.clip();
      var gr=ctx.createLinearGradient(S.x0,0,S.x0+S.rw,0);gr.addColorStop(0,'rgba(150,215,245,0)');gr.addColorStop(1,'rgba(150,215,245,.34)');
      ctx.strokeStyle=gr;
      S.rays.forEach(function(pts){ctx.beginPath();ctx.moveTo(pts[0],pts[1]+.5);for(var j=2;j<pts.length;j+=2)ctx.lineTo(pts[j],pts[j+1]+.5);ctx.stroke();});
      ctx.restore();
    }
    /* the mass: a small dark disk and a thin photon-sphere hairline (1.5 r_s) */
    if(la>0){ctx.globalAlpha=la;ctx.fillStyle='#000';ctx.beginPath();ctx.arc(lx,ly,rd,0,6.2832);ctx.fill();
      ctx.strokeStyle='rgba(235,242,250,.55)';ctx.beginPath();ctx.arc(lx,ly,rd*1.5,0,6.2832);ctx.stroke();ctx.globalAlpha=1;}
    /* annotations type in */
    var ta=clamp((t-.78)/.22,0,1);
    function lab(txt,x0,y0,al,right){var c=Math.round(txt.length*ta);if(c<=0)return;ctx.fillStyle='rgba(235,242,250,'+al+')';ctx.font='400 '+(small?10:11)+'px '+MONO;ctx.textAlign=right?'right':'left';ctx.textBaseline='alphabetic';ctx.fillText(txt.slice(0,c),x0,y0);}
    var rx=W-16;
    if(!small){lab('θ_E = 1.2″',rx,28,.85,true);lab('α = 4GM/c²b',rx,44,.7,true);lab('z = 0.83',rx,60,.7,true);}
    else lab('θ_E = 1.2″',rx,H-34,.8,true);
    /* scale bar: 1 arcsec = thetaE/1.2 */
    var bl=Math.round(E/1.2),by2=Math.round(H-(small?18:22))+.5;
    if(ta>0){ctx.strokeStyle='rgba(235,242,250,'+(.7*ta)+')';ctx.beginPath();ctx.moveTo(rx-bl+.5,by2);ctx.lineTo(rx+.5,by2);ctx.moveTo(rx-bl+.5,by2-3);ctx.lineTo(rx-bl+.5,by2+3);ctx.moveTo(rx+.5,by2-3);ctx.lineTo(rx+.5,by2+3);ctx.stroke();
      lab('1″',rx-bl-8,by2+4,.7,true);}
    /* fade the scene under the text column (stars stay faintly visible) */
    ctx.globalCompositeOperation='destination-out';
    var g=small?ctx.createLinearGradient(0,0,0,H*.62):ctx.createLinearGradient(0,0,W*.58,0);
    g.addColorStop(0,'rgba(0,0,0,.78)');g.addColorStop(small?.9:.7,'rgba(0,0,0,.4)');g.addColorStop(1,'rgba(0,0,0,0)');
    ctx.fillStyle=g;if(small)ctx.fillRect(0,0,W,H*.62);else ctx.fillRect(0,0,W*.58,H);
    ctx.globalCompositeOperation='source-over';
  }

  function size(){
    W=hero.clientWidth;H=hero.clientHeight;small=W<900;dpr=Math.min(window.devicePixelRatio||1,2);
    cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);S=build();draw(T);
  }
  var lastW=hero.clientWidth,lastH=hero.clientHeight;
  addEventListener('resize',function(){if(hero.clientWidth!==lastW||Math.abs(hero.clientHeight-lastH)>80){lastW=hero.clientWidth;lastH=hero.clientHeight;size();}});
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
