// Shared club navigation, overview and local setup. Uses dashboard.html's route and dialogs.
const symbols = {
  overview:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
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
    <nav>${Object.entries({overview:"Overview",matches:"Matches",members:"Members",camera:"Camera"}).map(([k,label])=>
       `<a href="#${k==="camera"?k:"t/"+T.id+"/"+k}" ${active===k?'aria-current="page"':""}>${icon(k)}${label}</a>`).join("")}<i class="navPill" aria-hidden="true"></i></nav>
    <div class="account">
      <button class="setupLink" onclick="${HK.demo&&!setup?'changeWorkspace()':'setupClub()'}">${HK.demo?(setup?"Set up club":"My club"):"Settings"}</button>
      <a class="plain alerts" href="#t/${T.id}/members" title="${T.requests.length} membership requests" aria-label="${T.requests.length} membership requests">${icon("bell",20)}${T.requests.length?'<i></i>':""}</a>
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
    <details class="menu pickTeam"><summary>${icon("shirt")}<span class="cut">${E(T.name)}</span>${icon("down",14)}</summary>
      <div class="pop"><small>Switch team</small>${HK.S.teams.map(t=>`<a href="#t/${t.id}/${section}">${icon("shirt")}${E(t.name)} ${t.id===T.id?icon("check"):""}</a>`).join("")}
      <button onclick="openModal('teamDlg')">${icon("plus")}New team</button></div></details>
    <div class="tools">${section==="members" ? `<button class="btn" onclick="copyInv()">${icon("invite")}Copy invite</button>` :
      `<a class="btn" href="#t/${T.id}/members">${icon("invite")}Invite<span>members</span></a>
       <button class="btn ${goButton()?"":"main"}" onclick="newMatch()">${icon("plus",19)}Add match</button>${goButton()}`}</div></div>`;
}
function cover(T,m,up) {
  let body;
  if (m) {
    const [left,right]=teams(m,T), [a,b]=scoreLR(m);
    body = `<div class="kicker"><i></i>Latest match</div>
      <div class="vsBoard"><div>${HK.crest(left.n,left.k,61)}<b>${E(left.n)}</b></div>
        <strong>${a}<span>–</span>${b}</strong><div>${HK.crest(right.n,right.k,61)}<b>${E(right.n)}</b></div></div>
      <div class="fixtureMeta">${[HK.fmtDate(m.at),m.comp,m.home?"Home":"Away"].filter(Boolean).map(E).join(" <i></i> ")}</div>
      <div class="coverTools">${m.state==="processing"?'<span class="pill or">Processing video</span>':
        `<button class="btn watch" data-a="watch">${icon("play",15)}Watch match</button>
        <button class="btn" data-a="full">${icon("stats")}Analysis</button>`}</div>`;
  } else {
    body=`<div class="kicker"><i></i>${up?"Next match":"Getting started"}</div><h2>${up?E(T.name)+" vs "+E(up.opp):"Plan your first match"}</h2>
      <p>${up?HK.fmtDate(up.at)+" · "+HK.fmtTime(up.at):"Set the kick-off time and choose both kits."}</p>
      ${up?`<a class="btn watch" href="${recordingURL(up)}">${icon("camera")}Match setup</a>`:`<button class="btn watch" onclick="newMatch()">${icon("plus")}Add match</button>`}`;
  }
  return `<section class="cover" ${m?'data-m="'+m.id+'"':""}>${body}</section>`;
}
function upcoming(up,T,all) {
  return `<section class="schedule panel"><div class="panelHead"><h2>Upcoming</h2>
    <button class="plain" aria-label="Schedule a match" title="Schedule a match" onclick="newMatch()">${icon("calendar",19)}</button></div>
    <div class="fixtures">${up.slice(0,all?up.length:2).map(m=>{
      const d=new Date(m.at);
      return `<a class="fixture" href="${recordingURL(m)}" title="Set up ${E(m.opp)}">
        <time><span>${d.toLocaleDateString("en-GB",{month:"short"})}</span>${d.getDate()}</time>
        ${HK.crest(m.opp,m.oppKit,33)}
        <div><b class="cut">${E(m.opp)}</b><small>${HK.fmtTime(m.at)} · ${m.home?"Home":"Away"}${m.comp?" · "+E(m.comp):""}</small></div>${icon("right",16)}</a>`;
    }).join("")||'<p class="mute">No matches scheduled.</p>'}</div>
    ${all?"":`<a class="scheduleLink" href="#t/${T.id}/matches">View schedule ${icon("arrow")}</a>`}</section>`;
}
function season(played,T) {
  const wins=played.filter(m=>HK.result(m)==="W").length;
  const draws=played.filter(m=>HK.result(m)==="D").length;
  const rate=Math.round(100*wins/played.length);
  const recent=played.slice(0,5).reverse(), goals=i=>played.reduce((s,m)=>s+m.score[i],0);
  const minutes=played.reduce((s,m)=>s+(parseInt(m.len)||0),0);
  const mx=Math.max(1,...recent.flatMap(m=>m.score));
  const graph=recent.map(m=>`<div title="${E(m.opp)} · ${m.score.join("–")}">${m.score.map(n=>`<i style="height:${n/mx*100}%"></i>`).join("")}</div>`).join("");
  return `<section class="summary panel" aria-label="Season totals">
    <div><div>Matches played<strong>${played.length}</strong><small>${Math.floor(minutes/60)}h ${minutes%60}m recorded</small></div>
      <svg class="pitchIcon" width="72" height="48" viewBox="0 0 72 48" fill="none" stroke="currentColor" aria-hidden="true"><rect x="1" y="1" width="70" height="46" rx="4"/><path d="M36 1v46M1 12h12v24H1M71 12H59v24h12M1 19h5v10H1M71 19h-5v10h5"/><circle cx="36" cy="24" r="8"/><circle cx="36" cy="24" r="1"/></svg></div>
    <div><div>Win rate<strong>${rate}%</strong><small>${wins}W · ${draws}D · ${played.length-wins-draws}L</small></div>
      <svg class="rate" width="56" height="56" viewBox="0 0 56 56" fill="none" stroke-width="5" aria-hidden="true"><circle cx="28" cy="28" r="24" stroke="#333539"/><circle cx="28" cy="28" r="24" pathLength="100" stroke-dasharray="${rate} 100" stroke="var(--a)" stroke-linecap="round" transform="rotate(-90 28 28)"/></svg></div>
    <div><div>Goals scored<strong>${goals(0)}</strong><small>${goals(1)} conceded</small></div><div class="goalBars" title="Recent goals scored and conceded">${graph}</div></div>
    <div><div>Recent form<div class="results">${recent.map(m=>{
       const tag=m.state==="processing"?"span":"a";
       const link=tag==="a"?`href="#game/${T.id}/${m.id}"`:"";
       return `<${tag} ${link} class="res ${HK.result(m)}" title="${E(m.opp)} · ${m.score.join("–")}">${HK.result(m)}</${tag}>`;
     }).join("")}</div>
    <small>Last ${recent.length} · newest on right</small></div></div>
  </section>`;
}
function archive(played,T,all) {
  const rows=played.slice(0,all?played.length:3);
  const filter = `<div class="filters"><label>${icon("search")}<input type="search" placeholder="Opponent" aria-label="Search opponents" id="search"></label>
    <div class="seg" id="rf">${["All","Won","Drawn","Lost"].map((x,i)=>`<button data-f="${i?x[0]:""}" aria-pressed="${!i}">${x}</button>`).join("")}</div></div>`;
  return `<section class="archive panel"><div class="panelHead"><h2>${all?"Match library":"Recent matches"}</h2>
    ${all?filter:`<a href="#t/${T.id}/matches">View all ${icon("arrow",16)}</a>`}</div>
    <div id="library">${rows.map(m=>`<article data-m="${m.id}" data-r="${HK.result(m)}" data-opponent="${E(m.opp)}">
      <button class="matchName" data-a="watch"><span class="shot"><img alt="" loading="lazy" src="${HK.thumb(m)}">${icon("play",14)}</span>
      <span><b class="cut">${E(m.opp)}</b><small>${m.home?"Home":"Away"}${m.comp?" · "+E(m.comp):""}</small></span></button>
      <time>${HK.fmtDate(m.at)}</time>
      <button class="scoreBtn" data-a="score" aria-label="Edit score against ${E(m.opp)}"><span class="res ${HK.result(m)}">${HK.result(m)}</span>${m.score.join(" – ")} ${icon("edit",14)}</button>
      <span class="duration">${m.state==="processing"?"Processing":E(m.len)}</span>
      ${m.state==="processing"?"":`<button class="reviewBtn" data-a="full">${icon("stats",16)}Analysis</button>`}
      <button class="plain" data-a="watch" aria-label="Open ${E(m.opp)}">${icon("right")}</button>
    </article>`).join("")}</div><p class="mute" id="noResults" hidden>No matches found. Try another opponent or result.</p></section>`;
}
function overview(T,all=false) {
  const played=T.matches.filter(m=>m.score).sort((a,b)=>b.at.localeCompare(a.at));
  const up=T.matches.filter(m=>m.state==="next").sort((a,b)=>a.at.localeCompare(b.at));
  const schedule=upcoming(up,T,all);
  return teamHeader(T,all?"Matches":"Overview") + (all?"":liveHero()) + realMatch() + (all?schedule:
    `<div class="feature">${cover(T,played[0],up[0])}${schedule}</div>`) +
    (played.length?(!all?season(played,T):"")+archive(played,T,all):"") +
    `<footer>${HK.demo?"Demo club · Sample scores and fixtures. All replays use the same 29-second test clip.":"Saved in this browser · Recording and invitations are simulated."}
    <a href="index.html#home">${icon("phone",14)}Phone demo</a></footer>`;
}
// The one real match recorded with the prototype camera: opens the full match page (video with boxes, stats).
function realMatch() {
  return `<section class="archive panel real"><div class="panelHead"><h2>Full match analysed</h2><span class="pill ok">Real recording</span></div>
    <a class="realRow" href="../watch/"><span class="shot"><img alt="" loading="lazy" src="thumbs/ibercup.jpg">${icon("play",14)}</span>
      <span class="grow"><b>White v Red</b><small>Ibercup · 11 Dec 2026 · full match</small></span>${icon("right")}</a></section>`;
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
