// Signing in, joining a team, watching and the plan, in any browser: for everybody without the iPhone app.
// The address of the accounts server is "server" in phone/content.json, the same as for the app.
{
const $ = i => document.getElementById(i), E = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), q = new URLSearchParams(location.search);
const get = k => { try { return localStorage.getItem(k); } catch { return null; } }, set = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch {} };
const WORDS = { "wrong code": "That code is not right, or it is too old.", "bad email": "That is not an email address.", "too often": "Too many tries. Wait an hour.", invite: "This invitation does not work any more. Ask for a new one.", "other email": "This invitation is for another email address. Sign out and use that one.", "no parents": "This team is for players only.", email: "The email could not be sent. Try again." };
const PLANS = [["starter", "Starter", 5, 29, 290], ["team", "Team", 10, 49, 490], ["club", "Club", 30, 99, 990]];
let base = "", token = get("haukMe"), code = q.get("code") || get("haukInvite") || "", me, feed = [];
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
const draw = h => { $("p").innerHTML = h; $("out").hidden = !token; };

function enter(email) {
  draw(email ? `<h1>Your code</h1><p>We sent it to ${E(email)}. It works for 10 minutes.</p><label for="c">6 numbers</label><input id="c" inputmode="numeric" autocomplete="one-time-code" maxlength="6"><button class="w gap" id="go">Sign in</button><button class="t" id="back">Another email</button>`
    : `<h1>${code ? "You are invited" : "Every match of your team"}</h1><p>${code ? "Sign in to join." : "For players, supporters and coaches."} We send you a code by email, there is no password.</p><label for="m">Email</label><input id="m" type="email" autocomplete="email" placeholder="name@example.com"><button class="w gap" id="go">Send code</button>${code ? `<a class="b gap" href="hauk://join/${code}">Open in the iPhone app</a>` : ""}`);
  on($("go"), async () => {
    if (!email) { const m = $("m").value.trim(); await ask("POST", "/code", { email: m }); return enter(m); }
    token = (await ask("POST", "/login", { email, code: $("c").value.trim() })).token; set("haukMe", token); await load();
  });
  on($("back"), () => enter());
}
async function load() {
  [me, feed] = await Promise.all([ask("GET", "/me"), ask("GET", "/feed")]);
  if (code) return join();
  if (q.has("paid")) { say("Thank you. The plan is active in a moment."); q.delete("paid"); history.replaceState(null, "", location.pathname); }
  draw(`<h1>${E(me.clubs.length === 1 ? me.clubs[0].name : "Watch")}</h1>` + lives() + (me.clubs.map(club).join("") || `<p>You are in no team yet. Open the invitation of your team, or start your club in the iPhone app.</p>`));
  for (const b of document.querySelectorAll("[data-f]")) on(b, async () => { const m = feed.find(m => m.id === b.dataset.f); await ask(m.following ? "DELETE" : "PUT", `/teams/${m.team}/follow`, m.following ? undefined : {}); await load(); });
  for (const b of document.querySelectorAll("[data-no]")) on(b, () => follow(b.dataset.no));
  for (const b of document.querySelectorAll("[data-m]")) on(b, () => watch(b.dataset.m));
  for (const b of document.querySelectorAll("[data-pay]")) on(b, async () => { const [c, plan, y] = b.dataset.pay.split(" "); location.href = (await ask("POST", `/clubs/${c}/pay`, { plan, year: y === "1" })).url; });
}
const day = t => new Date(t).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "short" }), score = m => m.us == null || m.them == null ? "" : `${m.us}–${m.them}`;
// live games: the own and followed teams first (the server sorts them), then every club that shows its games to everybody
const lives = () => [["Live from your teams", feed.filter(m => m.live && m.following)], ["More live games", feed.filter(m => m.live && !m.following)], ["Latest from teams you follow", feed.filter(m => !m.live && m.following && !m.mine)]].filter(x => x[1].length).map(([t, l]) => `<h2>${t}</h2>` + l.map(m =>
  `<div class="live"><div class="r"><span>${m.live ? "<i></i>" : ""}${E(m.club)} – ${E(m.opp)}<small>${E(m.teamName)}</small></span><b>${score(m)}</b></div><div class="${m.mine ? "" : "two"} gap"><a class="b w" href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener">Watch${m.live ? " live" : ""}</a>${m.mine ? "" : `<button data-f="${E(m.id)}" style="border-radius:12px">${m.following ? "Following" : "Follow"}</button>`}</div></div>`).join("")).join("");
