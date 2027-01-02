// Go live: camera, internet, YouTube, start. After that it just rolls until the coach ends it: no score to keep, no half-time button, nothing to mark.
// Demo club: nothing is sent. A real club with its website link (cloud.js) really starts its camera and its own YouTube channel: see "for real" below.
// The demo's steps, speeds and sizes follow the real parts (hardware/production/arc_slim/PARTS.md) and YouTube's encoder page.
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
    <div class="liveVid">${L.yt ? ytFrame(L.yt) : `<video src="../watch/v2/follow_003.mp4" poster="shop/last2.webp?v=107" muted loop autoplay playsinline></video><img class="wm" src="hauk-wordmark.svg" alt=""><span class="onv"><i>LIVE</i><time data-clock>${liveClock(L)}</time></span>`}
      ${GO.lost ? `<div class="lostNote"><b>Signal lost at the pitch</b><span>The picture comes back by itself. The camera is still recording.</span></div>` : ""}</div>
    <div class="airSide"><div class="duel">${(m.home ? [us, them] : [them, us]).map(x => `<span>${HK.crest(x.n, x.k, 44)}<b class="cut">${E(x.n)}</b></span>`).join("")}</div><p>${[t.name, m.comp].filter(Boolean).map(E).join(", ")}</p>
      ${page === "coach" ? (L.real ? realSig(L) : `<div class="sig ${GO.lost ? "bad" : ""}"><i></i><span><b>${GO.lost ? "Reconnecting" : "Everything is running"}</b><small>${GO.lost ? L.net === NETS.phone.label ? "Move the phone closer to the camera" : "Is the club Wi-Fi still on?" : `${STREAM.find(x => x.name === L.q).name} live, 4K recording, ${E(L.net.toLowerCase())}`}</small></span></div>`) + `
        <p class="calm">Leave it running, breaks included. Nothing to press until the match is over.</p><button class="btn wide" onclick="shareLive()">Share the link</button><button class="btn wide stop" id="endLive">End live</button>`
      : `<button class="btn wide" onclick="shareLive()">Share</button>${page === true ? L.yt ? ytOpen(L.yt) : "" : `<a class="btn wide" href="#live">Manage</a>`}`}</div></section>`;
}
function shareLive() {
  share(clubURL(onAir().t, onAir().L.yt));
}

// ---- the coach's page ----
function livePage() {
  const A = onAir();
  if (!HK.demo) return realPage(A);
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
  if (!HK.demo) return realSteps();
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
  GO.match = matchKey(pick); const { t, m } = pick, steps = goSteps(), at = steps.findIndex(s => !s.ok), left = steps.filter(s => !s.ok).length, cam = HK.demo && GO.cam === "on";
  const mark = (s, i) => `<div class="gost ${s.ok ? "ok" : i === at ? "here" : ""}"><i>${s.ok ? icon("check", 18) : i + 1}</i><h2>${s.t}</h2>${s.ok && s.redo ? `<button class="textBtn" data-do="${s.redo}">Change</button>` : ""}${i === at ? `<div>${s.busy ? `<p class="waiting"><i></i>${s.busy}</p>` : s.body}</div>` : `<small class="cut">${s.ok ? s.sum : s.todo}</small>`}</div>`;
  if (!HK.demo && !cloudLink()) { $("go").innerHTML = `<div class="gc gNone"><p>Connect your camera to this website first. You do that once.</p><a class="btn main" href="#camera">Connect camera</a></div>`; return; }
  const going = (HK.demo ? ["Camera is recording", "Sending the video", "YouTube is receiving it", "On your club page"] : ["Camera is recording", "Sending the video", "Live on YouTube"]).map((x, i) => `<div class="gost ${i < GO.n ? "ok" : i === GO.n ? "here" : ""}"><i>${i < GO.n ? icon("check", 18) : i + 1}</i><h2>${x}</h2></div>`).join("");
  $("go").innerHTML = `<section class="g2 mt" aria-label="Match">
      <div class="gc gm">${[[club().name, club().kit, t.name, club().name], [m.opp, m.oppKit, m.opp, [m.comp, m.home ? "home" : "away"].filter(Boolean).join(", ")]].map(([n, k, b, s]) => `<div class="gt">${HK.crest(n, k, 56)}<span><b class="cut">${E(b)}</b><small class="cut">${E(s)}</small></span></div>`).join("")}</div>
      <div class="gc gd">${day(m.at)}<span><b>${HK.fmtTime(m.at)}</b><small>${until(m.at)}</small></span>${list.length > 1 ? `<label class="btn other">Other match<select id="goMatch" aria-label="Other match">${list.map(x => `<option value="${matchKey(x)}" ${x === pick ? "selected" : ""}>${E(x.t.name)} v ${E(x.m.opp)}, ${HK.fmtDate(x.m.at)}</option>`).join("")}</select></label>` : ""}</div></section>
    <section class="g2"><div class="gp ${cam ? "" : "cam"}"><img src="${cam ? "shop/last2.webp?v=107" : "shop/cam/00.webp?v=108"}" alt="${cam ? "" : "Hauk Cam"}">${cam ? "<span>What people will see</span>" : ""}</div>
      <div class="gc gs">${GO.busy === "go" ? going : steps.map(mark).join("")}${!HK.demo && !GO.busy && (GO.stop || liveErr) ? `<p class="stopNote" role="alert">${E(GO.stop || liveErr)}</p>` : ""}<button class="btn main" data-do="go" ${left || GO.busy ? "disabled" : ""}>${GO.busy === "go" ? "Starting" : left ? `${left} ${left > 1 ? "steps" : "step"} left` : "Go live"}</button></div></section>
    ${yt && (HK.demo || !GO.first && !GO.busy) ? `<section class="gy"><p>Shown on YouTube, channel <b>${E(yt.name)}</b>. <button class="textBtn" data-do="ytoff">Use another</button></p><div class="chips two2">${[["unlisted", "Only with the link"], ["public", "Everyone"]].map(([k, l]) => `<button data-vis="${k}" aria-pressed="${yt.vis === k}">${l}</button>`).join("")}</div></section>` : ""}`;
}
const later = (busy, ms, then) => { GO.busy = busy; drawGo(); setTimeout(() => { if (GO.busy !== busy) return; GO.busy = ""; then(); HK.save(); drawGo(); }, ms); };
function goLiveNow() {
  if (!HK.demo) return realGo();
  GO.busy = "go"; GO.n = 0; drawGo();
  const next = () => { if (GO.busy !== "go") return; GO.n++; if (GO.n < 4) { drawGo(); return setTimeout(next, 900); }
    const [team, match] = GO.match.split("/"); GO.busy = ""; GO.lost = GO.ok = false;
    GO.first = false; HK.S.live = { team, match, start:Date.now(), q:quality(GO.net).name, net:GO.net.label, vis:HK.S.yt.vis }; HK.save(); if (R.page === "live") render(); else toast("You are live"); };
  setTimeout(next, 900);
}
function wireLive() {
  clearInterval(wireLive.t);
  if (onAir()) wireLive.t = setInterval(() => { const A = onAir(); if (A) document.querySelectorAll("[data-clock]").forEach(c => c.textContent = liveClock(A.L)); }, 1000);
  clearTimeout(ask.t);
  if (R.page !== "live") { if (GO.busy) GO.busy = ""; if (HK.S.live?.real || R.page === "camera") ask(); return; }
  const redraw = () => { const y = scrollY; render(); scrollTo(0, y); };
  if (onAir()) {
    const L = HK.S.live;
    if ($("ytSet")) $("ytSet").onclick = () => { const t = $("ytLink").value.trim(), id = ytId(t); if (t && !id) return toast("That is not a YouTube video link"); L.yt = id; HK.save(); redraw(); };
    if ($("lose")) $("lose").onclick = () => { GO.lost = !GO.lost; redraw(); };
    if (L.real) { ask(); $("endLive").onclick = realEnd; return; }
    if ($("endLive")) $("endLive").onclick = () => { if (!confirm("End the live stream and the recording?")) return;
      const { t, m } = onAir(); Object.assign(m, { state:"processing", len:Math.max(1, Math.round((Date.now() - L.start) / 60000)) + " min", at:new Date(L.start).toISOString() });
      delete HK.S.live; GO.cam = "off"; GO.net = null; HK.save(); location.hash = `t/${t.id}/overview`; toast("Live ended. The match is being analysed."); };
    return;
  }
  if (R.id) GO.match = R.team + "/" + R.id; GO.first = !HK.S.yt; drawGo(); if (!HK.demo && cloudLink()) { backFromGoogle(); ask(); }
  const go = e => { const b = e.target.closest("[data-do],[data-net],[data-vis]"); if (!b) return; const a = b.dataset.do;
    if (b.dataset.net) return later("net", 1500, () => { GO.net = NETS[b.dataset.net]; });
    if (b.dataset.vis) { HK.S.yt.vis = b.dataset.vis; HK.save(); drawGo(); }
    if (a === "cam") later("cam", 1200, () => { GO.cam = "on"; });
    if (a === "netoff") { GO.net = null; drawGo(); }
    if (!HK.demo && (a === "yt" || a === "ytoff")) return a === "yt" ? connectYT() : dropYT();
    if (a === "yt") later("yt", 1500, () => { HK.S.yt = { name:club().name, vis:"unlisted" }; });
    if (a === "ytoff") { delete HK.S.yt; GO.first = true; HK.save(); drawGo(); }
    if (a === "ok" || a === "notok") { GO.ok = a === "ok"; drawGo(); }
    if (a === "go") goLiveNow(); };
  $("go").onclick = go;
  $("go").onchange = e => { if (e.target.id === "goMatch") { GO.match = e.target.value; GO.ok = false; drawGo(); } };
}

// ---- for real: the club's own camera and YouTube channel, through the club's small server (pitchcam/cloud/golive.js) ----
// The camera asks that server for orders every few seconds, so it only shows up here when it is on and has internet.
let LIVE = null, liveErr = "", drawn = "";                    // LIVE: the last answer of the server
const WHY = { camera:"The camera is not connected any more. Is it on, and is the internet still there?", recording:"The camera is already recording. Stop it on the camera's own page first.", live:"A match is still live. End it first.",
  reconnect:"YouTube has forgotten us. Connect your channel again.", liveStreamingNotEnabled:"Live is not switched on for this channel yet. A new channel can need 24 hours.", google:"Connecting YouTube is not set up on the server yet.",
  livePermissionBlocked:"YouTube has blocked live on this channel. Look in YouTube Studio.", quotaExceeded:"YouTube takes no more new matches today. The camera can still record.", rateLimitExceeded:"YouTube is busy. Try again in a minute." };
const whyText = k => WHY[k] || "YouTube did not answer. Try again.";
async function order(path, method = "POST", d) {               // gives [answer, ""] or [null, what went wrong]
  const r = await cloudAsk(cloudLink(), "/live" + path, method, d).catch(() => null);
  if (!r) return [null, "No internet here. Try again."];
  const a = await r.json().catch(() => ({}));
  return r.ok ? [a, ""] : [null, r.status === 401 ? "The website link is not right. Connect the camera again." : r.status === 404 ? "The server is older than this page. It has to be updated first." : whyText(a.error)];
}
async function ask() {                                         // how is the camera? again and again while this page is open
  if (HK.demo || !cloudLink()) return;
  const turn = ask.n = (ask.n || 0) + 1, [a, err] = await order(GO.busy === "go" || HK.S.live?.real ? "?check" : "", "GET");
  if (turn !== ask.n || HK.demo) return;
  liveErr = err; if (a) LIVE = a; told();
  clearTimeout(ask.t); ask.t = setTimeout(ask, ["live", "camera"].includes(R.page) ? 3000 : 15000);
}
function told() {
  const n = LIVE?.now, c = LIVE?.camera, L = HK.S.live; if ($("camNow")) $("camNow").innerHTML = camNow();
  if (LIVE) { if (LIVE.youtube) HK.S.yt = { name:LIVE.youtube.name, vis:HK.S.yt?.vis || "unlisted" }; else delete HK.S.yt; GO.first = !LIVE.youtube?.ready; }
  if (L?.real) {
    if (n?.done && n.yt === L.yt) return liveOver();           // ended here, on the camera, or by an empty battery
    if (R.page === "live" && $("realSig")) $("realSig").outerHTML = realSig(L); return;
  }
  if (GO.busy === "go" && n && n.yt === GO.yt) {
    GO.n = !c.took || c.problem ? 0 : !c.recording ? 0 : c.stream !== "sending" ? 1 : n.live ? 3 : 2;
    const late = Date.now() - GO.since;
    if (c.took && c.problem || n.done || !c.took && late > 40000) { GO.busy = ""; GO.stop = c.problem || (n.done ? "The camera has stopped." : WHY.camera); order("/stop"); }
    else if (GO.n === 3 || GO.n === 2 && late > 60000) return isLive(n);
  } else if (!GO.busy && n?.on && c?.took && HK.S.teams.some(t => t.id === n.team && t.matches.some(m => m.id === n.match))) { GO.match = n.team + "/" + n.match; return isLive(n); }   // started on another phone
  const now = JSON.stringify([LIVE?.youtube, c && [c.here, c.battery, c.space, c.trouble], GO.busy, GO.n, GO.stop, liveErr]);
  if (R.page === "live" && now !== drawn && document.activeElement?.id !== "goMatch") { drawn = now; drawGo(); }
}
function isLive(n) {
  const [team, match] = GO.match.split("/"); GO.busy = ""; GO.stop = ""; GO.ok = false;
  HK.S.live = { real:true, team, match, start:n.at, yt:n.yt, vis:HK.S.yt?.vis }; HK.save(); if (R.page === "live") render(); else toast("You are live");
}
function liveOver() {
  const A = onAir(), L = HK.S.live; if (A) Object.assign(A.m, { state:"processing", at:new Date(L.start).toISOString() });
  delete HK.S.live; GO.ending = false; HK.save(); if (R.page === "live" && A) location.hash = `t/${A.t.id}/matches`; else render(); toast("Live ended. The video comes here by itself.");
}
async function realEnd() {
  if (GO.ending || !confirm("End the live stream and the recording?")) return;
  GO.ending = true; $("endLive").textContent = "Ending"; $("endLive").disabled = true;
  const [, err] = await order("/stop"); if (!err) return ask();
  GO.ending = false; toast(err); if ($("endLive")) { $("endLive").textContent = "End live"; $("endLive").disabled = false; }
}
async function realGo() {
  const [team, match] = GO.match.split("/"), t = HK.S.teams.find(x => x.id === team), m = t.matches.find(x => x.id === match), us = `${club().name} ${t.name}`;
  GO.busy = "go"; GO.n = 0; GO.stop = ""; GO.yt = null; GO.since = Date.now(); drawGo();
  const [a, err] = await order("/start", "POST", { title:`${m.home ? us : m.opp} v ${m.home ? m.opp : us}, ${HK.fmtDate(m.at)}`, vis:HK.S.yt.vis, team, match });
  if (!a) { GO.busy = ""; GO.stop = err; drawGo(); return ask(); }
  GO.yt = a.yt; ask();
}
async function connectYT() {
  GO.busy = "yt"; GO.stop = ""; drawGo();
  const [a, err] = await order("/connect", "POST", { back:location.origin + location.pathname });
  if (a) return location.assign(a.url);
  GO.busy = ""; GO.stop = err; drawGo();
}
async function dropYT() {
  if (!confirm("Disconnect this YouTube channel?")) return;
  const [, err] = await order("/connect", "DELETE"); if (err) return toast(err);
  delete HK.S.yt; GO.first = true; HK.save(); ask();
}
function backFromGoogle() {
  const r = new URLSearchParams(location.search).get("youtube"); if (!r) return;
  history.replaceState(null, "", location.pathname + location.hash);
  if (r === "ok") toast("YouTube is connected"); else { GO.stop = { no:"YouTube was not connected. Press the button again and allow it.", nochannel:"This Google account has no YouTube channel. Make one on YouTube first." }[r] || "Google did not finish. Try again."; drawGo(); }
}
function realSteps() {
  const c = LIVE?.camera, y = LIVE?.youtube, here = !!c?.here, bat = c?.battery != null ? `, battery ${c.battery}%` : "";
  return [
    { t:"Camera", ok:here, sum:here ? E(c.trouble) || `Connected${bat}` : "", todo:"Switched on, with internet", body:`<p>Put it on the tripod and switch it on. Turn on the phone hotspot or club Wi-Fi it knows. It shows up here by itself.</p><p class="waiting"><i></i>${LIVE ? "Waiting for your camera" : "Looking for your camera"}</p>` },
    ...GO.first ? [{ t:"YouTube", ok:false, busy:GO.busy === "yt" && "Opening Google", todo:"Only the first time", body:!y ? `<p>Sign in with the Google account of your club's channel. Only the first time. Do it the day before: a new channel can need 24 hours.</p><button class="btn" data-do="yt">${ytMark}Connect YouTube</button>
        <p class="fine">You agree to the <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener">YouTube Terms</a>. We only make and end your live videos. <a href="https://policies.google.com/privacy" target="_blank" rel="noopener">Google privacy</a></p>`
      : `<p><b>${E(y.name)}</b> is connected. ${E(whyText(y.why))}</p><a class="btn" href="https://www.youtube.com/features" target="_blank" rel="noopener">Switch on live at YouTube</a><p class="waiting"><i></i>Checking again every minute</p>` }] : [],
    { t:"Everyone knows", ok:GO.ok, sum:"Both teams and the parents", redo:"notok", todo:"Both teams and the parents", body:`<p>Do both teams and the parents know that the match is filmed and shown live? With players under 16, YouTube wants an adult in the picture.</p><button class="btn" data-do="ok">Yes, they know</button>` }];
}
const realSig = L => { const c = LIVE?.camera, ok = c?.here && c.recording && c.stream === "sending" && !liveErr, wait = !LIVE;
  return `<div class="sig ${ok || wait ? "" : "bad"}" id="realSig"><i></i><span><b>${wait ? "Looking for your camera" : ok ? E(c.trouble) || "Everything is running" : liveErr ? "No internet on this phone" : c?.here ? c.recording ? "Reconnecting" : "The camera is not recording" : "No contact with the camera"}</b><small>${wait ? "One moment" : ok ? `Live and recording${c.battery != null ? `, battery ${c.battery}%` : ""}` : liveErr ? "The camera goes on by itself" : c?.here ? "The camera keeps trying by itself" : "Is the hotspot still on? The camera keeps recording"}</small></span></div>`; };
