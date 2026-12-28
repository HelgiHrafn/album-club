/* ---------- look G (Liquid glass): spring motion everywhere, lens refraction in Chromium; nothing here runs in other looks ----------
   glassFx() runs after every render() (from core.js). Motion: the selected segment (Home/Stats/Members, language, look) is one
   white thumb that springs to its new place and stretches on the way; pages ease in when the route changes; presses squish
   (CSS). Lens: small glass (header controls, status pills on covers, round buttons) bends what is behind its rim, from an
   SVG displacement map made per size. Chromium (Chrome, Edge, the desktop app's WebView2) applies SVG filters in
   backdrop-filter; Safari and Firefox don't, so html.lens is only set in Chromium and they keep the plain frost. */
const LG_MOTION=!matchMedia("(prefers-reduced-motion: reduce)").matches;
const LG_SPRING=CSS.supports("transition-timing-function","linear(0,1)") // a damped spring, about 10% overshoot
  ?"linear(0,0.028,0.102,0.205,0.326,0.452,0.576,0.692,0.795,0.884,0.956,1.013,1.054,1.082,1.099,1.106,1.106,1.1,1.09,1.078,1.064,1.051,1.038,1.026,1.016,1.008,1.001,0.996,0.992,0.99,0.989,0.989,0.989,0.99,0.991,0.993,0.994,0.995,0.997,0.998,1)"
  :"cubic-bezier(.3,1.35,.5,1)";
document.documentElement.style.setProperty("--spring",LG_SPRING);
const LG_LENS=!!navigator.userAgentData?.brands?.some(b=>/Chromium/.test(b.brand));
if(LG_LENS) document.documentElement.classList.add("lens");
const LG_SEL="#bar .seg,#menuBtn,.cov .pill,.uarr button,.pen,.tg,#np,.xclose";
let lgPrev={},lgHash=null,lgSvg=null,lgQueued=false;const lgMade=new Set();

function glassFx(){if(look!=="G") return;requestAnimationFrame(()=>{lgThumbs();lgEnter();lgLens()})}

// the selected segment as one thumb: placed under the pressed button, animated from where it was before this render
function lgThumbs(){
  document.querySelectorAll("#bar .seg.nav,#bar .seg.lang,#bar .seg.looks").forEach(seg=>{
    const key=["nav","lang","looks"].find(c=>seg.classList.contains(c)),on=seg.querySelector("button[aria-pressed=true]");
    let th=seg.querySelector(":scope>.thumb");
    if(!on||!on.offsetWidth){th?.remove();seg.classList.remove("has-thumb");return} // nothing pressed, or hidden in the closed phone menu
    if(!th){th=document.createElement("span");th.className="thumb";th.setAttribute("aria-hidden","true");seg.prepend(th)}
    seg.classList.add("has-thumb");
    const b={x:on.offsetLeft,y:on.offsetTop,w:on.offsetWidth,h:on.offsetHeight};
    Object.assign(th.style,{left:b.x+"px",top:b.y+"px",width:b.w+"px",height:b.h+"px"});
    const p=lgPrev[key];lgPrev[key]=b;
    if(!LG_MOTION||!p||p.x===b.x&&p.w===b.w||!th.animate) return;
    const dx=p.x+p.w/2-(b.x+b.w/2),sx=p.w/b.w,stretch=1+Math.min(.3,Math.abs(dx)/b.w*.18);
    th.animate([{transform:`translateX(${dx}px) scaleX(${sx})`},{transform:`translateX(${dx*.4}px) scale(${stretch},.92)`,offset:.3},{transform:"none"}],
      {duration:620,easing:LG_SPRING});
  })}

// a new page: its glass panels rise into place, one after another
function lgEnter(){
  const h=location.hash||"#/",first=lgHash===null;if(h===lgHash) return;lgHash=h;if(!LG_MOTION||first) return;
  document.querySelectorAll("main .glass").forEach((el,i)=>el.animate?.([{opacity:0,transform:"translateY(14px) scale(.985)"},{opacity:1,transform:"none"}],
    {duration:640,delay:Math.min(i,6)*50,easing:LG_SPRING,fill:"backwards"}))}

// displacement map for a rounded rect: within `band` of the rim, sample further in, so the rim bends the backdrop like the
// edge of a thick lens. R is x, G is y; 128 means no shift.
function lgMap(w,h,r,band){
  const c=document.createElement("canvas");c.width=w;c.height=h;const x=c.getContext("2d"),img=x.createImageData(w,h),d=img.data;
  for(let j=0;j<h;j++) for(let i=0;i<w;i++){
    const px=i+.5-w/2,py=j+.5-h/2,qx=Math.abs(px)-(w/2-r),qy=Math.abs(py)-(h/2-r);let dist,nx=0,ny=0;
    if(qx>0&&qy>0){const l=Math.hypot(qx,qy);dist=r-l;nx=qx/l*Math.sign(px);ny=qy/l*Math.sign(py)}
    else if(qx>qy){dist=r-qx;nx=Math.sign(px)}else{dist=r-qy;ny=Math.sign(py)}
    const t=Math.max(0,Math.min(1,1-dist/band)),m=t*t*(3-2*t),k=(j*w+i)*4;
    d[k]=Math.round(128-nx*m*127);d[k+1]=Math.round(128-ny*m*127);d[k+2]=128;d[k+3]=255}
  x.putImageData(img,0,0);return c.toDataURL()}
function lgFilter(w,h,r){
  const id=`lg${w}x${h}r${r}`;if(lgMade.has(id)) return id;
  if(!lgSvg){lgSvg=document.createElementNS("http://www.w3.org/2000/svg","svg");lgSvg.setAttribute("aria-hidden","true");
    lgSvg.style.cssText="position:absolute;width:0;height:0;overflow:hidden";document.body.append(lgSvg)}
  const band=Math.max(4,Math.min(r||8,Math.min(w,h)/2,18)),scale=Math.round(Math.min(w,h)*.55);
  lgSvg.insertAdjacentHTML("beforeend",`<filter id="${id}" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse" primitiveUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
<feImage href="${lgMap(w,h,r,band)}" x="0" y="0" width="${w}" height="${h}" result="m"/>
<feDisplacementMap in="SourceGraphic" in2="m" scale="${scale}" xChannelSelector="R" yChannelSelector="G"/></filter>`);
  lgMade.add(id);return id}
function lgLens(){
  if(!LG_LENS||look!=="G") return;
  document.querySelectorAll(LG_SEL).forEach(el=>{
    const w=el.offsetWidth,h=el.offsetHeight;if(!w||!h||w>640||h>160) return; // small glass only: big panels would bend text and cost a lot
    const r=Math.round(Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius)||0,w/2,h/2)),id=lgFilter(w,h,r);
    if(el.dataset.lens!==id){el.dataset.lens=id;el.style.setProperty("--lens",`url(#${id})`)}})}
// parts of a page render after render() (album page, stats, tiles loading): lens new glass as it appears
if(LG_LENS){
  const q=()=>{if(lgQueued) return;lgQueued=true;requestAnimationFrame(()=>{lgQueued=false;lgLens()})};
  new MutationObserver(q).observe(document.body,{childList:true,subtree:true});addEventListener("resize",q);
}
