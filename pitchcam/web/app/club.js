// Shared club navigation, overview and local setup. Uses dashboard.html's route and dialogs.
const symbols = {
  overview:'M3 11 12 3l9 8v8q0 2-2 2h-4v-7H9v7H5q-2 0-2-2Z',
  matches:'M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2Z M10 9l5 3-5 3Z',
  camera:'M5 6h14q3 0 3 3v7q0 3-3 3H5q-3 0-3-3V9q0-3 3-3Z M10 12.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M19 12.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
  members:'M15 20v-1a6 5 0 0 0-12 0v1M12.5 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 4.5a3.5 3.5 0 0 1 0 6.5 M18 14a5 5 0 0 1 3.5 5.5',
  invite:'M15 20v-1a6 5 0 0 0-12 0v1M12.5 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 10h6m-3-3v6',
  shirt:'M8 3Q12 8 16 3L22 6 20 12 17 11V21H7V11L4 12 2 6Z',
  down:'M6 9l6 6 6-6', right:'M9 6l6 6-6 6', plus:'M12 5v14M5 12h14',
  arrow:'M4 12h16m-6-6 6 6-6 6',check:'M4 12l5 5L20 6',
  stats:'M5 19v-6m7 6V5m7 14V9', play:'M7 4L20 12 7 20Z',
  calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2Z M3 10h18M8 3v4m8-4v4',
  edit:'M4 16 16 4q1-1 2 0l2 2q1 1 0 2L8 20l-5 1ZM14 6l4 4',
  wifi:'M2 9q10-9 20 0M5.5 13q6.5-6 13 0M9 16.8q3-2.8 6 0M12 20.5v.01',
  phone:'M8 2h8q2 0 2 2v16q0 2-2 2H8q-2 0-2-2V4q0-2 2-2ZM11 18h2',
  bell:'M4 17h16l-2-4V9a6 6 0 0 0-12 0v4zM10 20q2 2 4 0',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6'
};
const icon = (k,size=17) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="${k==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${symbols[k]}"/></svg>`;
const coach = () => HK.team(R.team).members.find(p=>p.me)?.n || "Coach";
const recordingURL = m => `index.html?team=${HK.team(R.team).id}&fixture=${m.id}#setup`;
function lastRecorded() {
  const latest = HK.S.teams.flatMap(t=>t.matches).filter(m=>m.score).map(m=>m.at).sort().pop();
  return latest ? HK.fmtDate(latest) : "—";
}
function changeWorkspace() {
  if (HK.switchClub(!HK.demo)) location.assign("dashboard.html");
}
function navigation(T) {
  document.body.classList.toggle("fan",!!R.fan);
  if (R.fan) { $("topbar").innerHTML=`<div class="fanBar"><a href="#club/${T.id}">${HK.crest(club().name,club().kit,28)}<span class="cut">${E(club().name)}</span></a><a class="txt" href="#t/${T.id}/overview">Coach view</a></div>`; pillAt=null; return; }
  const setup = HK.demo && !HK.hasClub();
  const active = R.page==="game" ? "matches" : R.page==="live" ? "overview" : R.page;
  $("topbar").innerHTML = `<div class="brand">
    <a href="#t/${T.id}/overview" aria-label="Hauk overview"><img src="hauk-wordmark.svg" alt="Hauk"></a>
    <details class="menu"><summary>${HK.crest(club().name,club().kit,27)}<span class="cut">${E(club().name)}</span>${icon("down",14)}</summary>
      <div class="pop"><small>${HK.demo?"Demo club":"On this device"}</small>
      ${!HK.demo || setup ? `<button onclick="setupClub()">${icon("edit")}${setup?"Set up club":"Club & team settings"}</button>`:""}
      ${!setup ? `<button onclick="changeWorkspace()">${icon("overview")}${HK.demo?"Open my club":"View demo club"}</button>`:""}
      <a href="index.html#home">${icon("phone")}Phone demo</a>
      ${HK.demo?'<button id="restart">Reset demo</button>':""}</div></details></div>
    <nav>${Object.entries({overview:"Home",matches:"Matches",members:"Members",camera:"Camera"}).map(([k,label])=>
       `<a href="#${k==="camera"?k:"t/"+T.id+"/"+k}" ${active===k?'aria-current="page"':""}>${icon(k)}${label}${k==="members"&&T.requests.length?`<span class="badge" aria-label="${T.requests.length} waiting">${T.requests.length}</span>`:""}</a>`).join("")}<i class="navPill" aria-hidden="true"></i></nav>
    <div class="account">
      <button class="setupLink" onclick="${HK.demo&&!setup?'changeWorkspace()':'setupClub()'}">${HK.demo?(setup?"Set up club":"My club"):"Settings"}</button>
      <details class="menu"><summary class="avatar" aria-label="Profile">${E(HK.ini(coach()))}</summary>
        <div class="pop"><strong>${E(coach())}</strong><small>${HK.demo?"Demo coach":"Local profile"}</small>
        <a href="#t/${T.id}/members">${icon("members")}Team members</a><a href="index.html#home">${icon("phone")}Phone demo</a></div>
      </details></div>`;
  navPill();
  if ($("restart")) $("restart").onclick=()=>{
    if (confirm("Reset all demo teams and matches? Your own club stays saved.")) { HK.reset(); location.assign("dashboard.html"); }
  };
}
// Top bar pill: the highlight slides from the last tab to the new one (the bar is rebuilt on every page change,
// so the last spot is remembered between renders).
let pillAt = null;
function navPill() {
  const nav = document.querySelector("#topbar nav"), pill = nav && nav.querySelector(".navPill"), on = nav && nav.querySelector("[aria-current]");
  if (!pill) return;
  if (!on) { pill.style.opacity = 0; pillAt = null; return; }
  const to = {x: on.offsetLeft, y: on.offsetTop, w: on.offsetWidth, h: on.offsetHeight};
  const put = p => { pill.style.transform = `translate(${p.x}px,${p.y}px)`; pill.style.width = p.w + "px"; pill.style.height = p.h + "px"; };
  pill.style.transition = "none"; put(pillAt || to); pill.style.opacity = 1;
  pill.getBoundingClientRect();   // apply the start spot before animating
  pill.style.transition = ""; put(to); pillAt = to;
}
addEventListener("resize", () => { pillAt = null; navPill(); });
function teamHeader(T, title) {
  const section = R.page;
  return `<div class="teamHead"><h1>${title}</h1>
    <details class="menu pickTeam"><summary><span class="cut">${E(T.name)}</span>${icon("down",14)}</summary>
      <div class="pop"><small>Switch team</small>${HK.S.teams.map(t=>`<a href="#t/${t.id}/${section}">${icon("shirt")}${E(t.name)} ${t.id===T.id?icon("check"):""}</a>`).join("")}
      <button onclick="openModal('teamDlg')">${icon("plus")}New team</button></div></details>
    <div class="tools">${section==="members" ? `<button class="btn main" onclick="copyInv()">Copy invite link</button>` :
      `<button class="btn ${goButton()?"":"main"}" onclick="newMatch()">Add match</button>${goButton()}`}</div></div>`;
}
// Links on the club page: visitors stay in the visitor pages, the coach stays in the coach's.
const mLink = (T,m,at) => `#${R.fan?"watch":"game"}/${T.id}/${m.id}${at?"/"+at:""}`;
const teamLink = T => R.fan ? `#club/${T.id}` : `#t/${T.id}/overview`;
const clubURL = (T,yt) => new URL(`dashboard.html#club/${T.id}${yt?"/"+yt:""}`,location.href).href;
function until(at) {
  const h=(new Date(at)-Date.now())/36e5, day=Math.round((new Date(at).setHours(0,0,0,0)-new Date().setHours(0,0,0,0))/864e5);
  return h<0?"Now":day===0?`In ${Math.max(1,Math.round(h))} ${Math.round(h)>1?"hours":"hour"}`:day===1?"Tomorrow":`In ${day} days`;
}
function nextUp(T,m) {
  if (!m) return R.fan?"":`<aside class="nextUp"><header><span>Next match</span></header><b>Nothing planned yet</b><button class="btn main" onclick="newMatch()">Add match</button></aside>`;
  return `<aside class="nextUp"><header><span>Next match</span><b>${until(m.at)}</b></header>
    <div class="versus">${HK.crest(m.opp,m.oppKit,46)}<span><b class="cut">${E(m.opp)}</b><small>${[HK.fmtDate(m.at),HK.fmtTime(m.at),m.home?"Home":"Away"].join(" · ")}</small></span></div>
    ${R.fan?"":`<a class="btn" href="${recordingURL(m)}">Match setup</a>`}</aside>`;
}
function cover(T,m) {
  if (m.state==="processing") return `<div class="cover"><img alt="" src="${HK.thumb(m)}"><span class="coverIn"><p>The video of ${E(m.opp)} is being prepared.</p></span></div>`;
  const [left,right]=teams(m,T), [a,b]=scoreLR(m);
  return `<a class="cover" href="${mLink(T,m)}" aria-label="Watch the match against ${E(m.opp)}"><img alt="" src="shop/last.webp">
    <span class="coverIn"><p>${["Last match",HK.fmtDate(m.at),m.comp].filter(Boolean).map(E).join(" · ")}</p>
    <span class="lines">${[[left,a],[right,b]].map(([x,n])=>`<div>${HK.crest(x.n,x.k,32)}<b class="cut">${E(x.n)}</b><strong>${n}</strong></div>`).join("")}</span>
    <span class="watch play">${icon("play",15)}Watch</span></span></a>`;
}
function results(T,l) {
  return `<section class="resList panel"><div class="hd"><h2>Results</h2>${R.fan?"":`<a class="txt" href="#t/${T.id}/matches">All matches</a>`}</div>${l.map(m=>{
    const r=HK.result(m), tag=m.state==="processing"?"div":"a";
    return `<${tag} class="resRow" ${tag==="a"?`href="${mLink(T,m)}"`:""}><span class="res ${r}">${r}</span>${HK.crest(m.opp,m.oppKit,28)}<span><b class="cut">${E(m.opp)}</b><small>${HK.fmtDate(m.at)}${tag==="a"?"":" · video on its way"}</small></span><strong>${m.score.join(" – ")}</strong></${tag}>`;
  }).join("")}</section>`;
}
// Four real moments of the test clip; each opens the match at that second.
const STILLS=[[127,"Pass","19 m"],[490,"Interception","no. 6"],[625,"Tackle won","no. 1"],[736,"Pass","6 m"]];
const moments=(T,m)=>`<section class="block"><div class="hd"><h2>Moments from the last match</h2></div><div class="stills">${STILLS.map(([f,n,d],i)=>
  `<a class="still" href="${mLink(T,m,f)}"><span><img alt="" loading="lazy" src="shop/m${i+1}.webp"><time>0:${String(Math.floor(f/30)).padStart(2,"0")}</time></span><div><b>${n}</b><small>${d}</small></div></a>`).join("")}</div></section>`;
