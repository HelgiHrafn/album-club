/* ---------- looks ---------- */
const LOOKS={
  C:{name:"Black chrome",meta:"#020306",sw:"radial-gradient(circle at 35% 30%,#dfe6ff,#4f63ff 35%,#0d1030 70%,#000)",
     stops:["#05060c","#1a2350","#6f86ff","#e9efff","#ffffff","#8f7cff","#1a1430","#05060a","#3b4fb8","#dfe6ff"],o:{seed:2,band:.12,spec:1.1}},
  D:{name:"Latex lace",meta:"#f3f2ef",sw:"url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22%3E%3Cpath d=%22M12 4C12.4 9 15 11.6 20 12C15 12.4 12.4 15 12 20C11.6 15 9 12.4 4 12C9 11.6 11.6 9 12 4Z%22/%3E%3C/svg%3E') center/13px no-repeat,#fbfaf7",paper:true},
  E:{name:"Red latex",meta:"#0d0d0d",sw:"url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22%3E%3Cpath fill=%22%23fff%22 fill-opacity=%22.92%22 d=%22M12 4C12.4 9 15 11.6 20 12C15 12.4 12.4 15 12 20C11.6 15 9 12.4 4 12C9 11.6 11.6 9 12 4Z%22/%3E%3C/svg%3E') center/13px no-repeat,radial-gradient(circle at 35% 28%,#ff8a92,#d01a28 40%,#7a0710 80%,#3a0509)",paper:true},
  G:{name:"Liquid glass",meta:"#e4e8f1",sw:"radial-gradient(circle at 32% 26%,#fff 0 14%,#ffffff99 22%,#fff0 46%),conic-gradient(from 210deg,#ffb3d9,#a8d4ff,#b9f5dc,#ffe3a6,#ffb3d9)",
     bg:"radial-gradient(40% 50% at 18% 22%,#ffb3d9,#ffb3d900),radial-gradient(45% 55% at 82% 18%,#9fd0ff,#9fd0ff00),radial-gradient(50% 50% at 70% 85%,#b9f5dc,#b9f5dc00),radial-gradient(45% 45% at 20% 85%,#ffe3a6,#ffe3a600),linear-gradient(#e4e8f1,#e4e8f1)"}
};
let look=LOOKS[localStorage.getItem("look")]?localStorage.getItem("look"):"D";
if(localStorage.getItem("look")&&!LOOKS[localStorage.getItem("look")]) localStorage.removeItem("look"); // looks A and B were removed (Dec 2026)
function liquid(stops,{seed=4,freq="0.0019 0.0024",scale=640,band=.11,spec=.9}={}){
  const st=stops.map((c,i)=>`<stop offset="${i/(stops.length-1)}" stop-color="${c}"/>`).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1400" viewBox="0 0 1400 1400"><defs><linearGradient id="g" x1="0" y1="0" x2="${band}" y2="${band*1.3}" spreadMethod="reflect">${st}</linearGradient>
<filter id="w" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="${freq}" numOctaves="2" seed="${seed}" result="t"/>
<feDisplacementMap in="SourceGraphic" in2="t" scale="${scale}" xChannelSelector="R" yChannelSelector="G" result="d1"/>
<feTurbulence type="fractalNoise" baseFrequency="0.0032" numOctaves="1" seed="${seed+7}" result="t2"/>
<feDisplacementMap in="d1" in2="t2" scale="${scale*.44}" xChannelSelector="G" yChannelSelector="B" result="d"/>
<feGaussianBlur in="d" stdDeviation="1.5" result="ds"/><feColorMatrix in="ds" type="luminanceToAlpha" result="l"/><feGaussianBlur in="l" stdDeviation="8" result="lb"/>
<feSpecularLighting in="lb" surfaceScale="9" specularConstant="${spec}" specularExponent="28" lighting-color="#fff" result="s"><feDistantLight azimuth="225" elevation="48"/></feSpecularLighting>
<feComposite in="ds" in2="s" operator="arithmetic" k2="1" k3=".5"/></filter></defs>
<rect x="-300" y="-300" width="2000" height="2000" fill="url(#g)" filter="url(#w)"/></svg>`}
const mq=matchMedia("(prefers-color-scheme: dark)");
const latex=()=>look==="D"||look==="E"; // Look D's style (E is D in red, always dark)
const dark=()=>look==="E"||look==="D"&&(localStorage.getItem("lookDMode")?localStorage.getItem("lookDMode")==="dark":mq.matches); // Look D dark mode: stored override, else the system setting
const stageDir=()=>look==="E"?"stage/red/":dark()?"stage/dark/":"stage/";
function applyLook(){
  const L=LOOKS[look],dk=dark(),pg=look==="E"?L.meta:dk?"#101010":L.meta;document.body.className=look==="E"?"t-D dark red":"t-"+look+(dk?" dark":"");
  if(!L.paper) L.bg??=`url("data:image/svg+xml,${encodeURIComponent(liquid(L.stops,L.o))}")`; // D is paper: no liquid
  const lq=$(".liquid");lq.style.backgroundImage=L.bg;delete lq.dataset.bg; // look G: render() then tints it (glassTint)
  document.querySelector('meta[name=theme-color]').content=pg;
  document.documentElement.style.background=pg; // on <html>, not <body>: a body background would cover the liquid layer
  document.querySelectorAll(".stage").forEach(st=>st.classList.toggle("bare",!gloved())); // an open album view or editor drops or gets its gloves too
  document.querySelectorAll(".stage img.lay").forEach(i=>i.setAttribute("src",i.getAttribute("src").replace(/^stage\/((dark|red)\/)?/,stageDir()))); // an open album view swaps its hands too
}
applyLook();
$("header h1 .home").addEventListener("click",e=>{if(!location.hash||location.hash==="#/"){e.preventDefault();scrollTo({top:0,behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"})}}); // the title goes home; on home it scrolls back up

function glassTint(){ // look G: the page's colour field is the album in view (the open album, else this week's first), blurred in CSS
  if(look!=="G") return;const rt=route(),id=["album","edit"].includes(rt.p)?rt.id:null;
  const r=id?reviews.find(x=>x.id===id):weekRows(thisWeek()).find(x=>safeUrl(x.album?.cover));let u=safeUrl(r?.album?.cover);
  try{u=u&&new URL(u).href}catch{u=""} // href percent-encodes quotes, so it is safe inside url("")
  const bg=(u?`url("${u}"),`:"")+LOOKS.G.bg,el=$(".liquid");if(el.dataset.bg!==bg){el.dataset.bg=bg;el.style.backgroundImage=bg}}
mq.addEventListener("change",()=>{if(look==="D"&&!localStorage.getItem("lookDMode")){applyLook();render()}});
const MOON='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5Z"/></svg>',
  SUN='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/></svg>';

/* ---------- weeks ---------- */
const iso=d=>d.toISOString().slice(0,10);
const W1=Date.UTC(2026,11,7); // week 1 starts here; weeks go on forever, numbered 1, 2, 3...
const weekAt=n=>{const d=new Date(W1+(n-1)*6048e5);return{date:iso(d),n,y:d.getUTCFullYear(),m:d.getUTCMonth()}};
const todayUTC=()=>{const n=new Date();return Date.UTC(n.getFullYear(),n.getMonth(),n.getDate())};
function thisWeek(){return weekAt(Math.max(0,Math.floor((todayUTC()-W1)/6048e5))+1)}
function wk(d){ // the week starting on Monday date d (YYYY-MM-DD), or undefined
  if(typeof d!=="string"||!/^\d{4}-\d\d-\d\d$/.test(d)) return;
  const x=(Date.parse(d+"T00:00:00Z")-W1)/6048e5;return Number.isInteger(x)&&x>=0?weekAt(x+1):undefined}
// finite week lists: week 1 up to this week + 12, or later when a review (or `extra`, a week date) lives there
const weeksList=(extra)=>{const last=Math.max(thisWeek().n+12,...reviews.map(r=>wk(r.week)?.n||0),wk(extra)?.n||0);return Array.from({length:last},(_,i)=>weekAt(i+1))};
// Own formatting: Chrome ships without Icelandic date data. "15–21 Mar 2027" / "15.–21. mar. 2027"
const MON={en:["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],
  is:["jan.","feb.","mar.","apr.","maí","jún.","júl.","ágú.","sep.","okt.","nóv.","des."]};
const MONF={en:["January","February","March","April","May","June","July","August","September","October","November","December"],
  is:["janúar","febrúar","mars","apríl","maí","júní","júlí","ágúst","september","október","nóvember","desember"]};
function range(w,year=true){
  const a=new Date(w.date+"T00:00:00Z"),b=new Date(a.getTime()+6*864e5);
  const d=x=>x.getUTCDate()+(lang==="is"?".":""),m=x=>MON[lang][x.getUTCMonth()],y=x=>year?" "+x.getUTCFullYear():"";
  if(a.getUTCFullYear()!==b.getUTCFullYear()) return `${d(a)} ${m(a)}${y(a)} – ${d(b)} ${m(b)}${y(b)}`;
  if(a.getUTCMonth()!==b.getUTCMonth()) return `${d(a)} ${m(a)} – ${d(b)} ${m(b)}${y(b)}`;
  return `${d(a)}–${d(b)} ${m(a)}${y(a)}`}
const theme=w=>themes[w.date]||""; // no built-in themes: a week has one only once someone writes it

/* ---------- icons ---------- */
const ico=p=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
const HEART=ico('<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21.2l7.8-7.8 1-1.1a5.5 5.5 0 0 0 0-7.7z"/>');
const DOWN=ico('<path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.7a2 2 0 0 0-2 1.7l-1.4 9a2 2 0 0 0 2 2.3zM17 2h2.7A2.3 2.3 0 0 1 22 4v7a2.3 2.3 0 0 1-2.3 2H17"/>');
const PEN=ico('<path d="M17 3a2.8 2.8 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5z"/>');
const LOCK=ico('<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>');
const CHECK=ico('<polyline points="20 6 9 17 4 12"/>');
const GEAR=ico('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>');
const STAR='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.6l2.9 6 6.6.8-4.9 4.6 1.3 6.6L12 17.3l-5.9 3.3 1.3-6.6-4.9-4.6 6.6-.8z"/></svg>';
const STAR4='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.5C12.8 8.4 15.6 11.2 22.5 12C15.6 12.8 12.8 15.6 12 22.5C11.2 15.6 8.4 12.8 1.5 12C8.4 11.2 11.2 8.4 12 1.5Z"/></svg>';
const starsHTML=(s,cls="")=>{const S=latex()?STAR4:STAR;return`<span class="stars ${cls}" style="--v:${(s||0)*10}%"><span class="s-bg">${S.repeat(5)}</span><span class="s-fg">${S.repeat(5)}</span></span>`};
const half=s=>s?(Math.floor(s/2)||"")+(s%2?"½":""):"–";
const spark=(x,y,s,d=0)=>`<svg class="sp" viewBox="0 0 24 24" style="left:${x};top:${y};--s:${s}px;--d:${d}s" aria-hidden="true"><use href="#spk"/></svg>`;
$("header").insertAdjacentHTML("afterbegin",spark("-14px","-6px",22)+spark("min(300px,55%)","4px",13,1.3));

/* ---------- data ---------- */
let reviews=[],members=[],themes={},invites=[],me=null,viewing=null,note="";
let club={admin:null,hide:false,gloves:[]}; // club-wide settings (migration 008); hide = others' ratings stay hidden until I rate the album; gloves (009) = members the admin let see the hands
const isAdmin=()=>LIVE&&!!me&&club.admin===me.id;
// the gloved hands on the album stage are a secret mode, switched per member by the admin. club.gloves lists the members it is on for;
// the admin is the other way round (on unless listed), so the admin keeps the hands until switching them off
const hasGloves=id=>!!id&&(id===club.admin)!==club.gloves.includes(id);
const gloved=()=>latex()&&(!LIVE||!!me&&hasGloves(me.id)); // only the Latex lace looks (D, its dark mode, E) have gloves
const norm=r=>({...r,status:r.status||"listened",
  thoughts:r.thoughts??[r.first_impression,r.verdict].filter(Boolean).join("\n\n"),
  fav_tracks:r.fav_tracks??(r.best_track?[r.best_track]:[]),
  least_tracks:r.least_tracks??(r.skip_track?[r.skip_track]:[])});
const FAM=["firstListen","heardBefore","knowWell"]; // familiarity levels 0-2
const fam=r=>r.familiarity??(r.first_listen===true?0:r.first_listen===false?1:null); // first_listen: test-mode data saved before migration 010 (the column is gone from the database since 011)
function demoRows(){const d=store.get("demo",[]);return Array.isArray(d)?d:Object.values(d).map((r,i)=>({...r,id:i+1}))}
const isMember=()=>!LIVE||!!(me&&members.some(m=>m.user_id===me.id));
const mine=()=>!LIVE||(isMember()&&viewing===me.id);
const weekRows=w=>reviews.filter(r=>r.week===w.date&&(!LIVE||r.user_id===viewing)).sort((a,b)=>a.id-b.id);
const planned=r=>r.status==="planned";
/* ---------- same album + club visibility (app-side only: a spoiler shield among friends, not security) ---------- */
const plain=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const normName=s=>plain(s).replace(/\[[^\]]*\]/g," ").replace(/\((?:[^)]*\b(?:deluxe|remaster\w*|expanded|anniversary|edition|bonus)\b[^)]*)\)/g," ")
  .replace(/\s[-\u2013\u2014]\s*(?:\d{4}\s+)?(?:remaster|deluxe|expanded|anniversary|bonus)[^]*$/,"").replace(/[^\p{L}\p{N}]+/gu," ").trim();
const albumKeys=a=>{a=a||{};const k=[];if(a.id&&(!a.source||a.source==="spotify")) k.push("spotify:"+a.id);
  const n=normName(a.name);if(n) k.push(n+"|"+normName(a.artist));return k};
const albumKey=a=>albumKeys(a)[0]||"";
const sameAlbum=(a,b)=>{const y=albumKeys(b);return albumKeys(a).some(k=>y.includes(k))};
let _rk={r:null,u:null,s:null};
function myRated(){ // keys of albums I have rated (listened + score)
  if(_rk.r!==reviews||_rk.u!==me?.id){const s=new Set();if(me) reviews.forEach(r=>{if(r.user_id===me.id&&!planned(r)&&r.score) albumKeys(r.album).forEach(k=>s.add(k))});_rk={r:reviews,u:me?.id,s}}
  return _rk.s}
const iRated=a=>!LIVE||!club.hide||albumKeys(a).some(k=>myRated().has(k));
const canSee=r=>!LIVE||(!!me&&r.user_id===me.id)||iRated(r.album); // with club.hide on, others' per-album ratings stay hidden until I have rated the album
const veil=r=>!planned(r)&&!canSee(r);
const hasRating=r=>!!(r.score||r.thoughts||r.replay||r.fav_tracks?.length||r.least_tracks?.length);
const lockTag=(r,sm)=>hasRating(r)?`<span class="lock${sm?" sm":""}"${sm?` title="${t("rateToSee")}" role="img" aria-label="${t("rateToSee")}"`:""}>${LOCK}${sm?"":`<span>${t("rateToSee")}</span>`}</span>`:"";

async function load(){
  if(LIVE){
    me=(await sb.auth.getSession()).data.session?.user??null;
    const [m,r,th,st]=await Promise.all([sb.from("members").select(),sb.from("reviews").select().order("id"),sb.from("themes").select(),sb.from("settings").select()]);
    const s0=!st.error&&st.data?.[0];club={admin:s0?.admin||null,hide:!!s0?.hide_until_rated,gloves:Array.isArray(s0?.gloves)?s0.gloves:[]};
    if(m.error||r.error){note=t("loadErr")+(m.error||r.error).message;render();return}
    members=m.data;reviews=r.data.map(norm);themes=Object.fromEntries((th.data||[]).map(x=>[x.week,x.theme]));note="";
    if(!members.some(x=>x.user_id===viewing)) viewing=isMember()?me.id:members[0]?.user_id;
    if(!me){np=null;npRow=null}
    await loadNP();
    invites=isMember()?((await sb.from("invites").select()).data||[]).filter(i=>i.created_by===me.id&&!i.used_by&&new Date(i.expires_at)>Date.now()).sort((a,b)=>String(b.created_at).localeCompare(String(a.created_at))):[];
  }else{reviews=demoRows().map(norm);themes=store.get("themes",{});note="testMode";
    members=[{user_id:"demo",name:"You",handle:"you",bio:"",...store.get("profile",{})}]}
  render();
  npTick();lpPoll();
  if(LIVE) await pendingInvite();
}
/* ---------- routes: #/ (home), #/a/<id> (album), #/a/<id>/edit and #/new/<date|q> (editor), #/members, #/u/<handle> ---------- */
const route=()=>{const [a,b]=location.hash.replace(/^#\/?/,"").split("/");
  const c=location.hash.replace(/^#\/?/,"").split("/")[2];
  return a==="a"&&b?{p:c==="edit"?"edit":"album",id:+b}:a==="new"&&b?{p:"new",d:b}:a==="members"?{p:"members"}:a==="settings"?{p:"settings"}:a==="stats"?{p:"stats"}:a==="u"&&b?{p:"user",h:decodeURIComponent(b).toLowerCase()}:{p:"home"}};
addEventListener("hashchange",()=>{$("#dlg").close();menuOpen=false;render();scrollTo(0,0)});
const HANDLE=/^[a-z0-9_-]{2,24}$/,slug=v=>v.toLowerCase().replace(/[^a-z0-9_-]/g,"").slice(0,24);
const taken=m=>/members_handle_key|duplicate key|unique/i.test(m||"");
const rowsOf=m=>LIVE?reviews.filter(r=>r.user_id===m.user_id):reviews;
const isOwn=m=>!LIVE||(!!me&&m.user_id===me.id);
const myQueue=()=>reviews.filter(r=>!r.week&&(!LIVE||r.user_id===me?.id));
const nextFreeWeek=()=>{const n0=thisWeek().n;for(let n=n0;n<=n0+52;n++){const w=weekAt(n);if(!reviews.some(r=>r.week===w.date&&(!LIVE||r.user_id===me?.id))) return w}};
let surpLast=null; // the last surprise pick, for Undo
const surpHTML=list=>{const w=nextFreeWeek(),l=surpLast&&reviews.some(r=>r.id===surpLast.id&&r.week)?surpLast:null;
  return`<div class="surp">${list.length?`<button type="button" id="surp"${w?"":" disabled"} title="${esc(w?t("surpriseHint",w.n):t("noFreeWeek"))}">🎲 ${t("surprise")}</button>`:""}${!w&&list.length?`<span class="sub sm">${t("noFreeWeek")}</span>`:""}${l?`<span class="sub sm" role="status">${esc(t("surprised",l.name,l.n))}</span><button type="button" class="ghost" id="surpUndo">${t("undo")}</button>`:""}</div>`};
async function setWeek(id,date){ // move an album into a week (or null = back to the queue)
  if(LIVE){const {error}=await sb.from("reviews").update({week:date,updated_at:new Date().toISOString()}).eq("id",id);return error?.message||""}
  store.set("demo",demoRows().map(norm).map(({first_impression,verdict,best_track,skip_track,...x})=>x).map(x=>x.id===id?{...x,week:date}:x));return "";
}

/* ---------- header menu (phones: a panel; PC: the same controls in one row) ---------- */
let menuOpen=false;
function setMenu(on){menuOpen=on;$("header").classList.toggle("menu-open",on);const b=$("#menuBtn");if(b) b.setAttribute("aria-expanded",on)}
addEventListener("keydown",e=>{if(e.key==="Escape"&&menuOpen){setMenu(false);const b=$("#menuBtn");if(b&&b.offsetParent) b.focus()}});
addEventListener("click",e=>{if(menuOpen&&!e.target.closest("#menu,#menuBtn")) setMenu(false)});
/* ---------- page ---------- */
function render(){
  document.documentElement.lang=lang;
  document.title=t("club");$("header h1 .c").textContent=t("club");
  $("#note").textContent=note==="testMode"?t("testMode"):note;
  const bar=$("#bar"),rt=route(),ae=document.activeElement,fk=ae&&bar.contains(ae)?(ae.id?"#"+ae.id:ae.dataset.look?`[data-look=${ae.dataset.look}]`:ae.dataset.l?`[data-l=${ae.dataset.l}]`:""):"";
  const mine=LIVE&&me?members.find(m=>m.user_id===me.id):null,pg=(on,id,h,txt)=>`<button type="button" id="${id}" aria-pressed="${on}"${on?' aria-current="page"':""} data-go="${h}">${txt}</button>`;
  bar.innerHTML=`<button type="button" id="menuBtn" class="hc" aria-label="${t("menu")}" title="${t("menu")}" aria-expanded="${menuOpen}" aria-controls="menu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
  <div id="menu" role="group" aria-label="${t("menu")}">
  <div class="msec"><div class="mlab">${t("navSec")}</div><nav class="seg nav hc" aria-label="${t("navSec")}">${pg(rt.p==="home","homeBtn","#/",t("home"))}${pg(rt.p==="stats","statsBtn","#/stats",t("stats"))}${pg(rt.p==="members"||rt.p==="user"&&!(mine&&rt.h===mine.handle),"membersBtn","#/members",t("members"))}${mine?pg(rt.p==="user"&&rt.h===mine.handle,"myBtn","#/u/"+encodeURIComponent(mine.handle),t("myProfile")):""}</nav></div>
  <div id="mset"><div class="msec"><div class="mlab">${t("look")}</div><div class="seg looks hc" role="group" aria-label="${t("look")}">${Object.entries(LOOKS).map(([k,L])=>`<button type="button" data-look="${k}" aria-pressed="${k===look}" title="${L.name}" aria-label="${L.name}"><i style="background:${L.sw}"></i></button>`).join("")}</div></div>
  <div class="msec"><div class="mlab">${t("lang")}</div><div class="seg lang hc" role="group" aria-label="${t("lang")}">${["en","is"].map(l=>`<button type="button" data-l="${l}" aria-pressed="${l===lang}">${l.toUpperCase()}</button>`).join("")}</div></div>
  ${look==="D"?`<div class="msec mdk"><div class="mlab">${t("darkMode")}</div><div class="seg dk hc"><button type="button" class="tmode" id="tmode" aria-pressed="${dark()}" title="${t("darkMode")}" aria-label="${t("darkMode")}">${dark()?SUN:MOON}</button></div></div>`:""}
  <div class="msec mst"><div class="mlab">${t("settings")}</div><div class="seg st hc"><button type="button" class="tmode" id="gear" aria-pressed="${rt.p==="settings"}"${rt.p==="settings"?' aria-current="page"':""} data-go="#/settings" title="${t("settings")}" aria-label="${t("settings")}">${GEAR}</button></div></div></div>
  <span class="grow"></span>
  ${LIVE?`<div class="msec"><div class="seg auth hc"><button type="button" id="auth">${me?t("signOut"):t("signIn")}</button></div></div>`:""}</div>`;
  $("header").classList.toggle("menu-open",menuOpen);
  if($("#tmode")) $("#tmode").onclick=()=>{const d=dark(),n=d?"light":"dark";if(n==="dark"===mq.matches) localStorage.removeItem("lookDMode"); else localStorage.setItem("lookDMode",n);applyLook();render()};
  $("#menuBtn").onclick=()=>setMenu(!menuOpen);
  bar.querySelectorAll("[data-look]").forEach(b=>b.onclick=()=>{look=b.dataset.look;localStorage.setItem("look",look);applyLook();render()});
  bar.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{lang=b.dataset.l;localStorage.setItem("lang",lang);$("#dlg").close();if(!$("#login").hidden) (panel==="join"?joinPanel(true):signIn(true));render()});
  bar.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>{setMenu(false);if(location.hash.replace(/^#\/?/,"")===b.dataset.go.replace(/^#\/?/,"")) return;location.hash=b.dataset.go});
  if(LIVE){const b=$("#auth");b.onclick=me?async()=>{setMenu(false);await sb.auth.signOut();load()}:()=>{setMenu(false);signIn()}}
  if(fk){const e=bar.querySelector(fk);if(e) e.focus()}
  if(!note&&LIVE&&me&&!isMember()&&!localStorage.getItem("invite")) $("#note").textContent=t("notMember");
  $("#npask").hidden=true;updateNP();glassTint();glassFx();
  if(rt.p==="album") return albumPage(reviews.find(x=>x.id===rt.id));
  if(rt.p==="edit"||rt.p==="new"){const e=$("#ed");if(e&&e.dataset.key===location.hash.slice(2)&&e.dataset.lang===lang) return; // an open editor survives a re-render (look switch, reload of data)
    if(rt.p==="edit"){const r=reviews.find(x=>x.id===rt.id);if(!r||!(!LIVE||isMember()&&me&&r.user_id===me.id)) return albumPage(r);if(LIVE) viewing=me.id;return editor(r.week?wk(r.week):null,r)}
    if(LIVE&&me&&isMember()) viewing=me.id;if(!mine()) return renderHome();return editor(rt.d==="q"?null:wk(rt.d))}
  if(rt.p==="stats") return statsPage();
  if(rt.p==="settings") return settingsPage();
  if(rt.p==="members") return membersPage();
  if(rt.p==="user") return profilePage(members.find(m=>m.handle===rt.h));
  renderHome();
}
function renderHome(){
  const w=thisWeek(),rows=weekRows(w);
  const card=r=>{const a=r.album,pl=planned(r);return`<article class="alb${pl?" planned":""}">
    <button type="button" class="cov" data-id="${r.id}" aria-label="${esc(a.name)}"><img src="${esc(coverSrc(a))}" alt=""><span class="pill${pl?" pl":""}">${t(pl?"planned":"listened")}</span></button>
    <div class="ai"><h2 title="${esc(a.name)}"><span class="c">${esc(a.name)}</span></h2><div class="sub">${esc(a.artist)}</div>
    ${veil(r)?lockTag(r,1):!pl&&r.score?starsHTML(r.score,"sm"):""}${lpSlot(r)}</div></article>`}; // compact: cover, status, title, artist, stars (thoughts live in the review)
  $("#hero").innerHTML=`<section class="hero glass">${spark("calc(100% - 46px)","16px",26,.6)}${spark("calc(100% - 78px)","52px",12,1.9)}
    <div class="kick"><span class="orb"></span>${t("thisWeek")} · ${esc(range(w))}</div>
    <div class="theme-line" id="hth"></div>
    <div class="albums">${rows.length?rows.map(card).join(""):`<article class="alb"><div class="cov ph">?</div><div class="ai"><h2><span class="c">${t("nothing")}</span></h2></div></article>`}</div>
    <div class="foot"><button class="primary" id="open">${mine()?(rows.length>1?t("openWeek"):rows.length?t("editReview"):t("addAlbum")):t("view")}</button></div></section>`;
  themeLine($("#hth"),w);arm($("#hero"));
  $("#open").hidden=!rows.length&&!mine();$("#open").onclick=()=>openWeek(w);
  document.querySelectorAll("#hero .cov[data-id]").forEach(b=>b.onclick=()=>openReview(w,+b.dataset.id));

  homeWeeks(w);
}
function homeWeeks(w){
  const n0=w.n,hz=52,mo=k=>MONF[lang][k.m]+" "+k.y;
  const wkl=n=>t("wkShort",n);
  const tile=(k,r)=>{
    if(!r){const th=theme(k);return`<div class="ut"><button type="button" class="utile empty" data-w="${k.date}" aria-label="${esc(wkl(k.n)+(th?" · "+th:""))}"><span class="cov ph">${k.n}</span></button><div class="uwk">${wkl(k.n)}</div>${th?`<div class="uth">${esc(th)}</div>`:""}</div>`}
    const pl=planned(r);
    return`<div class="ut"><button type="button" class="utile${pl?" planned":""}" data-w="${k.date}" data-id="${r.id}" aria-label="${esc(r.album.name+" – "+r.album.artist)}"><span class="cov"><img loading="lazy" src="${esc(coverSrc(r.album))}" alt="">${pl?`<span class="pill pl">${t("planned")}</span>`:""}</span></button><div class="uwk">${wkl(k.n)}</div></div>`};
  let up="";
  for(let n=n0+1;n<=n0+hz;n++){const k=weekAt(n),rs=weekRows(k);up+=rs.length?rs.map(r=>tile(k,r)).join(""):tile(k)}
  const past=[];for(let n=n0-1;n>=1;n--){const k=weekAt(n);past.push({k,rs:weekRows(k)})}
  const groups=[];
  past.forEach(p=>{const key=p.k.y+"-"+String(p.k.m+1).padStart(2,"0");let g=groups[groups.length-1];if(!g||g.key!==key){g={key,y:p.k.y,m:p.k.m,items:[]};groups.push(g)}g.items.push(p)});
  const row=(k,r)=>{
    if(!r) return`<button type="button" class="prow none" data-w="${k.date}"><span class="pt"><span class="pn">${wkl(k.n)} · ${t("nothing")}</span></span></button>`;
    const pl=planned(r);
    return`<button type="button" class="prow${pl?" planned":""}" data-w="${k.date}" data-id="${r.id}"><span class="cov pc"><img loading="lazy" src="${esc(coverSrc(r.album))}" alt=""></span>
      <span class="pt"><span class="pn">${esc(r.album.name)}</span><span class="pa">${esc(r.album.artist)}</span></span>
      <span class="pr"><span class="uwk">${wkl(k.n)}</span>${veil(r)?lockTag(r,1):!pl&&r.score?starsHTML(r.score,"sm"):""}</span></button>`};
  const cy=new Date(todayUTC()).getUTCFullYear();
  $("#weeks").innerHTML=`<section class="wsec" aria-labelledby="upH"><div class="uhead"><h2 class="kick wl" id="upH">${t("upNext")}</h2><span class="uarr"><button type="button" class="uprev" aria-label="${t("earlierWeeks")}">‹</button><button type="button" class="unext" aria-label="${t("laterWeeks")}">›</button></span></div>
    <div class="ugrid" tabindex="0" aria-labelledby="upH">${up}</div></section>`+
  (groups.length?`<section class="wsec" aria-labelledby="erH"><h2 class="kick wl" id="erH">${t("earlier")}</h2>
    <div class="mchips" role="group" aria-label="${t("earlier")}">${groups.map(g=>`<button type="button" class="chip mchip" data-mo="mo-${g.key}">${MON[lang][g.m]}${g.y!==cy?" ’"+String(g.y).slice(2):""}</button>`).join("")}</div>
    ${groups.map(g=>`<h3 class="mh" id="mo-${g.key}">${MONF[lang][g.m]} ${g.y}</h3><div class="plist2">${g.items.map(p=>p.rs.length?p.rs.map(r=>row(p.k,r)).join(""):row(p.k)).join("")}</div>`).join("")}</section>`:"");
  const ug=$("#weeks .ugrid"),pv=$("#weeks .uprev"),nx=$("#weeks .unext"),arr=()=>{pv.disabled=ug.scrollLeft<4;nx.disabled=ug.scrollLeft+ug.clientWidth>=ug.scrollWidth-4};
  const page=d=>ug.scrollBy({left:d*ug.clientWidth*.9,behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"});
  pv.onclick=()=>page(-1);nx.onclick=()=>page(1);ug.onscroll=arr;arr();
  document.querySelectorAll("#weeks [data-w]").forEach(b=>b.onclick=()=>{const k=wk(b.dataset.w);b.dataset.id?openReview(k,+b.dataset.id):openWeek(k)});
  document.querySelectorAll("#weeks [data-mo]").forEach(b=>b.onclick=()=>{const h=document.getElementById(b.dataset.mo);if(h) h.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"start"})});
}
const fold=(html,max)=>`<div class="fold" style="--fm:${max}"><div class="ft">${html}</div><button type="button" class="more" aria-expanded="false">${t("more")}</button></div>`;
function arm(root){root.querySelectorAll(".fold").forEach(f=>{const x=f.firstElementChild,b=f.querySelector(".more");
  f.classList.toggle("long",x.scrollHeight>x.clientHeight+4);
  b.onclick=e=>{e.stopPropagation();const o=f.classList.toggle("open");b.textContent=t(o?"less":"more");b.setAttribute("aria-expanded",o)}})}

/* ---------- themes ---------- */
function themeLine(el,w){
  const show=()=>{el.innerHTML=`<span class="tt c">${esc(theme(w))}</span>${(!LIVE||isMember())?`<button type="button" class="pen" title="${t("editTheme")}" aria-label="${t("editTheme")}">${PEN}</button>`:""}`;
    el.querySelector(".pen")?.addEventListener("click",edit)};
  const edit=()=>{el.innerHTML=`<input maxlength="60" value="${esc(theme(w))}" aria-label="${t("theme")}" placeholder="${t("theme")}"><button type="button" class="pen" title="${t("save")}" aria-label="${t("save")}">${CHECK}</button>`;
    const i=el.querySelector("input"),ok=el.querySelector(".pen");let done=false;i.focus();i.select();
    const commit=async save=>{if(done)return;done=true;if(save) await saveTheme(w,i.value.trim());show()};
    i.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();commit(true)}else if(e.key==="Escape"){e.preventDefault();commit(false)}};
    i.onblur=()=>commit(true);ok.onpointerdown=e=>e.preventDefault();ok.onclick=()=>commit(true)};
  show();
}
async function saveTheme(w,v){
  const custom=v||null;
  if(custom===(themes[w.date]||null)) return;
  if(LIVE){const {error}=custom?await sb.from("themes").upsert({week:w.date,theme:custom}):await sb.from("themes").delete().eq("week",w.date);
    if(error){alert(error.message);return}}
  if(custom) themes[w.date]=custom; else delete themes[w.date];
  if(!LIVE) store.set("themes",themes);
  render();
}

