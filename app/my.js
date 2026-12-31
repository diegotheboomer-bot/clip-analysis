// Watching public games without an account, like YouTube; signing in, joining a team, starting one, and the plan. For everybody without the iPhone app.
// The address of the accounts server is "server" in phone/content.json, the same as for the app.
{
const $ = i => document.getElementById(i), E = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), q = new URLSearchParams(location.search);
const get = k => { try { return localStorage.getItem(k); } catch { return null; } }, set = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch {} };
const WORDS = { "wrong code": "That code is not right, or it is too old.", "bad email": "That is not an email address.", "too often": "Too many tries. Wait an hour.", invite: "This invitation does not work any more. Ask for a new one.", "other email": "This invitation is for another email address. Sign out and use that one.", "no parents": "This team is for players only.", email: "The email could not be sent. Try again." };
const PLANS = [["starter", "Starter", 5, 29, 290], ["team", "Team", 10, 49, 490], ["club", "Club", 30, 99, 990]];
let base = "", mails = true, gid = "", sells = false, token = get("haukMe"), code = q.get("code") || get("haukInvite") || "", me, feed = [], teams = [], run = false, follows = (get("haukFollows") || "").split(",").filter(Boolean);
if (!/^[0-9a-f]{20,32}$/.test(code)) code = "";
set("haukInvite", code);
const say = t => { $("say").textContent = t; };
async function ask(how, path, body) {
  say("");
  let r;
  try { r = await fetch(base + path, { method: how, headers: { ...(token && { Authorization: "Bearer " + token }), "Content-Type": "application/json" }, body: body && JSON.stringify(body) }); } catch { throw Error("No answer. Check the internet and try again."); }
  const d = await r.json().catch(() => ({}));
  if (r.ok) return d;
  if (r.status === 401 && d.error === "sign in") { token = null; set("haukMe"); enter(); throw Error("Sign in again."); }
  throw Error(WORDS[d.error] ?? "That did not work. Try again.");
}
// one thing at a time: the button waits for its answer, and what goes wrong stands under it
const on = (b, f) => b && (b.onclick = async () => { b.disabled = true; try { await f(); } catch (e) { say(e.message); } b.disabled = false; });
const draw = (h, front) => { document.body.className = front || ""; $("p").innerHTML = h; $("out").textContent = token ? "Sign out" : "Sign in"; $("out").hidden = !token && (!(mails || gid) || !!$("home")); };

