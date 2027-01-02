// The website for everybody: watch games without an account, or manage a club. The same server and the same look as the iPhone app.
// Filming and going live are in the app; everything else of a club works here too.
// The address of the accounts server is "server" in phone/content.json, the same as for the app.
{
const $ = i => document.getElementById(i), E = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), q = new URLSearchParams(location.search);
const get = k => { try { return localStorage.getItem(k); } catch { return null; } }, set = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch {} };
const WORDS = { "wrong code": "That code is not right, or it is too old.", "bad email": "That is not an email address.", "too often": "Too many tries. Wait an hour.", invite: "This invitation does not work any more. Ask for a new one.", "other email": "This invitation is for another email address. Sign out and use that one.", "no parents": "This team is for players only.", "last admin": "You are the only admin. Make somebody else admin first.", email: "The email could not be sent. Try again." };
const PLANS = [["starter", "Starter", 5, 29, 290], ["team", "Team", 10, 49, 490], ["club", "Club", 30, 99, 990]];
let base = "", mails = true, gid = "", sells = false, token = get("haukMe"), code = q.get("code") || get("haukInvite") || "", me, feed = [], teams = [], follows = (get("haukFollows") || "").split(",").filter(Boolean);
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
const on = (b, f) => b && (b.onclick = async e => { e?.preventDefault(); b.disabled = true; try { await f(); } catch (x) { say(x.message); } b.disabled = false; });
const all = (s, f, el = document) => { for (const b of el.querySelectorAll(s)) f(b); };
const draw = (h, css = "") => { document.body.className = css; $("p").innerHTML = h; $("out").hidden = !token; all("#nav a", a => a.toggleAttribute("aria-current", a.dataset.go === (q.get("p") || (css === "first" ? "" : "watch")))); document.title = ($("p").querySelector("h1")?.textContent || "Watch") + " · Hauk"; };
const go = p => { for (const k of ["p", "team", "game"]) q.delete(k); if (p) q.set("p", p); history.pushState(null, "", p ? "?" + q : location.pathname); scrollTo(0, 0); return load(); };
const ICON = { play: '<path d="M7 4.5v15l12.500-7.500z"/>', club: '<path d="M12 2.500 4 5.300v6.200c0 5 3.300 8.700 8 10.500 4.700-1.800 8-5.500 8-10.500V5.300z"/>', find: '<path fill="none" stroke="currentColor" stroke-width="2.400" stroke-linecap="round" d="M10.500 4a6.500 6.500 0 1 1 0 13 6.500 6.500 0 0 1 0-13Zm5 11.500L20.500 20.500"/>', back: '<path fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" d="M14.500 5 8 12l6.500 7"/>', plus: '<path fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" d="M12 5v14M5 12h14"/>', x: '<path fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" d="m6 6 12 12M18 6 6 18"/>', next: '<path fill="none" stroke="#a8a39c" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round" d="m9 5 7 7-7 7"/>' };
const icon = (n, s = 24) => `<svg viewBox="0 0 24 24" width="${s}" height="${s}" fill="currentColor" aria-hidden="true">${ICON[n]}</svg>`;
const COLOURS = ["#fff", "#d6263d", "#1f5ebf", "#2e9e5c", "#f2c230", "#7a40a1"];
const shield = (n, c, big) => `<span class="shield${big ? " l" : ""}" style="color:${c === 0 || c === 4 ? "#000" : "#fff"}" aria-hidden="true"><svg viewBox="4 2 16 20.500" preserveAspectRatio="none" fill="${COLOURS[c] ?? "#58585e"}">${ICON.club}</svg>${E(String(n).split(/\s+/).slice(0, 3).map(w => w[0]).join("").toUpperCase())}</span>`;
const bar = (t, side = "") => `<div class="head"><h1>${t}</h1>${side}</div>`, back = (w = "Back") => `<button class="x" id="back" aria-label="${w}">${icon("back", 20)}</button>`, bar2 = t => `<div class="head">${back()}<h1>${t}</h1></div>`, none = (a, b) => `<div class="empty"><b>${a}</b><p>${b}</p></div>`;

