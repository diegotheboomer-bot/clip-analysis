// Go live: camera, internet, YouTube, start. After that it just rolls until the coach ends it: no score to keep, no half-time button, nothing to mark.
// Demo: nothing is sent. The steps, speeds and sizes follow the real parts (hardware/production/arc_slim/PARTS.md) and YouTube's encoder page.
const STREAM = [{ need:7.5, rate:6, name:"1080p" }, { need:4.5, rate:3.5, name:"720p" }];   // Mbit/s; YouTube's minimum is 5 for 1080p30 and 3 for 720p30
const NETS = { phone:{ label:"Phone hotspot", ssid:"Alex’s phone", up:11.2 }, club:{ label:"Club Wi-Fi", ssid:"Northvale-Clubhouse", up:5.8 } };
const ytMark = '<svg class="yt" width="26" height="19" viewBox="0 0 26 19" aria-hidden="true"><rect width="26" height="19" rx="5" fill="#f03"/><path d="M10.4 5.4 17.6 9.5l-7.2 4.1Z" fill="#fff"/></svg>';
const quality = net => STREAM.find(q => net && net.up >= q.need);
const nextMatches = () => HK.S.teams.flatMap(t => t.matches.filter(m => m.state === "next").map(m => ({ t, m }))).sort((a, b) => a.m.at.localeCompare(b.m.at));
const onAir = () => { const L = HK.S.live, t = L && HK.S.teams.find(x => x.id === L.team), m = t && t.matches.find(x => x.id === L.match); return m ? { L, t, m } : null; };
const liveClock = L => { const s = Math.max(0, Math.floor((Date.now() - L.start) / 1000)); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const GO = { match:null, cam:"off", net:null, ok:false, first:false, busy:"", lost:false };
const goButton = () => !onAir() && !nextMatches().length ? "" : onAir() ? `<button class="btn onair" onclick="location.hash='live'">On air</button>` : `<button class="btn main" onclick="location.hash='live/'+HK.S.cur">Go live</button>`;

// ---- what everybody sees ----
// A real YouTube link can be pasted while on air. Its video id travels in the shared link, so visitors see the real stream without any server of ours.
const ytId = s => (String(s).match(/(?:[?&]v=|live\/|youtu\.be\/|embed\/)([\w-]{11})/) || [])[1] || "";
const ytFrame = id => `<iframe src="https://www.youtube-nocookie.com/embed/${id}?autoplay=1&mute=1&playsinline=1" title="The match on YouTube" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
const ytOpen = id => `<a class="btn" href="https://www.youtube.com/watch?v=${id}" target="_blank" rel="noopener">YouTube</a>`;
function liveHero(page) {
  const A = onAir(); if (!A) return !R.yt ? "" : `<section class="air fan1" aria-label="Watch the match"><div class="liveVid">${ytFrame(R.yt)}</div><div class="airSide"><h2>${E(club().name)}</h2><p>${E(HK.team(R.team).name)}</p><p>Watch here, no account needed.</p>${ytOpen(R.yt)}</div></section>`;
  const { L, t, m } = A, us = { n:club().name, k:t.kit }, them = { n:m.opp, k:m.oppKit };
  return `<section class="air ${page === "coach" ? "coach" : "fan1"}" aria-label="Live now">
    <div class="liveVid">${L.yt ? ytFrame(L.yt) : `<video src="../watch/v2/follow_003.mp4" poster="shop/last2.webp?v=104" muted loop autoplay playsinline></video><span class="onv"><i>LIVE</i><time data-clock>${liveClock(L)}</time></span>`}
      ${GO.lost ? `<div class="lostNote"><b>Signal lost at the pitch</b><span>The picture comes back by itself. The camera is still recording.</span></div>` : ""}</div>
    <div class="airSide"><div class="duel">${(m.home ? [us, them] : [them, us]).map(x => `<span>${HK.crest(x.n, x.k, 44)}<b class="cut">${E(x.n)}</b></span>`).join("")}</div><p>${[t.name, m.comp].filter(Boolean).map(E).join(", ")}</p>
      ${page === "coach" ? `<div class="sig ${GO.lost ? "bad" : ""}"><i></i><span><b>${GO.lost ? "Reconnecting" : "Everything is running"}</b><small>${GO.lost ? L.net === NETS.phone.label ? "Move the phone closer to the camera" : "Is the club Wi-Fi still on?" : `${STREAM.find(x => x.name === L.q).name} live, 4K recording, ${E(L.net.toLowerCase())}`}</small></span></div>
        <p class="calm">Leave it running, breaks included. Nothing to press until the match is over.</p><button class="btn wide" onclick="shareLive()">Share the link</button><button class="btn wide stop" id="endLive">End live</button>`
      : `<button class="btn wide" onclick="shareLive()">Share</button>${page === true ? L.yt ? ytOpen(L.yt) : "" : `<a class="btn wide" href="#live">Manage</a>`}`}</div></section>`;
}
function shareLive() {
  share(clubURL(onAir().t, onAir().L.yt));
}

// ---- the coach's page ----
function livePage() {
  const A = onAir();
  if (!A) return `<div class="teamHead"><h1>Go live</h1></div><div id="go"></div>
    <footer>Demo: no camera or YouTube channel is contacted. The picture is from our test match. The live software runs on test recordings, not yet on the new camera.</footer>`;
  return `<div class="teamHead"><h1>You are live</h1></div>${liveHero("coach")}
    <details class="more2"><summary>${A.L.yt ? "Change the YouTube link" : "Show my real YouTube stream here"}</summary><div class="ytRow"><input id="ytLink" value="${A.L.yt ? "https://youtu.be/" + A.L.yt : ""}" placeholder="https://youtube.com/live/..." aria-label="YouTube link" inputmode="url"><button class="btn" id="ytSet">Show it</button></div></details>
    <footer><span>Demo. <button class="textBtn" id="lose">${GO.lost ? "Bring the signal back" : "Try what happens when the signal drops"}</button></span></footer>`;
}
// Which match comes first and is big, so the wrong one is obvious. Then one thing at a time, next to the picture people will see.
// The YouTube channel is a step only the first time; after that it is one line at the bottom.
const matchKey = x => x.t.id + "/" + x.m.id;
function goSteps() {
  const cam = GO.cam === "on", q = quality(GO.net), yt = HK.S.yt, two = l => `<div class="pair">${l}</div>`;
  return [
    { t:"Camera", ok:cam, busy:GO.busy === "cam" && "Looking for your camera", sum:"Connected, battery 100%", todo:"On the tripod and switched on", body:`<p>Put it on the tripod, lenses to the pitch. Press the button on top and wait until its light stays on.</p><button class="btn main" data-do="cam">The light is on</button>` },
    { t:"Internet", ok:!!q, busy:GO.busy === "net" && "Testing the upload speed", sum:q ? `${E(GO.net.label)}, good for ${q.name}` : "", redo:"netoff", todo:"Phone hotspot or club Wi-Fi", body:`<p>${GO.net && !q ? "Too slow for live. Try the other one." : "Which internet is at the pitch? Keep a phone near the tripod."}</p>${two(Object.entries(NETS).map(([k, n]) => `<button class="btn" data-net="${k}">${n.label}</button>`).join(""))}` },
    ...GO.first ? [{ t:"YouTube", ok:!!yt, busy:GO.busy === "yt" && "Waiting for you in the Google window", sum:yt ? E(yt.name) : "", todo:"Only the first time", body:`<p>Only the first time. A new channel can need 24 hours before its first live, so do this the day before.</p><button class="btn" data-do="yt">${ytMark}Connect YouTube</button>` }] : [],
    { t:"Everyone knows", ok:GO.ok, sum:"Both teams and the parents", redo:"notok", todo:"Both teams and the parents", body:`<p>Do both teams and the parents know that the match is filmed and shown live?</p><button class="btn" data-do="ok">Yes, they know</button>` }];
}
function drawGo() {
  if (!$("go")) return;
  const list = nextMatches(), pick = list.find(x => matchKey(x) === GO.match) || list.find(x => x.t.id === HK.S.cur) || list[0], yt = HK.S.yt;
  if (!pick) { $("go").innerHTML = `<div class="gc gNone"><p>Add the match first. Then you can go live.</p><button class="btn main" onclick="newMatch()">Add match</button></div>`; return; }
  GO.match = matchKey(pick); const { t, m } = pick, steps = goSteps(), at = steps.findIndex(s => !s.ok), left = steps.filter(s => !s.ok).length, cam = GO.cam === "on";
  const mark = (s, i) => `<div class="gost ${s.ok ? "ok" : i === at ? "here" : ""}"><i>${s.ok ? icon("check", 18) : i + 1}</i><h2>${s.t}</h2>${s.ok && s.redo ? `<button class="textBtn" data-do="${s.redo}">Change</button>` : ""}${i === at ? `<div>${s.busy ? `<p class="waiting"><i></i>${s.busy}</p>` : s.body}</div>` : `<small class="cut">${s.ok ? s.sum : s.todo}</small>`}</div>`;
  const going = ["Camera is recording", "Sending the video", "YouTube is receiving it", "On your club page"].map((x, i) => `<div class="gost ${i < GO.n ? "ok" : i === GO.n ? "here" : ""}"><i>${i < GO.n ? icon("check", 18) : i + 1}</i><h2>${x}</h2></div>`).join("");
  $("go").innerHTML = `<section class="g2 mt" aria-label="Match">
      <div class="gc gm">${[[club().name, club().kit, t.name, club().name], [m.opp, m.oppKit, m.opp, [m.comp, m.home ? "home" : "away"].filter(Boolean).join(", ")]].map(([n, k, b, s]) => `<div class="gt">${HK.crest(n, k, 56)}<span><b class="cut">${E(b)}</b><small class="cut">${E(s)}</small></span></div>`).join("")}</div>
      <div class="gc gd">${day(m.at)}<span><b>${HK.fmtTime(m.at)}</b><small>${until(m.at)}</small></span>${list.length > 1 ? `<label class="btn other">Other match<select id="goMatch" aria-label="Other match">${list.map(x => `<option value="${matchKey(x)}" ${x === pick ? "selected" : ""}>${E(x.t.name)} v ${E(x.m.opp)}, ${HK.fmtDate(x.m.at)}</option>`).join("")}</select></label>` : ""}</div></section>
    <section class="g2"><div class="gp ${cam ? "" : "cam"}"><img src="${cam ? "shop/last2.webp?v=104" : "shop/cam/00.webp?v=104"}" alt="${cam ? "" : "Hauk Cam"}">${cam ? "<span>What people will see</span>" : ""}</div>
      <div class="gc gs">${GO.busy === "go" ? going : steps.map(mark).join("")}<button class="btn main" data-do="go" ${left || GO.busy ? "disabled" : ""}>${GO.busy === "go" ? "Starting" : left ? `${left} ${left > 1 ? "steps" : "step"} left` : "Go live"}</button></div></section>
    ${yt ? `<section class="gy"><p>Shown on YouTube, channel <b>${E(yt.name)}</b>. <button class="textBtn" data-do="ytoff">Use another</button></p><div class="chips two2">${[["unlisted", "Only with the link"], ["public", "Everyone"]].map(([k, l]) => `<button data-vis="${k}" aria-pressed="${yt.vis === k}">${l}</button>`).join("")}</div></section>` : ""}`;
}
const later = (busy, ms, then) => { GO.busy = busy; drawGo(); setTimeout(() => { if (GO.busy !== busy) return; GO.busy = ""; then(); HK.save(); drawGo(); }, ms); };
function goLiveNow() {
  GO.busy = "go"; GO.n = 0; drawGo();
  const next = () => { if (GO.busy !== "go") return; GO.n++; if (GO.n < 4) { drawGo(); return setTimeout(next, 900); }
    const [team, match] = GO.match.split("/"); GO.busy = ""; GO.lost = GO.ok = false;
    GO.first = false; HK.S.live = { team, match, start:Date.now(), q:quality(GO.net).name, net:GO.net.label, vis:HK.S.yt.vis }; HK.save(); if (R.page === "live") render(); else toast("You are live"); };
  setTimeout(next, 900);
}
function wireLive() {
  clearInterval(wireLive.t);
  if (onAir()) wireLive.t = setInterval(() => { const A = onAir(); if (A) document.querySelectorAll("[data-clock]").forEach(c => c.textContent = liveClock(A.L)); }, 1000);
  if (R.page !== "live") { if (GO.busy) GO.busy = ""; return; }
  const redraw = () => { const y = scrollY; render(); scrollTo(0, y); };
  if (onAir()) {
    const L = HK.S.live;
    if ($("ytSet")) $("ytSet").onclick = () => { const t = $("ytLink").value.trim(), id = ytId(t); if (t && !id) return toast("That is not a YouTube video link"); L.yt = id; HK.save(); redraw(); };
    if ($("lose")) $("lose").onclick = () => { GO.lost = !GO.lost; redraw(); };
    if ($("endLive")) $("endLive").onclick = () => { if (!confirm("End the live stream and the recording?")) return;
      const { t, m } = onAir(); Object.assign(m, { state:"processing", len:Math.max(1, Math.round((Date.now() - L.start) / 60000)) + " min", at:new Date(L.start).toISOString() });
      delete HK.S.live; GO.cam = "off"; GO.net = null; HK.save(); location.hash = `t/${t.id}/overview`; toast("Live ended. The match is being analysed."); };
    return;
  }
  if (R.id) GO.match = R.team + "/" + R.id; GO.first = !HK.S.yt; drawGo();
  const go = e => { const b = e.target.closest("[data-do],[data-net],[data-vis]"); if (!b) return; const a = b.dataset.do;
    if (b.dataset.net) return later("net", 1500, () => { GO.net = NETS[b.dataset.net]; });
    if (b.dataset.vis) { HK.S.yt.vis = b.dataset.vis; HK.save(); drawGo(); }
    if (a === "cam") later("cam", 1200, () => { GO.cam = "on"; });
    if (a === "netoff") { GO.net = null; drawGo(); }
    if (a === "yt") later("yt", 1500, () => { HK.S.yt = { name:club().name, vis:"unlisted" }; });
    if (a === "ytoff") { delete HK.S.yt; GO.first = true; HK.save(); drawGo(); }
    if (a === "ok" || a === "notok") { GO.ok = a === "ok"; drawGo(); }
    if (a === "go") goLiveNow(); };
  $("go").onclick = go;
  $("go").onchange = e => { if (e.target.id === "goMatch") { GO.match = e.target.value; GO.ok = false; drawGo(); } };
}
