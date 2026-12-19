/* ---------- dialogs ---------- */
{const d=$("#dlg");let downOut=false;
 const outside=e=>{const r=d.getBoundingClientRect();return e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom};
 d.addEventListener("pointerdown",e=>downOut=e.target===d&&outside(e));
 d.addEventListener("click",e=>{if(downOut&&e.target===d&&outside(e)) d.close();downOut=false})}
function shell(w,body){
  const d=$("#dlg");
  d.innerHTML=`<button type="button" class="xclose x" aria-label="${t("close")}" title="${t("close")}">×</button><div class="dh"><div class="kick">${w?`${t("week")} ${w.n} · ${esc(range(w))}`:t("queue")}</div>${w?`<div class="theme-line" id="dth"></div>`:""}</div>${body}`;
  if(w) themeLine(d.querySelector("#dth"),w);
  d.querySelectorAll(".x").forEach(b=>b.onclick=()=>d.close());
  if(!d.open) d.showModal();
  arm(d);d.scrollTop=0;return d;
}
// the editor is a page too: #/a/<id>/edit for an album, #/new/<week date> or #/new/q for a new one. Returns an element standing in for the old dialog (.close() leaves the page)
function edShell(w,r,body){
  const key=r.id?`a/${r.id}/edit`:`new/${w?w.date:"q"}`,out=r.id?"#/a/"+r.id:w?"#/":"#/u/"+encodeURIComponent(members.find(m=>me&&m.user_id===me.id)?.handle||"you");
  if(location.hash!=="#/"+key) history.pushState(null,"","#/"+key);
  $("#dlg").close();setMenu(false);
  page(t(r.id?"editReview":"addAlbum"),`<a class="back" href="${out}">‹ ${t(r.id?"backAlbum":"close")}</a>
   <div id="ed" data-key="${key}" data-lang="${lang}"><div class="dh"><div class="kick">${w?`${t("week")} ${w.n} · ${esc(range(w))}`:t("queue")}</div>${w?`<div class="theme-line" id="dth"></div>`:""}</div>${body}</div>`);
  const d=$("#ed");d.close=()=>{location.hash=out};
  if(w) themeLine(d.querySelector("#dth"),w);
  d.querySelectorAll(".x").forEach(b=>b.onclick=()=>d.close());
  arm(d);scrollTo(0,0);return d;
}
const edCard=(a,pl)=>`<div class="ecard${pl?" planned":""}">${stageHTML(a)}${a?`<div class="ameta"><h3 class="atitle"><span class="c">${esc(a.name)}</span></h3><div class="sub">${esc(a.artist)}${a.year?" · "+esc(a.year):""}</div>${linkLine(a)}</div>`:""}</div>`;
function openWeek(w){
  const rows=weekRows(w);
  if(!rows.length) return mine()?editor(w):undefined;
  if(rows.length===1) return mine()?editor(w,rows[0]):openReview(w,rows[0].id);
  weekView(w);
}
function openReview(w,id){location.hash="#/a/"+id} // every album opens as a full page (#/a/<id>); its owner edits from there
function back(w){return weekRows(w).length>1?weekView(w):openWeek(w)}

function weekView(w){
  const rows=weekRows(w);
  const d=shell(w,`<div class="alist">${rows.map(r=>`<button type="button" class="arow${planned(r)?" planned":""}" data-id="${r.id}"><img src="${esc(coverSrc(r.album))}" alt="">
    <span><b>${esc(r.album.name)}</b><br><span class="sub">${esc(r.album.artist)}</span><br>${planned(r)?`<span class="pill pl">${t("planned")}</span>${lpSlot(r,1)}`:veil(r)?lockTag(r):r.score?starsHTML(r.score,"sm"):""}</span></button>`).join("")}</div>
    ${mine()?`<button type="button" class="ghost" id="another">＋ ${t("addAnother")}</button>`:""}
    <div class="foot"><span class="sp2"></span><button type="button" class="x">${t("close")}</button></div>`);
  d.querySelectorAll(".arow").forEach(b=>b.onclick=()=>openReview(w,+b.dataset.id));
  d.querySelector("#another")?.addEventListener("click",()=>editor(w));
}