const squads=()=>`<section class="block"><div class="hd"><h2>Teams</h2></div><div class="squads">${HK.S.teams.map(t=>{
  const last=t.matches.filter(m=>m.score).sort((a,b)=>b.at.localeCompare(a.at))[0], next=t.matches.filter(m=>m.state==="next").sort((a,b)=>a.at.localeCompare(b.at))[0];
  return `<a class="squad panel" href="${teamLink(t)}"><b class="cut">${E(t.name)}</b><p><span>Last</span><i class="cut">${last?`${last.score.join(" – ")} v ${E(last.opp)}`:"No match yet"}</i><span>Next</span><i class="cut">${next?`${HK.fmtDate(next.at)}, ${E(next.opp)}`:"Not planned"}</i></p></a>`;
}).join("")}</div></section>`;
function home(T) {
  const played=T.matches.filter(m=>m.score).sort((a,b)=>b.at.localeCompare(a.at)), next=T.matches.filter(m=>m.state==="next").sort((a,b)=>a.at.localeCompare(b.at))[0], fan=R.fan;
  return liveHero(fan)+`<section class="clubHero"><img src="shop/hero.webp" alt="">
    ${fan?"":`<div class="tools"><a class="btn" href="#club/${T.id}">See as visitor</a><button class="btn" onclick="share(clubURL(HK.team(R.team)))">Share page</button>${goButton()}</div>`}
    <div class="clubId">${HK.crest(club().name,club().kit,112)}<div><h1>${E(club().name)}</h1>
      <details class="menu pickTeam"><summary><span class="cut">${E(T.name)}</span>${icon("down",15)}</summary><div class="pop"><small>Switch team</small>${HK.S.teams.map(t=>`<a href="${teamLink(t)}">${E(t.name)} ${t.id===T.id?icon("check"):""}</a>`).join("")}
      ${fan?"":`<button onclick="openModal('teamDlg')">${icon("plus")}New team</button>`}</div></details></div></div>${nextUp(T,next)}</section>`+
    (played.length?`<div class="homeRow">${cover(T,played[0])}${results(T,played.slice(0,5))}</div>${HK.demo&&played[0].state==="done"?moments(T,played[0]):""}${season(played,T)}`:"")+
    (HK.S.teams.length>1?squads():"")+(HK.demo&&!fan?realMatch():"")+
    `<footer>${HK.demo?"Demo club. Names, scores and fixtures are samples. Every replay uses the same 29-second test clip.":"Saved in this browser only. Recording and invitations are simulated."}
    <span class="footLinks">${fan?"":'<a href="buy.html">Hauk Cam PT2</a><a href="index.html#home">Phone demo</a>'}</span></footer>`;
}
function upcoming(up,T,all) {
  return `<section class="schedule panel"><div class="panelHead"><h2>Next matches</h2></div>
    <div class="fixtures">${up.slice(0,all?up.length:2).map(m=>{
      return `<a class="fixture" href="${recordingURL(m)}" title="Set up ${E(m.opp)}">${HK.crest(m.opp,m.oppKit,26)}
        <span><b class="cut">${E(m.opp)}</b><small>${m.home?"Home":"Away"}${m.comp?" · "+E(m.comp):""}</small></span>
        <time>${HK.fmtDate(m.at)}<small>${HK.fmtTime(m.at)}</small></time></a>`;
    }).join("")||`<div class="none"><p>Nothing planned yet.</p><button class="btn" onclick="newMatch()">${icon("plus")}Add match</button></div>`}</div>
    ${all?"":`<a class="scheduleLink" href="#t/${T.id}/matches">See all matches</a>`}</section>`;
}
function season(played,T) {
  const n=r=>played.filter(m=>HK.result(m)===r).length, goals=i=>played.reduce((s,m)=>s+m.score[i],0);
  const form=played.slice(0,5).reverse().map(m=>{
    const tag=m.state==="processing"?"span":"a";
    return `<${tag} ${tag==="a"?`href="${mLink(T,m)}"`:""} class="res ${HK.result(m)}" title="${E(m.opp)} · ${m.score.join("–")}">${HK.result(m)}</${tag}>`;
  }).join("");
  return `<section class="summary panel" aria-label="Season totals">${[["Played",played.length],["Won",n("W")],["Drawn",n("D")],["Lost",n("L")],["Scored",goals(0)],["Conceded",goals(1)],["Win rate",Math.round(100*n("W")/played.length)+"%"]]
    .map(([k,v])=>`<div>${k}<strong>${v}</strong></div>`).join("")}<div>Last ${Math.min(5,played.length)}<div class="form">${form}</div></div></section>`;
}
function archive(played,T,all) {
  const rows=played.slice(0,all?played.length:3);
  const filter = `<div class="filters"><label>${icon("search")}<input type="search" placeholder="Opponent" aria-label="Search opponents" id="search"></label>
    <div class="seg" id="rf">${["All","Won","Drawn","Lost"].map((x,i)=>`<button data-f="${i?x[0]:""}" aria-pressed="${!i}">${x}</button>`).join("")}</div></div>`;
  return `<section class="archive panel"><div class="panelHead"><h2>${all?"All matches":"Recent matches"}</h2>
    ${all?filter:`<a href="#t/${T.id}/matches">See all</a>`}</div>
    <div class="cols" aria-hidden="true"><span>Opponent</span><span>Date</span><span class="c2">Competition</span><span>Result</span><span class="duration">Length</span><span></span></div>
    <div id="library">${rows.map(m=>`<article data-m="${m.id}" data-r="${HK.result(m)}" data-opponent="${E(m.opp)}">
      <button class="matchName" data-a="watch"><span class="shot"><img alt="" loading="lazy" src="${HK.thumb(m)}"></span>
      <span><b class="cut">${E(m.opp)}</b><small>${m.home?"Home":"Away"}</small></span></button>
      <time>${HK.fmtDate(m.at)}</time><span class="c2">${E(m.comp||"")}</span>
      <button class="scoreBtn" data-a="score" aria-label="Edit score against ${E(m.opp)}"><span class="res ${HK.result(m)}">${{W:"Won",D:"Drew",L:"Lost"}[HK.result(m)]}</span>${m.score.join(" – ")}${icon("edit",13)}</button>
      <span class="duration">${m.state==="processing"?"Processing":E(m.len)}</span>
      ${m.state==="processing"?"":'<button class="reviewBtn" data-a="full">See stats</button>'}
    </article>`).join("")}</div><p class="mute" id="noResults" hidden>No matches found. Try another opponent or result.</p></section>`;
}
function overview(T,all=false) {
  if (!all) return home(T);
  const played=T.matches.filter(m=>m.score).sort((a,b)=>b.at.localeCompare(a.at));
  const up=T.matches.filter(m=>m.state==="next").sort((a,b)=>a.at.localeCompare(b.at));
  return teamHeader(T,"Matches")+upcoming(up,T,true)+(played.length?archive(played,T,true):"")+realMatch()+
    `<footer>${HK.demo?"Demo club. Sample scores and fixtures. All replays use the same 29-second test clip.":"Saved in this browser only. Recording and invitations are simulated."}</footer>`;
}
// The one real match recorded with the prototype camera: opens the full match page (video with boxes, stats).
function realMatch() {
  return `<section class="archive panel real">
    <a class="realRow" href="../watch/"><span class="shot"><img alt="" loading="lazy" src="thumbs/ibercup.jpg"></span>
      <span class="grow"><b>White v Red</b><small>Real full match from our camera · Ibercup, 11 Dec 2026</small></span><span class="txt">Open match</span></a></section>`;
}
function bindOverview() {
  if (!$("rf")) return;
  let filter="";
  const apply = ()=>{
    const q=$("search").value.trim().toLowerCase();
    for(const row of $("library").children)
      row.hidden=!!(filter&&filter!==row.dataset.r)||!row.dataset.opponent.toLowerCase().includes(q);
    $("noResults").hidden=!!$("library").querySelector("article:not([hidden])");
  };
  $("search").oninput=apply;
  $("rf").onclick=e=>{
    if (!e.target.matches("button")) return;
    filter=e.target.dataset.f;
    for(const b of $("rf").children) b.setAttribute("aria-pressed",b===e.target);
    apply();
  };
}