async function signed(d) { token = (await ask("POST", "/login", d)).token; set("haukMe", token); await load(); }
// Google's own button, with their logo; it gives a signed note who this is, the server checks it
function google() {
  const show = () => { google.ready ??= (window.google.accounts.id.initialize({ client_id: gid, callback: r => signed({ google: r.credential }).catch(e => say(e.message)) }), true); const g = $("g"); if (g) window.google.accounts.id.renderButton(g, { theme: "outline", size: "large", text: "continue_with", shape: "pill", width: Math.min(400, g.clientWidth) }); };
  if (window.google?.accounts) return show();
  const s = document.createElement("script"); s.src = "https://accounts.google.com/gsi/client"; s.onload = show; s.onerror = () => say("Google did not answer. Try again."); document.head.append(s);
}
function enter(email) {
  const back = `<button class="t" id="home" style="padding:0">Back</button>`, app = code ? `<a class="b gap" href="hauk://join/${code}">Open in the iPhone app</a>` : "";
  if (email) draw(`${back}<h1>Your code</h1><p>We sent it to ${E(email)}. It works for 10 minutes.</p><label for="c">6 numbers</label><input id="c" inputmode="numeric" autocomplete="one-time-code" maxlength="6"><button class="w gap" id="go">Sign in</button><button class="t" id="back">Another email</button>`);
  else if (!mails && !gid) draw(`${back}<h1>${code ? "You are invited" : "Your team on Hauk"}</h1><p>${code ? "Open this link on your iPhone, with the Hauk app." : "Start your team in the Hauk app on an iPhone. It takes a minute."}</p>${app}`, "mid");
  else draw(`${back}<h1>${code ? "You are invited" : run ? "Your team on Hauk" : "Sign in"}</h1><p>${code ? "Sign in to join." : "Use the same account here and in the iPhone app. Then your club and your plan are in both."}</p>${gid ? `<div id="g"></div>` : ""}${mails ? `<label for="m">${gid ? "Or with your email" : "Email"}</label><input id="m" type="email" autocomplete="email" placeholder="name@example.com"><button class="${gid ? "" : "w "}gap" id="go">Send code</button>` : ""}${app}`, "mid");
  if (gid && !email) google();
  on($("go"), async () => {
    if (!email) { const m = $("m").value.trim(); await ask("POST", "/code", { email: m }); return enter(m); }
    await signed({ email, code: $("c").value.trim() });
  });
  on($("back"), () => enter());
  on($("home"), async () => { run = false; if (code) { code = ""; set("haukInvite"); history.replaceState(null, "", location.pathname); } await load(); });
}
async function load() {
  if (token) for (const t of follows) { await ask("PUT", `/teams/${t}/follow`, {}).catch(() => {}); follows = follows.filter(x => x !== t); set("haukFollows", follows.join()); }
  const f = "?f=" + follows.join();
  [me, feed, teams] = await Promise.all([token ? ask("GET", "/me") : { clubs: [] }, ask("GET", "/feed" + f), ask("GET", "/teams" + f)]);
  if (code) return token ? join() : enter();
  if (run) return token ? start() : enter();
  if (q.has("paid")) { say("Thank you. The plan is active in a moment."); q.delete("paid"); history.replaceState(null, "", location.pathname); }
  if (q.get("game")) return only(q.get("game"));
  if (q.get("team")) return side(q.get("team"));
  draw(`<input id="find" type="search" placeholder="Find a team or club" aria-label="Find a team or club" style="margin-top:24px"><div id="hits"></div><div id="all">${teams.length ? `<h2>Teams you follow</h2>${sides(teams)}` : ""}${lives()}${me.clubs.map(club).join("")}`
    + (me.clubs.length ? "" : more()) + `</div>`, "front");
  for (const b of document.querySelectorAll("[data-run]")) on(b, async () => { run = true; await load(); });
  let n = 0;
  $("find").oninput = async () => {
    const w = $("find").value.trim(), k = ++n; $("all").hidden = w.length > 1; if (w.length < 2) return void ($("hits").innerHTML = "");
    await new Promise(r => setTimeout(r, 250)); if (k !== n) return;
    const l = await ask("GET", "/teams" + f + "&q=" + encodeURIComponent(w)).catch(e => (say(e.message), [])); if (k !== n) return;
    $("hits").innerHTML = l.length ? `<h2>Teams</h2>${sides(l)}` : `<p style="margin-top:28px">No team with that name. Only teams that show their games to everyone are here.</p>`; wire();
  };
  wire();
}
function wire(again = load) {
  for (const b of document.querySelectorAll("[data-t]")) on(b, () => { q.set("team", b.dataset.t); history.pushState(null, "", "?" + q); return side(b.dataset.t); });
  for (const b of document.querySelectorAll("[data-f]")) on(b, async () => {
    const t = b.dataset.f, no = b.dataset.on === "1";
    if (token) await ask(no ? "DELETE" : "PUT", `/teams/${t}/follow`, no ? undefined : {}); else { follows = follows.filter(x => x !== t); if (!no) follows.push(t); set("haukFollows", follows.join()); }
    await again();
  });
  for (const b of document.querySelectorAll("[data-m]")) on(b, () => watch(b.dataset.m, b.dataset.h, again));
  for (const b of document.querySelectorAll("[data-air]")) on(b, () => live(b.dataset.air, b.dataset.h, again));
  for (const b of document.querySelectorAll("[data-pay]")) on(b, async () => { const [c, plan, y] = b.dataset.pay.split(" "); location.href = (await ask("POST", `/clubs/${c}/pay`, { plan, year: y === "1" })).url; });
}
const sides = l => `<div class="g">${l.map(t => `<button class="r" data-t="${E(t.id)}"><span>${E(t.club)}<small>${E(t.name)}</small></span></button>`).join("")}</div>`;
const heart = (id, on, css = "") => `<button data-f="${E(id)}" data-on="${on ? 1 : 0}" class="${on ? "" : "w"}" style="${css}">${on ? "Following" : "Follow"}</button>`;
// the page of a team: all its games
async function side(id) {
  let t; try { t = await ask("GET", `/teams/${encodeURIComponent(id)}/page?f=${follows.join()}`); } catch (e) { q.delete("team"); history.replaceState(null, "", location.pathname); await load(); return say("This team page is not open."); }
  const live = t.games.filter(m => m.live), old = t.games.filter(m => !m.live);
  draw(`<button class="t" id="back" style="padding:0">Back</button><h1>${E(t.club)}</h1><p>${E(t.name)}, ${t.games.length === 1 ? "1 game" : t.games.length + " games"}</p>${t.mine ? "" : `<div class="gap">${heart(t.id, t.following)}</div>`}${live.length ? "<h2>Live now</h2>" + live.map(m => card(m, true)).join("") : ""}${old.length ? `<h2>All games</h2><div class="g">${old.map(past).join("")}</div>` : ""}${t.games.length ? "" : `<p style="margin-top:28px">No games yet.</p>`}`);
  on($("back"), () => { q.delete("team"); history.replaceState(null, "", location.pathname); return load(); });
  wire(() => side(id));
}
// a private link: one game, and nothing else of the club
async function only(key) {
  let x; try { x = await ask("GET", "/shared/" + encodeURIComponent(key)); } catch { draw(`<h1>This link does not work any more</h1><p>Ask your team for a new one.</p><button class="gap" id="back">See other games</button>`); return void on($("back"), leave); }
  const m = x.game, again = () => only(key);
  if (m?.live && m.air) return live(m.id, name(m), null, key);
  if (m?.films && !m.live) return watch(m.id, name(m), null, key);
  if (m) draw(`<h1>${E(name(m))}</h1><p>${E(m.teamName)}</p><a class="b w gap" href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener">Watch${m.live ? " live" : ""} on YouTube</a>`);
  else {
    draw(`<h1>${E(name(x.soon))}</h1><p>${E(x.soon.teamName)}</p><p class="gap" style="color:#fff">${x.soon.done ? "There is no video of this match." : `Starts ${day(x.soon.at)}, ${new Date(x.soon.at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}. This page opens the live picture by itself.`}</p><i id="wait"></i>`);
    if (!x.soon.done) setTimeout(() => $("wait") && again().catch(() => {}), 20000);
  }
}
const leave = () => { q.delete("game"); history.replaceState(null, "", location.pathname); return load(); };
// the eye with how many watch. "who" is a random number of this browser, not a person
const eye = n => n ? `<span class="eye"><svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M12 4.5C6.4 4.5 2.3 8.4.8 12c1.5 3.600 5.600 7.500 11.200 7.500S21.700 15.600 23.200 12C21.700 8.400 17.600 4.500 12 4.500Zm0 12.200a4.700 4.700 0 1 1 0-9.400 4.700 4.700 0 0 1 0 9.400Zm0-2.400a2.300 2.300 0 1 0 0-4.600 2.300 2.300 0 0 0 0 4.600Z"/></svg>${Intl.NumberFormat("en", { notation: "compact" }).format(n)}<em> views</em></span>` : "";
let who = get("haukWho"); if (!/^[0-9a-f]{32}$/.test(who || "")) { who = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, "0")).join(""); set("haukWho", who); }
function seen(id, key, now) {
  const v = document.querySelector("video"), tell = async () => { if (!v?.isConnected) return clearInterval(t); if (document.hidden && v.paused) return; try { const r = await fetch(`${base}/matches/${id}/seen${key ? "?k=" + key : ""}`, { method: "POST", headers: { ...(token && { Authorization: "Bearer " + token }), "Content-Type": "application/json" }, body: JSON.stringify({ who }) }), d = await r.json(); if (r.ok && $("eyes")) $("eyes").innerHTML = eye(now ? d.now : d.all); } catch {} };
  const t = setInterval(tell, 30000); tell();
}
// a new team: two names, one choice, done
function start() {
  let all = false;
  draw(`<button class="t" id="back" style="padding:0">Back</button><h1>Your team</h1><label for="c">Name of the club</label><input id="c" maxlength="60" placeholder="For example Northvale FC"><label for="n">Name of the team</label><input id="n" maxlength="40" placeholder="For example First team or U13"><h2>Who can watch your games?</h2><div class="two"><button data-a="0" aria-pressed="true">Only the team</button><button data-a="1" aria-pressed="false">Everyone</button></div><p class="gap">You can change this at any time. For children, ask the parents before you choose Everyone.</p><button class="w" id="go" style="margin-top:28px">Start</button>`);
  for (const b of document.querySelectorAll("[data-a]")) b.onclick = () => { all = b.dataset.a === "1"; for (const x of document.querySelectorAll("[data-a]")) x.setAttribute("aria-pressed", x === b); };
  on($("back"), () => { run = false; return load(); });
  on($("go"), async () => {
    const c = $("c").value.trim(), n = $("n").value.trim(); if (!c || !n) throw Error("Give the club and the team a name.");
    const id = (await ask("POST", "/clubs", { name: c })).id; run = false;
    await ask("PUT", "/teams/" + crypto.randomUUID(), { club: id, name: n, parents: true, first: true, open: all }); await load(); say("Your team is ready. Film and invite people with the iPhone app Hauk.");
  });
}
const day = t => new Date(t).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "short" }), score = m => m.us == null || m.them == null ? "" : `${m.us}–${m.them}`;
// live games first, the own and followed teams before every club that shows its games to everybody (the server sorts them)
const name = m => m.home ? `${m.club} – ${m.opp}` : `${m.opp} – ${m.club}`, goals = m => m.home || m.us == null ? score(m) : `${m.them}–${m.us}`;
const card = (m, own) => `<div class="live"><button class="r" data-t="${E(m.team)}"><span>${m.live ? "<i></i>" : ""}${E(name(m))}<small>${E(m.teamName)}${m.live ? "" : ", " + day(m.at)}</small>${eye(m.live ? m.now : m.views)}</span><b>${goals(m)}</b></button><div class="${m.mine || own ? "" : "two"} gap">${m.live && m.air ? `<button class="w" data-air="${E(m.id)}" data-h="${E(name(m))}" style="border-radius:12px">Watch live</button>` : m.films && !m.live ? `<button class="w" data-m="${E(m.id)}" data-h="${E(name(m))}" style="border-radius:12px">Watch</button>` : `<a class="b w" href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener">Watch${m.live ? " live" : ""}</a>`}${m.mine || own ? "" : heart(m.team, m.following, m.following ? "border-radius:12px" : "border-radius:12px;background:var(--card2);color:#fff")}</div></div>`;
// for who has no team yet: what it does, and how to start
const more = () => `<h2 class="big">Film your own team</h2><div class="pics">${[["last2", "Film the whole game", "With your iPhone today, with the Hauk camera later."], ["n2", "Go live on YouTube", "Everybody who cannot come watches from home."], ["n3", "Keep every game", "In one place for players and supporters."]].map(([i, t, p]) => `<div><img src="shop/${i}.webp" alt="" loading="lazy" width="800" height="450">${i === "n2" ? "<i>Live</i>" : ""}<b>${t}</b><p>${p}</p></div>`).join("")}</div>
  <h2 class="big">How to start</h2><ol class="g">${(gid ? ["Sign in here with Google and name your team", sells ? "Choose a plan" : "Plans open soon, until then it is free to look around", "Open Hauk on your iPhone and use the same Google account"] : ["Open Hauk on your iPhone", "Sign in with Google", "Give your team a name"]).map((t, i) => `<li class="r"><b>${i + 1}</b><span>${t}</span></li>`).join("")}</ol>
  <button data-run class="w gap">I run a team</button><p class="gap">Player, family or friend? Tap the link your coach sent you.</p>`;
