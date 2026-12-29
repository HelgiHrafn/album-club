/* ---------- Spotify playlists: "Album Club — Listened" and "— Favourites" in the member's own account ---------- */
const PLN={listened:"Album Club — Listened",fav:"Album Club — Favourites"};
const plOnNow=()=>store.get("plOn",false)===true;
const PLC={listened:"covers/listened.jpg",fav:"covers/favourites.jpg"}; // Listened: black star on white; Favourites: red star on black
async function plCover(id,k){ // a playlist the club has just made gets its cover; needs ugc-image-upload (tokens from before it skip this) and never stops a sync
  if(!hasScope("ugc-image-upload")) return;
  try{const b=new Uint8Array(await (await fetch(PLC[k])).arrayBuffer());let s="";for(let i=0;i<b.length;i+=8192) s+=String.fromCharCode(...b.subarray(i,i+8192));
    await spSend("PUT",`/playlists/${encodeURIComponent(id)}/images`,btoa(s),"image/jpeg")}catch{}}
const plCan=()=>hasScope("playlist-modify-private")&&hasScope("playlist-read-private");
let plBusy=false,plAgain=false,plLast="";
class PlErr extends Error{constructor(code,st){super(code);this.code=code;this.st=st}}
const plOk=(r,ok=[200,201])=>{if(r.status===429) throw new PlErr("later");if(r.status===401) throw new PlErr("auth");if(!ok.includes(r.status)) throw new PlErr("fail",r.status);return r.json||{}};
const uniq=a=>[...new Set(a)],plChunks=(a,n=100)=>Array.from({length:Math.ceil(a.length/n)},(_,i)=>a.slice(i*n,i*n+n));
async function plPages(path,pick){ // follow `next`, one request after another
  const out=[];let p=path;
  for(let i=0;p&&i<200;i++){const j=plOk(await spGet(p));out.push(...pick(j));p=(j.next||"").replace(/^https:\/\/api\.spotify\.com\/v1/,"");if(p&&!p.startsWith("/")) p=""}
  return out;
}
const KEEP=/deluxe|remaster|edition|expanded|anniversary|version|bonus/;
const nn=s=>String(s||"").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"")
  .replace(/\s*[(\[][^)\]]*[)\]]/g,m=>KEEP.test(m)?"":m).replace(/\s+-\s+[^-]*$/,m=>KEEP.test(m)?"":m)
  .replace(/&/g," and ").replace(/[^\p{L}\p{N}]+/gu," ").trim();