function numbers(l, no) { return `<div class="no">${l.sort((a, b) => a - b).map(n => `<button data-n="${E(n)}" aria-pressed="${n === no}">${E(n)}</button>`).join("")}</div>`; }
function follow(id) {
  const t = me.clubs.flatMap(c => c.teams).find(t => t.id === id); let no = t.no;
  const show = () => {
    draw(`<button class="t" id="back" style="padding:0">Back</button><h1>Follow a player</h1><p>Family, friend or fan: pick a number. Tap it again to follow the whole team.</p><div class="gap"></div>${numbers(t.numbers, no)}<button class="w" id="go" style="margin-top:28px">${no ? "Follow number " + E(no) : "Follow the whole team"}</button>`);
    for (const b of document.querySelectorAll("[data-n]")) b.onclick = () => { no = no === b.dataset.n ? "" : b.dataset.n; show(); };
    on($("back"), load); on($("go"), async () => { await ask("PUT", `/teams/${id}/number`, { no }); await load(); });
  };
  show();
}
function club(c) {
  const many = me.clubs.length > 1;
  return (many ? `<h1>${E(c.name)}</h1>` : "") + c.teams.map(t => {
    if (t.waiting) return `<h2>${E(t.name)}</h2><p>A coach still has to let you in.</p>`;
    const next = t.matches.filter(m => !m.done && !m.live && m.at > Date.now() - 72e5).sort((a, b) => a.at - b.at).slice(0, 3), past = t.matches.filter(m => m.done);
    const tube = m => `href="https://youtu.be/${E(m.yt)}" target="_blank" rel="noopener"`;
    return (c.teams.length > 1 || many || feed.length ? `<h2>${E(t.name)}</h2>` : `<p>${E(t.name)}</p>`)
      + (t.role === "parent" ? `<div class="g gap"><button class="r" data-no="${E(t.id)}"><span>Player you follow</span><b>${t.no ? E(t.no) : "None"}</b></button></div>` : "")
      + (next.length ? `<h2>Coming up</h2><div class="g">${next.map(m => `<div class="r"><span>${E(m.opp)}<small>${day(m.at)}, ${m.home ? "home" : "away"}</small></span><span>${new Date(m.at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}</span></div>`).join("")}</div>` : "")
      + (past.length ? `<h2>Results</h2><div class="g">${past.map(m => { const i = `<span>${E(m.opp)}<small>${day(m.at)}${m.films || m.yt ? "" : ", no video"}</small></span><b>${score(m)}</b>`; return m.films ? `<button class="r" data-m="${E(m.id)}">${i}</button>` : m.yt ? `<a class="b r" ${tube(m)}>${i}</a>` : `<div class="r">${i}</div>`; }).join("")}</div>` : "")
      + (t.matches.length ? "" : `<p class="gap">No matches yet.</p>`);
  }).join("") + (c.admin ? plan(c) : "");
}
function plan(c) {
  if (c.games) return `<h2>Plan</h2><div class="g"><div class="r"><span>Games this month</span><b>${c.used} of ${c.games}</b></div></div><button class="gap" data-pay="${E(c.id)} ${E(c.plan)} 0">Change plan, bills and ending it</button>`;
  return `<h2>Choose a plan</h2><p>Recordings are kept for the whole team as long as there is a plan. Live on YouTube is included. Prices without VAT.</p><div class="g gap">${PLANS.map(([k, n, g, m, y]) => `<div style="padding-block:16px"><div class="r" style="min-height:52px"><span>${n}<small>${g} games a month</small></span></div><div class="two"><button data-pay="${E(c.id)} ${k} 0" style="border-radius:12px">€${m} a month</button><button data-pay="${E(c.id)} ${k} 1" style="border-radius:12px">€${y} a year</button></div></div>`).join("")}</div>`;
}
async function watch(id) {
  const m = me.clubs.flatMap(c => c.teams).flatMap(t => t.matches ?? []).find(m => m.id === id), l = await ask("GET", `/matches/${id}/films`);
  draw(`<button class="t" id="back" style="padding:0">Back</button><h1>${E(m.opp)} ${score(m)}</h1><p>${day(m.at)}</p>${l.map(f => `<video controls playsinline preload="metadata" src="${E(f.url)}"></video>`).join("")}`);
  on($("back"), load);
}
async function join() {
  let i;
  const done = () => { code = ""; set("haukInvite"); history.replaceState(null, "", location.pathname); };
  try { i = await ask("GET", "/invites/" + code); } catch (e) { done(); await load(); return say(e.message); }
  let role = i.parents ? "parent" : "player", no = "";
  const show = () => {
    draw(`<h1>${E(i.team ?? i.club)}</h1><p>${i.role ? `You are invited as ${i.role === "admin" ? "club admin" : "coach"}.` : E(i.club)}</p>` + (i.role ? "" : `${i.parents ? `<h2>I am</h2><div class="two"><button data-r="parent" aria-pressed="${role === "parent"}">Supporter</button><button data-r="player" aria-pressed="${role === "player"}">Player</button></div>` : ""}
      <h2>${role === "parent" ? "Follow a player" : "Your number"}</h2>${role === "parent" ? "<p style='margin-bottom:12px'>Family or friend? Pick the number. Or just join.</p>" : ""}${i.numbers.length ? numbers(i.numbers, no) : "<p>The coach has not added the numbers yet. You can join without.</p>"}`) + `<button class="w" id="go" style="margin-top:28px">Join</button>`);
    for (const b of document.querySelectorAll("[data-r]")) b.onclick = () => { role = b.dataset.r; show(); };
    for (const b of document.querySelectorAll("[data-n]")) b.onclick = () => { no = no === b.dataset.n ? "" : b.dataset.n; show(); };
    on($("go"), async () => { await ask("POST", "/join", i.role ? { code } : { code, role, no }); done(); await load(); });
  };
  show();
}
on($("out"), async () => { try { await ask("POST", "/logout"); } finally { token = null; set("haukMe"); enter(); } });
(async () => {
  const local = ["localhost", "127.0.0.1"].includes(location.hostname);
  try { base = local && q.get("server") || (await (await fetch("phone/content.json", { cache: "no-cache" })).json()).server || ""; } catch {}
  if (!base) return draw(`<h1>Club accounts are not open yet</h1><p>This page starts to work when our accounts server is switched on. Until then you can look around in the <a href="phone.html" style="color:#fff">sample club</a>.</p>`);
  if (!token) return enter();
  try { await load(); } catch (e) { say(e.message); }
})();
}