const realPage = A => A ? `<div class="teamHead"><h1>You are live</h1></div>${liveHero("coach")}` : `<div class="teamHead"><h1>Go live</h1></div><div id="go"></div>`;
// Camera page of a real club: what the camera said last.
function camNow() {
  const c = LIVE?.camera, y = LIVE?.youtube, row = (a, b, t) => `<div class="kv"><span>${a}</span><b>${b}${t ? `<small>${t}</small>` : ""}</b></div>`;
  if (!cloudLink()) return `<div class="state off">Not connected yet</div><p class="mute">Paste the website link below. You do that once.</p>`;
  if (!LIVE) return `<div class="state off">${E(liveErr) || "Looking for your camera"}</div>`;
  return `<div class="state ${c?.here ? "" : "off"}">${!c ? "Waiting for your camera" : c.here ? c.recording ? "Recording" : E(c.trouble) || "Ready to record" : "Switched off, or without internet"}</div>
    ${c ? row("Battery", c.battery != null ? c.battery + "%" : "Not measured", c.here ? "" : "Last time it was on") + row("Space left", c.space != null ? `${Math.floor(c.space / 60)} h ${c.space % 60} min` : "Unknown", "of recording") : ""}
    ${row("YouTube", y ? E(y.name) : "Not connected", y && !y.ready ? E(whyText(y.why)) : "")}`;
}
