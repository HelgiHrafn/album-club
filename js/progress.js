/* ---------- listening progress: recent Spotify plays counted against my planned albums (per browser, localStorage `lp`) ---------- */
const LPS="user-read-recently-played";
let lp=store.get("lp",null);if(!lp||lp.v!==1||typeof lp.albums!=="object") lp={v:1,after:0,albums:{},tot:{}};
lp.tot=lp.tot||{};
const lpCtx={tr:new Map(),res:new Map()};
let lpBusy=false,lpDead=false,lpLast=0,lpSig="";
const lpWho=()=>{if(LIVE&&me&&lp.who!==me.id){lp={v:1,after:0,albums:{},tot:{},who:me.id};store.set("lp",lp)}};
const lpOwn=r=>!LIVE||!!(me&&r.user_id===me.id);
const lpRows=()=>reviews.filter(r=>r.album&&planned(r)&&r.week&&lpOwn(r));
const lpAid=a=>(a.source||"spotify")==="spotify"&&a.id?a.id:store.get("sp_alb",{})[(a.name||"")+"|"+(a.artist||"")]||""; // same cache key as plAlbumId
let lpRetry=0;
async function lpPoll(){
  lpWho();
  if(lpBusy||lpDead||spForbidden||!hasScope(LPS)||!isMember()||document.visibilityState!=="visible"||Date.now()<spUntil) return;
  const rows=lpRows();if(!rows.length) return;
  const sig=rows.map(r=>r.id+":"+(r.album.id||"")+(r.album.name||"")+(r.album.trimmed?"~"+r.album.tracks.length:"")).join("|"),now=Date.now();
  if(sig!==lpSig&&now-lpLast<15e3){clearTimeout(lpRetry);lpRetry=setTimeout(lpPoll,15e3-(now-lpLast)+50)} // changed too soon after the last poll: try again shortly
  if(!(now-lpLast>=18e4||(sig!==lpSig&&now-lpLast>=15e3))) return; // every 3 minutes, sooner only when the planned albums changed
  lpBusy=true;lpLast=now;lpSig=sig;
  try{
    const infos=[];
    for(const r of rows){ // album ids (search for non-Spotify albums) and track ids, resolved once per page load
      const aid=await plAlbumId(r.album,lpCtx);if(!aid||infos.some(x=>x.aid===aid)) continue;
      const tr=plKeep(await plTracks(aid,lpCtx),r.album),trim=!!r.album.trimmed;
      infos.push({aid,trim,n:r.album.tracks?.length||0,ids:new Set(tr.map(x=>String(x.uri).split(":").pop())),total:tr.length||r.album.tracks?.length||0});
    }
    if(!infos.length) return;
    const fresh=infos.some(x=>!(x.aid in lp.albums)); // a newly planned album: look at the whole window again, not only after the cursor
    const j=plOk(await spGet("/me/player/recently-played?limit=50"+(!fresh&&lp.after?"&after="+lp.after:"")));
    let newest=lp.after||0;
    for(const it of j.items||[]){
      const tr=it?.track,ms=Date.parse(it?.played_at);if(!tr?.id) continue;
      if(ms>newest) newest=ms;
      for(const x of infos) if((!x.trim&&tr.album?.id===x.aid)||x.ids.has(tr.id)){const a=lp.albums[x.aid]||(lp.albums[x.aid]=[]);if(!a.includes(tr.id)&&a.length<500) a.push(tr.id)}
    }
    lp.after=newest;
    const keep=new Set(infos.map(x=>x.aid));
    infos.forEach(x=>{lp.albums[x.aid]=(lp.albums[x.aid]||[]).filter(id=>!x.trim||x.ids.has(id));lp.tot[x.aid]=x.total;if(x.trim) (lp.tk??={})[x.aid]=x.n;else if(lp.tk) delete lp.tk[x.aid]}); // trimmed: forget plays of removed tracks; tk = the kept count they were counted for
    Object.keys(lp.albums).forEach(k=>{if(!keep.has(k)){delete lp.albums[k];delete lp.tot[k];if(lp.tk) delete lp.tk[k]}}); // albums no longer planned
    store.set("lp",lp);lpPaint();
  }catch(e){if(e instanceof PlErr&&(e.code==="auth"||e.st===403)) lpDead=true} // 401/403: stop quietly; 429 is held back by spUntil
  finally{lpBusy=false}
}
function lpInner(r,ed,sp){ // the progress line of one planned album, "" when there is nothing to show
  lpWho();
  if(!hasScope(LPS)) return ed&&lpRows().length?`<a href="#" class="lpc" data-lpconn>${t("lpConn")}</a>`:"";
  if(!r||!planned(r)||!r.week||!lpOwn(r)) return "";
  const aid=lpAid(r.album),total=lp.tot[aid]||r.album.tracks?.length||0,n=Math.min((lp.albums[aid]||[]).length,total);
  if(!aid||!n||(r.album.trimmed&&lp.tk?.[aid]!==r.album.tracks?.length)) return ""; // trimmed since the last poll: wait for the recount
  const st=ed&&document.querySelector("#dlg")?.querySelector("#status [aria-pressed=true]")?.dataset.s,btn=n/total>=.8&&st!=="listened";
  const mk=btn?(sp?`<span role="button" tabindex="0" class="lpm" data-lpmark="${r.id}">${t("lpMark")}</span>`:`<button type="button" class="lpm" data-lpmark="${r.id}">${t("lpMark")}</button>`):"";
  return`<span class="lpb" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${n}" aria-label="${esc(t("lpOf",n,total))}"><i style="width:${Math.round(100*n/total)}%"></i></span><span class="lpt">${esc(t("lpOf",n,total))}</span>${mk}`;
}
const lpSlot=(r,sp)=>r&&planned(r)&&r.week&&lpOwn(r)?`<span class="lp" data-lp="${r.id}"${sp?' data-sp="1"':""}>${lpInner(r,false,sp)}</span>`:""; // filled by lpPaint after a poll
function lpPaint(){
  document.querySelectorAll("[data-lp]").forEach(el=>{el.innerHTML=lpInner(reviews.find(x=>x.id===+el.dataset.lp),!!el.dataset.ed,!!el.dataset.sp)});
}
document.addEventListener("click",e=>{ // capture phase: the mark button can sit inside a week-list row that is itself a button
  if(e.target.closest("[data-lpconn]")){e.preventDefault();e.stopPropagation();spotifyLogin(null);return}
  const b=e.target.closest("[data-lpmark]");if(!b) return;
  e.preventDefault();e.stopPropagation();
  if(b.closest("[data-ed]")){document.querySelector("#dlg #status [data-s=listened]")?.click();return}
  const r=reviews.find(x=>x.id===+b.dataset.lpmark);if(!r||!r.week) return;
  if(LIVE&&me) viewing=me.id;
  editor(wk(r.week),r,null,{status:"listened"});
},true);
document.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.matches?.("span[data-lpmark]")){e.preventDefault();e.target.click()}},true);
setInterval(lpPoll,3e4);
document.addEventListener("visibilitychange",()=>lpPoll());
