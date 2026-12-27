/* ---------- share card: a 1080×1080 PNG of an album in the current look (phone: share sheet; PC: download; desktop app: save dialog, or Copy picture) ---------- */
const SHARE_BG={A:["#3a2f5c","#120d1d"],B:["#f4f7ff","#c9d6f2"],C:["#2b2b30","#050506"],D:["#f3f0e8","#e2ddd0"],Ddark:["#1c1c1f","#0b0b0c"],E:["#1d0d10","#0b0b0c"],G:["#eef1f8","#cfd8ea"]};
function shareImg(src){return new Promise(ok=>{const i=new Image();i.crossOrigin="anonymous";i.onload=()=>ok(i);
  i.onerror=()=>{if(src===PH) return ok(null);const p=new Image();p.onload=()=>ok(p);p.onerror=()=>ok(null);p.src=PH};i.src=src})}
function shareLines(x,s,max,n){ // word-wrap s into at most n lines that fit max px, the last one with an ellipsis if cut
  const out=[];let cur="";for(const w of String(s).split(/\s+/).filter(Boolean)){const tr=cur?cur+" "+w:w;
    if(x.measureText(tr).width<=max){cur=tr;continue}if(cur) out.push(cur);cur=w;if(out.length===n) break}
  if(out.length<n&&cur) out.push(cur);
  const cut=out.join(" ").length<String(s).trim().length;
  if(cut&&out.length){let l=out[out.length-1];while(l&&x.measureText(l+"…").width>max) l=l.slice(0,-1);out[out.length-1]=l.trimEnd()+"…"}
  return out}
async function shareBlob(w,r){
  const cs=getComputedStyle(document.body),v=k=>cs.getPropertyValue(k).trim();
  const key=look==="D"&&dark()?"Ddark":look,[b1,b2]=SHARE_BG[key]||SHARE_BG.A,ink=v("--ink")||"#fff",dim=v("--dim")||"#bbb";
  const hf=(v("--h")||"900 26px 'Playfair Display',serif").replace(/\/[\d.]+/,"").replace(/\d+px/,"PX"),bf=cs.fontFamily;
  const head=px=>hf.replace("PX",px+"px");
  await Promise.all([document.fonts.load(head(64)),document.fonts.load(`400 34px ${bf}`)]).catch(()=>{});
  const S=1080,c=document.createElement("canvas");c.width=c.height=S;const x=c.getContext("2d");
  const g=x.createLinearGradient(0,0,S,S);g.addColorStop(0,b1);g.addColorStop(1,b2);x.fillStyle=g;x.fillRect(0,0,S,S);
  const a=r.album,img=await shareImg(coverSrc(a)),C=540,cx=(S-C)/2,cy=80;
  x.save();x.shadowColor="#0008";x.shadowBlur=40;x.shadowOffsetY=14;x.fillStyle="#000";x.fillRect(cx,cy,C,C);x.restore();
  if(img) x.drawImage(img,cx,cy,C,C);
  x.textAlign="center";x.textBaseline="alphabetic";x.fillStyle=ink;let y=cy+C+92;
  x.font=head(60);for(const l of shareLines(x,a.name,940,2)){x.fillText(l,S/2,y);y+=66}
  x.font=`400 32px ${bf}`;x.fillStyle=dim;x.fillText(shareLines(x,[a.artist,a.year].filter(Boolean).join(" · "),940,1)[0]||"",S/2,y-12);y+=40;
  if(r.status!=="planned"&&r.score){ // stars: the look's own star shape, filled to the score (1–10 = half stars)
    const d=((latex()?STAR4:STAR).match(/ d="([^"]+)"/)||[])[1],p=new Path2D(d),sz=50,gap=12,x0=S/2-(5*sz+4*gap)/2;
    for(let i=0;i<5;i++){const sx=x0+i*(sz+gap),f=Math.max(0,Math.min(1,r.score/2-i));
      x.save();x.translate(sx,y);x.scale(sz/24,sz/24);x.fillStyle=ink;x.globalAlpha=.22;x.fill(p);
      if(f>0){x.globalAlpha=1;x.beginPath();x.rect(0,0,24*f,24);x.clip();x.fill(p)}x.restore()}
    y+=sz+56}
  const th=(r.thoughts||"").replace(/\s+/g," ").trim();
  if(th&&r.status!=="planned"){const s=(th.match(/^.{20,180}?[.!?](\s|$)/)||[th])[0].trim();
    x.font=`italic 400 32px ${bf}`;x.fillStyle=ink;for(const l of shareLines(x,"“"+s+"”",900,2)){x.fillText(l,S/2,y);y+=44}}
  x.font=`600 24px ${bf}`;x.fillStyle=dim;x.fillText(t("club")+(w?` · ${t("week")} ${w.n}`:""),S/2,S-44);
  const blob=await new Promise(ok=>c.toBlob(ok,"image/png"));if(!blob) throw new Error("canvas");
  const name=("album-club-"+(a.name||"album")).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/[^a-z0-9]+/g,"-").replace(/-+$/,"").slice(0,60)+".png";
  return{blob,name};
}
async function shareCard(w,r){
  const {blob,name}=await shareBlob(w,r);
  if(DESKTOP) return await desktopSave(blob,name)?"saved":"cancelled";
  const file=new File([blob],name,{type:"image/png"});
  if(navigator.canShare?.({files:[file]})&&matchMedia("(pointer:coarse)").matches){
    try{await navigator.share({files:[file],title:a.name})}catch(e){if(e.name!=="AbortError") throw e}return "shared"}
  const u=URL.createObjectURL(blob),l=document.createElement("a");l.href=u;l.download=name;document.body.append(l);l.click();l.remove();
  setTimeout(()=>URL.revokeObjectURL(u),4000);return "downloaded";
}