async function signed(d) { token = (await ask("POST", "/login", d)).token; set("haukMe", token); await load(); }
// Google's own button, with their logo; it gives a signed note who this is, the server checks it
function google() {
  const show = () => { google.ready ??= (window.google.accounts.id.initialize({ client_id: gid, callback: r => signed({ google: r.credential }).catch(e => say(e.message)) }), true); const g = $("g"); if (g) window.google.accounts.id.renderButton(g, { theme: "outline", size: "large", text: "continue_with", shape: "pill", width: Math.min(400, g.clientWidth) }); };
  if (window.google?.accounts) return show();
  const s = document.createElement("script"); s.src = "https://accounts.google.com/gsi/client"; s.onload = show; s.onerror = () => say("Google did not answer. Try again."); document.head.append(s);
}
// ---- first page: two ways in, and below them what is on now
async function first(f) {
  feed = await ask("GET", "/feed" + f).catch(() => []);
  draw(`<div id="start"><div class="say"><h1>Your games,<br>live and saved</h1><p>Watch any public game for free, or manage your club’s matches, players and people.</p></div><div class="cam"><img src="startcam.webp" width="1470" height="757" alt="The Hauk camera"></div><div class="pair"><button class="w" data-p="watch">Watch games</button><button data-p="club">Manage my club</button></div></div>${feed.length ? lives(feed) : ""}`, "first");
  all("[data-p]", b => on(b, () => go(b.dataset.p))); wire();
}
function enter(email) {
  const app = code ? `<a class="b gap" href="hauk://join/${code}">Open in the iPhone app</a>` : "";
  if (email) draw(`<div class="slim">${bar2("Your code")}<p>We sent it to ${E(email)}. It works for 10 minutes.</p><label for="c">6 numbers</label><input id="c" inputmode="numeric" autocomplete="one-time-code" maxlength="6"><button class="w gap" id="go">Sign in</button></div>`);
  else if (!mails && !gid) draw(`<div class="slim">${bar2(code ? "You are invited" : "My club")}<p>${code ? "Open this link on your iPhone, with the Hauk app." : "Signing in on the website opens soon. Until then you manage your club in the Hauk app on an iPhone."}</p>${app}${code ? "" : `<a class="b w" style="margin-top:26px" href="dashboard.html">Look around in a sample club</a>`}</div>`);
  else draw(`<div class="slim">${bar2(code ? "You are invited" : "My club")}<p>${code ? "Sign in to join." : "Sign in with the same account as in the iPhone app. New here? Then you start your club next."}</p>${gid ? `<div id="g"></div>` : ""}${mails ? `<label for="m">${gid ? "Or with your email" : "Email"}</label><input id="m" type="email" autocomplete="email" placeholder="name@example.com"><button class="${gid ? "" : "w "}gap" id="go">Send code</button>` : ""}${app}${code ? "" : `<a class="t b" style="width:100%;margin-top:16px" href="dashboard.html">Look around in a sample club</a>`}</div>`);
  if (gid && !email) google();
  on($("go"), async () => {
    if (!email) { const m = $("m").value.trim(); await ask("POST", "/code", { email: m }); return enter(m); }
    await signed({ email, code: $("c").value.trim() });
  });
  on($("back"), () => { if (email) return enter(); if (code) { code = ""; set("haukInvite"); } return go(""); });
}
async function load() {
  if (token) for (const t of follows) { await ask("PUT", `/teams/${t}/follow`, {}).catch(() => {}); follows = follows.filter(x => x !== t); set("haukFollows", follows.join()); }
  const p = q.get("p"), f = "?f=" + follows.join();
  if (q.has("paid")) { q.delete("paid"); q.set("p", "club"); tab = "club"; history.replaceState(null, "", "?" + q); await load(); return say("Thank you. The plan is active in a moment."); }
  if (code) return token ? join() : enter();
  if (q.get("game")) return only(q.get("game"));
  if (q.get("team")) return side(q.get("team"));
  if (p === "club") { if (!token) return enter(); me = await ask("GET", "/me"); return manage(); }
  if (p !== "watch") return first(f);
  [feed, teams] = await Promise.all([ask("GET", "/feed" + f), ask("GET", "/teams" + f)]);
  const one = top1(feed), rest = feed.filter(m => m !== one);
  draw(`<div id="lead">${one ? lead(one, false, true) : ""}</div><div class="head"><h1 class="f">Watch</h1><div class="find">${icon("find", 20)}<input id="find" type="search" placeholder="Find a team" aria-label="Find a team or club"></div></div><div id="hits"></div><div id="all">${teams.length ? `<h2>Teams you follow</h2><div class="follow">${teams.map(t => `<button data-t="${E(t.id)}" aria-label="${E(t.club)} ${E(t.name)}">${shield(t.club, t.colour, true)}${E(t.club)}</button>`).join("")}</div>` : ""}${one && !rest.length ? "" : lives(rest)}</div>`);
  let n = 0;
  $("find").oninput = async () => {
    const w = $("find").value.trim(), k = ++n; $("all").hidden = $("lead").hidden = w.length > 1; if (w.length < 2) return void ($("hits").innerHTML = "");
    await new Promise(r => setTimeout(r, 250)); if (k !== n) return;
    const l = await ask("GET", "/teams" + f + "&q=" + encodeURIComponent(w)).catch(e => (say(e.message), [])); if (k !== n) return;
    $("hits").innerHTML = l.length ? `<h2>Teams</h2>${sides(l)}` : none("No team with that name", "Only teams that show their games to everyone are here."); wire();
  };
  wire();
}
function wire(again = load) {
  all("[data-t]", b => on(b, () => { q.set("team", b.dataset.t); history.pushState(null, "", "?" + q); scrollTo(0, 0); return side(b.dataset.t); }));
  all("[data-f]", b => on(b, async () => {
    const t = b.dataset.f, no = b.dataset.on === "1";
    if (token) await ask(no ? "DELETE" : "PUT", `/teams/${t}/follow`, no ? undefined : {}); else { follows = follows.filter(x => x !== t); if (!no) follows.push(t); set("haukFollows", follows.join()); }
    await again();
  }));
  // YouTube has the large picture only of sharp videos; otherwise it sends a tiny grey one
  all("img[data-yt]", i => { const small = () => { if (i.naturalWidth < 200 && !i.src.includes("hqdef")) i.src = `https://i.ytimg.com/vi/${i.dataset.yt}/hqdefault.jpg`; }; i.onload = i.onerror = small; if (i.complete) small(); });
  all("[data-m]", b => on(b, () => watch(b.dataset.m, b.dataset.h, again)));
  all("[data-air]", b => on(b, () => live(b.dataset.air, b.dataset.h, again)));
}
const sides = l => `<div class="g">${l.map(t => `<button class="r" data-t="${E(t.id)}">${shield(t.club, t.colour)}<span class="f">${E(t.club)}<small>${E(t.name)}</small></span>${icon("next", 18)}</button>`).join("")}</div>`;
const heart = (id, on, big) => `<button data-f="${E(id)}" data-on="${on ? 1 : 0}" class="${on ? "" : "w"}${big ? "" : " s"}">${on ? "Following" : "Follow"}</button>`;
const tube = m => `href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener"`, still = m => m.yt ? `<img src="https://i.ytimg.com/vi/${E(m.yt)}/hqdefault.jpg" alt="" loading="lazy">` : "";
// the page of a team: all its games
async function side(id) {
  const leave = async w => { q.delete("team"); if (!q.get("p")) q.set("p", "watch"); history.replaceState(null, "", "?" + q); await load(); if (w) say(w); };
  let t; try { t = await ask("GET", `/teams/${encodeURIComponent(id)}/page?f=${follows.join()}`); } catch { return leave("This team page is not open."); }
  const one = top1(t.games), more = t.games.filter(m => m !== one), live = more.filter(m => m.live), old = more.filter(m => !m.live);
  draw(`<div class="head">${back()}<span class="f" style="flex:1"></span>${t.mine ? "" : heart(t.id, t.following)}</div><div class="r" style="margin-top:6px;gap:16px">${shield(t.club, t.colour, true)}<div class="f"><h1>${E(t.club)}</h1><small style="margin-top:4px">${E(t.name)}, ${t.games.length === 1 ? "1 game" : t.games.length + " games"}</small></div></div>${one ? lead(one, true) : ""}${live.length ? `<h2>Live now</h2><div class="games">${live.map(m => card(m, true)).join("")}</div>` : ""}${old.length ? `<h2>${one ? "More games" : "All games"}</h2><div class="games">${old.map(m => card(m, true)).join("")}</div>` : ""}${t.games.length ? "" : none("No games yet", "Follow the team, then you find them here.")}`);
  on($("back"), () => leave()); wire(() => side(id));
}
// a private link: one game, and nothing else of the club
async function only(key) {
  let x; try { x = await ask("GET", "/shared/" + encodeURIComponent(key)); } catch { draw(`<div class="slim">${bar("This link does not work any more")}<p>Ask your team for a new one.</p><button style="margin-top:26px" id="back">See other games</button></div>`); return void on($("back"), leave); }
  const m = x.game, again = () => only(key);
  if (m?.live && m.air) return live(m.id, name(m), null, key);
  if (m?.films && !m.live) return watch(m.id, name(m), null, key);
  if (m) draw(`<div class="slim">${bar(E(name(m)))}<p>${E(m.teamName)}</p><a class="b w" style="margin-top:26px" ${tube(m)}>Watch${m.live ? " live" : ""} on YouTube</a></div>`);
  else {
    draw(`<div class="slim">${bar(E(name(x.soon)))}<p>${E(x.soon.teamName)}</p><p class="gap" style="color:var(--cream)">${x.soon.done ? "There is no video of this match." : `Starts ${day(x.soon.at)}, ${clock(x.soon.at)}. This page opens the live picture by itself.`}</p><i id="wait"></i></div>`);
    if (!x.soon.done) setTimeout(() => $("wait") && again().catch(() => {}), 20000);
  }
}
const leave = () => go("watch");
// the eye with how many watch. "who" is a random number of this browser, not a person
const eye = n => n ? `<span class="eye"><svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M12 4.5C6.4 4.5 2.3 8.4.8 12c1.5 3.600 5.600 7.500 11.200 7.500S21.700 15.600 23.200 12C21.700 8.400 17.600 4.500 12 4.500Zm0 12.200a4.700 4.700 0 1 1 0-9.400 4.700 4.700 0 0 1 0 9.400Zm0-2.400a2.300 2.300 0 1 0 0-4.600 2.300 2.300 0 0 0 0 4.600Z"/></svg>${Intl.NumberFormat("en", { notation: "compact" }).format(n)}<em> views</em></span>` : "";
let who = get("haukWho"); if (!/^[0-9a-f]{32}$/.test(who || "")) { who = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, "0")).join(""); set("haukWho", who); }
function seen(id, key, now) {
  const v = document.querySelector("video"), tell = async () => { if (!v?.isConnected) return clearInterval(t); if (document.hidden && v.paused) return; try { const r = await fetch(`${base}/matches/${id}/seen${key ? "?k=" + key : ""}`, { method: "POST", headers: { ...(token && { Authorization: "Bearer " + token }), "Content-Type": "application/json" }, body: JSON.stringify({ who }) }), d = await r.json(); if (r.ok && $("eyes")) $("eyes").innerHTML = eye(now ? d.now : d.all); } catch {} };
  const t = setInterval(tell, 30000); tell();
}
const day = t => new Date(t).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "short" }), score = m => m.us == null || m.them == null ? "" : `${m.us}–${m.them}`;
const clock = t => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
// live games first, the own and followed teams before every club that shows its games to everybody (the server sorts them)
const name = m => m.home ? `${m.club} – ${m.opp}` : `${m.opp} – ${m.club}`, goals = m => m.home || m.us == null ? score(m) : `${m.them}–${m.us}`;
const how = m => m.live && m.air ? `button data-air="${E(m.id)}" data-h="${E(name(m))}"` : m.films && !m.live ? `button data-m="${E(m.id)}" data-h="${E(name(m))}"` : `a ${tube(m)}`;
const card = (m, own) => { const h = how(m), i = `${shield(m.club, m.colour)}<span>${E(name(m))}<small>${E(m.teamName)}${m.live ? "" : ", " + day(m.at)}</small>${eye(m.live ? m.now : m.views)}</span>`;
  return `<div class="game"><${h} class="b shot" aria-label="${m.live ? "Live, " : ""}${E(name(m))}">${still(m)}<span class="pl">${icon("play", 24)}</span>${m.live ? `<span class="tag">Live</span>` : ""}<span class="mark">${goals(m)}</span></${h.split(" ")[0]}><div class="r">${own ? `<div class="f" style="display:flex;gap:12px">${i}</div>` : `<button class="f" data-t="${E(m.team)}">${i}</button>${m.mine ? "" : heart(m.team, m.following)}`}</div></div>`; };