const stageHTML=(a,d=stageDir(),g=gloved())=>`<div class="stage-w" aria-hidden="true"><div class="stage${a?"":" blank"}${g?"":" bare"}"><div class="hands">
  <div class="rec"><img class="lay" src="${d}record.webp" alt="">${a?`<img class="label" src="${esc(coverSrc(a))}" alt=""><span class="hole"></span>`:""}</div>
  ${g?`<img class="lay" src="${d}back.webp" alt="">`:`<span class="cover sleeve"></span>`}${a?`<img class="cover" src="${esc(coverSrc(a))}" alt="">${g?`<img class="lay shade" src="${d}shade.webp" alt="">`:""}`:""}
  ${g?`<img class="lay" src="${d}thumbs.webp" alt="">`:""}</div></div></div>`; // without gloves (everyone but the admin and those they pick): just the sleeve and record
const albumCard=(a,pl)=>latex()?`<div class="acard d${pl?" planned":""}">${stageHTML(a)}${a?`<div class="ai2"><h3><span class="c">${esc(a.name)}</span></h3>
  <div class="sub">${esc(a.artist)}${a.year?" · "+esc(a.year):""}</div>${linkLine(a)}</div>`:""}</div>`
  :a?`<div class="acard${pl?" planned":""}"><div class="cov"><img src="${esc(coverSrc(a))}" alt=""></div><div><h3><span class="c">${esc(a.name)}</span></h3>
  <div class="sub">${esc(a.artist)}${a.year?" · "+esc(a.year):""}</div>${linkLine(a)}</div></div>`:"";
// a.discs (only stored when an album has more than one disc): the disc number of each track, parallel to a.tracks
const discsOf=d=>new Set(d).size>1?{discs:d}:{};
function trackList(a,fav,least,edit,trim,full){
  if(!a?.tracks?.length) return "";
  const ds=a.discs?.length===a.tracks.length&&new Set(a.discs).size>1?a.discs:null;let no=0;
  const head=edit?`<span>${trim?"":`${HEART} ${fav.length} ${DOWN} ${least.length}`}<button type="button" class="trim" id="trim" aria-pressed="${!!trim}">${t(trim?"trimDone":"trimEdit")}</button></span>`:"";
  return `<div class="lab trk-h"><span>${t("tracks")}</span>${head}</div>
  ${trim?`<div class="sub sm trimhint">${t("trimHint")}${full?` <button type="button" class="trim" id="untrim">${t("trimReset",full)}</button>`:""}</div>`:""}
  <ol class="tracks${trim?" trimming":""}">${a.tracks.map((n,i)=>{const f=fav.includes(n),l=least.includes(n),dh=ds&&(i===0||ds[i]!==ds[i-1]);if(dh) no=0;no++;
  return`${dh?`<li class="disc"><span>${t("disc",ds[i])}</span>${trim&&a.tracks.length>ds.filter(x=>x===ds[i]).length?`<button type="button" class="trim" data-disc="${ds[i]}">${t("trimDisc",ds[i])}</button>`:""}</li>`:""}<li class="${f?"f":""}${l?" l":""}"><span class="no">${ds?no:i+1}</span><span class="tn">${esc(n)}</span>
  ${trim?(a.tracks.length>1?`<button type="button" class="tx" data-i="${i}" aria-label="${t("trimOne")}: ${esc(n)}">×</button>`:""):edit?`<button type="button" class="tg fav${f?" on":""}" data-i="${i}" data-k="fav" aria-pressed="${f}" aria-label="${t("fav")}: ${esc(n)}">${HEART}</button>
  <button type="button" class="tg least${l?" on":""}" data-i="${i}" data-k="least" aria-pressed="${l}" aria-label="${t("least")}: ${esc(n)}">${DOWN}</button>`
  :f?`<span class="tg fav on" aria-label="${t("fav")}">${HEART}</span>`:l?`<span class="tg least on" aria-label="${t("least")}">${DOWN}</span>`:""}</li>`}).join("")}</ol>`;
}

