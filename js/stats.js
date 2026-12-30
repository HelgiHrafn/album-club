/* ---------- stats page (#/stats): plain HTML/CSS charts in the look's own colours ---------- */
let statUser="";
const nameOf=uid=>members.find(m=>m.user_id===uid)?.name||"";
function groupAlbums(rows){ // the same album reviewed by several members: same source+id, or same name+artist
  const by=new Map(),out=[];
  rows.forEach(r=>{const a=r.album||{},keys=albumKeys(a);let g=keys.map(k=>by.get(k)).find(Boolean);
    if(!g){g={name:a.name,artist:a.artist,cover:a.cover,url:a.url,sc:new Map()};out.push(g)}
    keys.forEach(k=>by.set(k,g));if(r.score) g.sc.set(r.user_id||"demo",r.score)});
  return out.map(g=>{const v=[...g.sc.values()];return{...g,v,avg:v.length?v.reduce((a,b)=>a+b,0)/v.length:0,spread:v.length>1?Math.max(...v)-Math.min(...v):0}});
}
const statCard=(lab,html)=>`<div class="scard"><div class="lab">${lab}</div>${html}</div>`;
function distHTML(rows,uid){
  const c=Array(10).fill(0);rows.filter(r=>r.score&&(!uid||r.user_id===uid)).forEach(r=>c[Math.min(10,Math.max(1,r.score))-1]++);
  const mx=Math.max(1,...c);
  return`<div class="chart" role="img" aria-label="${t("ratingDist")}: ${c.map((n,i)=>(half(i+1))+" ★ "+n).join(", ")}">${c.map((n,i)=>
    `<div class="col" title="${half(i+1)} ★ · ${t("ratingsN",n)}"><span class="n">${n||""}</span><i class="bar" style="height:${n?Math.max(3,Math.round(n/mx*110)):0}px"></i><span class="x">${half(i+1)}</span></div>`).join("")}</div>`;
}
const albRow=g=>`<div class="srow">${g.cover?`<img src="${esc(coverSrc(g))}" alt="">`:`<img src="${esc(PH)}" alt="">`}<div class="pt"><b>${esc(g.name)}</b><div class="sub sm">${esc(g.artist)}</div></div><div class="sr">${starsHTML(g.avg,"sm")}<span class="sub sm">${(g.avg/2).toFixed(1)} · ${t("ratingsN",g.v.length)}</span></div></div>`;
function agreeCard(groups){ // albums rated by me and at least one other member: where the club agrees and splits
  const el=groups.filter(g=>g.v.length>1&&g.sc.has(me.id)),byS=(x,y)=>x.spread-y.spread||y.v.length-x.v.length||String(x.name).localeCompare(String(y.name));
  const asc=[...el].sort(byS),k=Math.min(5,Math.ceil(asc.length/2)),agreed=asc.slice(0,k),split=[...asc].reverse().filter(g=>!agreed.includes(g)&&g.spread>0).slice(0,5);
  const row=g=>{const lo=Math.min(...g.v),hi=Math.max(...g.v);return`<div class="srow"><img src="${esc(coverSrc(g))}" alt=""><div class="pt"><b>${esc(g.name)}</b><div class="sub sm">${esc(g.artist)}</div></div><div class="sr">${starsHTML(g.avg,"sm")}<span class="sub sm">${(g.avg/2).toFixed(1)} · ${lo===hi?half(lo):half(lo)+"–"+half(hi)} ★</span></div></div>`};
  const sec=(lab,l)=>l.length?`<div class="lab agh">${lab}</div><div class="agl">${l.map(row).join("")}</div>`:"";
  return statCard(t("agreement"),el.length?sec(t("agreedMost"),agreed)+sec(t("splitMost"),split):`<p class="sub sm">${t("agreeHint")}</p>`).replace('class="scard"','class="scard" id="agreement"');
}
function famHTML(fl){ // how well members knew the albums: share of each level, and its average rating (does knowing it raise the score?)
  return`<div id="fam">${FAM.map((k,v)=>{const rs=fl.filter(r=>fam(r)===v),sc=rs.filter(r=>r.score),a=sc.length?sc.reduce((x,r)=>x+r.score,0)/sc.length:0;
    return`<div class="hrow" data-f="${v}"><span class="hl">${t(k)}</span><span class="ht"><i style="width:${Math.round(rs.length/fl.length*100)}%${rs.length?"":";min-width:0"}"></i></span><span class="hn">${rs.length}</span></div>
     <div class="sub sm favg">${sc.length?`${t("avgRating")}: ${(a/2).toFixed(1)} ★`:t("avgRating")+": –"}</div>`}).join("")}</div>`;
}
function statsPage(){
  const rows=reviews.filter(r=>!planned(r)&&r.week),sc=rows.filter(r=>r.score),fl=rows.filter(r=>fam(r)!=null);
  const mineIn=g=>!LIVE||(!!me&&g.sc.has(me.id)),avg=sc.length?sc.reduce((a,r)=>a+r.score,0)/sc.length:0,groups=groupAlbums(rows),rated=groups.filter(g=>g.v.length);
  let h=`<a class="back" href="#/">‹ ${t("home")}</a><h2 class="c">${t("stats")}</h2><div class="psec"><h3 class="c">${t("clubStats")}</h3>`;
  if(!rows.length) h+=`<p class="sub" id="nostats">${t("noStats")}</p></div>`;
  else{
    h+=`<div class="stats" id="totals"><div class="stat"><div class="lab">${t("albumsListened")}</div><b>${rows.length}</b></div>
      <div class="stat"><div class="lab">${t("members")}</div><b>${members.length}</b></div>
      <div class="stat"><div class="lab">${t("avgRating")}</div><b>${sc.length?`${starsHTML(avg,"sm")} ${(avg/2).toFixed(1)}`:"–"}</b></div>
      <div class="stat"><div class="lab">${t("firstShare")}</div><b>${fl.length?`${Math.round(100*fl.filter(r=>fam(r)===0).length/fl.length)}% <span class="sub sm">(${t("ofN",fl.filter(r=>fam(r)===0).length,fl.length)})</span>`:"–"}</b></div></div>`;
    const sel=members.length>1?`<select class="sel" id="distSel" aria-label="${t("members")}"><option value="">${t("allMembers")}</option>${[...members].sort((a,b)=>a.name.localeCompare(b.name)).map(m=>`<option value="${esc(m.user_id)}"${m.user_id===statUser?" selected":""}>${esc(m.name)}</option>`).join("")}</select>`:"";
    const arts=new Map();rows.forEach(r=>{const a=(r.album?.artist||"").trim();if(!a) return;const k=a.toLowerCase(),e=arts.get(k)||{a,n:0};e.n++;arts.set(k,e)});
    const topA=[...arts.values()].sort((x,y)=>y.n-x.n||x.a.localeCompare(y.a)).slice(0,5),mxA=topA[0]?.n||1;
    const ranked=[...rated].filter(mineIn).sort((x,y)=>y.avg-x.avg||y.v.length-x.v.length||String(x.name).localeCompare(String(y.name)));
    const top=ranked.slice(0,5),bottom=ranked.slice(Math.max(5,ranked.length-5)).reverse();
    const dis=groups.filter(g=>g.v.length>1&&g.spread>0&&mineIn(g)).sort((x,y)=>y.spread-x.spread||String(x.name).localeCompare(String(y.name))).slice(0,5);
    const per=[...members].map(m=>({m,s:stats(m),best:rowsOf(m).filter(r=>!planned(r)&&r.week&&r.score).sort((a,b)=>b.score-a.score||b.week.localeCompare(a.week))[0]})).sort((a,b)=>b.s.n-a.s.n||a.m.name.localeCompare(b.m.name));
    h+=`<div class="sgrid">${statCard(t("ratingDist"),`${sel?`<div class="fsel">${sel}</div>`:""}<div id="dist">${distHTML(rows,statUser)}</div>`)}
      ${statCard(t("topArtists"),topA.map(e=>`<div class="hrow"><span class="hl">${esc(e.a)}</span><span class="ht"><i style="width:${Math.round(e.n/mxA*100)}%"></i></span><span class="hn" title="${t("reviewsN",e.n)}">${e.n}</span></div>`).join(""))}
      ${statCard(t("perMember"),per.map(({m,s,best})=>`<div class="mrow"><a href="#/u/${encodeURIComponent(m.handle)}">${esc(m.name)}</a><span class="sub sm">${t("albumsN",s.n)} · ${s.nsc?(s.avg/2).toFixed(1)+" ★":"–"}</span>${best?`<div class="sub sm mb">${t("highest")}: ${canSee(best)?`${esc(best.album.name)} (${half(best.score)} ★)`:lockTag(best)}</div>`:""}</div>`).join(""))}
      ${fl.length?statCard(t("famTitle"),famHTML(fl)):""}
      ${top.length?statCard(t("topAlbums"),top.map(albRow).join("")):""}
      ${bottom.length?statCard(t("bottomAlbums"),bottom.map(albRow).join("")):""}
      ${LIVE&&isMember()?agreeCard(groups):""}
      ${dis.length?statCard(t("disagree"),dis.map(g=>`<div class="drow"><div class="pt"><b>${esc(g.name)}</b><div class="sub sm">${esc(g.artist)}</div></div><div class="dv sm">${[...g.sc].map(([u,s])=>`<span>${esc(nameOf(u)||"?")} ${half(s)} ★</span>`).join("")}<span class="sub">${t("spread",(g.spread/2).toFixed(1))}</span></div></div>`).join("")).replace('class="scard"','class="scard" id="disagree"'):""}</div></div>`;
  }
  if(isMember()) h+=`<div class="psec" id="spsec"><h3 class="c">${t("youSpotify")}</h3><div id="spbox"></div></div>`;
  page(t("stats"),`<section class="glass page stats-page">${h}</section>`);
  const ds=$("#distSel");if(ds) ds.onchange=()=>{statUser=ds.value;$("#dist").innerHTML=distHTML(rows,statUser)};
  if(isMember()) spStatsLoad();
}
let spTok=0;
async function spStatsLoad(){
  const box=$("#spbox");if(!box) return;const my=++spTok,rg=localStorage.getItem("spRange")||"medium_term";
  const quiet=()=>{box.innerHTML=`<p class="sub" id="spquiet">${t("spForbidden")}</p>`};
  if(spForbidden) return quiet();
  if(!hasScope("user-top-read")){box.innerHTML=`<p class="sub">${t("connectHint")}</p><button type="button" class="primary" id="spc">${t("connectSpotify")}</button>`;$("#spc").onclick=()=>spotifyLogin(null);return}
  box.innerHTML=`<div class="seg" role="group" aria-label="${t("timeRange")}">${[["short_term","rShort"],["medium_term","rMed"],["long_term","rLong"]].map(([k,l])=>`<button type="button" data-r="${k}" aria-pressed="${k===rg}">${t(l)}</button>`).join("")}</div><div id="splists" class="sub">${t("spLoading")}</div>`;
  box.querySelectorAll("[data-r]").forEach(b=>b.onclick=()=>{localStorage.setItem("spRange",b.dataset.r);spStatsLoad()});
  const [a,tr,rc]=await Promise.all([spGet(`/me/top/artists?time_range=${rg}&limit=10`),spGet(`/me/top/tracks?time_range=${rg}&limit=10`),hasScope("user-read-recently-played")?spGet("/me/player/recently-played?limit=10"):{status:0}]);
  if(my!==spTok||!$("#splists")) return;
  if(spForbidden) return quiet();
  const ok=r=>r.status===200&&r.json,li=(img,name,sub,url,extra="")=>{const u=safeUrl(url),n=`<b>${esc(name)}</b>`;
    return`<div class="srow">${img?`<img src="${esc(img)}" alt="">`:`<span class="mono sm2" aria-hidden="true">${esc([...name][0]||"?")}</span>`}<div class="pt">${u?`<a href="${esc(u)}" target="_blank" rel="noopener">${n}</a>`:n}${sub?`<div class="sub sm">${esc(sub)}</div>`:""}</div>${extra}</div>`};
  const col=(lab,r,fn)=>`<div class="scard"><div class="lab">${lab}</div>${!ok(r)?`<div class="sub sm">${t(r.status===200||r.status===204?"noneS":"spError")}</div>`:(fn(r.json)||`<div class="sub sm">${t("noneS")}</div>`)}</div>`;
  $("#splists").className="sgrid";
  $("#splists").innerHTML=col(t("topArtistsS"),a,j=>(j.items||[]).map(x=>li(imgOf(x.images,2),x.name,"",x.external_urls?.spotify)).join(""))
    +col(t("topTracksS"),tr,j=>(j.items||[]).map(x=>li(imgOf(x.album?.images,2),x.name,(x.artists||[]).map(y=>y.name).join(", "),x.external_urls?.spotify)).join(""))
    +(hasScope("user-read-recently-played")?col(t("recent"),rc,j=>(j.items||[]).filter(x=>x.track).map(x=>li(imgOf(x.track.album?.images,2),x.track.name,(x.track.artists||[]).map(y=>y.name).join(", "),x.track.external_urls?.spotify,x.played_at?`<span class="sub sm sr">${agoTxt(Date.now()-new Date(x.played_at).getTime())}</span>`:"")).join("")):"");
}

