// Go live: camera, internet, YouTube, start. After that it just rolls until the coach ends it: no score to keep, no half-time button, nothing to mark.
// Demo: nothing is sent. The steps, speeds and sizes follow the real parts (hardware/production/arc_slim/PARTS.md) and YouTube's encoder page.
const STREAM = [{ need:7.5, rate:6, name:"1080p" }, { need:4.5, rate:3.5, name:"720p" }];   // Mbit/s; YouTube's minimum is 5 for 1080p30 and 3 for 720p30
const NETS = { phone:{ label:"Phone hotspot", ssid:"Alex’s phone", up:11.2 }, club:{ label:"Club Wi-Fi", ssid:"Northvale-Clubhouse", up:5.8 } };
const ytMark = '<svg class="yt" width="26" height="19" viewBox="0 0 26 19" aria-hidden="true"><rect width="26" height="19" rx="5" fill="#f03"/><path d="M10.4 5.4 17.6 9.5l-7.2 4.1Z" fill="#fff"/></svg>';
const quality = net => STREAM.find(q => net && net.up >= q.need);
const nextMatches = () => HK.S.teams.flatMap(t => t.matches.filter(m => m.state === "next").map(m => ({ t, m }))).sort((a, b) => a.m.at.localeCompare(b.m.at));
const onAir = () => { const L = HK.S.live, t = L && HK.S.teams.find(x => x.id === L.team), m = t && t.matches.find(x => x.id === L.match); return m ? { L, t, m } : null; };
const liveClock = L => { const s = Math.max(0, Math.floor((Date.now() - L.start) / 1000)); return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const GO = { match:null, cam:"off", net:null, ok:false, busy:"", lost:false };
const goButton = () => !onAir() && !nextMatches().length ? "" : onAir() ? `<button class="btn onair" onclick="location.hash='live'">On air</button>` : `<button class="btn main" onclick="location.hash='live'">Go live</button>`;

// ---- what everybody sees ----
// A real YouTube link can be pasted while on air. Its video id travels in the shared link, so visitors see the real stream without any server of ours.
const ytId = s => (String(s).match(/(?:[?&]v=|live\/|youtu\.be\/|embed\/)([\w-]{11})/) || [])[1] || "";
const ytFrame = id => `<iframe src="https://www.youtube-nocookie.com/embed/${id}?autoplay=1&mute=1&playsinline=1" title="The match on YouTube" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
const ytOpen = id => `<a class="btn" href="https://www.youtube.com/watch?v=${id}" target="_blank" rel="noopener">YouTube</a>`;
function liveHero(page) {
  const A = onAir(); if (!A) return !R.yt ? "" : `<section class="air fan1" aria-label="Watch the match"><div class="liveVid">${ytFrame(R.yt)}</div><div class="airSide"><h2>${E(club().name)}</h2><p>${E(HK.team(R.team).name)}</p><p>Watch here, no account needed.</p>${ytOpen(R.yt)}</div></section>`;
  const { L, t, m } = A, us = { n:club().name, k:t.kit }, them = { n:m.opp, k:m.oppKit };
  return `<section class="air ${page === "coach" ? "coach" : "fan1"}" aria-label="Live now">
    <div class="liveVid">${L.yt ? ytFrame(L.yt) : `<video src="../watch/v2/follow_003.mp4" poster="shop/last2.webp?v=92" muted loop autoplay playsinline></video><span class="onv"><i>LIVE</i><time data-clock>${liveClock(L)}</time></span>`}
      ${GO.lost ? `<div class="lostNote"><b>Signal lost at the pitch</b><span>The picture comes back by itself. The camera is still recording.</span></div>` : ""}</div>
    <div class="airSide"><div class="duel">${(m.home ? [us, them] : [them, us]).map(x => `<span>${HK.crest(x.n, x.k, 44)}<b class="cut">${E(x.n)}</b></span>`).join("")}</div><p>${[t.name, m.comp].filter(Boolean).map(E).join(", ")}</p>
      ${page === "coach" ? `<div class="sig ${GO.lost ? "bad" : ""}"><i></i><span><b>${GO.lost ? "Reconnecting" : "Everything is running"}</b><small>${GO.lost ? "Move the hotspot closer to the camera" : `${STREAM.find(x => x.name === L.q).name} live, 4K recording, ${E(L.net.toLowerCase())}`}</small></span></div>
        <p class="calm">Leave it running, breaks included. Nothing to press until the match is over.</p><button class="btn wide" onclick="shareLive()">Share the link</button><button class="btn wide stop" id="endLive">End live</button>`
      : `<button class="btn wide" onclick="shareLive()">Share</button>${page === true ? L.yt ? ytOpen(L.yt) : "" : `<a class="btn wide" href="#live">Manage</a>`}`}</div></section>`;
}
function shareLive() {
  share(clubURL(onAir().t, onAir().L.yt));
}

// ---- the coach's page ----
function livePage() {
  const A = onAir();
  if (!A) return `<div class="teamHead"><h1>Go live</h1></div><div class="ready" id="goSteps"></div><section class="startBar" id="goSide"></section>
    <footer>Demo: no camera or YouTube channel is contacted. The live software runs on test recordings, not yet on the new camera.</footer>`;
  return `<div class="teamHead"><h1>You are live</h1></div>${liveHero("coach")}
    <details class="more2"><summary>${A.L.yt ? "Change the YouTube link" : "Show my real YouTube stream here"}</summary><div class="ytRow"><input id="ytLink" value="${A.L.yt ? "https://youtu.be/" + A.L.yt : ""}" placeholder="https://youtube.com/live/..." aria-label="YouTube link" inputmode="url"><button class="btn" id="ytSet">Show it</button></div></details>
    <footer><span>Demo. <button class="textBtn" id="lose">${GO.lost ? "Bring the signal back" : "Try what happens when the signal drops"}</button></span></footer>`;
}
// Three things must be ready. Each is one card with one thing to do; a ready card turns into a tick.
const readyCard = (n, ic, title, done, sum, body, off) => `<section class="rd ${done ? "done" : ""} ${off ? "off" : ""}"><header><i>${icon(done ? "check" : ic, 26)}</i><span><h2>${title}</h2><small class="cut">${done ? sum : `Step ${n} of 3`}</small></span></header><div>${body}</div></section>`;
function drawGo() {
  if (!$("goSteps")) return;
  const list = nextMatches(), S = HK.S; GO.match ||= list[0] && list[0].t.id + "/" + list[0].m.id;
  const pick = list.find(x => x.t.id + "/" + x.m.id === GO.match), cam = GO.cam === "on", net = cam && GO.net, q = quality(net), yt = S.yt, wait = t => `<p class="waiting"><i></i>${t}</p>`;
  $("goSteps").innerHTML = readyCard(1, "camera", "Camera", cam, "Connected", GO.busy === "cam" ? wait("Looking for your camera") : cam ? `<p>Battery 100%. Room for about 2 hours.</p>` :
      `<p>Put it on the tripod, lenses to the pitch. Press the button on top and wait for the blue ring.</p><button class="btn main wide" data-do="cam">The ring is blue</button>`) +
    readyCard(2, "wifi", "Internet", !!q, net ? E(net.label) : "", GO.busy === "net" ? wait("Testing the upload speed") : q ? `<p>Good for ${q.name} live.</p><button class="btn wide" data-do="netoff">Change</button>` :
      `<p>${net ? "Too slow for live. Try the other one." : "Which internet is at the pitch? Keep the phone near the tripod."}</p><div class="yn wide2">${Object.entries(NETS).map(([k, n]) => `<button class="btn" data-net="${k}">${n.label}</button>`).join("")}</div>`, !cam) +
    readyCard(3, "play", "YouTube", !!yt, yt ? E(yt.name) : "", GO.busy === "yt" ? wait("Waiting for you in the Google window") : yt ?
      `<div class="chips two2">${[["unlisted", "Only with the link"], ["public", "Everyone"]].map(([k, l]) => `<button data-vis="${k}" aria-pressed="${yt.vis === k}">${l}</button>`).join("")}</div><button class="textBtn" data-do="ytoff">Use another channel</button>` :
      `<p>Once only. A new channel can need 24 hours before its first live, so do this the day before.</p><button class="btn wide" data-do="yt">${ytMark}Connect YouTube</button>`);
  const miss = !pick ? "Add the match first" : !cam ? "Connect the camera first" : !q ? "Choose the internet" : !yt ? "Connect YouTube" : !GO.ok ? "Tick the box to start" : "";
  $("goSide").innerHTML = GO.busy === "go" ? `<ul class="starting">${["Camera is recording", "Sending the video", "YouTube is receiving it", "On your club page"].map((x, i) => `<li class="${i < GO.n ? "ok" : i === GO.n ? "now" : ""}"><i>${i < GO.n ? icon("check", 13) : ""}</i>${x}</li>`).join("")}</ul>` :
    `<div class="which">${pick ? `${HK.crest(pick.m.opp, pick.m.oppKit, 48)}<label><span>Match</span><select id="goMatch" aria-label="Match">${list.map(x => `<option value="${x.t.id}/${x.m.id}" ${x === pick ? "selected" : ""}>${E(x.t.name)} v ${E(x.m.opp)}, ${HK.fmtDate(x.m.at)}</option>`).join("")}</select></label>` : `<button class="btn" onclick="newMatch()">Add match</button>`}</div>
     <label class="agree"><input type="checkbox" id="agree" ${GO.ok ? "checked" : ""}><span>Both teams${pick && pick.t.halves < 45 ? " and the parents" : ""} know the match is filmed and shown live.</span></label>
     <button class="btn main big" data-do="go" ${miss ? "disabled" : ""}>${miss || "Go live"}</button>`;
}
const later = (busy, ms, then) => { GO.busy = busy; drawGo(); setTimeout(() => { if (GO.busy !== busy) return; GO.busy = ""; then(); HK.save(); drawGo(); }, ms); };
function goLiveNow() {
  GO.busy = "go"; GO.n = 0; drawGo();
  const next = () => { if (GO.busy !== "go") return; GO.n++; if (GO.n < 4) { drawGo(); return setTimeout(next, 900); }
    const [team, match] = GO.match.split("/"); GO.busy = ""; GO.lost = GO.ok = false;
    HK.S.live = { team, match, start:Date.now(), q:quality(GO.net).name, net:GO.net.label, vis:HK.S.yt.vis }; HK.save(); if (R.page === "live") render(); else toast("You are live"); };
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
  drawGo();
  const go = e => { const b = e.target.closest("[data-do],[data-net],[data-vis]"); if (!b) return; const a = b.dataset.do;
    if (b.dataset.net) return later("net", 1500, () => { GO.net = NETS[b.dataset.net]; });
    if (b.dataset.vis) { HK.S.yt.vis = b.dataset.vis; HK.save(); drawGo(); }
    if (a === "cam") later("cam", 1200, () => { GO.cam = "on"; });
    if (a === "netoff") { GO.net = null; drawGo(); }
    if (a === "yt") later("yt", 1500, () => { HK.S.yt = { name:club().name, vis:"unlisted" }; });
    if (a === "ytoff") { delete HK.S.yt; HK.save(); drawGo(); }
    if (a === "go") goLiveNow(); };
  $("goSteps").onclick = $("goSide").onclick = go;
  $("goSide").onchange = e => { if (e.target.id === "goMatch") { GO.match = e.target.value; GO.ok = false; drawGo(); }
    if (e.target.id === "agree") { GO.ok = e.target.checked; drawGo(); $("agree").focus(); } };
}