/* ---------- album page (#/a/<id>): the stage with the album on the left, review and tracks on the right, the member's other albums underneath ---------- */
function albumPage(r){
  if(!r) return page(t("noAlbum"),`<section class="glass page"><h2 class="c">${t("noAlbum")}</h2><p><a href="#/">‹ ${t("goHome")}</a></p></section>`);
  const a=r.album,pl=planned(r),vl=veil(r),w=r.week?wk(r.week):null,own=!LIVE||(isMember()&&!!me&&r.user_id===me.id);
  const m=LIVE?members.find(x=>x.user_id===r.user_id):null,hide=pl||vl,fav=hide?[]:r.fav_tracks||[],least=hide?[]:r.least_tracks||[];
  const chips=(k,arr)=>arr?.length?`<div class="lab">${t(k)}</div><div class="chips">${arr.map(n=>`<span class="chip ${k}">${k==="favs"?HEART:DOWN}${esc(n)}</span>`).join("")}</div>`:"";
  const cur=thisWeek().date,others=(LIVE?reviews.filter(x=>x.user_id===r.user_id):reviews).filter(x=>x.id!==r.id&&(own||x.week));
  const todo=others.filter(x=>planned(x)&&(!x.week||x.week>=cur)).sort((x,y)=>(x.week||"9999").localeCompare(y.week||"9999")||x.id-y.id);
  const prev=others.filter(x=>x.week&&!planned(x)).sort((x,y)=>y.week.localeCompare(x.week)||y.id-x.id);
  const tile=x=>{const k=x.week&&wk(x.week),p=planned(x);return`<a class="atile${p?" planned":""}" href="#/a/${x.id}"><span class="cov"><img loading="lazy" src="${esc(coverSrc(x.album))}" alt=""></span>
    <span class="atn">${esc(x.album.name)}</span><span class="sub sm">${esc(x.album.artist)}</span><span class="uwk">${k?t("wkShort",k.n):t("queue")}</span>${veil(x)?lockTag(x,1):!p&&x.score?starsHTML(x.score,"sm"):""}</a>`};
  const sec=(k,list)=>list.length?`<section class="wsec asec" data-sec="${k}"><h2 class="kick wl">${t(k)}</h2><div class="agrid2">${list.map(tile).join("")}</div></section>`:"";
  const review=vl?lockTag(r):!pl&&r.thoughts?fold(`<div class="thoughts">${esc(r.thoughts)}</div>`,"calc(12 * 1.6em + 30px)"):`<div class="sub">${t(pl?"notYet":"noThoughts")}</div>`;
  page(a.name,`<a class="back" href="#/">‹ ${t("home")}</a>
   <div class="apage">
    <section class="aleft glass">${stageHTML(a)}
     <div class="ameta"><div class="kick">${w?`${t("week")} ${w.n} · ${esc(range(w))}`:t("queue")}${m?` · <a href="#/u/${encodeURIComponent(m.handle)}">${esc(m.name)}</a>`:""}</div>
      <h2 class="atitle"><span class="c">${esc(a.name)}</span></h2><div class="sub">${esc(a.artist)}${a.year?" · "+esc(a.year):""}</div>
      <div class="vrate">${pl?`<span class="pill pl">${t("planned")}</span>`:vl?"":r.score?starsHTML(r.score,"lg"):""}${!hide&&r.replay?`<span class="tag">${t("replay")} ${t(r.replay)}</span>`:""}${r.first_listen===true?`<span class="tag">${t("firstListen")}</span>`:r.first_listen===false?`<span class="tag">${t("heardBefore")}</span>`:""}</div>
      ${lpSlot(r)}${linkLine(a)}${r.picked_by?`<div class="sub sm">${t("pickedBy")}: ${esc(r.picked_by)}</div>`:""}
      <div class="foot">${own?`<button type="button" class="primary" id="aedit">${t("editReview")}</button>`:""}${w&&!vl?`<button type="button" id="ashare">${t("share")}</button>`:""}</div></div></section>
    <div class="aright"><section class="abox glass" aria-label="${t("thoughts")}"><div class="lab">${t("thoughts")}</div>${review}${chips("favs",fav)+chips("leasts",least)}</section>
     <section class="abox glass">${trackList(a,fav,least,false)||`<div class="lab">${t("tracks")}</div><div class="sub">${t("noneYet")}</div>`}</section></div>
   </div>${sec("toListen",todo)}${sec("prevReviews",prev)}`);
  $("#aedit")?.addEventListener("click",()=>{if(LIVE) viewing=me.id;editor(w,r)});
  $("#ashare")?.addEventListener("click",async e=>{const b=e.currentTarget;b.disabled=true;try{await shareCard(w,r)}catch{}finally{b.disabled=false}});
}