// the match that matters most, large: live first, else the newest with a picture. Both teams under each other like on TV.
const top1 = l => l.find(m => m.live) ?? l.find(m => m.yt) ?? null;
const lead = (m, own, wide) => { const h = how(m), side = [[m.club, m.us, shield(m.club, m.colour)], [m.opp, m.them, shield(m.opp, -1)]]; if (!m.home) side.reverse();
  return `<section class="lead${wide ? " wide" : ""}">${m.yt ? `<img data-yt="${E(m.yt)}" src="https://i.ytimg.com/vi/${E(m.yt)}/maxresdefault.jpg" alt="">` : ""}<div class="on"><p>${m.live ? `<span class="tag">Live</span>${eye(m.now)}` : `${own ? "Last match" : E(m.teamName)}, ${day(m.at)}`}</p><div class="duel">${side.map(([n, s, i]) => `<div>${i}<b>${E(n)}</b><span class="mark">${s ?? ""}</span></div>`).join("")}</div><div class="go"><${h} class="b w">${icon("play", 20)}${m.live ? "Watch live" : "Watch"}</${h.split(" ")[0]}>${own ? "" : `<button data-t="${E(m.team)}">Team page</button>`}</div></div></section>`; };
const lives = feed => [["Live from your teams", feed.filter(m => m.live && m.following)], ["Live now", feed.filter(m => m.live && !m.following)], ["Latest from your teams", feed.filter(m => !m.live && m.following)], ["New games", feed.filter(m => !m.live && !m.following)]].filter(x => x[1].length).map(([t, l]) => `<h2>${t}</h2><div class="games${l.length === 2 ? " pairs" : ""}">${l.map(m => card(m)).join("")}</div>`).join("") || `${none("No games yet", "Public games of every club show up here by themselves.")}<div><a class="b w" style="width:auto" href="dashboard.html">Look around in a sample club</a></div>`;

