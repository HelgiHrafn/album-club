/* ---------- desktop app: only runs inside the Tauri shell in desktop/, which loads this same site ---------- */
const tauri=(cmd,args,opts)=>window.__TAURI__.core.invoke(cmd,args,opts);
async function desktopSave(blob,name){ // share card: a save dialog in Downloads; false if cancelled
  return tauri("save_image",new Uint8Array(await blob.arrayBuffer()),{headers:{"x-name":name}})}
async function desktopSpotify(url,{v,state,pending}){ // PKCE in the system browser; the shell waits for Spotify's redirect to SP_LOOP
  const note=$("#note");note.textContent=t("spBrowser");
  let q;try{q=new URLSearchParams(await tauri("spotify_login",{url}))}
  catch(e){if(String(e)!=="replaced") note.textContent=t("spFailed");return} // "replaced": a newer login took over
  if(note.textContent===t("spBrowser")) note.textContent="";
  if(q.get("state")!==state||!q.get("code")) return; // cancelled on Spotify's page, or not our login
  if(!await token({grant_type:"authorization_code",code:q.get("code"),redirect_uri:SP_LOOP,code_verifier:v})){note.textContent=t("spFailed");return}
  await load();spResume(pending);
}
if(DESKTOP){
  document.documentElement.classList.add("desktop");
  // title bar follows the look: applyLook() sets theme-color to the page colour
  const tc=document.querySelector("meta[name=theme-color]"),sync=()=>tauri("set_title_color",{color:tc.content}).catch(()=>{});
  new MutationObserver(sync).observe(tc,{attributes:true,attributeFilter:["content"]});sync();
  // new-tab links (Spotify, MusicBrainz, profiles' links) open in the system browser, not in a new app window
  document.addEventListener("click",e=>{const a=e.target.closest?.("a[target=_blank]");if(!a||!/^https?:/.test(a.href)) return;
    e.preventDefault();tauri("open_external",{url:a.href}).catch(()=>{})},true);
}
