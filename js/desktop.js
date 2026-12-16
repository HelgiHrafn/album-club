/* ---------- desktop app: only runs inside the Tauri shell in desktop/, which loads this same site ---------- */
const tauri=(cmd,args,opts)=>window.__TAURI__.core.invoke(cmd,args,opts);
async function desktopSave(blob,name){ // share card: a save dialog in Downloads; false if cancelled
  return tauri("save_image",new Uint8Array(await blob.arrayBuffer()),{headers:{"x-name":name}})}
let dnTimer=0;
function dnote(msg,stay){ // desktop: a small pop-up at the bottom of the window, above any open dialog (top layer); "" hides it
  let n=$("#dnote");
  if(!n){n=document.createElement("div");n.id="dnote";n.className="msg";n.setAttribute("popover","manual");n.setAttribute("role","status");
    n.onclick=()=>dnote("");document.body.append(n)}
  clearTimeout(dnTimer);n.textContent=msg;
  if(!msg){if(n.matches(":popover-open")) n.hidePopover();return}
  if(!n.matches(":popover-open")) n.showPopover();
  if(!stay) dnTimer=setTimeout(()=>dnote(""),10000);
}
async function desktopSpotify(url,{v,state,pending}){ // PKCE in the system browser; the shell waits for Spotify's redirect to SP_LOOP
  dnote(t("spBrowser"),true);
  let q;try{q=new URLSearchParams(await tauri("spotify_login",{url}))}
  catch(e){e=String(e);console.warn("spotify_login:",e);if(e==="replaced") return; // a newer login took over
    dnote(t(e==="timeout"?"spTimeout":/busy/.test(e)?"spBusy":"spFailed"));return}
  dnote("");
  if(q.get("state")!==state||!q.get("code")){if(q.get("error")) console.warn("Spotify:",q.get("error"));return} // cancelled on Spotify's page, or not our login
  if(!await token({grant_type:"authorization_code",code:q.get("code"),redirect_uri:SP_LOOP,code_verifier:v})){dnote(t("spToken"));return}
  await load();spResume(pending);
}
if(DESKTOP){
  document.documentElement.classList.add("desktop");
  // title bar follows the look: applyLook() sets theme-color to the page colour
  const tc=document.querySelector("meta[name=theme-color]"),sync=()=>tauri("set_title_color",{color:tc.content}).catch(()=>{});
  new MutationObserver(sync).observe(tc,{attributes:true,attributeFilter:["content"]});sync();
  // gaming overlay (Ctrl+Shift+A): it follows the site's language, and Spotify supplies the track number the media session lacks.
  // An older app has neither the command nor the event API; both are optional.
  const ovLang=()=>tauri("overlay_lang",{lang}).catch(()=>{});
  new MutationObserver(ovLang).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});ovLang();
  try{window.__TAURI__.event?.listen("np-track",async e=>{
    const tr=e.payload?.track;if(!tr||!hasScope("user-read-currently-playing")||Date.now()<spUntil) return;
    const i=(await spGet("/me/player/currently-playing")).json?.item;
    if(i&&i.name===tr&&i.track_number>0&&i.album?.total_tracks>0) tauri("overlay_track_no",{track:tr,n:i.track_number,total:i.album.total_tracks}).catch(()=>{})
  })?.catch?.(()=>{})}catch{}
  // new-tab links (Spotify, MusicBrainz, profiles' links) open in the system browser, not in a new app window
  document.addEventListener("click",e=>{const a=e.target.closest?.("a[target=_blank]");if(!a||!/^https?:/.test(a.href)) return;
    e.preventDefault();tauri("open_external",{url:a.href}).catch(()=>{})},true);
}