// ---- my club. Who may do what decides the server; here only what makes sense for a role is shown.
let tab = "games", cur = get("haukTeam");
const PLACES = ["Goalkeeper", "Defender", "Midfielder", "Forward"], ROLE = { admin: "Admin", coach: "Coach", player: "Player", parent: "Supporter" };
const pick = (a, l, v) => l.map(([k, t]) => `<button type="button" data-${a}="${E(k)}" aria-pressed="${k === v}">${t}</button>`).join("");
function manage() {
  const c = me.clubs.find(c => c.teams.some(t => t.id === cur)) ?? me.clubs.find(c => c.admin) ?? me.clubs[0];
  if (!c || c.admin && !c.teams.length) return start(c);
  const t = c.teams.find(t => t.id === cur) ?? c.teams.find(t => !t.waiting) ?? c.teams[0], staff = ["admin", "coach"].includes(t.role), many = me.clubs.length > 1;
  cur = t.id; set("haukTeam", cur);
  const tabs = staff ? [["games", "Matches"], ["squad", "Squad"], ["people", "People" + (t.asks?.length ? `<i aria-label="${t.asks.length} waiting">${t.asks.length}</i>` : "")], ...(c.admin ? [["club", "Club"]] : [])] : [];
  if (!tabs.some(x => x[0] === tab)) tab = "games";
  const plus = { games: "Plan a match", squad: "Add a player", people: "Invite", club: "" }[tab];
  const choose = (id, l, v) => `<select class="switch" id="${id}" aria-label="${id === "team" ? "Team" : "Club"}">${l.map(x => `<option value="${E(x.id)}"${x.id === v ? " selected" : ""}>${E(x.name)}</option>`).join("")}</select>`;
  draw(`<div class="head">${shield(c.name, c.colour, true)}<div class="f"><h1>${E(c.name)}</h1>${c.teams.length > 1 ? choose("team", c.teams, t.id) : `<small>${E(t.name)}</small>`}${many ? " " + choose("clubs", me.clubs, c.id) : ""}</div>${staff && plus ? `<button class="x w add" id="plus" aria-label="${plus}">${icon("plus", 20)}<span class="big2">${plus}</span></button>` : ""}</div>
    ${tabs.length ? `<div class="tabs">${pick("tab", tabs, tab)}</div>` : ""}<div id="in">${t.waiting ? none("Almost there", "A coach still has to let you in.") : { games, squad, people, club }[tab](c, t, staff)}</div>`);
  all("[data-tab]", b => b.onclick = () => { tab = b.dataset.tab; manage(); }); if ($("team")) $("team").onchange = e => { cur = e.target.value; manage(); }; if ($("clubs")) $("clubs").onchange = e => { cur = me.clubs.find(x => x.id === e.target.value).teams[0]?.id; manage(); };
  const m = id => t.matches.find(x => x.id === id);
  on($("plus"), () => tab === "games" ? match(c, t) : tab === "squad" ? shirt(t) : invite(c, t));
  all("[data-edit]", b => on(b, () => match(c, t, m(b.dataset.edit)))); all("[data-shirt]", b => on(b, () => shirt(t, t.squad.find(x => x.id === b.dataset.shirt)))); all("[data-who]", b => on(b, () => person(c, t, t.people.find(x => x.id === b.dataset.who))));
  all("[data-in]", b => on(b, async () => { await ask("PATCH", `/teams/${t.id}/people/${b.dataset.in}`, {}); await again(); })); all("[data-no]", b => on(b, async () => { await ask("DELETE", `/teams/${t.id}/people/${b.dataset.no}`); await again(); }));
  all("[data-pay]", b => on(b, async () => { const [k, plan, y] = b.dataset.pay.split(" "); location.href = (await ask("POST", `/clubs/${k}/pay`, { plan, year: y === "1" })).url; }));
  on($("more"), () => team(c)); on($("name"), () => rename(c)); all("[data-set]", b => on(b, () => team(c, c.teams.find(x => x.id === b.dataset.set)))); on($("boss"), () => invite(c, t, "admin"));
  wire(again);
}
const again = async () => { me = await ask("GET", "/me"); manage(); };
function games(c, t, staff) {
  const next = t.matches.filter(m => !m.done && !m.live && m.at > Date.now() - 72e5).sort((a, b) => a.at - b.at), old = t.matches.filter(m => m.done || m.live), full = m => ({ ...m, club: c.name, colour: c.colour, team: t.id, teamName: t.name });
  const date = m => `<span class="mark d">${new Date(m.at).getDate()}<small>${new Date(m.at).toLocaleDateString("en-GB", { month: "short" })}</small></span>`, wd = m => new Date(m.at).toLocaleDateString("en-GB", { weekday: "long" });
  const one = top1(old.filter(m => m.live || m.films || m.yt).map(full));
  const soon = next.length ? `<div><h2>Coming up</h2><div class="g">${next.map(m => { const i = `${date(m)}<span class="f">${E(m.opp)}<small>${wd(m)} ${clock(m.at)}, ${m.home ? "home" : "away"}</small></span>`; return staff ? `<button class="r" data-edit="${E(m.id)}">${i}${icon("next", 16)}</button>` : `<div class="r">${i}</div>`; }).join("")}</div></div>` : "";
  const played = old.length ? `<div>${one ? lead(one, true) : ""}<h2>Played</h2><div class="g">${old.map(x => { const m = full(x), see = m.live || m.films || m.yt, k = how(m), edit = staff && !m.live, i = `<span class="f">${E(m.opp)}<small>${m.live ? "Live now" : new Date(m.at).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }) + (m.home ? ", home" : ", away")}</small>${see ? eye(m.views) : ""}</span><span class="mark">${score(m)}</span>`;
    return `<div class="r">${see ? `<${k} class="b thumb" aria-label="Watch ${E(m.opp)}">${still(m)}${icon("play", 24)}</${k.split(" ")[0]}>` : `<span class="thumb" style="display:grid;place-items:center"><small>No video</small></span>`}${edit ? `<button class="r f" style="min-height:0;padding:0" data-edit="${E(m.id)}" aria-label="Change ${E(m.opp)}">${i}</button>` : i}</div>`; }).join("")}</div></div>` : "";
  return soon && played ? `<div class="cols m">${innerWidth < 860 ? soon + played : played + soon}</div>` : soon || played || none("No matches yet", staff ? "Plan one here. You film it with the iPhone app." : "They show up here by themselves.");
}
function squad(c, t) {
  return [...PLACES, ""].map(p => { const l = t.squad.filter(x => PLACES.includes(x.pos) ? x.pos === p : !p).sort((a, b) => (a.no || 999) - (b.no || 999)); return l.length ? `<h2>${p ? l.length === 1 ? p : p + "s" : "No position yet"}</h2><div class="g">${l.map(x => `<button class="r" data-shirt="${E(x.id)}"><span class="mark no">${E(x.no || "–")}</span><span class="f">${E(x.name || "No name")}</span>${icon("next", 18)}</button>`).join("")}</div>` : ""; }).join("") || none("No players yet", "Only admins and coaches see the squad.");
}
function people(c, t) {
  const line = x => `${x.role !== "player" ? ROLE[x.role] : x.no ? "Player, number " + E(x.no) : "Player"}${x.email ? ", " + E(x.email) : ""}`;
  return (t.asks.length ? `<h2>Wants to join</h2><div class="g">${t.asks.map(x => `<div class="r"><span class="f">${E(x.name)}<small>${line(x)}</small></span><button class="x" style="background:none" data-no="${E(x.id)}" aria-label="Do not let in ${E(x.name)}">${icon("x", 20)}</button><button class="s w" data-in="${E(x.id)}">Let in</button></div>`).join("")}</div>` : "")
    + (t.people.length ? `<h2>In the team</h2><div class="g">${t.people.map(x => `<button class="r" data-who="${E(x.id)}"><span class="f">${E(x.name)}<small>${line(x)}</small></span>${icon("next", 18)}</button>`).join("")}</div>` : t.asks.length ? "" : none("Nobody here yet", "Send the link to your team chat. You let everybody in yourself."));
}
function club(c) {
  return `<div class="cols"><div><h2>Teams<button class="t" id="more">Add</button></h2><div class="g">${c.teams.map(t => `<button class="r" data-set="${E(t.id)}"><span class="f">${E(t.name)}<small>${t.open ? "Everyone can watch" : "Only the team can watch"}</small></span>${icon("next", 18)}</button>`).join("")}</div>
    <h2>Admins<button class="t" id="boss">Add</button></h2><div class="g">${c.admins.map(x => `<div class="r"><span class="f">${E(x.name)}${x.id === me.id ? " (you)" : ""}<small>${E(x.email)}</small></span></div>`).join("")}</div></div>
    <div>${plan(c)}<h2>Club</h2><div class="g"><button class="r" id="name"><span class="f">Name and colour</span>${icon("next", 18)}</button></div></div></div>`;
}
function plan(c) {
  if (c.games) return `<h2>Plan</h2><div class="g"><div class="r"><span class="f">Games this month</span><span class="mark">${c.used} of ${c.games}</span></div></div>${sells ? `<button class="gap" data-pay="${E(c.id)} ${E(c.plan)} 0">Change plan and bills</button>` : ""}`;
  if (!sells) return `<h2>Plan</h2><p>Plans open soon. Live on YouTube already works without one.</p>`;
  return `<h2>Choose a plan</h2><p>Recordings are kept for the whole team as long as there is a plan. Prices without VAT.</p><div class="g gap">${PLANS.map(([k, n, g, m, y]) => `<div style="padding-block:14px"><b>${n}</b><small>${g} games a month</small><div class="two gap"><button class="s" style="width:auto" data-pay="${E(c.id)} ${k} 0">€${m} a month</button><button class="s" style="width:auto" data-pay="${E(c.id)} ${k} 1">€${y} a year</button></div></div>`).join("")}</div>`;
}