function setupClub() {
  if (HK.demo && HK.hasClub()) return changeWorkspace();
  $("storageInfo").textContent="Saved in this browser only. The demo club stays separate.";
  const T=HK.team(), create=HK.demo;
  $("setupTitle").textContent=create?"Set up your club":"Club & team settings";
  $("saveClub").textContent=create?"Create club":"Save changes";
  $("clubName").value=create?"":club().name;
  $("coachName").value=create?"":coach();
  $("squadName").value=create?"":T.name;
  $("lengthSelect").innerHTML=$("ntHalves").innerHTML;
  $("lengthSelect").value=create?45:T.halves;
  let kit=create?HK.KITS[0]:T.kit;
  const preview=()=>{
    const name=$("clubName").value.trim()||"Your club";
    $("identity").innerHTML=`${HK.crest(name,kit,57)}<div><b class="cut">${E(name)}</b>
      <span class="cut">${E($("squadName").value.trim()||"First team")} · 2 × ${$("lengthSelect").value} min</span></div>`;
  };
  const form=$("clubForm");
  form.oninput=e=>{ e.target.setCustomValidity(""); preview(); };
  kitPicker($("colour"),k=>{kit=k;preview();},kit);
  $("colour").querySelectorAll("button").forEach(b=>b.type="button");
  form.onsubmit=e=>{
    e.preventDefault();
    for(const input of form.querySelectorAll("input")) {
      if (!input.value.trim()) {input.setCustomValidity("Enter a name.");input.reportValidity();return;}
    }
    const name=$("clubName").value.trim(), n=$("coachName").value.trim();
    const team={name:$("squadName").value.trim(),kit,halves:+$("lengthSelect").value};
    const identity={name,kit:create||T===HK.S.teams[0]?kit:club().kit,short:HK.ini(name)};
    const warn=()=>{$("storageInfo").textContent="Unable to save. Check browser storage or reload this page.";};
    if(create) {
      if (!HK.createClub(identity,{...team,id:"team-"+Date.now().toString(36),members:[{n,r:"Head coach",me:1}],requests:[],matches:[]})) return warn();
      location.assign("dashboard.html");
      return;
    }
    const before=structuredClone(HK.S);
    Object.assign(T,team);
    HK.S.club=identity;
    for(const t of HK.S.teams) for(const member of t.members) if(member.me) member.n=n;
    if (!HK.save()) { Object.assign(HK.S,before); return warn(); }
    $("settings").close(); render(); toast("Changes saved");
  };
  preview(); $("settings").showModal(); $("clubName").focus();
}
function bindSetup() {
  const dismiss = except => document.querySelectorAll("details[open]").forEach(d=>{if(d!==except)d.open=false;});
  document.addEventListener("click",e=>dismiss(e.target.closest("summary")?.parentElement));
  document.addEventListener("keydown",e=>{ if(e.key==="Escape") dismiss(); });
  $("settings").onclose=()=>{if(location.hash==="#setup") history.replaceState(null,"",location.pathname);};
  addEventListener("storage",e=>{
    if (e.key==="hauk.workspace") location.reload();
    else if (e.key=== (HK.demo?"hauk.demo.v2":"hauk.club.v1") && R.page!=="game" &&
      !$("settings").open && !document.querySelector(".modal:not([hidden])")) render(true);
  });
}
