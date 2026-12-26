// Shared club navigation, overview and local setup. Uses dashboard.html's route and dialogs.
const symbols = {
  overview:'M3 11 12 3l9 8v8q0 2-2 2h-4v-7H9v7H5q-2 0-2-2Z',
  matches:'M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2Z M10 9l5 3-5 3Z',
  camera:'M5 6h14q3 0 3 3v7q0 3-3 3H5q-3 0-3-3V9q0-3 3-3Z M10 12.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M19 12.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
  members:'M15 20v-1a6 5 0 0 0-12 0v1M12.5 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 4.5a3.5 3.5 0 0 1 0 6.5 M18 14a5 5 0 0 1 3.5 5.5',
  invite:'M15 20v-1a6 5 0 0 0-12 0v1M12.5 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0 M16 10h6m-3-3v6',
  shirt:'M8 3Q12 8 16 3L22 6 20 12 17 11V21H7V11L4 12 2 6Z',
  org:'M4 21V7l8-4 8 4v14M4 21h16M9 21v-5h6v5M8.5 10h.01M12 10h.01M15.5 10h.01',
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
const recordingURL = (m,T=HK.team(R.team)) => `#live/${T.id}/${m.id}`;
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
  const active = R.page==="game" ? "matches" : R.page==="live"||R.page==="film" ? "matches" : R.page;
  $("topbar").innerHTML = `<div class="brand">
    <a href="#t/${T.id}/overview" aria-label="Hauk overview"><img src="hauk-wordmark.svg" alt="Hauk"></a>
    <details class="menu"><summary>${HK.crest(club().name,club().kit,27)}<span class="cut">${E(club().name)}</span>${icon("down",14)}</summary>
      <div class="pop"><small>${HK.demo?"Demo club":"On this device"}</small>
      ${!HK.demo || setup ? `<button onclick="setupClub()">${icon("edit")}${setup?"Set up club":"Club & team settings"}</button>`:""}
      ${!setup ? `<button onclick="changeWorkspace()">${icon("overview")}${HK.demo?"Open my club":"View demo club"}</button>`:""}
      ${HK.demo?'<button id="restart">Reset demo</button>':""}</div></details></div>
    <nav>${Object.entries({overview:"Home",matches:"Matches",members:"Team",org:"Club",camera:"Camera"}).map(([k,label])=>
       `<a href="#${k==="camera"||k==="org"?k:"t/"+T.id+"/"+k}" ${active===k?'aria-current="page"':""}>${icon(k)}${label}${k==="members"&&T.requests.length?`<span class="badge" aria-label="${T.requests.length} waiting">${T.requests.length}</span>`:""}</a>`).join("")}<i class="navPill" aria-hidden="true"></i></nav>
    <div class="account">
      <button class="setupLink" onclick="${HK.demo&&!setup?'changeWorkspace()':'setupClub()'}">${HK.demo?(setup?"Set up club":"My club"):"Settings"}</button>
      <details class="menu"><summary class="avatar" aria-label="Profile">${E(HK.ini(coach()))}</summary>
        <div class="pop"><strong>${E(coach())}</strong><small>${HK.demo?"Demo coach":"Local profile"}</small>
        <a href="#t/${T.id}/members">${icon("members")}Team</a><a href="#org">${icon("org")}Club</a></div>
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
document.fonts.ready.then(() => { pillAt = null; navPill(); });   // the letters get wider once the font is there
function teamHeader(T, title) {
  const section = R.page;
  return `<div class="teamHead"><h1>${title}</h1>
    <details class="menu pickTeam"><summary><span class="cut">${E(T.name)}</span>${icon("down",14)}</summary>
      <div class="pop"><small>Switch team</small>${HK.S.teams.map(t=>`<a href="#t/${t.id}/${section}">${icon("shirt")}${E(t.name)} ${t.id===T.id?icon("check"):""}</a>`).join("")}
      <button onclick="openModal('teamDlg')">${icon("plus")}New team</button></div></details>
    <div class="tools">${section==="members" ? `<button class="btn" onclick="addPlayers()">Add players</button>` :
      `${goButton()}`}</div></div>`;
}
// Links on the club page: visitors stay in the visitor pages, the coach stays in the coach's.
const mLink = (T,m,at) => filmOf(m)&&!R.fan ? `#film/${filmOf(m).id}` : `#${R.fan?"watch":"game"}/${T.id}/${m.id}${at?"/"+at:""}`;
const teamLink = T => R.fan ? `#club/${T.id}` : `#t/${T.id}/overview`;
const clubURL = (T,yt) => new URL(`dashboard.html#club/${T.id}${yt?"/"+yt:""}`,location.href).href;
function until(at) {
  const h=(new Date(at)-Date.now())/36e5, day=Math.round((new Date(at).setHours(0,0,0,0)-new Date().setHours(0,0,0,0))/864e5);
  return h<0?"Now":day===0?`In ${Math.max(1,Math.round(h))} ${Math.round(h)>1?"hours":"hour"}`:day===1?"Tomorrow":`In ${day} days`;
}
const shot = m => filmOf(m) ? E(filmURL(filmOf(m),".jpg"))  : !HK.demo ? NONE : `shop/t${[...m.id].reduce((s,c)=>s+c.charCodeAt(0),0)%6+1}.webp?v=106`;
const played = T => T.matches.filter(m=>m.state!=="next"||filmOf(m)).sort((a,b)=>b.at.localeCompare(a.at));
const badge = m => { const r=HK.result(m); return r?`<i class="won ${r}">${{W:"Won",D:"Drew",L:"Lost"}[r]}</i>`:""; };
const realNote = () => FILMS ? "Videos come from your camera. Names, scores and teams are saved in this browser only." : "Saved in this browser only. Recording and invitations are simulated.";
// A real club never sees our sample match: without its own video there is nothing to open.
const noFilm = m => !HK.demo&&!filmOf(m)&&m.state!=="processing";
// A match is a picture with the result on it. Nothing to read in rows.
function matchCard(T,m) {
  const wait=m.state==="processing"&&!filmOf(m), none=noFilm(m), inside=`<span class="pic"><img alt="" loading="lazy" src="${shot(m)}">${wait?'<i class="won">Being prepared</i>':none?'<i class="won">No video</i>':filmOf(m)?.yt===""?'<i class="won">Not on YouTube yet</i>':badge(m)}</span>
    <span class="vs">${HK.crest(m.opp,m.oppKit,40)}<span><b class="cut">${E(m.opp)}</b><small class="cut">${[HK.fmtDate(m.at),m.comp].filter(Boolean).map(E).join(", ")}</small></span>`;
  const score=m.score?m.score.join("–"):R.fan?"":"Add score";
  return `<article class="mc" data-r="${HK.result(m)}" data-opponent="${E(m.opp)}" data-m="${m.id}">${wait||none?`<div class="go">${inside}</span></div>`:`<a class="go" href="${mLink(T,m)}" aria-label="Watch ${E(m.opp)}">${inside}</span></a>`}
    ${R.fan?`<strong>${score}</strong>`:`<button data-a="score" class="${m.score?"":"add"}" aria-label="Edit score against ${E(m.opp)}">${score}</button>`}${ytGo(filmOf(m))}</article>`;
}
const day = at => { const d=new Date(at); return `<time class="day"><b>${d.getDate()}</b>${d.toLocaleDateString(undefined,{month:"short"})}</time>`; };
function nextCard(T,m,big) {
  return `<a class="nc ${big?"big":""}" ${R.fan?"":`href="${recordingURL(m,T)}"`}>${day(m.at)}<span class="vs">${HK.crest(m.opp,m.oppKit,big?64:44)}<span><b class="cut">${E(m.opp)}</b><small class="cut">${[until(m.at),HK.fmtTime(m.at),m.home?"home":"away"].join(", ")}</small></span></span></a>`;
}
function teamCard(t) {
  const last=played(t).find(m=>m.score), next=coming(t), line=(k,m,v)=>`<span class="tl"><small>${k}</small>${m?`${HK.crest(m.opp,m.oppKit,26)}<b class="cut">${E(m.opp)}</b><em>${v}</em>`:`<b class="none2">Nothing yet</b>`}</span>`;
  return `<a class="tc" href="${R.page==="org"||t.requests.length&&!R.fan?`#t/${t.id}/members`:teamLink(t)}"><span class="tn"><b class="cut">${E(t.name)}</b>${t.requests.length&&!R.fan?`<i class="won ask2">${t.requests.length} waiting</i>`:""}</span>${line("Last",last,last?last.score.join("–"):"")}${line("Next",next,next?HK.fmtDate(next.at).replace(/^\w+,? /,""):"")}</a>`;
}
function nextUp(T,m) {
  if (!m) return R.fan?"":`<aside class="nextUp"><header><span>Next match</span></header><b>Nothing planned yet</b><button class="btn main" onclick="newMatch()">Add match</button></aside>`;
  return `<aside class="nextUp"><header><span>Next match</span><b>${until(m.at)}</b></header>
    <div class="versus">${HK.crest(m.opp,m.oppKit,46)}<span><b class="cut">${E(m.opp)}</b><small>${[HK.fmtDate(m.at),HK.fmtTime(m.at),m.home?"Home":"Away"].join(", ")}</small></span></div>
    ${R.fan?"":`<a class="btn" href="${recordingURL(m)}">Get ready</a>`}</aside>`;
}
function cover(T,m) {
  if (m.state==="processing"&&!filmOf(m)) return `<div class="cover"><img alt="" src="${shot(m)}"><span class="coverIn"><p>The video of ${E(m.opp)} is being prepared.</p></span></div>`;
  if (noFilm(m)) return `<div class="cover"><img alt="" src="${shot(m)}"><span class="coverIn"><p>There is no video of the match against ${E(m.opp)}.</p></span></div>`;
  const [left,right]=teams(m,T), [a,b]=scoreLR(m);
  const yt=filmOf(m)?.yt;
  return `<a class="cover" ${yt?`href="${E(filmURL(filmOf(m)))}" target="_blank" rel="noopener"`:`href="${mLink(T,m)}"`} aria-label="Watch the match against ${E(m.opp)}">${filmOf(m)||HK.demo?`<img alt="" src="${filmOf(m)?shot(m):"shop/last2.webp?v=106"}">`:""}
    <span class="coverIn"><p>${["Last match",HK.fmtDate(m.at),m.comp].filter(Boolean).map(E).join(", ")}</p>
    <span class="lines">${[[left,a],[right,b]].map(([x,n])=>`<div>${HK.crest(x.n,x.k,32)}<b class="cut">${E(x.n)}</b><strong>${n}</strong></div>`).join("")}</span>
    <span class="watch play">${icon("play",15)}${yt?"Watch on YouTube":"Watch"}</span></span></a>`;
}
// Four real moments of the match in the demo; each opens the match at that second.
const STILLS=[[53680,"Ball won"],[53722,"Pass, 13 m"],[54340,"Pass, 11 m"],[54556,"Ball won"]];
const moments=(T,m)=>`<section class="sec"><h2>Moments</h2><div class="grid4">${STILLS.map(([f,n],i)=>
  `<a class="mo4" href="${mLink(T,m,f)}"><span class="pic"><img alt="" loading="lazy" src="shop/n${i+1}.webp?v=106"><time>${Math.floor(f/1800)}:${String(Math.floor(f/30)%60).padStart(2,"0")}</time></span><b>${n}</b></a>`).join("")}</div></section>`;
const coming=t=>t.matches.filter(m=>m.state==="next"&&!filmOf(m)&&new Date(m.at)>Date.now()-864e5).sort((a,b)=>a.at.localeCompare(b.at))[0];
const squads=()=>`<section class="sec"><div class="hd2"><h2>Teams</h2>${R.fan?"":'<a class="txt" href="#org">Whole club</a>'}</div><div class="grid4">${HK.S.teams.map(teamCard).join("")}</div></section>`;
function home(T) {
  const l=played(T), next=coming(T), fan=R.fan;
  return liveHero(fan)+`<section class="clubHero"><img src="shop/hero.webp" alt="">
    ${fan?"":`<div class="tools"><a class="btn" href="#club/${T.id}">See as visitor</a><button class="btn" onclick="share(clubURL(HK.team(R.team)))">Share page</button>${goButton()}</div>`}
    <div class="clubId">${HK.crest(club().name,club().kit,112)}<div><h1>${E(club().name)}</h1>
      <details class="menu pickTeam"><summary><span class="cut">${E(T.name)}</span>${icon("down",15)}</summary><div class="pop"><small>Switch team</small>${HK.S.teams.map(t=>`<a href="${teamLink(t)}">${E(t.name)} ${t.id===T.id?icon("check"):""}</a>`).join("")}
      ${fan?"":`<button onclick="openModal('teamDlg')">${icon("plus")}New team</button>`}</div></details></div></div>${nextUp(T,next)}</section>`+
    (l.length?`<div class="homeRow">${cover(T,l[0])}${season(l,T)}</div>${HK.demo&&l[0].state==="done"?moments(T,l[0]):""}${l.length>1?`<section class="sec"><div class="hd2"><h2>Earlier matches</h2>${fan?"":`<a class="txt" href="#t/${T.id}/matches">All matches</a>`}</div><div class="grid4">${l.slice(1,5).map(m=>matchCard(T,m)).join("")}</div></section>`:""}`:"")+
    recordings(4,"grid4")+(HK.S.teams.length>1?squads():"")+
    `<footer>${HK.demo?"Demo club. Names, scores and fixtures are samples. Every match opens the same real test match.":realNote()}
    <span class="footLinks">${fan?"":'<a href="buy.html">Hauk Cam PT2</a>'}</span></footer>`;
}
// The season in one look: wins, draws and losses as one bar, then goals and the last five.
function season(all,T) {
  const l=all.filter(m=>m.score), n=r=>l.filter(m=>HK.result(m)===r).length, goals=i=>l.reduce((s,m)=>s+m.score[i],0), parts=[["W","Won"],["D","Drawn"],["L","Lost"]].map(([r,t])=>[r,t,n(r)]);
  if (!l.length) return `<section class="season" aria-label="This season"><h2>This season</h2><p>Add the score of a match to see your season here.</p></section>`;
  return `<section class="season" aria-label="This season"><h2>This season</h2><div class="wdl">${parts.map(([r,t,k])=>`<div><strong>${k}</strong><span>${t}</span></div>`).join("")}</div>
    <div class="wdlBar">${parts.filter(p=>p[2]).map(([r,,k])=>`<i class="${r}" style="flex:${k}"></i>`).join("")}</div>
    <div class="goals"><div><strong>${goals(0)}</strong><span>Goals for</span></div><div><strong>${goals(1)}</strong><span>Goals against</span></div></div>
    <div class="last5"><span>Last ${Math.min(5,l.length)}</span><div>${l.slice(0,5).reverse().map(m=>`<i class="dot5 ${HK.result(m)}" title="${E(m.opp)} ${m.score.join("–")}">${HK.crest(m.opp,m.oppKit,34)}</i>`).join("")}</div></div></section>`;
}
function overview(T,all=false) {
  if (!all) return home(T);
  const l=played(T), up=T.matches.filter(m=>m.state==="next"&&!filmOf(m)).sort((a,b)=>a.at.localeCompare(b.at));
  return teamHeader(T,"Matches")+`<section class="sec"><h2>Coming up</h2><div class="grid3">${up.slice(0,3).map(m=>nextCard(T,m,1)).join("")}<button class="nc big plus" onclick="newMatch()">${icon("plus",26)}<b>Add match</b></button></div></section>`+
    (l.length?`<section class="sec"><div class="hd2"><h2>Played</h2><div class="filters"><div class="chips" id="rf">${["All","Won","Drawn","Lost"].map((x,i)=>`<button data-f="${i?x[0]:""}" aria-pressed="${!i}">${x}</button>`).join("")}</div></div></div><div class="grid3" id="playedL">${l.map(m=>matchCard(T,m)).join("")}</div><p class="mute" id="noResults" hidden>No matches like that yet.</p></section>`:"")+recordings(99,"grid3")+
    `<footer>${HK.demo?"Demo club. Sample scores and fixtures. Every match opens the same real test match.":realNote()}</footer>`;
}
function bindOverview() {
  if (!$("rf")) return;
  $("rf").onclick=e=>{ const b=e.target.closest("button"); if(!b) return; const f=b.dataset.f; for(const x of $("rf").children) x.setAttribute("aria-pressed",x===b);
    for(const c of $("playedL").children) c.hidden=!!f&&c.dataset.r!==f; $("noResults").hidden=!!$("playedL").querySelector("article:not([hidden])"); };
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
      if (!HK.createClub(identity,{...team,id:"team-"+Date.now().toString(36),members:[{n,r:"Head coach",me:1}],requests:[],matches:[],squad:[]})) return warn();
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
