/* ---------- Spotify: authorization code with PKCE, no secret ---------- */
const REDIRECT=location.origin+location.pathname.replace(/index\.html$/,"");
const SP_LOOP="http://127.0.0.1:43117/spotify"; // desktop app: Spotify returns here, to a one-off listener in desktop/src-tauri (add it as a redirect URI in the Spotify app)
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
async function spotifyLogin(pending){
  const v=b64(crypto.getRandomValues(new Uint8Array(64))),state=b64(crypto.getRandomValues(new Uint8Array(16)));
  const ch=b64(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(v)));
  const url="https://accounts.spotify.com/authorize?"+new URLSearchParams({client_id:C.SPOTIFY_CLIENT_ID,response_type:"code",
    redirect_uri:DESKTOP?SP_LOOP:REDIRECT,code_challenge_method:"S256",code_challenge:ch,state,scope:SCOPE});
  if(DESKTOP){desktopSpotify(url,{v,state,pending});return} // the app logs in through the system browser (js/desktop.js), the page stays
  localStorage.setItem("sp_pkce",JSON.stringify({v,state,pending}));
  location.href=url;
}
function spResume(p){ // after a Spotify login: reopen the album editor the login interrupted, with its draft
  if(!p||!mine()) return;const w=p.week?wk(p.week):null;if(w||p.week===null) editor(w,reviews.find(x=>x.id===p.id)||null,p.link,p.draft)}
async function token(params){
  const res=await fetch("https://accounts.spotify.com/api/token",{method:"POST",body:new URLSearchParams({client_id:C.SPOTIFY_CLIENT_ID,...params})});
  if(!res.ok){console.warn("Spotify token:",res.status,await res.text().catch(()=>""));return null}
  const j=await res.json(),old=store.get("sp_tok",{});
  const tk={access:j.access_token,refresh:j.refresh_token||old.refresh,scope:j.scope||old.scope||"",exp:Date.now()+(j.expires_in-60)*1000};
  store.set("sp_tok",tk);return tk;
}
async function getAlbum(id,pending){
  let tk=store.get("sp_tok",null);
  if(tk&&Date.now()>tk.exp) tk=await token({grant_type:"refresh_token",refresh_token:tk.refresh});
  if(!tk){await spotifyLogin(pending);return null}
  const res=await fetch("https://api.spotify.com/v1/albums/"+id,{headers:{Authorization:"Bearer "+tk.access}});
  if(res.status===401){localStorage.removeItem("sp_tok");await spotifyLogin(pending);return null}
  if(!res.ok) throw new Error(t("spotifyErr",res.status));
  const j=await res.json();
  return{source:"spotify",id:j.id,name:j.name,artist:j.artists.map(a=>a.name).join(", "),year:(j.release_date||"").slice(0,4),
    cover:j.images[0]?.url||"",url:j.external_urls.spotify,tracks:j.tracks.items.map(x=>x.name),...discsOf(j.tracks.items.map(x=>x.disc_number||1))};
}
const PH="data:image/svg+xml,"+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#8c8ca0"/><path d="M50 22C51.5 40 60 48.5 78 50C60 51.5 51.5 60 50 78C48.5 60 40 51.5 22 50C40 48.5 48.5 40 50 22Z" fill="#fff" fill-opacity=".75"/></svg>');
const safeUrl=u=>{try{return /^https?:$/.test(new URL(String(u||"")).protocol)?String(u):""}catch{return ""}};
const coverSrc=a=>safeUrl(a?.cover)||PH;
const linkLine=a=>{const u=safeUrl(a?.url);if(!u) return "";const s=a.source||"spotify";
  const txt=s==="spotify"?t("openSpotify"):s==="musicbrainz"?t("openMB"):t("openOn",new URL(u).hostname.replace(/^www\./,""));
  return `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(txt)} ↗</a>`};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let mbLast=0,mbChain=Promise.resolve();
async function mbGo(path){ // MusicBrainz: ~1 request/second, often 503 when busy
  for(let i=0;;i++){
    await sleep(Math.max(0,mbLast+1100-Date.now()));mbLast=Date.now();
    let res=null;try{res=await fetch("https://musicbrainz.org/ws/2/"+path)}catch{}
    if(res?.ok) return res.json();
    if(i<2&&(!res||res.status===503)){await sleep(i?3000:1500);continue}
    throw new Error(t("mbBusy"));
  }}
const mb=p=>{const run=mbChain.catch(()=>{}).then(()=>mbGo(p));mbChain=run;return run};
const albumId=s=>s.match(/(?:open\.spotify\.com\/(?:intl-[\w-]+\/)?album\/|spotify:album:)([A-Za-z0-9]{22})/)?.[1];