// ---- windows for one thing. save() closes it when the server said yes.
function open(title, body, acts, save) {
  const d = $("d"); d.innerHTML = `<form method="dialog"><div class="head"><h1>${title}</h1><button type="button" class="x" data-x aria-label="Close">${icon("x", 20)}</button></div>${body}<p class="why" role="alert"></p><div class="acts">${acts}</div></form>`;
  const f = d.querySelector("form"), why = f.querySelector(".why"), run = async (b, x) => { b.disabled = true; why.textContent = ""; try { if (await x() !== false) { await again(); d.close(); } } catch (e) { why.textContent = e.message; say(""); } b.disabled = false; };
  f.querySelector("[data-x]").onclick = () => d.close(); d.onclick = e => { if (e.target === d) d.close(); };
  f.onsubmit = e => { e.preventDefault(); const b = f.querySelector("[type=submit]"); if (b && !b.disabled) run(b, save); };
  all("[data-pick]", g => { for (const b of g.children) b.onclick = () => { for (const x of g.children) x.setAttribute("aria-pressed", x === b); g.dataset.pick = Object.values(b.dataset)[0]; g.onpick?.(); }; }, f);
  d.showModal(); return { f, run, v: n => f.elements[n].value.trim(), p: n => f.querySelector("#" + n).dataset.pick };
}
const seg = (id, l, v) => `<div class="seg" id="${id}" data-pick="${v}" >${pick("k", l, v)}</div>`, sure = (b, t, f) => { if (!b) return; b.onclick = () => { if (b.dataset.sure) return f(); b.dataset.sure = 1; b.textContent = t; }; };
const both = n => `<button type="submit" class="w">${n}</button>`, cutOff = n => `<button type="button" class="t" id="cut" style="width:100%">${n}</button>`;
const key = () => [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, "0")).join("");
function match(c, t, m) {
  const local = d => new Date(d - new Date(d).getTimezoneOffset() * 6e4).toISOString().slice(0, 16), w = m ? m.open ? "all" : m.link ? "link" : "team" : t.open ? "all" : "link", soon = new Date(); soon.setDate(soon.getDate() + 1), soon.setHours(11, 0, 0, 0);
  const o = open(m?.done ? "Match" : m ? "Planned match" : "Plan a match", `<label for="opp">Opponent</label><input id="opp" name="opp" maxlength="60" required value="${E(m?.opp)}"><label>Where</label>${seg("home", [["1", "Home"], ["0", "Away"]], m && !m.home ? "0" : "1")}<label for="at">When</label><input id="at" name="at" type="datetime-local" required value="${local(m?.at ?? +soon)}">${m?.done ? `<label>Score</label><div class="two"><input name="us" inputmode="numeric" maxlength="2" aria-label="${E(c.name)}" placeholder="${E(c.name)}" value="${m.us ?? ""}"><input name="them" inputmode="numeric" maxlength="2" aria-label="${E(m.opp)}" placeholder="${E(m.opp)}" value="${m.them ?? ""}"></div>` : ""}<label>Who can watch</label>${seg("see", [["all", "Everyone"], ["link", "With link"], ["team", "Only team"]], w)}${m?.link && w !== "team" ? `<button type="button" class="t" id="copy" style="margin-top:6px">Copy the link</button>` : ""}`,
    both("Save") + (m ? cutOff("Delete match") : ""), async () => {
      const n = k => { const x = o.f.elements[k]?.value.trim(); return x ? /^\d+$/.test(x) ? +x : bad("The score is a number.") : null; }, bad = x => { throw Error(x); }, at = +new Date(o.v("at")), see = o.p("see"), us = m?.done ? n("us") : m?.us ?? null, them = m?.done ? n("them") : m?.them ?? null;
      if (!o.v("opp")) bad("Who is the opponent?"); if (!at) bad("When is the match?");
      await ask("PUT", "/matches/" + (m?.id ?? crypto.randomUUID().toUpperCase()), { team: t.id, opp: o.v("opp"), at, home: o.p("home") === "1", comp: m?.comp ?? "League", us, them, done: !!m?.done, yt: m?.yt ?? null, live: !!m?.live, open: see === "all", link: see === "team" ? null : m?.link || key() });
    });
  sure($("cut"), m?.films ? "Delete it with its video?" : "Really delete?", () => o.run($("cut"), () => ask("DELETE", "/matches/" + m.id)));
  if ($("copy")) $("copy").onclick = () => copy($("copy"), site() + "my.html?game=" + m.link);
}
function shirt(t, x) {
  const o = open(x ? "Player" : "New player", `<div class="two" style="grid-template-columns:90px 1fr"><div><label for="no">Number</label><input id="no" name="no" inputmode="numeric" maxlength="3" value="${E(x?.no)}"></div><div><label for="nm">Name</label><input id="nm" name="nm" maxlength="60" value="${E(x?.name)}"></div></div><label for="pos">Position</label><select id="pos" name="pos"><option value="">Not set</option>${PLACES.map(p => `<option${x?.pos === p ? " selected" : ""}>${p}</option>`).join("")}</select>`, both("Save") + (x ? cutOff("Remove player") : ""), async () => {
    if (!o.v("no") && !o.v("nm")) throw Error("Give a number or a name."); if (!/^\d*$/.test(o.v("no"))) throw Error("The number has only digits.");
    await ask("PUT", `/teams/${t.id}/squad/${x?.id ?? crypto.randomUUID().toUpperCase()}`, { no: o.v("no"), name: o.v("nm"), pos: o.v("pos") });
  });
  sure($("cut"), "Really remove?", () => o.run($("cut"), () => ask("DELETE", `/teams/${t.id}/squad/${x.id}`)));
}
function person(c, t, x) {
  const may = c.admin || x.role !== "coach", o = open(E(x.name), `<p>${E(x.email)}</p>${may ? `<label>Role</label>${seg("role", [...(c.admin ? [["coach", "Coach"]] : []), ["player", "Player"], ["parent", "Supporter"]], x.role)}` : `<p class="gap">Only an admin changes a coach.</p>`}`, may ? both("Save") + cutOff("Remove from the team") : "", () => ask("PATCH", `/teams/${t.id}/people/${x.id}`, { role: o.p("role") }));
  sure($("cut"), "Really remove?", () => o.run($("cut"), () => ask("DELETE", `/teams/${t.id}/people/${x.id}`)));
}
const site = () => location.origin + location.pathname.replace(/[^/]*$/, "");
async function copy(b, text) { try { await navigator.clipboard.writeText(text); b.textContent = "Copied"; } catch { b.textContent = text; b.style.userSelect = "text"; } }
function invite(c, t, role = "team") {
  const l = [["team", "Players"], ...(c.admin ? [["coach", "Coach"], ["admin", "Admin"]] : [])];
  const o = open("Invite", `${l.length > 1 ? `<div style="height:18px"></div>${seg("kind", l, role)}` : ""}<div id="how"></div>`, `<button type="submit" class="w">Copy the link</button>`, async () => {
    const k = l.length > 1 ? o.p("kind") : "team", d = k === "team" ? { team: t.id } : { club: c.id, team: t.id, role: k, email: o.v("mail") };
    const link = site() + "join.html?code=" + (await ask("POST", "/invites", d)).code; await copy(o.f.querySelector("[type=submit]"), link); return false;
  });
  const show = () => { const k = l.length > 1 ? o.p("kind") : "team"; $("how").innerHTML = k === "team" ? `<p style="margin-top:18px">One link for players and supporters of ${E(t.name)}. Put it in the team chat. You let everybody in yourself.</p>` : `<label for="mail">Email</label><input id="mail" name="mail" type="email" required placeholder="name@example.com"><p class="gap">${k === "admin" ? "An admin can do everything in the club." : `A coach runs ${E(t.name)}.`} The link works only for this email, for 14 days.</p>`; o.f.querySelector("[type=submit]").textContent = "Copy the link"; };
  if ($("kind")) $("kind").onpick = show; show();
}
function team(c, t) {
  const o = open(t ? "Team" : "New team", `<label for="tn">Name</label><input id="tn" name="tn" maxlength="40" required placeholder="For example U13" value="${E(t?.name)}"><label>Who can watch your games</label>${seg("all2", [["1", "Everyone"], ["0", "Only the team"]], t?.open ? "1" : "0")}<p class="gap">For children, ask the parents before you choose Everyone.</p>`, both("Save") + (t && c.teams.length > 1 ? cutOff("Delete team") : ""), () => { if (!o.v("tn")) throw Error("Give the team a name."); return ask("PUT", "/teams/" + (t?.id ?? crypto.randomUUID().toUpperCase()), { club: c.id, name: o.v("tn"), parents: t?.parents ?? true, first: t?.first ?? true, open: o.p("all2") === "1" }); });
  sure($("cut"), "Delete it with all its matches and videos?", () => o.run($("cut"), () => ask("DELETE", "/teams/" + t.id)));
}
function rename(c) {
  const o = open("Club", `<label for="cn">Name</label><input id="cn" name="cn" maxlength="60" required value="${E(c.name)}"><label>Colour</label><div class="pick">${COLOURS.map((x, i) => `<input type="radio" name="col" value="${i}" style="--c:${x}" aria-label="${["White", "Red", "Blue", "Green", "Yellow", "Purple"][i]}"${i === c.colour ? " checked" : ""}>`).join("")}</div>`, both("Save"), () => { if (!o.v("cn")) throw Error("Give the club a name."); return ask("PATCH", "/clubs/" + c.id, { name: o.v("cn"), colour: +o.v("col") }); });
}
// a new club, or the first team of one: two names, one choice, done
function start(c) {
  draw(`<div class="slim">${bar("Start your club")}<p>Player, family or friend? Tap the link your coach sent you instead.</p>${c ? "" : `<label for="c">Name of the club</label><input id="c" maxlength="60" placeholder="For example Northvale FC">`}<label for="n">Name of the team</label><input id="n" maxlength="40" placeholder="For example First team or U13"><label>Who can watch your games?</label><div class="seg">${pick("a", [["0", "Only the team"], ["1", "Everyone"]], "0")}</div><p class="gap">You can change this at any time. For children, ask the parents before you choose Everyone.</p><button class="w" id="go" style="margin-top:28px">Start</button></div>`);
  let open = false; all("[data-a]", b => b.onclick = () => { open = b.dataset.a === "1"; all("[data-a]", x => x.setAttribute("aria-pressed", x === b)); });
  on($("go"), async () => {
    const n = $("n").value.trim(), k = c ? "-" : $("c").value.trim(); if (!k || !n) throw Error("Give the club and the team a name.");
    c ??= { id: (await ask("POST", "/clubs", { name: k })).id };       // kept, so that a second try does not make a second club
    cur = crypto.randomUUID().toUpperCase(); await ask("PUT", "/teams/" + cur, { club: c.id, name: n, parents: true, first: true, open }); await again(); say("Your club is ready. Film your games with the iPhone app Hauk, with the same account.");
  });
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
const filmTop = (title, last) => `<div class="head" style="justify-content:flex-start">${back(last ? "Back" : "More games")}<h1>${E(title)}</h1></div>`;
async function live(id, title, back, key) {
  const a = await ask("GET", `/matches/${id}/air${key ? "?k=" + key : ""}`);
  draw(`<div class="film">${filmTop(title, back)}<video id="v" controls playsinline autoplay></video><div class="line gap"><p id="how" role="status">Live</p><span id="eyes"></span></div><button class="w gap" id="now" hidden>Back to live</button></div>`);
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
  draw(`<div class="film">${filmTop(title, back)}${l.map(() => `<video controls playsinline preload="metadata"></video>`).join("") || "<p>There is no video of this match.</p>"}<div class="gap"><span id="eyes"></span></div></div>`);
  l.forEach((f, i) => play(document.querySelectorAll("video")[i], f.url));
  if (l.length) seen(id, key, false);
  on($("back"), back ?? leave);
}
async function join() {
  let i;
  const done = () => { code = ""; set("haukInvite"); q.delete("code"); q.set("p", "club"); history.replaceState(null, "", "?" + q); };
  try { i = await ask("GET", "/invites/" + code); } catch (e) { done(); await load(); return say(e.message); }
  let role = i.parents ? "parent" : "player";
  const show = () => {
    draw(`<div class="slim">${bar(E(i.team ?? i.club))}<p>${i.role ? `You are invited as ${i.role === "admin" ? "club admin" : "coach"}.` : E(i.club)}</p>` + (i.role ? "" : `${i.parents ? `<label>I am</label><div class="seg"><button data-r="parent" aria-pressed="${role === "parent"}">Supporter</button><button data-r="player" aria-pressed="${role === "player"}">Player</button></div>` : ""}`) + `<button class="w" id="go" style="margin-top:28px">Join</button></div>`);
    for (const b of document.querySelectorAll("[data-r]")) b.onclick = () => { role = b.dataset.r; show(); };
    on($("go"), async () => { await ask("POST", "/join", i.role ? { code } : { code, role }); done(); await load(); });
  };
  show();
}
on($("out"), async () => { try { await ask("POST", "/logout"); } finally { token = null; set("haukMe"); await go(""); } });
all("[data-go]", a => a.onclick = e => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); go(a.dataset.go).catch(x => say(x.message)); });
addEventListener("popstate", () => { const n = new URLSearchParams(location.search); for (const k of ["p", "team", "game"]) n.get(k) ? q.set(k, n.get(k)) : q.delete(k); $("d").close(); load().catch(e => say(e.message)); });
(async () => {
  const local = ["localhost", "127.0.0.1"].includes(location.hostname);
  try { const c = await (await fetch("phone/content.json", { cache: "no-cache" })).json(), own = local && q.get("server"); base = own || c.server || ""; mails = !!own && !q.has("nomail") || c.email !== false; gid = c.googleWeb || ""; sells = !!own || !!c.sells; } catch {}
  if (!base) return draw(`<div class="slim">${none("Hauk does not answer", "Check the internet and load the page again.")}</div>`);
  try { await load(); } catch (e) { say(e.message); }
})();
}