function clubHTML(a){ // the club's view of the album I'm editing (hidden until I have rated it, if the admin turned that on)
  if(!LIVE||!me||!a) return "";
  const rs=reviews.filter(x=>x.user_id!==me.id&&!planned(x)&&x.week&&sameAlbum(x.album,a)),by=new Map();
  rs.forEach(x=>{const o=by.get(x.user_id);if(!o||x.id>o.id) by.set(x.user_id,x)});
  const list=[...by.values()].filter(hasRating).sort((x,y)=>nameOf(x.user_id).localeCompare(nameOf(y.user_id))),n=list.filter(x=>x.score).length;
  if(!list.length) return "";
  const head=`<div class="lab">${t("clubSec")}</div>`;
  if(!iRated(a)) return n?`<div class="club">${head}<p class="sub lockline"><span class="lock">${LOCK}<span>${t("clubRatedN",n)}</span></span></p></div>`:"";
  const sc=new Map(list.filter(x=>x.score).map(x=>[x.user_id,x.score]));
  reviews.filter(x=>x.user_id===me.id&&!planned(x)&&x.score&&sameAlbum(x.album,a)).forEach(x=>sc.set(me.id,x.score));
  const v=[...sc.values()],avg=v.reduce((p,c)=>p+c,0)/(v.length||1);
  return`<div class="club">${head}${v.length?`<div class="cavg">${starsHTML(avg,"sm")}<b>${(avg/2).toFixed(1)}</b><span class="sub sm">· ${t("clubN",v.length)}</span></div>`:""}
  ${list.map(x=>{const m=members.find(y=>y.user_id===x.user_id)||{name:"?",handle:""};
   return`<div class="crow">${mono(m)}<div class="cn"><a href="#/u/${encodeURIComponent(m.handle)}">${esc(m.name)}</a>${x.score?starsHTML(x.score,"sm"):""}${x.replay?`<span class="tag">${t("replay")} ${t(x.replay)}</span>`:""}</div>
   <div>${x.thoughts?fold(`<p class="quote">${esc(x.thoughts)}</p>`,"6em"):""}</div></div>`}).join("")}</div>`;
}
function editor(w,r,prefill,draft){
  r=r||{};const rows=w?weekRows(w):[],src={...r,...(draft||{})},queue=!r.id&&w?myQueue():[];
  let album=r.album,full=r.album,trim=false,score=src.score||0,replay=src.replay||"",fav=[...(src.fav_tracks||[])],least=[...(src.least_tracks||[])];
  let status=w?src.status||"planned":"planned";
  const home=w?w.date:"",back0=w?w.date:thisWeek().date;let sel=typeof draft?.week==="string"&&(draft.week===""||wk(draft.week))?draft.week:home;
  let first=src.first_listen??null;
  const man=r.album?.source==="manual"?r.album:{};
  const stored=store.get("albumSource",null),osrc=r.album?.source;
  let pane=osrc==="musicbrainz"?"search":osrc==="manual"?"manual":r.album||prefill||draft?"spotify":!C.SPOTIFY_CLIENT_ID?"search":["spotify","search","manual"].includes(stored)?stored:"spotify";
  const showBack=w&&(r.id?rows.length>1:rows.length>0);
  const d=edShell(w,r,`<form novalidate class="epage"><div class="aright"><section class="abox glass esrc">
  ${queue.length?`<div id="fq"><div class="lab">${t("fromQueue")}</div><div class="alist">${queue.map(x=>`<button type="button" class="arow" data-id="${x.id}"><img src="${esc(coverSrc(x.album))}" alt=""><span><b>${esc(x.album.name)}</b><br><span class="sub">${esc(x.album.artist)}</span></span></button>`).join("")}</div></div>`:""}
  <button type="button" class="ghost" id="srctog" aria-expanded="false" hidden>${t("changeAlbum")}</button>
  <div id="srcbox">
  <div class="seg" id="srcseg" role="group" aria-label="${t("srcLabel")}">${["spotify","search","manual"].map(p=>`<button type="button" data-p="${p}" aria-pressed="${pane===p}">${t("src_"+p)}</button>`).join("")}</div>
  <div class="pane" id="p-spotify"><label>${t("link")}<div class="row"><input id="link" placeholder="https://open.spotify.com/album/…" autocomplete="off" inputmode="url"><button type="button" id="fetch">${t("load")}</button></div></label></div>
  <div class="pane" id="p-search"><label>${t("searchLabel")}<div class="row"><input id="sq" placeholder="${t("searchPh")}" autocomplete="off"><button type="button" id="sgo">${t("searchGo")}</button></div></label><div class="alist sres" id="sres" role="status"></div></div>
  <div class="pane" id="p-manual">
   <label>${t("mTitle")} *<input id="m-name" maxlength="200" autocomplete="off" value="${esc(man.name)}"></label>
   <label>${t("mArtist")} *<input id="m-artist" maxlength="200" autocomplete="off" value="${esc(man.artist)}"></label>
   <label>${t("mYear")}<input id="m-year" maxlength="10" inputmode="numeric" autocomplete="off" value="${esc(man.year)}"></label>
   <label>${t("mCover")}<input id="m-cover" maxlength="500" inputmode="url" autocomplete="off" placeholder="https://…" value="${esc(man.cover)}"></label>
   <label>${t("mUrl")}<input id="m-url" maxlength="500" inputmode="url" autocomplete="off" placeholder="${t("mUrlPh")}" value="${esc(man.url)}"></label>
   <label>${t("mTracks")}<textarea id="m-tracks" rows="5">${esc((man.tracks||[]).join("\n"))}</textarea></label>
   <button type="button" id="m-use">${t("mUse")}</button></div>
  <div class="msg" id="smsg" role="status"></div>
  </div></section>
  <section class="abox glass"><label class="lthoughts">${t("thoughts")}<textarea name="thoughts" rows="9" placeholder="${t("thoughtsPh")}">${esc(src.thoughts)}</textarea></label></section>
  <section class="abox glass etrk"><div id="trk"></div></section></div>
  <section class="aleft glass eleft"><div id="card"></div><div class="epad">
  <label>${t("week")}<select id="wk" class="sel"><option value="">${t("queue")}</option>${weeksList(w?.date||(typeof draft?.week==="string"?draft.week:"")).map(k=>`<option value="${k.date}">${t("week")} ${k.n} · ${esc(range(k,false))}</option>`).join("")}</select></label><div class="sub sm" id="whint" aria-live="polite"></div>
  <span class="lp lped" data-lp="${r.id||0}" data-ed="1"></span>
  <div class="seg" id="status" style="margin-top:16px">${["listened","planned"].map(s=>`<button type="button" data-s="${s}" aria-pressed="${status===s}">${t(s)}</button>`).join("")}</div>
  <div id="lsec">
   <div class="rate"><div><div class="lab">${t("rating")}</div><div class="rater" id="rater"></div></div>
   <div><div class="lab">${t("replay")}</div><div class="seg" id="replay">${["Yes","Maybe","No"].map(o=>`<button type="button" data-v="${o}" aria-pressed="${replay===o}">${t(o)}</button>`).join("")}</div></div></div>
   <div id="club"></div>
  </div>
  <div class="sub sm" id="phint" style="margin-top:10px">${t("plannedHint")}</div>
  <div><div class="lab">${t("firstListen")}?</div><div class="seg" id="first">
  ${[[true,"firstListen"],[false,"heardBefore"]].map(([v,k])=>`<button type="button" data-v="${v}" aria-pressed="${first===v}">${t(k)}</button>`).join("")}
  </div></div>
  <label>${t("pickedBy")}<input name="picked_by" value="${esc(src.picked_by)}" autocomplete="off"></label></div></section>
  <div class="efoot"><div class="msg" role="status"></div>
  ${r.id&&w?`<button type="button" class="ghost" id="another">＋ ${t("addAnother")}</button>`:""}
  <div class="foot">${showBack?`<button type="button" id="back">‹ ${t("back")}</button>`:""}${r.id?`<button type="button" id="del">${t("del")}</button><button type="button" id="share" title="${t("shareHint")}">${t("shareCard")}</button>${DESKTOP?`<button type="button" id="copypic">${t("copyPic")}</button>`:""}`:""}
  <span class="sp2"></span><button type="button" class="x">${t("close")}</button><button class="primary" id="save">${t("save")}</button></div></div></form>`);
  const q=s=>d.querySelector(s),msg=m=>q(".msg:not(#smsg)").textContent=m,smsg=m=>q("#smsg").textContent=m;
  // once an album is chosen the source picker folds away behind a "change album" button
  const fold=c=>{q("#srcbox").hidden=c;q("#srctog").hidden=!album;q("#srctog").setAttribute("aria-expanded",!c)};
  q("#srctog").onclick=()=>fold(!q("#srcbox").hidden);

  const card=()=>q("#card").innerHTML=edCard(album,status==="planned");
  const club=()=>{const c=q("#club");c.innerHTML=clubHTML(album);arm(c)};
  const showSel=()=>{const o=q("#wk");o.value=sel;q("#whint").textContent=sel===home?"":sel?t("moveWeek").replace("{n}",wk(sel).n):t("moveQueue");q("#phint").hidden=status!=="planned"||!sel};
  const setStatus=s=>{status=s;q("#lsec").hidden=s==="planned";q("#wk").options[0].disabled=s==="listened";if(s==="listened"&&!sel) sel=back0;showSel();club();
    q("#status").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.s===s));q("#card .ecard")?.classList.toggle("planned",s==="planned");lpPaint()};
  q("#status").querySelectorAll("button").forEach(b=>b.onclick=()=>setStatus(b.dataset.s));
  q("#wk").onchange=e=>{sel=e.target.value;msg("");showSel()};
  function tracks(focus){
    q("#trk").innerHTML=trackList(album,fav,least,true,trim,full&&full.tracks.length>album.tracks.length?full.tracks.length:0);
    if(!q("#trim")) return;
    q("#trim").onclick=()=>{trim=!trim;tracks("#trim")};
    if(q("#untrim")) q("#untrim").onclick=()=>{album=full;tracks("#trim")};
    // drop tracks (or a whole disc), e.g. half of a double album; fav/least keep only tracks still on it
    const cut=keep=>{const ix=album.tracks.map((_,i)=>i).filter(keep);
      const d=album.discs?.length===album.tracks.length?ix.map(i=>album.discs[i]):null;
      album={...album,tracks:ix.map(i=>album.tracks[i]),trimmed:true};delete album.discs;Object.assign(album,discsOf(d||[]));
      fav=fav.filter(n=>album.tracks.includes(n));least=least.filter(n=>album.tracks.includes(n));tracks("#trim")};
    q("#trk").querySelectorAll(".tx").forEach(b=>b.onclick=()=>cut(i=>i!==+b.dataset.i));
    q("#trk").querySelectorAll("[data-disc]").forEach(b=>b.onclick=()=>cut(i=>album.discs[i]!==+b.dataset.disc));
    q("#trk").querySelectorAll(".tg").forEach(b=>b.onclick=()=>{
      const n=album.tracks[b.dataset.i],[list,other]=b.dataset.k==="fav"?[fav,least]:[least,fav];
      if(list.includes(n)) list.splice(list.indexOf(n),1);
      else{list.push(n);if(other.includes(n)) other.splice(other.indexOf(n),1)}
      msg("");tracks(`.tg[data-i="${b.dataset.i}"][data-k="${b.dataset.k}"]`)});
    if(focus) q("#trk "+focus)?.focus();
  }
  // stars: click a star's left half for a half-star, click the current value again to clear
  const rater=q("#rater");
  rater.innerHTML=starsHTML(score);
  const st=rater.querySelector(".stars");
  st.tabIndex=0;st.setAttribute("role","slider");st.setAttribute("aria-label",t("rateLabel"));
  st.setAttribute("aria-valuemin","0");st.setAttribute("aria-valuemax","5");
  const paint=v=>st.style.setProperty("--v",v*10+"%");
  const setScore=v=>{score=Math.max(0,Math.min(10,v));paint(score);st.setAttribute("aria-valuenow",score/2);st.setAttribute("aria-valuetext",half(score))};
  const at=e=>{const b=st.getBoundingClientRect();return Math.max(1,Math.min(10,Math.ceil((e.clientX-b.left)/b.width*10)))};
  st.onpointermove=e=>{if(e.pointerType==="mouse") paint(at(e))};
  st.onpointerleave=()=>paint(score);
  st.onclick=e=>{const v=at(e);setScore(v===score?0:v)};
  st.onkeydown=e=>{const k={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1}[e.key];if(k){e.preventDefault();setScore(score+k)}
    else if(e.key==="Home"||e.key==="Delete"||e.key==="Backspace"){e.preventDefault();setScore(0)}else if(e.key==="End"){e.preventDefault();setScore(10)}};
  setScore(score);
  q("#replay").querySelectorAll("button").forEach(b=>b.onclick=()=>{replay=replay===b.dataset.v?"":b.dataset.v;
    q("#replay").querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",x.dataset.v===replay))});
  q("#first").querySelectorAll("button").forEach(b=>b.onclick=()=>{
    const value=b.dataset.v==="true";
    first=first===value?null:value;
    q("#first").querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",x.dataset.v===String(first)));
  });

  const draftNow=()=>({week:sel,thoughts:q("[name=thoughts]").value,picked_by:q("[name=picked_by]").value,score,replay,status,first_listen:first,fav_tracks:fav,least_tracks:least});
  async function fetchIt(){
    const link=q("#link").value.trim(),id=albumId(link);
    if(!id) return smsg(t("badLink"));
    if(!C.SPOTIFY_CLIENT_ID) return smsg(t("noClient"));
    smsg(t("loading"));
    try{const a=await getAlbum(id,{week:w?w.date:null,link,id:r.id??null,draft:draftNow()});
      if(a) setAlbum(a)}
    catch(e){smsg(e.message)}
  }
  function setAlbum(a){album=full=a;trim=false;fav=fav.filter(n=>a.tracks.includes(n));least=least.filter(n=>a.tracks.includes(n));card();tracks();club();smsg("");fold(true)}
  const showPane=p=>{pane=p;q("#srcseg").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.p===p));
    ["spotify","search","manual"].forEach(k=>q("#p-"+k).hidden=k!==p)};
  q("#srcseg").querySelectorAll("button").forEach(b=>b.onclick=()=>{store.set("albumSource",b.dataset.p);showPane(b.dataset.p);smsg("")});
  // MusicBrainz search
  const TYPES={Album:"tAlbum",EP:"tEP",Single:"tSingle"},sres=q("#sres");let groups=[],busy=false;
  const credit=g=>(g["artist-credit"]||[]).map(c=>(c.name||c.artist?.name||"")+(c.joinphrase||"")).join("");
  async function search(){
    const text=q("#sq").value.trim();if(!text||busy) return;
    busy=true;sres.innerHTML="";smsg(t("loading"));
    try{const j=await mb("release-group?query="+encodeURIComponent(text)+"&fmt=json&limit=8");groups=(j["release-groups"]||[]).slice(0,8);
      smsg(groups.length?"":t("noResults"));
      sres.innerHTML=groups.map((g,i)=>`<button type="button" class="arow" data-i="${i}"><img src="https://coverartarchive.org/release-group/${esc(g.id)}/front-250" alt="" loading="lazy">
        <span><b>${esc(g.title)}</b><br><span class="sub">${esc(credit(g))}${g["first-release-date"]?" · "+esc(g["first-release-date"].slice(0,4)):""}${TYPES[g["primary-type"]]?" · "+t(TYPES[g["primary-type"]]):""}</span></span></button>`).join("");
      sres.querySelectorAll("img").forEach(im=>im.onerror=()=>{im.onerror=null;im.src=PH});
      sres.querySelectorAll(".arow").forEach(b=>b.onclick=()=>pick(groups[+b.dataset.i]));
    }catch(e){smsg(e.message)}
    busy=false;
  }
  const imgOk=u=>new Promise(ok=>{const im=new Image(),to=setTimeout(()=>ok(false),6000);im.onload=()=>{clearTimeout(to);ok(true)};im.onerror=()=>{clearTimeout(to);ok(false)};im.src=u});
  async function pick(g){
    if(!g||busy) return;busy=true;smsg(t("loading"));
    try{const j=await mb("release?release-group="+encodeURIComponent(g.id)+"&inc=recordings&fmt=json&limit=25");
      const n=x=>(x.media||[]).reduce((m,d)=>m+(d.tracks||[]).length,0);
      const rel=[...(j.releases||[])].sort((x,y)=>(y.status==="Official")-(x.status==="Official")||(x.date||"9999").localeCompare(y.date||"9999")||n(y)-n(x))[0];
      const md=(rel?.media||[]).map((d,k)=>(d.tracks||[]).filter(x=>x.title).map(x=>[x.title.slice(0,200),k+1])).flat();
      const tr=md.map(x=>x[0]);
      const cover="https://coverartarchive.org/release-group/"+g.id+"/front-500";
      setAlbum({source:"musicbrainz",id:g.id,name:g.title,artist:credit(g),year:(g["first-release-date"]||"").slice(0,4),
        cover:await imgOk(cover)?cover:"",url:"https://musicbrainz.org/release-group/"+g.id,tracks:tr,...discsOf(md.map(x=>x[1]))});
    }catch(e){smsg(e.message)}
    busy=false;
  }
  q("#sgo").onclick=search;
  q("#sq").onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();search()}};
  // manual entry
  q("#m-use").onclick=()=>{
    const v=id=>q("#"+id).value.trim(),name=v("m-name").slice(0,200),artist=v("m-artist").slice(0,200),cover=v("m-cover"),url=v("m-url");
    if(!name||!artist) return smsg(t("mNeed"));
    if(cover&&!safeUrl(cover)) return smsg(t("mBadCover"));
    if(url&&!safeUrl(url)) return smsg(t("mBadUrl"));
    setAlbum({source:"manual",id:"",name,artist,year:v("m-year").slice(0,10),cover,url,
      tracks:q("#m-tracks").value.split("\n").map(x=>x.trim().slice(0,200)).filter(Boolean).slice(0,100)});
  };
  q("#fetch").onclick=fetchIt;
  q("#link").onpaste=()=>setTimeout(fetchIt);
  q("#link").onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();fetchIt()}};
  q("#back")?.addEventListener("click",()=>back(w));
  d.querySelectorAll("#fq .arow").forEach(b=>b.onclick=async()=>{const e=await setWeek(+b.dataset.id,w.date);if(e) return msg(e);d.close();load()});
  q("#another")?.addEventListener("click",()=>editor(w));
  q("#share")?.addEventListener("click",async e=>{const b=e.currentTarget;b.disabled=true;
    try{const how=await shareCard(w,{...r,status});if(how==="downloaded") msg(t("cardSaved"));if(how==="saved") msg(t("picSaved"))}catch{msg(t("cardErr"))}finally{b.disabled=false}});
  q("#copypic")?.addEventListener("click",async()=>{ // the blob is a promise so the copy keeps the click's user activation
    try{await navigator.clipboard.write([new ClipboardItem({"image/png":shareBlob(w,{...r,status}).then(x=>x.blob)})]);msg(t("picCopied"))}catch{msg(t("cardErr"))}});
  q("#del")?.addEventListener("click",async()=>{
    if(!confirm(t("confirmDel"))) return;
    if(LIVE){const {error}=await sb.from("reviews").delete().eq("id",r.id);if(error) return msg(error.message)}
    else store.set("demo",demoRows().filter(x=>x.id!==r.id));
    location.hash="#/"; // its page is gone: back home
    load().then(plAuto)});
  q("form").onsubmit=async e=>{e.preventDefault();
    if(!album) return msg(t("loadFirst"));
    const f=new FormData(e.target),btn=q("#save");
    if(!sel&&status==="listened") return msg(t("queueListened"));
    const row={week:sel||null,album,status,first_listen:first,score:score||null,replay:replay||null,thoughts:f.get("thoughts").trim()||null,
      picked_by:f.get("picked_by").trim()||null,fav_tracks:fav,least_tracks:least,updated_at:new Date().toISOString()};
    btn.disabled=true;btn.textContent=t("saving");
    if(LIVE){const {error}=r.id?await sb.from("reviews").update(row).eq("id",r.id):await sb.from("reviews").insert({...row,user_id:me.id});
      if(error){btn.disabled=false;btn.textContent=t("save");return msg(error.message)}}
    else{const all=demoRows().map(norm).map(({first_impression,verdict,best_track,skip_track,...x})=>x);
      if(r.id){const i=all.findIndex(x=>x.id===r.id);all[i]={...all[i],...row}}else all.push({...row,id:Date.now()});store.set("demo",all)}
    d.close();load().then(plAuto)};
  card();setStatus(status);tracks();showPane(pane);fold(!!album);
  if(prefill){q("#link").value=prefill;fetchIt()}
}

