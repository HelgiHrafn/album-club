/* ---------- start ---------- */
(async()=>{
  const p=new URLSearchParams(location.search),saved=store.get("sp_pkce",null),inv=p.get("invite");
  if(inv&&/^[\w-]{1,64}$/.test(inv)){ // invite link: keep the code, drop it from the address bar
    if(localStorage.getItem("invite")!==inv) localStorage.removeItem("inviteInfo");
    localStorage.setItem("invite",inv);history.replaceState(null,"",REDIRECT+location.hash)}
  let resume=null;
  if(saved&&p.get("state")===saved.state){
    if(p.get("code")&&await token({grant_type:"authorization_code",code:p.get("code"),redirect_uri:REDIRECT,code_verifier:saved.v})) resume=saved.pending;
    localStorage.removeItem("sp_pkce");history.replaceState(null,"",REDIRECT);
  }
  await load();
  if(resume&&mine()){const w=resume.week?WEEKS.find(k=>k.date===resume.week):null;if(w||resume.week===null) editor(w,reviews.find(x=>x.id===resume.id)||null,resume.link,resume.draft)}
})();
