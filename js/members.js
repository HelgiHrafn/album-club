/* ---------- members and profile pages (they replace the home content) ---------- */
const mono=(m,cls="")=>`<span class="mono ${cls}" aria-hidden="true">${esc([...(m.name||"").trim()][0]?.toUpperCase()||"?")}</span>`;
function stats(m){
  const rs=rowsOf(m).filter(r=>!planned(r)&&r.week),sc=rs.filter(r=>r.score),fl=rs.filter(r=>fam(r)!=null),arts={};
  rs.forEach(r=>{const a=r.album?.artist;if(a) arts[a]=(arts[a]||0)+1});
  const fav=Object.entries(arts).sort((x,y)=>y[1]-x[1]||x[0].localeCompare(y[0]))[0];
  return{n:rs.length,nsc:sc.length,avg:sc.length?sc.reduce((a,r)=>a+r.score,0)/sc.length:0,fl:fl.length,first:fl.filter(r=>fam(r)===0).length,well:fl.filter(r=>fam(r)===2).length,fav:fav?fav[0]:""};
}
function page(title,html){
  document.title=title+" · "+t("club");$("#weeks").innerHTML="";$("#hero").innerHTML=html;arm($("#hero"));
}
function membersPage(){
  const list=[...members].sort((a,b)=>a.name.localeCompare(b.name));
  page(t("members"),`<section class="glass page"><a class="back" href="#/">‹ ${t("home")}</a><h2 class="c">${t("members")}</h2><div class="mlist">${list.map(m=>{const s=stats(m);
    return`<a class="mem" href="#/u/${encodeURIComponent(m.handle)}">${mono(m)}<span class="mi"><b>${esc(m.name)}</b><span class="sub sm">@${esc(m.handle)}</span><span class="sub sm npl" data-npu="${esc(m.user_id)}">${npLine(m.user_id)}</span></span>
    <span class="ms sm sub">${s.n} ${t("albumsShort")}<br>${s.nsc?(s.avg/2).toFixed(1)+" ★":"–"}</span></a>`}).join("")}</div></section>`);
  npOthers();
}
function profilePage(m){
  if(!m) return page(t("noMember"),`<section class="glass page"><h2 class="c">${t("noMember")}</h2><p><a href="#/">‹ ${t("goHome")}</a></p></section>`);
  const own=isOwn(m),s=stats(m),rs=rowsOf(m),cur=thisWeek().date;
  const byWeek=(a,b)=>a.week.localeCompare(b.week)||a.id-b.id;
  const secs=[["secWeek",rs.filter(r=>r.week===cur).sort(byWeek)],["secQueue",rs.filter(r=>!r.week).sort((a,b)=>a.id-b.id)],
    ["secPlanned",rs.filter(r=>r.week>cur&&planned(r)).sort(byWeek)],["secReviews",rs.filter(r=>r.week&&!planned(r)).sort((a,b)=>b.week.localeCompare(a.week)||b.id-a.id)]];
  const opts=weeksList().filter(k=>k.date>=cur&&k.n<=thisWeek().n+12).map(k=>`<option value="${k.date}">${t("week")} ${k.n} · ${esc(range(k,false))}</option>`).join("");
  const item=r=>{const a=r.album,pl=planned(r),k=r.week&&wk(r.week),q=!r.week,img=`<img src="${esc(coverSrc(a))}" alt="">`;
    return`<article class="pi${pl?" planned":""}" data-id="${r.id}">${own||!q?`<button type="button" class="cov" data-open="${r.id}" aria-label="${esc(a.name)}">${img}</button>`:`<div class="cov">${img}</div>`}
    <div class="pt"><b>${esc(a.name)}</b><div class="sub sm">${esc(a.artist)}${a.year?" · "+esc(a.year):""}</div>
    ${k?`<div class="sub sm">${t("week")} ${k.n} · ${esc(range(k,false))}</div>`:""}
    ${veil(r)?lockTag(r):!pl&&r.score?starsHTML(r.score,"sm"):""}${lpSlot(r)}${!pl&&!veil(r)&&r.thoughts?fold(`<p class="quote">${esc(r.thoughts)}</p>`,"6em"):""}
    ${own&&q?`<div class="qc"><select class="sel" aria-label="${t("scheduleTo")}">${opts}</select><button type="button" data-act="sched">${t("schedule")}</button><button type="button" data-act="edit">${t("edit")}</button><button type="button" data-act="del">${t("del")}</button></div>`:""}</div></article>`};
  page(m.name,`<section class="glass page"><a class="back" href="#/members">‹ ${t("members")}</a>
   <div class="phead">${mono(m,"big")}<div><h2><span class="c">${esc(m.name)}</span></h2><div class="sub">@${esc(m.handle)}</div><div class="sub sm npl" data-npu="${esc(m.user_id)}" data-lk="1">${npLine(m.user_id,true)}</div></div></div>
   ${m.bio?`<p class="bio">${esc(m.bio)}</p>`:""}
   <div class="stats"><div class="stat"><div class="lab">${t("albumsListened")}</div><b>${s.n}</b></div>
    <div class="stat"><div class="lab">${t("avgRating")}</div><b>${s.nsc?`${starsHTML(s.avg,"sm")} ${(s.avg/2).toFixed(1)}`:"–"}</b></div>
    <div class="stat"><div class="lab">${t("firstShare")}</div><b>${s.fl?`${Math.round(100*s.first/s.fl)}% <span class="sub sm">(${t("ofN",s.first,s.fl)})</span>`:"–"}</b></div>
    <div class="stat"><div class="lab">${t("knowWellShare")}</div><b>${s.fl?`${Math.round(100*s.well/s.fl)}% <span class="sub sm">(${t("ofN",s.well,s.fl)})</span>`:"–"}</b></div>
    <div class="stat"><div class="lab">${t("favArtist")}</div><b>${s.fav?esc(s.fav):"–"}</b></div></div>
   <div class="pact"><button type="button" id="vw">${own?t("viewMine"):t("viewWeeks")}</button>
   ${!own&&isAdmin()&&latex()?`<button type="button" role="switch" class="sw" id="glsw" aria-checked="${hasGloves(m.user_id)}" title="${esc(t("glovesHint"))}"><span class="tr" aria-hidden="true"></span>${t("glovesSwitch")}</button>`:""}
   ${own?`<button type="button" id="pedit">${t("editProfile")}</button><button type="button" id="pset" data-go="#/settings">${t("settings")}</button>`:""}</div>
   <div class="msg" id="pmsg" role="status"></div>
   ${own?`<form class="pf" id="pform" hidden novalidate><label>${t("name")}<input name="name" maxlength="40" value="${esc(m.name)}" autocomplete="off"></label>
    <label>${t("handle")}<input name="handle" maxlength="24" value="${esc(m.handle)}" autocomplete="off" autocapitalize="none" spellcheck="false"></label><div class="sub sm">${t("handleHint")}</div>
    <label>${t("bio")}<textarea name="bio" rows="3" maxlength="280">${esc(m.bio)}</textarea></label><div class="msg" role="status"></div>
    <div class="foot"><span class="sp2"></span><button type="button" class="x">${t("cancel")}</button><button class="primary">${t("save")}</button></div></form>`:""}
   ${own&&isMember()?plSection():""}
   ${secs.map(([k,list])=>`<div class="psec" data-sec="${k}"><h3 class="c">${t(k)}</h3>${k==="secQueue"&&own?surpHTML(list):""}${list.length?`<div class="plist">${list.map(item).join("")}</div>`:`<div class="sub">${t("noneYet")}</div>`}</div>`).join("")}
   ${own?`<button type="button" class="ghost" id="addq">＋ ${t("addQueue")}</button>`:""}</section>`);
  bindProfile(m);npOthers();
}
function bindProfile(m){
  const R=$("#hero"),$$=s=>R.querySelector(s),pmsg=$$("#pmsg");
  $$("#vw").onclick=()=>{viewing=m.user_id;location.hash="#/"};
  const addq=$$("#addq");if(addq) addq.onclick=()=>editor(null);
  const sp=$$("#surp");if(sp) sp.onclick=async()=>{const w=nextFreeWeek(),q=myQueue();if(!w||!q.length) return;
    const r=q[Math.floor(Math.random()*q.length)];sp.disabled=true;const e=await setWeek(r.id,w.date);
    if(e){sp.disabled=false;pmsg.textContent=e;return}surpLast={id:r.id,name:r.album.name,n:w.n};load()};
  const su=$$("#surpUndo");if(su) su.onclick=async()=>{const l=surpLast;surpLast=null;if(!l) return;const e=await setWeek(l.id,null);if(e) pmsg.textContent=e;load()};
  const gs=$$("#glsw");if(gs) gs.onclick=()=>setGloves(m.user_id,gs,pmsg);
  const ps=$$("#pset");if(ps) ps.onclick=()=>location.hash="#/settings";
  bindPl(R);
  R.querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>{const r=reviews.find(x=>x.id===+b.dataset.open);if(!r) return;
    if(!r.week) return editor(null,r);viewing=m.user_id;openReview(wk(r.week),r.id)});
  R.querySelectorAll(".pi .qc").forEach(c=>{const r=reviews.find(x=>x.id===+c.closest(".pi").dataset.id);
    c.querySelector("[data-act=sched]").onclick=async()=>{const e=await setWeek(r.id,c.querySelector("select").value);if(e) pmsg.textContent=e;else load()};
    c.querySelector("[data-act=edit]").onclick=()=>editor(null,r);
    c.querySelector("[data-act=del]").onclick=async()=>{if(!confirm(t("confirmDel"))) return;
      if(LIVE){const {error}=await sb.from("reviews").delete().eq("id",r.id);if(error){pmsg.textContent=error.message;return}}
      else store.set("demo",demoRows().filter(x=>x.id!==r.id));
      load()}});
  const form=$$("#pform");
  if(form){const say=x=>form.querySelector(".msg").textContent=x;
    $$("#pedit").onclick=()=>{form.hidden=!form.hidden;if(!form.hidden) form.elements.name.focus()};
    form.querySelector(".x").onclick=()=>form.hidden=true;
    form.onsubmit=async e=>{e.preventDefault();
      const f=Object.fromEntries(new FormData(form)),name=f.name.trim(),handle=f.handle.trim().toLowerCase(),bio=f.bio.trim();
      if(!name||name.length>40) return say(t("badName"));
      if(!HANDLE.test(handle)) return say(t("badHandle"));
      if(bio.length>280) return say(t("badBio"));
      if(LIVE){const {error}=await sb.from("members").update({name,handle,bio:bio||null}).eq("user_id",me.id);
        if(error) return say(taken(error.message)?t("handleTaken"):error.message)}
      else store.set("profile",{name,handle,bio});
      if(handle!==m.handle) history.replaceState(null,"","#/u/"+handle);
      await load()}}
}
async function setGloves(uid,btn,msg){ // the admin's gloves switch: their own on the settings page, a member's on that profile
  const g=club.gloves.includes(uid)?club.gloves.filter(x=>x!==uid):[...club.gloves,uid];btn.disabled=true;
  const {error}=await sb.from("settings").update({gloves:g}).eq("id",true);btn.disabled=false;
  if(error){msg.textContent=error.message;return}club.gloves=g;render()}
