// Go live: connect the camera, its internet and YouTube, then show the match on the club page.
// Demo: nothing is sent. The steps, speeds and sizes follow the real parts (hardware/production/arc_slim/PARTS.md) and YouTube's encoder page.
const STREAM = [{ need:7.5, rate:6, name:"1080p" }, { need:4.5, rate:3.5, name:"720p" }];   // Mbit/s; YouTube's minimum is 5 for 1080p30 and 3 for 720p30
const NETS = { phone:{ label:"Phone hotspot", ssid:"Alex’s phone", up:11.2 }, club:{ label:"Club Wi-Fi", ssid:"Northvale-Clubhouse", up:5.8 } };
const ytMark = '<svg class="yt" width="26" height="19" viewBox="0 0 26 19" aria-hidden="true"><rect width="26" height="19" rx="5" fill="#f03"/><path d="M10.4 5.4 17.6 9.5l-7.2 4.1Z" fill="#fff"/></svg>';
const quality = net => STREAM.find(q => net && net.up >= q.need);
const nextMatches = () => HK.S.teams.flatMap(t => t.matches.filter(m => m.state === "next").map(m => ({ t, m }))).sort((a, b) => a.m.at.localeCompare(b.m.at));
const onAir = () => { const L = HK.S.live, t = L && HK.S.teams.find(x => x.id === L.team), m = t && t.matches.find(x => x.id === L.match); return m ? { L, t, m } : null; };
const liveClock = L => { const s = Math.max(0, Math.floor((Date.now() - L.start) / 1000)); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const GO = { match:null, cam:"off", net:null, ok:false, busy:"", view:"coach", lost:false };
const goButton = () => !onAir() && !nextMatches().length ? "" : onAir() ? `<button class="btn onair" onclick="location.hash='live'">On air</button>` : `<button class="btn main" onclick="location.hash='live'">Go live</button>`;

// ---- what everybody sees ----
// A real YouTube link can be pasted while on air. Its video id travels in the shared link, so visitors see the real stream without any server of ours.
const ytId = s => (String(s).match(/(?:[?&]v=|live\/|youtu\.be\/|embed\/)([\w-]{11})/) || [])[1] || "";
const ytFrame = id => `<iframe src="https://www.youtube-nocookie.com/embed/${id}?autoplay=1&mute=1&playsinline=1" title="The match on YouTube" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
const ytOpen = id => `<a class="btn" href="https://www.youtube.com/watch?v=${id}" target="_blank" rel="noopener">YouTube</a>`;
function liveHero(page) {
  const A = onAir(); if (!A) return !R.yt ? "" : `<section class="liveNow panel" aria-label="Watch the match"><div class="liveVid">${ytFrame(R.yt)}</div><div class="liveInfo"><div class="versus">${HK.crest(club().name, club().kit, 46)}<span><b>${E(club().name)}</b><small>${E(HK.team(R.team).name)}</small></span></div><p>Watch the match here, no account needed.</p><div class="liveBtns">${ytOpen(R.yt)}</div></div></section>`;
  const { L, t, m } = A, us = { n:club().name, k:t.kit }, them = { n:m.opp, k:m.oppKit }, [a, b] = m.home ? [us, them] : [them, us], s = m.home ? L.score : [L.score[1], L.score[0]];
  return `<section class="liveNow panel" aria-label="Live now">
    <div class="liveVid">${L.yt ? ytFrame(L.yt) : `<video src="../follow_clean.mp4" poster="${HK.thumb(m)}" muted loop autoplay playsinline controls></video>`}
      ${GO.lost ? `<div class="lostNote"><b>Signal lost at the pitch</b><span>The picture comes back by itself. The camera is still recording.</span></div>` : ""}</div>
    <div class="liveInfo"><div class="liveTag"><span>LIVE</span><time data-clock>${liveClock(L)}</time></div>
      <div class="scoreRows">${[[a, s[0]], [b, s[1]]].map(([x, n]) => `<div>${HK.crest(x.n, x.k, 26)}<b class="cut">${E(x.n)}</b><strong>${n}</strong></div>`).join("")}</div>
      <p>${[t.name, m.comp, m.home ? "Home" : "Away"].filter(Boolean).map(E).join(" · ")}</p>
      <div class="liveBtns"><button class="btn" onclick="shareLive()">Share</button>
        ${page ? L.yt ? ytOpen(L.yt) : "" : `<a class="btn" href="#live">Manage</a>`}</div>
      <small>${ytMark} Streamed through YouTube${L.vis === "public" ? "" : " · unlisted"}</small></div></section>`;
}
function shareLive() {
  share(clubURL(onAir().t, onAir().L.yt));
}

// ---- the coach's page ----
function livePage() {
  const A = onAir();
  if (!A) return `<div class="teamHead"><h1>Go live</h1></div><div class="goLive"><div id="goSteps"></div><aside id="goSide"></aside></div>
    <p class="demo-note">Demo: no camera or YouTube channel is contacted. The live software runs on test recordings, not yet on the new camera.</p>`;
  const { L, t, m } = A, q = STREAM.find(x => x.name === L.q);
  return `<div class="teamHead"><h1>On air</h1><div class="tools"><div class="seg viewAs">${[["coach", "Coach"], ["fans", "What people see"]].map(([k, l]) => `<button data-view="${k}" aria-pressed="${GO.view === k}">${l}</button>`).join("")}</div></div></div>
    ${liveHero(true)}
    ${GO.view === "fans" ? `<p class="fanNote">This is the top of your club page while you are live. No app or account is needed to watch an unlisted or public stream.</p>` : `
    <div class="control"><section class="panel"><h2>Score</h2><div class="scoreSet">${[[club().name, 0], [m.opp, 1]].map(([n, i]) => `<div><b class="cut">${E(n)}</b><span><button class="btn" data-goal="${i},-1" aria-label="Take a goal from ${E(n)}">−</button><strong>${L.score[i]}</strong><button class="btn" data-goal="${i},1" aria-label="Goal for ${E(n)}">+</button></span></div>`).join("")}</div></section>
      <section class="panel"><h2>Connection</h2>
        <div class="kv"><span>Camera to YouTube</span><b class="${GO.lost ? "bad" : "good"}">${GO.lost ? "Reconnecting" : "Good"}</b></div>
        <div class="kv"><span>Sending</span><b>${GO.lost ? "Paused" : `${q.name} · ${q.rate} Mbit/s`}</b></div>
        <div class="kv"><span>Internet</span><b class="cut">${E(L.net)}</b></div>
        <div class="kv"><span>4K recording on the camera</span><b class="good">Running</b></div>
        <button class="textBtn" id="lose">${GO.lost ? "Demo: bring the signal back" : "Demo: lose the signal"}</button></section></div>
    <section class="panel ytBox"><h2>Real YouTube stream</h2><p>${L.yt ? "Your stream plays on the club page. Share the page with the button above, the link holds the stream." : "Streaming for real? Paste the YouTube link of the live here and it plays on your club page."}</p>
      <div class="ytRow"><input id="ytLink" value="${L.yt ? "https://youtu.be/" + L.yt : ""}" placeholder="https://youtube.com/live/..." aria-label="YouTube link" inputmode="url"><button class="btn" id="ytSet">${L.yt ? "Change" : "Show it"}</button></div></section>
    <div class="endRow"><button class="btn stop" id="endLive">End live</button><span>Ends the YouTube stream and the recording. The match then goes to analysis.</span></div>`}`;
}
const step = (n, title, done, open, sum, body) => `<section class="panel goStep${done ? " done" : ""}${open ? " open" : ""}"><header><span class="num">${done ? icon("check", 15) : n}</span><h2>${title}</h2>${done ? `<span class="sum cut">${sum}</span>` : ""}</header>${open ? `<div class="stepBody">${body}</div>` : ""}</section>`;
function drawGo() {
  if (!$("goSteps")) return;
  const list = nextMatches(), S = HK.S; GO.match ||= list[0] && list[0].t.id + "/" + list[0].m.id;
  const pick = list.find(x => x.t.id + "/" + x.m.id === GO.match), cam = GO.cam === "on", net = cam && GO.net, q = quality(net), yt = S.yt;
  const at = !pick ? 0 : !cam ? 1 : !q ? 2 : !yt || GO.edit === 3 ? 3 : 4, mins = pick ? pick.t.halves * 2 + 15 : 0;
  const wait = t => `<div class="waiting"><i></i>${t}</div>`;
  $("goSteps").innerHTML = (pick ? `<label class="matchPick"><span>Match</span><select id="goMatch">${list.map(x => `<option value="${x.t.id}/${x.m.id}" ${x === pick ? "selected" : ""}>${E(x.t.name)} v ${E(x.m.opp)} · ${HK.fmtDate(x.m.at)}, ${HK.fmtTime(x.m.at)}</option>`).join("")}</select></label>`
    : `<section class="panel goStep open"><div class="stepBody"><p>Add the match first, then you can go live.</p><button class="btn main" onclick="newMatch()">Add match</button></div></section>`) +
  step(1, "Turn on the camera", cam, at === 1, "Connected · 212 GB free", GO.busy === "cam" ? wait("Looking for your camera…") :
    `<ol><li>Click the camera onto the tripod, lenses facing the pitch.</li><li>Press the metal button on top. Its ring lights up blue.</li></ol><button class="btn main" data-do="cam">The ring is blue, continue</button>`) +
  step(2, "Give it internet", !!q, at === 2, net ? `${E(net.ssid)} · ${net.up} Mbit/s · ${q ? q.name : ""}` : "", GO.busy === "net" ? wait("Joining and testing the upload speed…") :
    `<p>The camera has Wi-Fi but no SIM card, so it uses one of these.</p><div class="choices">${Object.entries(NETS).map(([k, n]) => `<button data-net="${k}"><span><b>${n.label}</b><small>${k === "phone" ? "Leave the phone near the tripod, on a charger or power bank" : "Only if it reaches the pitch"}</small></span></button>`).join("")}</div>
     <details><summary>First time with this camera?</summary><ol><li>On your phone, join the Wi-Fi called HaukCam-7KQ2.</li><li>Type in the name and password of your hotspot or club Wi-Fi.</li></ol><p>The camera remembers it and joins by itself next time.</p></details>`) +
  step(3, "Connect YouTube", !!yt && at !== 3, at === 3, yt ? `${E(yt.name)} · ${yt.vis === "public" ? "Public" : "Unlisted"}` : "", GO.busy === "yt" ? wait("Waiting for you to approve it in the Google window…") : !yt ?
    `<p>You do this once. Sign in with the club’s Google account and allow Hauk to start live streams.</p><button class="btn ytBtn" data-do="yt">${ytMark}Connect YouTube</button>
     <div class="tipBox"><b>New channel? Do this the day before.</b><span>YouTube wants the channel verified by phone, and the first live can take up to 24 hours to be allowed. The account holder must be 16 or older.</span></div>` :
    `<div class="checks"><span>Channel verified</span><span>Live streaming allowed</span></div><fieldset><legend>Who can find it on YouTube?</legend>
      ${[["unlisted", "Unlisted", "Only people with the link or your club page. Best for youth teams."], ["public", "Public", "Anyone can find it on YouTube."]].map(([k, l, d]) => `<label><input type="radio" name="vis" value="${k}" ${yt.vis === k ? "checked" : ""}><span><b>${l}</b><small>${d}</small></span></label>`).join("")}</fieldset>
     <div class="rowBtns"><button class="btn main" data-do="ytok">Continue</button><button class="textBtn" data-do="ytoff">Use another channel</button></div>`) +
  step(4, "Check and start", false, at === 4, "", GO.busy === "go" ? `<ul class="starting">${["Camera is recording in 4K", "Camera is sending the video", "YouTube is receiving it", "On your club page"].map((x, i) => `<li class="${i < GO.n ? "ok" : i === GO.n ? "now" : ""}"><i>${i < GO.n ? icon("check", 13) : ""}</i>${x}</li>`).join("")}</ul>` : pick && q ?
    `<div class="kv"><span>Picture</span><b>${q.name} live, 4K saved on the camera</b></div><div class="kv"><span>Data for the whole match</span><b>about ${(q.rate * mins * 60 / 8000).toFixed(1)} GB</b></div><div class="kv"><span>People watch on</span><b>Your club page and YouTube</b></div>
     <label class="agree"><input type="checkbox" id="agree" ${GO.ok ? "checked" : ""}><span>Both teams know the match is filmed and shown live${pick.t.halves < 45 ? ", and parents have agreed" : ""}.</span></label>
     <button class="btn main big" data-do="go" ${GO.ok ? "" : "disabled"}>Go live now</button>` : "");
  $("goSide").innerHTML = `<div class="panel"><h2 class="secT">This stream</h2>${[["Match", pick && `${pick.t.name} v ${pick.m.opp}`], ["Camera", cam && "Connected"], ["Internet", q && net.label], ["Picture", q && q.name], ["YouTube", yt && (yt.vis === "public" ? "Public" : "Unlisted")], ["People watch on", "Your club page"]]
    .map(([k, v]) => `<div class="kv"><span>${k}</span><b class="${v ? "" : "off"}">${E(v || "Not set")}</b></div>`).join("")}</div>`;
}
const later = (busy, ms, then) => { GO.busy = busy; drawGo(); setTimeout(() => { if (GO.busy !== busy) return; GO.busy = ""; then(); HK.save(); drawGo(); }, ms); };
function goLiveNow() {
  GO.busy = "go"; GO.n = 0; drawGo();
  const next = () => { if (GO.busy !== "go") return; GO.n++; if (GO.n < 4) { drawGo(); return setTimeout(next, 900); }
    const [team, match] = GO.match.split("/"); GO.busy = ""; GO.view = "coach"; GO.lost = GO.ok = false;
    HK.S.live = { team, match, start:Date.now(), score:[0, 0], q:quality(GO.net).name, net:GO.net.label, vis:HK.S.yt.vis }; HK.save(); if (R.page === "live") render(); else toast("You are live"); };
  setTimeout(next, 900);
}
function wireLive() {
  clearInterval(wireLive.t);
  if (onAir()) wireLive.t = setInterval(() => { const A = onAir(); if (A) document.querySelectorAll("[data-clock]").forEach(c => c.textContent = liveClock(A.L)); }, 1000);
  if (R.page !== "live") { if (GO.busy) GO.busy = ""; return; }
  const redraw = () => { const y = scrollY; render(); scrollTo(0, y); };
  if (onAir()) {
    const L = HK.S.live;
    document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => { GO.view = b.dataset.view; redraw(); });
    document.querySelectorAll("[data-goal]").forEach(b => b.onclick = () => { const [i, d] = b.dataset.goal.split(",").map(Number); L.score[i] = Math.max(0, L.score[i] + d); HK.save(); redraw(); });
    if ($("ytSet")) $("ytSet").onclick = () => { const t = $("ytLink").value.trim(), id = ytId(t); if (t && !id) return toast("That is not a YouTube video link"); L.yt = id; HK.save(); redraw(); };
    if ($("lose")) $("lose").onclick = () => { GO.lost = !GO.lost; redraw(); };
    if ($("endLive")) $("endLive").onclick = () => { if (!confirm("End the live stream and the recording?")) return;
      const { t, m } = onAir(); Object.assign(m, { state:"processing", score:L.score, len:Math.max(1, Math.round((Date.now() - L.start) / 60000)) + " min", at:new Date(L.start).toISOString() });
      delete HK.S.live; GO.cam = "off"; GO.net = null; HK.save(); location.hash = `t/${t.id}/overview`; toast("Live ended. The match is being analysed."); };
    return;
  }
  drawGo();
  const box = $("goSteps");
  box.onclick = e => { const b = e.target.closest("[data-do],[data-net]"); if (!b) return; const a = b.dataset.do;
    if (b.dataset.net) return later("net", 1500, () => { GO.net = NETS[b.dataset.net]; });
    if (a === "cam") later("cam", 1200, () => { GO.cam = "on"; });
    if (a === "yt") later("yt", 1500, () => { HK.S.yt = { name:club().name, vis:"unlisted" }; GO.edit = 3; });
    if (a === "ytok") { GO.edit = 0; drawGo(); }
    if (a === "ytoff") { delete HK.S.yt; GO.edit = 0; HK.save(); drawGo(); }
    if (a === "go") goLiveNow(); };
  box.onchange = e => { if (e.target.id === "goMatch") { GO.match = e.target.value; GO.ok = false; drawGo(); }
    if (e.target.name === "vis") { HK.S.yt.vis = e.target.value; HK.save(); }
    if (e.target.id === "agree") { GO.ok = e.target.checked; drawGo(); $("agree").focus(); } };
}
