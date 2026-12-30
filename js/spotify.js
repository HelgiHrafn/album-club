/* ---------- Spotify scopes, now playing, sharing with the club, stats page ---------- */
const SCOPE="user-read-currently-playing user-read-recently-played user-top-read playlist-modify-private playlist-read-private ugc-image-upload";
const hasScope=s=>(store.get("sp_tok",null)?.scope||"").split(" ").includes(s);
let spForbidden=false,spUntil=0;
async function spCall(method,path,body,type){ // Spotify request with one token refresh; {status,json}. 204 = nothing, 403 = not on the app's user list, 429 = back off. With `type`, body is sent as is (a playlist cover)
  const go=tk=>fetch("https://api.spotify.com/v1"+path,{method,headers:{Authorization:"Bearer "+tk.access,...(body?{"Content-Type":type||"application/json"}:{})},body:body?(type?body:JSON.stringify(body)):undefined});
  try{
    let tk=store.get("sp_tok",null);if(!tk) return{status:401};
    const refresh=()=>token({grant_type:"refresh_token",refresh_token:tk.refresh});
    if(Date.now()>tk.exp) tk=await refresh();
    if(!tk) return{status:401};
    let res=await go(tk);
    if(res.status===401){tk=await refresh();if(!tk) return{status:401};res=await go(tk)}
    if(res.status===429){spUntil=Date.now()+(Math.min(+res.headers.get("Retry-After")||30,600))*1000;return{status:429}}
    if(res.status===403) spForbidden=true;
    if(res.status===204||!res.ok) return{status:res.status};
    return{status:res.status,json:await res.json().catch(()=>null)};
  }catch{return{status:0}}
}
const spGet=path=>spCall("GET",path),spSend=(method,path,body,type)=>spCall(method,path,body,type);
const imgOf=(im,i=1)=>safeUrl(((im||[])[i]||(im||[])[0]||{}).url);
const eqHTML=on=>`<span class="eq${on?" on":""}" aria-hidden="true"><i></i><i></i><i></i></span>`;