// the plan goes with the account: the same Google account in the app, nothing to type
const inApp = () => `<h2>Now in the app</h2><ol class="g">${["Open Hauk on your iPhone", "Tap “I have an account or a plan”", `Continue with Google as ${E(me.email)}`].map((t, i) => `<li class="r"><b>${i + 1}</b><span>${t}</span></li>`).join("")}</ol><p class="gap">Your club and your plan are there by themselves.</p>`;
const past = m => { const i = `<span>${E(m.opp)}<small>${day(m.at)}, ${m.home ? "home" : "away"}</small>${eye(m.views)}</span><b>${score(m)}</b>`; return m.films ? `<button class="r" data-m="${E(m.id)}" data-h="${E(name(m))}">${i}</button>` : `<a class="b r" href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener">${i}</a>`; };
const lives = () => [["Live from your teams", feed.filter(m => m.live && m.following)], ["Live now", feed.filter(m => m.live && !m.following)], ["Latest from your teams", feed.filter(m => !m.live && m.following && !m.mine)], ["New games", feed.filter(m => !m.live && !m.following)]].filter(x => x[1].length).map(([t, l]) => `<h2>${t}</h2>` + l.map(m => card(m)).join("")).join("") || (me.clubs.length ? "" : `<p style="margin-top:28px">No games yet. They show up here by themselves.</p>`);
function club(c) {
  return `<h1 style="margin-top:44px">${E(c.name)}</h1>` + c.teams.map(t => {
    if (t.waiting) return `<h2>${E(t.name)}</h2><p>A coach still has to let you in.</p>`;
    const next = t.matches.filter(m => !m.done && !m.live && m.at > Date.now() - 72e5).sort((a, b) => a.at - b.at).slice(0, 3), past = t.matches.filter(m => m.done);
    const tube = m => `href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener"`;
    return (c.teams.length > 1 ? `<h2>${E(t.name)}</h2>` : `<p>${E(t.name)}</p>`)
      + (next.length ? `<h2>Coming up</h2><div class="g">${next.map(m => `<div class="r"><span>${E(m.opp)}<small>${day(m.at)}, ${m.home ? "home" : "away"}</small></span><span>${new Date(m.at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}</span></div>`).join("")}</div>` : "")
      + (past.length ? `<h2>Results</h2><div class="g">${past.map(m => { const i = `<span>${E(m.opp)}<small>${day(m.at)}${m.films || m.yt ? "" : ", no video"}</small>${eye(m.views)}</span><b>${score(m)}</b>`; return m.films ? `<button class="r" data-m="${E(m.id)}" data-h="${E(m.opp)}">${i}</button>` : m.yt ? `<a class="b r" ${tube(m)}>${i}</a>` : `<div class="r">${i}</div>`; }).join("")}</div>` : "")
      + (t.matches.length ? "" : `<p class="gap">No matches yet.</p>`);
  }).join("") + (c.admin ? plan(c) : "");
}
function plan(c) {
  if (c.games) return `<h2>Plan</h2><div class="g"><div class="r"><span>Games this month</span><b>${c.used} of ${c.games}</b></div></div><button class="gap" data-pay="${E(c.id)} ${E(c.plan)} 0">Change plan, bills and ending it</button>` + inApp();
  if (!sells) return `<h2>Plan</h2><p>Plans open soon. Live on YouTube already works without one.</p>` + inApp();
  return `<h2>Choose a plan</h2><p>Recordings are kept for the whole team as long as there is a plan. Live on YouTube is included. Prices without VAT.</p><div class="g gap">${PLANS.map(([k, n, g, m, y]) => `<div style="padding-block:16px"><div class="r" style="min-height:52px"><span>${n}<small>${g} games a month</small></span></div><div class="two"><button data-pay="${E(c.id)} ${k} 0" style="border-radius:12px">€${m} a month</button><button data-pay="${E(c.id)} ${k} 1" style="border-radius:12px">€${y} a year</button></div></div>`).join("")}</div>`;
}
// Safari plays our pieces by itself, the other browsers with hls.js, which is only loaded when somebody needs it
let hls;
async function play(v, url) {
  if (!/\.m3u8$/.test(url)) return void (v.src = url);
  if (!window.Hls && !(v.canPlayType("application/vnd.apple.mpegurl") && !window.MediaSource)) await new Promise((ok, bad) => { const s = document.createElement("script"); s.src = "hls.js"; s.onload = ok; s.onerror = () => bad(Error("No answer. Check the internet and try again.")); document.head.append(s); });
  if (!window.Hls?.isSupported()) return void (v.src = url);
  hls?.destroy(); hls = new window.Hls({ liveSyncDurationCount: 3, maxBufferLength: 30, backBufferLength: 60, manifestLoadPolicy: { default: { maxTimeToFirstByteMs: 10000, maxLoadTimeMs: 20000, timeoutRetry: { maxNumRetry: 99, retryDelayMs: 1000, maxRetryDelayMs: 5000 }, errorRetry: { maxNumRetry: 99, retryDelayMs: 1000, maxRetryDelayMs: 5000 } } } });
  hls.on("hlsError", (_, e) => { if (e.fatal) e.type === "mediaError" ? hls.recoverMediaError() : hls.startLoad(); });
  hls.loadSource(url); hls.attachMedia(v);
}
// A live match: the picture, and beside it only "back to live" when somebody fell behind
async function live(id, title, back, key) {
  const a = await ask("GET", `/matches/${id}/air${key ? "?k=" + key : ""}`);
  draw(`<button class="t" id="back" style="padding:0">${back ? "Back" : "More games"}</button><h1>${E(title)}</h1><video id="v" controls playsinline autoplay></video><div class="line gap"><p id="how" role="status">Live</p><span id="eyes"></span></div><button class="w gap" id="now" hidden>Back to live</button>`);
  const v = $("v"), end = () => v.seekable.length ? v.seekable.end(v.seekable.length - 1) : 0;
  let over = false, last = 0;
  const t = setInterval(async () => {
    if (!v.isConnected) { clearInterval(t); hls?.destroy(); hls = null; return; }
    if (Number.isFinite(v.duration) && v.duration > 0 && hls?.levels?.[0]?.details?.live !== true) over = true;
    const e = end(); if (e > last + .1) { last = e; live.at = Date.now(); }
    const still = !over && last && Date.now() - live.at > 16000, behind = !over && end() - v.currentTime > 30;
    $("how").textContent = over ? "The match is over. You can watch it again." : !last ? "Connecting" : still ? "The camera has no internet right now. It goes on by itself." : behind ? "You are behind the live picture" : v.paused ? "Paused" : v.readyState < 3 ? "Loading" : "Live";
    $("how").classList.toggle("onair", $("how").textContent === "Live");
    $("now").hidden = !behind;
  }, 1000);
  on($("now"), () => { v.currentTime = Math.max(0, end() - 10); return v.play(); });
  on($("back"), back ?? leave); seen(id, key, true);
  await play(v, a.url);
  v.play().catch(() => { v.muted = true; v.play().catch(() => {}); });      // a browser may refuse sound before somebody touched the page
}
async function watch(id, title, back, key) {
  const l = await ask("GET", `/matches/${id}/films${key ? "?k=" + key : ""}`);
  draw(`<button class="t" id="back" style="padding:0">${back ? "Back" : "More games"}</button><h1>${E(title)}</h1><span id="eyes"></span>${l.map(f => `<video controls playsinline preload="metadata" ></video>`).join("") || "<p>There is no video of this match.</p>"}`);
  l.forEach((f, i) => play(document.querySelectorAll("video")[i], f.url));
  if (l.length) seen(id, key, false);
  on($("back"), back ?? leave);
}
async function join() {
  let i;
  const done = () => { code = ""; set("haukInvite"); history.replaceState(null, "", location.pathname); };
  try { i = await ask("GET", "/invites/" + code); } catch (e) { done(); await load(); return say(e.message); }
  let role = i.parents ? "parent" : "player";
  const show = () => {
    draw(`<h1>${E(i.team ?? i.club)}</h1><p>${i.role ? `You are invited as ${i.role === "admin" ? "club admin" : "coach"}.` : E(i.club)}</p>` + (i.role ? "" : `${i.parents ? `<h2>I am</h2><div class="two"><button data-r="parent" aria-pressed="${role === "parent"}">Supporter</button><button data-r="player" aria-pressed="${role === "player"}">Player</button></div>` : ""}`) + `<button class="w" id="go" style="margin-top:28px">Join</button>`);
    for (const b of document.querySelectorAll("[data-r]")) b.onclick = () => { role = b.dataset.r; show(); };
    on($("go"), async () => { await ask("POST", "/join", i.role ? { code } : { code, role }); done(); await load(); });
  };
  show();
}
on($("out"), async () => { if (!token) return enter(); try { await ask("POST", "/logout"); } finally { token = null; set("haukMe"); await load(); } });
addEventListener("popstate", () => { const t = new URLSearchParams(location.search).get("team"); t ? q.set("team", t) : q.delete("team"); load().catch(e => say(e.message)); });
(async () => {
  const local = ["localhost", "127.0.0.1"].includes(location.hostname);
  try { const c = await (await fetch("phone/content.json", { cache: "no-cache" })).json(), own = local && q.get("server"); base = own || c.server || ""; mails = !!own && !q.has("nomail") || c.email !== false; gid = c.googleWeb || ""; sells = !!own || !!c.sells; } catch {}
  if (!base) return draw(`<h1>Club accounts are not open yet</h1><p>This page starts to work when our accounts server is switched on. Until then you can look around in the <a href="phone.html" style="color:#fff">sample club</a>.</p>`);
  try { await load(); } catch (e) { say(e.message); }
})();
}
