/* Render math with KaTeX if it loaded; otherwise the TeX source stays readable. */
window.addEventListener('load',function(){
  if(typeof renderMathInElement!=='function')return;
  try{renderMathInElement(document.querySelector('.statement')||document.body,{
    delimiters:[{left:'\\[',right:'\\]',display:true},{left:'\\(',right:'\\)',display:false}],
    throwOnError:false});}catch(e){}
});