let np=null,npBusy=false,npLast=0,npBlocked=false,npShareOff=false,npRow=null,nowPlaying={};
const npOn=()=>hasScope("user-read-currently-playing")&&isMember()&&!spForbidden&&!npBlocked;
const shareOn=()=>store.get("shareNP",null)===true;
function parseNP(j){ // an episode, an ad or nothing is "nothing playing"
  const i=j?.item;if(!i||j.currently_playing_type!=="track"||!i.name) return null;
  return{track:i.name,artist:(i.artists||[]).map(a=>a.name).filter(Boolean).join(", ")||"–",album:i.album?.name||"",cover:imgOf(i.album?.images),url:safeUrl(i.external_urls?.spotify),playing:!!j.is_playing};
}
async function npTick(force){ // shared timer: every 30 s while the page is visible, at once when it becomes visible
  if(npBusy||!npOn()||document.visibilityState!=="visible"||Date.now()<spUntil) return;
  if(!force&&Date.now()-npLast<5000) return;
  npBusy=true;npLast=Date.now();
  try{const r=await spGet("/me/player/currently-playing");
    if(r.status===200) np=parseNP(r.json); else if(r.status===204||r.status===403) np=null; else if(r.status===401) npBlocked=true;
    updateNP();await npShare()}
  finally{npBusy=false}
}
function npChip(){
  if(!npOn()||!np) return "";
  const tit=esc(np.track+" — "+np.artist),u=np.url,
    inner=`${np.cover?`<img src="${esc(np.cover)}" alt="">`:""}<span class="nt"><b>${esc(np.track)}</b> — ${esc(np.artist)}</span>${eqHTML(np.playing)}`;
  return u?`<a id="np" class="np hc${np.playing?"":" off"}" href="${esc(u)}" target="_blank" rel="noopener" title="${tit}">${inner}</a>`:`<span id="np" class="np hc${np.playing?"":" off"}" title="${tit}">${inner}</span>`;
}
function updateNP(){ // header chip and the one-time share question, without a full render
  $("#np")?.remove();
  const h=npChip();
  if(h) $("#bar").insertAdjacentHTML("beforeend",h)
  const el=$("#npask"),show=LIVE&&isMember()&&hasScope("user-read-currently-playing")&&!spForbidden&&store.get("shareNP",null)===null;
  if(!show){el.hidden=true;return}
  if(!el.hidden) return;
  el.innerHTML=`<span>${t("shareAsk")}</span><span class="btns"><button type="button" class="primary" data-a="y">${t("share")}</button><button type="button" data-a="n">${t("notNow")}</button></span>`;el.hidden=false;
  el.querySelector("[data-a=y]").onclick=()=>setShare(true);el.querySelector("[data-a=n]").onclick=()=>setShare(false);
}
async function setShare(on){
  store.set("shareNP",on);$("#npask").hidden=true;
  if(on) await npShare(true);
  else{npRow=null;if(LIVE&&me&&isMember()) await sb.from("now_playing").delete().eq("user_id",me.id)}
}
async function npShare(force){ // upsert when the track or play/pause changes, and at most every 2 minutes as a heartbeat; once with is_playing:false when it stops
  if(!LIVE||!me||!isMember()||!shareOn()||npShareOff||!npOn()) return;
  const now=Date.now(),L=npRow;let cur=null;
  if(np){const key=np.url||np.track+"|"+np.artist;if(force||!L||L.key!==key||L.playing!==np.playing||now-L.at>=12e4) cur={key,np}}
  else if(L&&L.playing) cur={key:L.key,np:{...L.np,playing:false}};
  if(!cur) return;
  const x=cur.np,row={user_id:me.id,track:x.track.slice(0,300),artist:x.artist.slice(0,300),album:x.album?x.album.slice(0,300):null,
    cover:/^https:\/\//.test(x.cover)?x.cover:null,url:/^https:\/\/open\.spotify\.com\//.test(x.url)?x.url:null,is_playing:x.playing,updated_at:new Date().toISOString()};
  npRow={key:cur.key,playing:x.playing,at:now,np:x};
  const {error}=await sb.from("now_playing").upsert(row,{onConflict:"user_id"});
  if(error&&/relation|does not exist|schema cache/i.test(error.message)) npShareOff=true; // migration 007 not run yet: stay quiet
}
async function loadNP(){
  if(!LIVE||!isMember()){nowPlaying={};return}
  const {data,error}=await sb.from("now_playing").select();
  nowPlaying=error?{}:Object.fromEntries((data||[]).map(r=>[r.user_id,r]));
}
const agoTxt=ms=>{const m=Math.floor(ms/6e4);return m<1?t("justNow"):m<60?t("agoMin",m):t("agoH",Math.floor(m/60))};
function npLine(uid,link){ // what a member is listening to: live within 5 min, "last played" within 60 min, else nothing
  const r=isMember()&&nowPlaying[uid];if(!r) return "";
  const age=Date.now()-new Date(r.updated_at).getTime();if(!(age<36e5)) return "";
  const u=link&&safeUrl(r.url),tr=`${esc(r.track)} — ${esc(r.artist)}`,name=u?`<a href="${esc(u)}" target="_blank" rel="noopener">${tr}</a>`:tr;
  return r.is_playing&&age<3e5?`${eqHTML(true)}${t("nowListening")} ${name}`:`${t("lastPlayed")} ${name} · ${agoTxt(age)}`;
}
const refreshNPLines=()=>document.querySelectorAll("[data-npu]").forEach(e=>e.innerHTML=npLine(e.dataset.npu,e.dataset.lk==="1"));
async function npOthers(){
  if(document.visibilityState!=="visible"||!["members","user"].includes(route().p)) return;
  await loadNP();refreshNPLines();
}
let npTicks=0;
setInterval(()=>{npTick();if(++npTicks%2===0) npOthers()},30000);
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible"){npTick(true);npOthers()}});