/* ---------- settings page (#/settings): what is set for me, not for my profile ---------- */
function settingsPage(){
  const mem=LIVE&&me&&isMember(),sp=mem,inv=mem,adm=isAdmin(),link=c=>REDIRECT+"?invite="+c;
  const sw=(id,on,title,txt)=>`<button type="button" role="switch" class="sw" id="${id}" aria-checked="${on}" title="${esc(title)}"><span class="tr" aria-hidden="true"></span>${t(txt)}</button>`;
  const sec=(k,body)=>`<div class="psec" data-sec="${k}"><h3 class="c">${t(k)}</h3>${body}</div>`;
  const ov=ovGet(),secs=[
    sp?sec("secSpotify",`<div class="pact">${hasScope("user-read-currently-playing")?sw("shsw",shareOn(),t("shareHint"),"shareSwitch"):`<button type="button" id="spconn">${t("connectSpotify")}</button>`}</div>`):"",
    inv?sec("secInvites",`<div class="pact"><button type="button" id="pinv" class="primary">${t("invite")}</button></div>
      <div class="inv">${invites.length?`<div class="lab">${t("openInvites")}</div>`:""}${invites.map(i=>`<div class="irow"><input readonly value="${esc(link(i.code))}" aria-label="${t("inviteLink")}"><button type="button" data-copy="${esc(i.code)}">${t("copy")}</button><button type="button" data-revoke="${esc(i.code)}">${t("revoke")}</button></div>`).join("")}</div>`):"",
    adm?sec("clubSec",`<div class="pact">${sw("hidesw",club.hide,t("hideHint"),"hideSwitch")}${latex()?sw("glsw",hasGloves(me.id),t("glovesMine"),"glovesSwitch"):""}</div>`):"",
    DESKTOP?sec("secOverlay",`<div id="ovc" hidden><div class="pact">${sw("ovauto",ov.auto>0,"","ovAuto")}
      <select class="sel" id="ovsec" aria-label="${t("ovFor")}"${ov.auto?"":" disabled"}>${[5,10,15,30].map(n=>`<option value="${n}"${n===(ov.auto||10)?" selected":""}>${t("ovSecs",n)}</option>`).join("")}</select></div>
      <div class="pact">${sw("ovkey",ov.hotkey,"","ovKey")}</div>
      <div class="pact"><button type="button" id="ovshow">${t("ovShow")}</button><button type="button" id="ovhide">${t("ovHide")}</button></div>
      <p class="sub sm">${t("ovHint")}</p>
      ${hasScope("user-read-currently-playing")?"":`<p class="sub sm">${t("ovNeedSp")}</p>${LIVE&&me?`<div class="pact"><button type="button" id="ovconn">${t("connectSpotify")}</button></div>`:""}`}</div>
      <p class="sub" id="ovold" hidden>${t("ovOld")}</p>`):""].filter(Boolean);
  page(t("settings"),`<section class="glass page"><a class="back" href="#/">‹ ${t("home")}</a><h2 class="c">${t("settings")}</h2>
    <div class="msg" id="pmsg" role="status"></div>
    ${secs.join("")||`<p class="sub">${t("setNone")}</p>`}</section>`);
  const R=$("#hero"),$$=s=>R.querySelector(s),pmsg=$$("#pmsg"),tog=b=>{const on=b.getAttribute("aria-checked")!=="true";b.setAttribute("aria-checked",on);return on};
  const sh=$$("#shsw");if(sh) sh.onclick=async()=>{await setShare(tog(sh))};
  const spc=$$("#spconn");if(spc) spc.onclick=()=>spotifyLogin(null);
  const hs=$$("#hidesw");if(hs) hs.onclick=async()=>{const on=!club.hide;hs.disabled=true;
    const {error}=await sb.from("settings").update({hide_until_rated:on}).eq("id",true);hs.disabled=false;
    if(error){pmsg.textContent=error.message;return}club.hide=on;render()};
  const gs=$$("#glsw");if(gs) gs.onclick=()=>setGloves(me.id,gs,pmsg);
  const pinv=$$("#pinv");
  if(pinv) pinv.onclick=async()=>{const {error}=await sb.rpc("create_invite");if(error){pmsg.textContent=error.message;return}await load()};
  R.querySelectorAll("[data-copy]").forEach(b=>b.onclick=async()=>{const i=b.closest(".irow").querySelector("input");
    try{await navigator.clipboard.writeText(i.value)}catch{i.select();document.execCommand?.("copy")}
    b.textContent=t("copied");setTimeout(()=>{if(b.isConnected) b.textContent=t("copy")},1500)});
  R.querySelectorAll("[data-revoke]").forEach(b=>b.onclick=async()=>{const {error}=await sb.from("invites").delete().eq("code",b.dataset.revoke);
    if(error){pmsg.textContent=error.message;return}await load()});
  if(DESKTOP){ // the controls appear only if the installed app knows the overlay commands
    const save=()=>{const on=$$("#ovauto").getAttribute("aria-checked")==="true";store.set("ovSet",{auto:on?+$$("#ovsec").value:0,hotkey:$$("#ovkey").getAttribute("aria-checked")==="true"});$$("#ovsec").disabled=!on;ovPush().catch(()=>{})};
    ovPush().then(()=>{if($$("#ovc")) $$("#ovc").hidden=false},()=>{if($$("#ovold")) $$("#ovold").hidden=false});
    $$("#ovauto").onclick=e=>{tog(e.currentTarget);save()};$$("#ovkey").onclick=e=>{tog(e.currentTarget);save()};$$("#ovsec").onchange=save;
    $$("#ovshow").onclick=()=>tauri("overlay_show",{show:true}).catch(()=>{});$$("#ovhide").onclick=()=>tauri("overlay_show",{show:false}).catch(()=>{});
    const oc=$$("#ovconn");if(oc) oc.onclick=()=>spotifyLogin(null)}
}