const plWords=s=>nn(s).split(" ").filter(w=>w.length>1&&w!=="the"&&w!=="and");
const tk1=s=>String(s||"").trim().toLowerCase();
const tk2=s=>tk1(s).replace(/\s*[(\[]\s*(feat|ft|featuring|with)\b[^)\]]*[)\]]/g,"").replace(/\s*[(\[][^)\]]*remaster[^)\]]*[)\]]/g,"").replace(/\s+-\s+(\d{4}\s+)?(remaster|mono|stereo|single version)[^-]*$/,"").trim();
async function plAlbumId(a,ctx){ // Spotify album id, or "" when it can't be found
  if((a.source||"spotify")==="spotify"&&a.id) return a.id;
  const key=(a.name||"")+"|"+(a.artist||"");
  if(ctx.res.has(key)) return ctx.res.get(key);
  const cache=store.get("sp_alb",{});let id=cache[key]||"";
  if(!id&&a.name){
    const q=`album:"${String(a.name).replace(/"/g,"")}" artist:"${String(a.artist||"").replace(/"/g,"")}"`,
      items=plOk(await spGet("/search?type=album&limit=5&q="+encodeURIComponent(q))).albums?.items||[],want=nn(a.name),aw=new Set(plWords(a.artist));
    const hit=items.find(x=>x&&x.id&&nn(x.name)===want&&(x.artists||[]).some(ar=>plWords(ar.name).some(w=>aw.has(w))));
    if(hit){id=hit.id;cache[key]=id;store.set("sp_alb",cache)}
  }
  ctx.res.set(key,id);return id;
}
// a trimmed album (tracks removed in the editor) keeps only the Spotify tracks whose names are still on it
const plKeep=(tr,a)=>{if(!a?.trimmed||!a.tracks?.length) return tr;const k=tr.filter(x=>a.tracks.some(n=>tk1(n)===tk1(x.name)||tk2(n)===tk2(x.name)));return k.length?k:tr};
async function plTracks(id,ctx){ // [{name,uri}] of an album
  if(ctx.tr.has(id)) return ctx.tr.get(id);
  let out=[];
  try{out=await plPages(`/albums/${encodeURIComponent(id)}/tracks?limit=50`,j=>(j.items||[]).filter(x=>x&&x.uri).map(x=>({name:x.name,uri:x.uri})))}
  catch(e){if(!(e instanceof PlErr&&e.st===404)) throw e}
  ctx.tr.set(id,out);return out;
}
const plItems=id=>plPages(`/playlists/${id}/items?limit=50`,j=>(j.items||[]).map(e=>e?.item?.uri||e?.track?.uri||e?.uri).filter(Boolean));
async function plDel(id,uris){
  for(const part of plChunks(uris)){
    let r=await spSend("DELETE",`/playlists/${id}/items`,{items:part.map(uri=>({uri}))});
    if(r.status===400) r=await spSend("DELETE",`/playlists/${id}/items`,{tracks:part.map(uri=>({uri}))});
    plOk(r);
  }
}
const plAdd=async(id,uris)=>{for(const part of plChunks(uris)) plOk(await spSend("POST",`/playlists/${id}/items`,{uris:part}))};
async function plFind(name,meId){
  const all=await plPages("/me/playlists?limit=50",j=>j.items||[]);
  return all.find(p=>p&&p.name===name&&p.owner?.id===meId)?.id||"";
}
async function plRun(){
  const ctx={tr:new Map(),res:new Map(),added:0,removed:0,missing:new Set(),unmatched:0};
  const meId=plOk(await spGet("/me")).id;if(!meId) throw new PlErr("fail",0);
  store.set("sp_me",meId);
  const all=store.get("sp_pl",{}),pl=all[meId]||{},save=()=>store.set("sp_pl",{...store.get("sp_pl",{}),[meId]:pl});
  const rows=(LIVE?reviews.filter(r=>me&&r.user_id===me.id):reviews).filter(r=>r.album&&!planned(r)&&r.week)
    .sort((a,b)=>a.week.localeCompare(b.week)||a.id-b.id);
  const wantL=[],wantF=[],ids=new Set();
  for(const r of rows){
    const key=(r.album.name||"")+" · "+(r.album.artist||""),id=await plAlbumId(r.album,ctx),tr=id?plKeep(await plTracks(id,ctx),r.album):[];
    if(!tr.length){ctx.missing.add(key);continue}
    ids.add(id);tr.forEach(x=>wantL.push(x.uri));
    if(r.fav_tracks?.length){
      const m1=new Map(),m2=new Map();tr.forEach(x=>{if(!m1.has(tk1(x.name))) m1.set(tk1(x.name),x.uri);if(!m2.has(tk2(x.name))) m2.set(tk2(x.name),x.uri)});
      uniq(r.fav_tracks).forEach(n=>{const u=m1.get(tk1(n))||m2.get(tk2(n));if(u) wantF.push(u);else ctx.unmatched++})
    }
  }
  const managed=new Set(); // every track of an album the club has put in the playlists, now or earlier
  for(const id of uniq([...ids,...(pl.managed||[])])) (await plTracks(id,ctx)).forEach(x=>managed.add(x.uri));
  for(const [k,want0] of [["listened",uniq(wantL)],["fav",uniq(wantF)]]){
    let id=pl[k],items=null;
    if(id){try{items=await plItems(id)}catch(e){if(!(e instanceof PlErr&&e.st===404)) throw e;id=""}}
    if(!id){
      id=await plFind(PLN[k],meId);
      if(id) items=await plItems(id);
      else{const j=plOk(await spSend("POST","/me/playlists",{name:PLN[k],public:false,description:t("plDesc")}));if(!j.id) throw new PlErr("fail",0);id=j.id;items=[];await plCover(id,k)}
    }
    pl[k]=id;save();
    const have=new Set(items),wantS=new Set(want0),add=want0.filter(u=>!have.has(u)),rem=uniq(items.filter(u=>managed.has(u)&&!wantS.has(u)));
    if(rem.length) await plDel(id,rem);
    if(add.length) await plAdd(id,add);
    ctx.added+=add.length;ctx.removed+=rem.length;
  }
  pl.managed=[...ids];save();
  return ctx;
}
function plResult(c){
  const bits=[c.added||c.removed?t("plDone",c.added,c.removed):t("plSame")];
  if(c.missing.size) bits.push(t("plMissing",c.missing.size));
  if(c.unmatched) bits.push(t("plUnm",c.unmatched));
  return bits.join(" ");
}
function plSay(text){plLast=text;const e=document.getElementById("plmsg");if(e) e.textContent=text;plRefresh()}
function plLinks(){
  const id=store.get("sp_me",""),p=store.get("sp_pl",{})[id]||{};
  return Object.entries(PLN).map(([k,n])=>{const u=p[k]&&safeUrl("https://open.spotify.com/playlist/"+encodeURIComponent(p[k]));return u?`<a href="${esc(u)}" target="_blank" rel="noopener" data-pl="${k}">${esc(n)}</a>`:""}).join("");
}
function plRefresh(){const e=document.getElementById("pllinks");if(e) e.innerHTML=plLinks()}
function plBusyUI(on){const b=document.getElementById("plnow");if(b){b.disabled=on;b.textContent=on?t("plSyncing"):t("plNow")}}
async function plSync(){ // one run at a time; a save during a run asks for one more run afterwards
  if(!plCan()||!isMember()) return;
  if(plBusy){plAgain=true;return}
  plBusy=true;plBusyUI(true);
  try{
    if(Date.now()<spUntil) throw new PlErr("later");
    plSay(plResult(await plRun()));
  }catch(e){
    plAgain=false;
    plSay(e instanceof PlErr?e.code==="later"?t("plLater"):e.code==="auth"?t("plAuth"):t("plFail",e.st||""):t("plFail",""));
  }finally{plBusy=false;plBusyUI(false);if(plAgain){plAgain=false;plSync()}}
}
const plAuto=()=>{if(plOnNow()&&plCan()) plSync()};
function plSection(){
  if(!plCan()) return`<div class="psec pl" id="plsec"><h3 class="c">${t("plTitle")}</h3><p class="sub hint">${t("plConnect")}</p><div class="pact"><button type="button" id="plconn">${t("connectSpotify")}</button></div></div>`;
  return`<div class="psec pl" id="plsec"><h3 class="c">${t("plTitle")}</h3><p class="sub hint">${t("plHint")}</p>
   <div class="pact"><button type="button" role="switch" class="sw" id="plsw" aria-checked="${plOnNow()}"><span class="tr" aria-hidden="true"></span>${t("plSwitch")}</button><button type="button" id="plnow"${plBusy?" disabled":""}>${plBusy?t("plSyncing"):t("plNow")}</button></div>
   <div class="pllinks" id="pllinks">${plLinks()}</div><div class="msg" id="plmsg" role="status">${esc(plLast)}</div></div>`;
}
function bindPl(R){
  const c=R.querySelector("#plconn");if(c) c.onclick=()=>spotifyLogin(null);
  const sw=R.querySelector("#plsw");if(sw) sw.onclick=()=>{const on=sw.getAttribute("aria-checked")!=="true";sw.setAttribute("aria-checked",on);store.set("plOn",on);if(on) plSync()};
  const n=R.querySelector("#plnow");if(n) n.onclick=()=>plSync();
}

