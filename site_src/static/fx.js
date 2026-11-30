/* Motion layer: reveals, count-up, contract sheen, Lenis. Everything is optional;
   under prefers-reduced-motion (html has no .fx class) this file does nothing. */
(function(){
  var root=document.documentElement;
  if(!root.classList.contains('fx'))return;
  var reduce=matchMedia('(prefers-reduced-motion: reduce)');
  if(reduce.matches||window.__reduce)return;

  /* smooth scroll: fine-pointer desktops only */
  if(window.Lenis&&matchMedia('(hover:hover) and (pointer:fine)').matches&&innerWidth>=900){
    try{
      var lenis=new Lenis({lerp:0.1,wheelMultiplier:1,smoothWheel:true});
      window.__lenis=lenis;
      (function raf(t){lenis.raf(t);requestAnimationFrame(raf);})(performance.now());
      document.addEventListener('click',function(e){
        var a=e.target.closest&&e.target.closest('a[href^="#"]');
        if(a&&a.hash.length>1){var el=document.getElementById(a.hash.slice(1));if(el){e.preventDefault();lenis.scrollTo(el,{offset:-84});history.replaceState(null,'',a.hash);}}
      });
    }catch(e){window.__lenis=null;}
  }

  /* reveal on scroll, staggered per sibling group */
  var items=[].slice.call(document.querySelectorAll('.rv'));
  var counters=[].slice.call(document.querySelectorAll('[data-count]'));
  var seen=new Map();
  items.forEach(function(el){
    var p=el.parentNode,n=seen.get(p)||0;seen.set(p,n+1);
    el.style.setProperty('--d',((n%4)*0.06).toFixed(2)+'s');
  });
  function count(el){
    var to=parseInt(el.getAttribute('data-count'),10);if(isNaN(to))return;
    var t0=performance.now(),dur=900;
    (function step(t){var k=Math.min(1,(t-t0)/dur),e=1-Math.pow(1-k,3);
      el.textContent=Math.round(to*e);if(k<1)requestAnimationFrame(step);else el.textContent=to;})(t0);
  }
  counters.forEach(function(el){el.textContent='0';});
  function show(el){
    el.classList.add('in');
    var c=el.querySelector&&el.querySelector('[data-count]');
    if(c&&!c.__done){c.__done=1;count(c);}
  }
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){show(e.target);io.unobserve(e.target);}});},{rootMargin:'0px 0px -6% 0px',threshold:0.08});
    items.forEach(function(el){io.observe(el);});
  }else{items.forEach(show);}
  /* never leave a number at 0 or content hidden if something stalls */
  setTimeout(function(){counters.forEach(function(el){if(!el.__done){el.__done=1;el.textContent=el.getAttribute('data-count');}});items.forEach(function(el){el.classList.add('in');});},3000);

  /* holographic sheen follows the pointer on the contract panel */
  var ct=document.querySelector('.contract');
  if(ct&&matchMedia('(hover:hover)').matches){
    ct.addEventListener('pointermove',function(e){var b=ct.getBoundingClientRect();
      ct.style.setProperty('--mx',(e.clientX-b.left)+'px');ct.style.setProperty('--my',(e.clientY-b.top)+'px');});
  }
})();
