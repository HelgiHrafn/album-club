/* ---------- sign in: an in-page form, not a modal, so password managers can offer to save ---------- */
let panel="",joinShown=false;
function signIn(keep){
  const p=$("#login");
  if(!p.hidden&&!keep&&panel==="in"){p.hidden=true;return}
  panel="in";
  p.innerHTML=`<form method="post" action="#" autocomplete="on"><h2 class="c">${t("signIn")}</h2>
  <label for="li-email">${t("email")}</label><input id="li-email" name="email" type="email" required autocomplete="username">
  <label for="li-pw">${t("password")}</label><input id="li-pw" name="password" type="password" required autocomplete="current-password">
  <div class="msg" role="status"></div><div class="foot"><span class="sp2"></span><button type="button" class="x">${t("cancel")}</button><button class="primary">${t("signIn")}</button></div></form>`;
  p.hidden=false;
  p.querySelector(".x").onclick=()=>p.hidden=true;
  p.querySelector("form").onsubmit=async e=>{e.preventDefault();
    const {error}=await sb.auth.signInWithPassword(Object.fromEntries(new FormData(e.target)));
    if(error){p.querySelector(".msg").textContent=error.message;return}
    p.hidden=true;viewing=null;load()};
  if(!keep) p.querySelector("#li-email").focus();
}

/* ---------- join with an invite: same in-page panel (a modal would lose the password manager prompt) ---------- */
function joinPanel(keep,err){
  const p=$("#login"),old=keep&&panel==="join"&&!p.hidden&&p.querySelector("form");
  const prev=old?Object.fromEntries(new FormData(old)):{},info=store.get("inviteInfo",{}),signed=!!me;
  const v=k=>esc(prev[k]??info[k]??"");
  panel="join";
  p.innerHTML=`<form method="post" action="#" autocomplete="on" novalidate><h2 class="c">${t("join")}</h2><p class="sub sm">${t("joinHint")}</p>
  <label for="jn-name">${t("name")}</label><input id="jn-name" name="name" maxlength="40" required autocomplete="name" value="${v("name")}">
  <label for="jn-handle">${t("handle")}</label><input id="jn-handle" name="handle" maxlength="24" required autocomplete="off" autocapitalize="none" spellcheck="false" value="${v("handle")}" aria-describedby="jn-hint">
  <div class="sub sm" id="jn-hint" style="margin-top:4px">${t("handleHint")}</div>
  ${signed?"":`<label for="jn-email">${t("email")}</label><input id="jn-email" name="email" type="email" required autocomplete="username" value="${v("email")}">
  <label for="jn-pw">${t("password")}</label><input id="jn-pw" name="password" type="password" minlength="8" required autocomplete="new-password">`}
  <div class="msg" role="status">${esc(err||"")}</div>
  ${signed?"":`<a href="#" class="have">${t("haveAccount")}</a>`}
  <div class="foot"><span class="sp2"></span><button type="button" class="x">${t("cancel")}</button><button class="primary">${t("createAccount")}</button></div></form>`;
  p.hidden=false;
  const f=p.querySelector("form"),msg=p.querySelector(".msg"),say=m=>msg.textContent=m;
  const nm=f.elements.name,hd=f.elements.handle;let touched=!!hd.value;
  nm.oninput=()=>{if(!touched) hd.value=slug(nm.value);check()};
  const check=()=>say(hd.value&&!HANDLE.test(hd.value)?t("badHandle"):"");
  hd.oninput=()=>{touched=true;if(hd.value!==hd.value.toLowerCase()) hd.value=hd.value.toLowerCase();check()};
  p.querySelector(".x").onclick=()=>p.hidden=true;
  p.querySelector(".have")?.addEventListener("click",e=>{e.preventDefault();signIn(true)});
  f.onsubmit=async e=>{e.preventDefault();
    const d=Object.fromEntries(new FormData(f)),name=d.name.trim(),handle=d.handle.trim().toLowerCase(),btn=f.querySelector(".primary");
    if(!name||name.length>40) return say(t("badName"));
    if(!HANDLE.test(handle)) return say(t("badHandle"));
    if(!me&&!d.email.trim()) return say(t("emailNeed"));
    if(!me&&d.password.length<8) return say(t("passwordMin"));
    const code=localStorage.getItem("invite");if(!code) return say(t("inviteBad"));
    store.set("inviteInfo",{name,handle});btn.disabled=true;say("");
    if(!me){const {data,error}=await sb.auth.signUp({email:d.email.trim(),password:d.password,options:{emailRedirectTo:REDIRECT}});
      if(error){btn.disabled=false;return say(error.message)}
      if(!data?.session){btn.disabled=false;return say(t("checkEmail"))}}
    const e2=await redeem(code,name,handle);if(e2){btn.disabled=false;say(e2)}};
  if(!keep) (nm.value?hd:nm).focus();
}
async function redeem(code,name,handle){ // "" on success, else the message to show
  const {error}=await sb.rpc("redeem_invite",{p_code:code,p_name:name,p_handle:handle});
  if(error){if(taken(error.message)) return t("handleTaken");
    if(/used or has expired/i.test(error.message)){localStorage.removeItem("invite");localStorage.removeItem("inviteInfo");return t("inviteBad")}
    return error.message}
  localStorage.removeItem("invite");localStorage.removeItem("inviteInfo");
  $("#login").hidden=true;viewing=null;await load();return "";
}
let inviteTried=false;
async function pendingInvite(){ // signed in, not a member, holding an invite code: redeem it
  const code=localStorage.getItem("invite");if(!code) return;
  if(isMember()){localStorage.removeItem("invite");localStorage.removeItem("inviteInfo");return}
  if(!me){if(!joinShown){joinShown=true;joinPanel()}return}
  const info=store.get("inviteInfo",null);
  if(info?.name&&info?.handle&&!inviteTried){inviteTried=true;const e=await redeem(code,info.name,info.handle);if(!e) return;joinPanel(false,e);return}
  if($("#login").hidden||panel!=="join") joinPanel(false,"");
}

