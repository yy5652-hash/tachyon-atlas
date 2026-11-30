/* Home hero: WebGL holographic vortex (Three.js, lazy) driven by scroll via GSAP ScrollTrigger.
   Fallbacks: 2D canvas (vortex.js), then the static CSS gradient. Reduced motion: none of this runs. */
(function(){
  var hero=document.getElementById('hero'),host=document.getElementById('hero-gl');
  if(!hero||!host)return;
  var root=document.documentElement;
  if(window.__reduce||root.classList.contains('rm'))return;

  var prog=0,target=0;
  var small=matchMedia('(max-width:700px)').matches||/Mobi|Android/i.test(navigator.userAgent);

  /* ---- scroll progress: ScrollTrigger scrub (plain scroll listener if GSAP is missing) ---- */
  function bindScroll(){
    if(window.gsap&&window.ScrollTrigger){
      gsap.registerPlugin(ScrollTrigger);
      if(window.__lenis){window.__lenis.on('scroll',ScrollTrigger.update);}
      ScrollTrigger.create({trigger:hero,start:'top top',end:'bottom top',scrub:true,onUpdate:function(s){target=s.progress;}});
      var hi=document.getElementById('hero-in');
      if(hi)gsap.to(hi,{yPercent:-10,ease:'none',scrollTrigger:{trigger:hero,start:'top top',end:'bottom top',scrub:true}});
      gsap.to(host,{scale:1.18,ease:'none',scrollTrigger:{trigger:hero,start:'top top',end:'bottom top',scrub:true}});
    }else{
      var f=function(){target=Math.max(0,Math.min(1,scrollY/Math.max(1,hero.offsetHeight)));};
      addEventListener('scroll',f,{passive:true});f();
    }
  }

  function fallback2d(){
    var s=document.createElement('script');s.src='assets/vortex.js';s.defer=true;document.body.appendChild(s);
  }

  var VERT='varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
  var FRAG=[
  'precision highp float;',
  'varying vec2 vUv;',
  'uniform vec2 uRes,uCenter;uniform float uTime,uProg,uDark,uRings,uMask,uCA;',
  /* thin-film interference ramp: cyan -> violet -> magenta -> gold -> cyan */
  'const vec3 C0=vec3(.10,.86,1.),C1=vec3(.52,.38,1.),C2=vec3(1.,.28,.80),C3=vec3(1.,.78,.30);',
  'vec3 film(float t){t=fract(t)*4.;float i=floor(t),f=smoothstep(0.,1.,fract(t));',
  ' vec3 a=i<1.?C0:(i<2.?C1:(i<3.?C2:C3));vec3 b=i<1.?C1:(i<2.?C2:(i<3.?C3:C0));return mix(a,b,f);}',
  /* ring + spiral-arm intensity at radius r, angle a (returns ring, arm, soft glow) */
  'vec3 bands(float r,float a){',
  ' float tw=uProg*9./(1.+r*4.)+uTime*.04;float aa=a+tw;',
  ' float wob=.22*sin(aa*3.+r*5.-uTime*.4)+.10*sin(aa*5.-r*9.+uTime*.25);',
  ' float ph=r*uRings*(1.+uProg*.35)-uTime*.30+wob;',
  ' float fw=fwidth(ph)+.0001;float d=abs(fract(ph)-.5);',
  ' float ring=1.-smoothstep(.015,.015+1.4*fw+.012,d);',
  ' float glow=exp(-d*d*38.);',
  ' float sp=aa*3./6.28318+log(r+.02)*(1.1+uProg*.6);',
  ' float fs=fwidth(sp)+.0001;float ds=abs(fract(sp)-.5);',
  ' float arm=1.-smoothstep(.01,.01+1.4*fs+.01,ds);',
  ' return vec3(ring,arm,glow);}',
  'void main(){',
  ' vec2 p=vUv-uCenter;p.x*=uRes.x/uRes.y;',
  ' float r=length(p),a=atan(p.y,p.x);',
  ' float tw=uProg*9./(1.+r*4.)+uTime*.04;float aa=a+tw;',
  ' float env=exp(-r*1.15)*smoothstep(.02,.16,r);',
  ' float halo=exp(-r*5.)*.22;',
  ' vec3 b=bands(r,a);',
  /* chromatic aberration: the three channels sample the rings at slightly different radii */
  ' vec3 bR=b,bB=b;',
  ' if(uCA>0.){bR=bands(r*(1.-.007*uCA),a);bB=bands(r*(1.+.007*uCA),a);}',
  ' vec3 I=vec3(bR.x*.80+bR.y*.40+bR.z*.22,b.x*.80+b.y*.40+b.z*.22,bB.x*.80+bB.y*.40+bB.z*.22);',
  ' float ph=r*uRings-uTime*.30;',
  /* film thickness varies with angle and radius, so the hue shifts around and out */
  ' float th=ph*.045+r*.85+aa*.16+uTime*.012;',
  ' vec3 c=film(th);',
  ' vec3 cr=film(th+.012),cb=film(th-.012);',
  ' vec3 col=vec3(cr.r*I.r,c.g*I.g,cb.b*I.b)*env;',
  ' float wash=(.5+.5*sin(aa*2.+r*6.-uTime*.2))*exp(-r*1.6)*smoothstep(.0,.2,r);',
  ' col+=film(th*.6+.15)*wash*mix(.34,.12,uDark);',
  ' col+=c*halo*.5;',
  /* faint laser scan line sweeping down the hero */
  ' float sy=1.-fract(uTime*.045);float ls=exp(-pow((vUv.y-sy)*70.,2.));',
  ' col+=vec3(.55,.95,1.)*ls*(.07+.10*env/(env+.2))*(.4+.6*smoothstep(.1,.7,1.-abs(vUv.x-uCenter.x)));',
  ' float mk=mix(1.,smoothstep(.08,.62,vUv.x)*.8+.2,uMask);',
  ' col*=mk;',
  ' float al;',
  ' if(uDark>.5){',
  /* dark: premultiplied, low alpha -> additive-looking glow */
  '  col=col*1.35;al=clamp(max(max(col.r,col.g),col.b)*.45,0.,1.);',
  ' }else{',
  /* light: deeper saturated inks so the hues survive on a pale ground */
  '  col=clamp(col,0.,1.)*vec3(.92,.90,1.);al=clamp(max(max(col.r,col.g),col.b)*1.1,0.,.8);',
  ' }',
  ' gl_FragColor=vec4(col,al);',
  '}'].join('\n');

  function isDark(){
    var t=root.getAttribute('data-theme');
    return t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;
  }

  function startGL(){
    var T=window.THREE;
    if(!T){fallback2d();return;}
    var renderer;
    try{
      renderer=new T.WebGLRenderer({antialias:false,alpha:true,powerPreference:'low-power'});
    }catch(e){fallback2d();return;}
    var cv=renderer.domElement;
    host.appendChild(cv);
    renderer.setClearColor(0x000000,0);
    var scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,0,1);
    var u={uRes:{value:new T.Vector2(1,1)},uCenter:{value:new T.Vector2(.7,.55)},uTime:{value:0},uProg:{value:0},
      uDark:{value:isDark()?1:0},uRings:{value:small?7:11},uMask:{value:small?0:1},uCA:{value:small?0:1}};
    var mat=new T.ShaderMaterial({uniforms:u,vertexShader:VERT,fragmentShader:FRAG,transparent:true,premultipliedAlpha:true,depthTest:false,depthWrite:false});
    var mesh=new T.Mesh(new T.PlaneGeometry(2,2,1,1),mat);
    mesh.frustumCulled=false;scene.add(mesh);

    var scale=small?0.6:1,maxDpr=small?1.25:2;
    function size(){
      var w=hero.clientWidth,h=hero.clientHeight;
      var dpr=Math.min(window.devicePixelRatio||1,maxDpr)*scale;
      renderer.setPixelRatio(dpr);renderer.setSize(w,h,false);
      u.uRes.value.set(w,h);
      u.uCenter.value.set(w>700?.72:.5,w>700?.55:.62);
      cv.style.width='100%';cv.style.height='100%';
    }
    size();
    var lastW=hero.clientWidth;
    addEventListener('resize',function(){if(hero.clientWidth!==lastW||!small){lastW=hero.clientWidth;size();draw();}});

    var visible=true,hidden=document.hidden,raf=0,t0=performance.now(),last=0;
    function draw(now){
      now=now||performance.now();
      prog+=(target-prog)*.08;
      u.uProg.value=prog;
      u.uTime.value=(now-t0)/1000;
      renderer.render(scene,cam);
    }
    function loop(now){
      raf=0;
      if(!visible||hidden)return;
      if(small&&now-last<33){raf=requestAnimationFrame(loop);return;}
      last=now;draw(now);raf=requestAnimationFrame(loop);
    }
    function kick(){if(!raf&&visible&&!hidden)raf=requestAnimationFrame(loop);}
    if('IntersectionObserver' in window){
      new IntersectionObserver(function(e){visible=e[0].isIntersecting;kick();}).observe(hero);
    }
    document.addEventListener('visibilitychange',function(){hidden=document.hidden;kick();});
    new MutationObserver(function(){u.uDark.value=isDark()?1:0;}).observe(root,{attributes:true,attributeFilter:['data-theme']});
    try{matchMedia('(prefers-color-scheme: dark)').addEventListener('change',function(){u.uDark.value=isDark()?1:0;});}catch(e){}
    cv.addEventListener('webglcontextlost',function(e){e.preventDefault();host.classList.remove('on');if(raf)cancelAnimationFrame(raf);raf=0;visible=false;});
    draw();
    host.classList.add('on');
    kick();
  }

  function loadThree(){
    /* ES-module build via the import map in the page head (exact version + SRI); no deprecated global build */
    import('three').then(function(m){window.THREE=m;startGL();},fallback2d);
  }

  function webglOK(){
    try{var c=document.createElement('canvas');return !!(window.WebGL2RenderingContext&&c.getContext('webgl2'));}catch(e){return false;}
  }

  bindScroll();
  function init(){if(webglOK())loadThree();else fallback2d();}
  function afterPaint(){(window.requestIdleCallback||function(f){setTimeout(f,200)})(init,{timeout:1500});}
  if(document.readyState==='complete')afterPaint();else addEventListener('load',afterPaint);
})();
