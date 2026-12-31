// The accounts of all clubs: who somebody is, what they may see, the plan of the club, and the recordings.
// Runs on Cloudflare (Worker, D1 database, R2 storage). Setup and secrets: README.md.
//
// Roles. Admin: the whole club. Coach: own teams. Player and parent (a supporter): watch the matches of the own team. Everybody, also without an account: the public matches.
// The server decides; an app that hides a button protects nothing. Somebody who only watches never gets names of other children, people or emails.

const H = 36e5, DAY = 24 * H, PIECE = 16 << 20, MAX = 20e9;
const GAMES = { starter: 5, team: 10, club: 30 };
const HEAD = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Authorization, Range, Content-Type", "Access-Control-Allow-Methods": "GET, HEAD, PUT, POST, PATCH, DELETE", "Access-Control-Expose-Headers": "Content-Range, Content-Length", "X-Content-Type-Options": "nosniff" };
const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { ...HEAD, "Content-Type": "application/json", "Cache-Control": "no-store" } });
class Say extends Error { constructor(status, why) { super(why); this.status = status; } }
const no = (status, why) => { throw new Say(status, why); };

const enc = new TextEncoder(), hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
const sha = async t => hex(await crypto.subtle.digest("SHA-256", enc.encode(t)));
const hmac = async (key, t) => hex(await crypto.subtle.sign("HMAC", await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]), enc.encode(t)));
const same = (a, b) => { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; };
const rand = n => hex(crypto.getRandomValues(new Uint8Array(n)));
const secret = (env, k) => env[k]?.length >= 16 ? env[k] : no(501, k.toLowerCase() + " is not set up");

const db = (env, q, ...a) => env.DB.prepare(q).bind(...a), one = (...a) => db(...a).first(), all = async (...a) => (await db(...a).all()).results, run = (...a) => db(...a).run();
const text = (v, n, must = true) => { const s = String(v ?? "").replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, n); return s || !must ? s : no(400, "empty"); };
const uid = v => /^[\w-]{8,40}$/.test(v) ? v : no(400, "bad id"), mail = v => { const s = String(v ?? "").trim().toLowerCase(); return s.length < 200 && /^[^\s@<>",;]+@[^\s@<>",;]+\.[^\s@<>",;]+$/.test(s) ? s : no(400, "bad email"); };
const shirt = v => /^\d{0,3}$/.test(v ?? "") ? v ?? "" : no(400, "bad number"), int = (v, a, b) => Number.isInteger(v) && v >= a && v <= b ? v : no(400, "bad number"), bit = v => v ? 1 : 0;

// ---- signing in
const keys = {};
async function signed(env, kind, token) {                 // a sign-in of Google or Apple: their signature, for our app, not too old
  const g = kind === "google", aud = (g ? env.GOOGLE_AUD : env.APPLE_AUD || "")?.split(",").filter(Boolean) ?? [], part = String(token).split(".");
  if (part.length !== 3 || !aud.length) no(401, "sign-in");
  const raw = s => Uint8Array.from(atob(s.replaceAll("-", "+").replaceAll("_", "/")), c => c.charCodeAt(0)), read = s => JSON.parse(new TextDecoder().decode(raw(s)));
  try {
    const head = read(part[0]), d = read(part[1]), url = g ? env.GOOGLE_KEYS || "https://www.googleapis.com/oauth2/v3/certs" : env.APPLE_KEYS || "https://appleid.apple.com/auth/keys";
    if (head.alg !== "RS256") no(401, "sign-in");
    if (!keys[url]?.some(k => k.kid === head.kid)) keys[url] = (await (await fetch(url)).json()).keys;
    const k = keys[url].find(k => k.kid === head.kid) ?? no(401, "sign-in");
    const key = await crypto.subtle.importKey("jwk", { kty: k.kty, n: k.n, e: k.e }, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const iss = g ? ["https://accounts.google.com", "accounts.google.com"] : ["https://appleid.apple.com"];
    if (!await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, raw(part[2]), enc.encode(part[0] + "." + part[1])) || !iss.includes(d.iss) || !aud.includes(d.aud) || !(d.exp * 1e3 > Date.now()) || !d.email || String(d.email_verified) !== "true") no(401, "sign-in");
    return { email: mail(d.email), name: d.name };
  } catch (e) { throw e instanceof Say ? e : new Say(401, "sign-in"); }
}
async function often(env, who, most) {                    // at most so many an hour from one place
  await run(env, "DELETE FROM knocks WHERE at < ?", Date.now() - H);
  if ((await one(env, "SELECT count(*) n FROM knocks WHERE who = ?", who)).n >= most) no(429, "too often");
  await run(env, "INSERT INTO knocks VALUES (?, ?)", who, Date.now());
}
async function sendCode(req, env, d) {
  const email = mail(d.email), key = secret(env, "MAIL_KEY");
  await often(env, "ip " + (await sha(req.headers.get("CF-Connecting-IP") || "")).slice(0, 16), 20);
  await often(env, "to " + (await sha(email)).slice(0, 16), 5);
  const code = String(crypto.getRandomValues(new Uint32Array(1))[0] % 1e6).padStart(6, "0");
  await run(env, "INSERT INTO codes VALUES (?, ?, ?, 0) ON CONFLICT (email) DO UPDATE SET hash = excluded.hash, at = excluded.at, tries = 0", email, await sha(email + code), Date.now());
  const r = await fetch(env.MAIL_URL || "https://api.resend.com/emails", { method: "POST", headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
    body: JSON.stringify({ from: env.MAIL_FROM, to: [email], subject: `${code} is your Hauk code`, text: `Your code for Hauk: ${code}\n\nIt works for 10 minutes. If you did not ask for it, you can ignore this email.` }) }).catch(() => null);
  return r?.ok ? json({ ok: true }) : no(502, "email");
}
async function login(req, env, d) {
  let who;
  if (d.google || d.apple) who = await signed(env, d.google ? "google" : "apple", d.google || d.apple);
  else {
    const email = mail(d.email), c = await one(env, "UPDATE codes SET tries = tries + 1 WHERE email = ? AND at > ? AND tries < 5 RETURNING hash", email, Date.now() - 10 * 6e4);
    if (!c || !same(c.hash, await sha(email + String(d.code ?? "").trim()))) no(401, "wrong code");
    await run(env, "DELETE FROM codes WHERE email = ?", email);
    who = { email };
  }
  await run(env, "INSERT INTO users VALUES (?, ?, ?, ?) ON CONFLICT (email) DO NOTHING", crypto.randomUUID(), who.email, text(d.name || who.name || who.email.split("@")[0], 60), Date.now());
  const u = await one(env, "SELECT * FROM users WHERE email = ?", who.email), token = rand(32);
  await run(env, "DELETE FROM sessions WHERE until < ?", Date.now());
  await run(env, "INSERT INTO sessions VALUES (?, ?, ?)", await sha(token), u.id, Date.now() + 180 * DAY);
  return json({ token });
}

// ---- who may do what
const isAdmin = (env, me, club) => one(env, "SELECT 1 x FROM admins WHERE club = ? AND user = ?", club, me.id);
const admin = async (env, me, club) => await isAdmin(env, me, uid(club)) || no(403, "only an admin");
/// The team, when this person runs it.
async function runs(env, me, team) {
  const t = await one(env, "SELECT * FROM teams WHERE id = ?", uid(team)) ?? no(404, "team");
  if (await isAdmin(env, me, t.club) || await one(env, "SELECT 1 x FROM people WHERE team = ? AND user = ? AND role = 'coach' AND ok = 1", t.id, me.id)) return t;
  no(403, "only a coach");
}
const oneMatch = async (env, id) => await one(env, "SELECT * FROM matches WHERE id = ?", uid(id)) ?? no(404, "match");
async function watches(env, me, id, key) {
  const m = await oneMatch(env, id);
  if (key && (await shared(env, key))?.id === m.id) return m;
  if (await one(env, `SELECT 1 x FROM matches m JOIN teams t ON t.id = m.team JOIN clubs c ON c.id = m.club WHERE m.id = ?1 AND ${PUBLIC}`, id, Date.now())) return m;
  if (!me) no(401, "sign in");
  if (await isAdmin(env, me, m.club) || await one(env, "SELECT 1 x FROM people p JOIN teams t ON t.id = p.team WHERE p.team = ? AND p.user = ? AND p.ok = 1 AND (p.role <> 'parent' OR t.parents = 1)", m.team, me.id)) return m;
  no(403, "not your team");
}
// A stranger sees a match only while the club has a plan, so nobody can put any video there for free; three reports take it away from strangers. ?2 is now.
const PUBLIC = "t.open = 1 AND m.open = 1 AND c.paid > ?2 AND (SELECT count(*) FROM reports r WHERE r.match = m.id) < 3";
// A match with a private link: whoever has the link can watch, nobody finds it otherwise. The same limits as for a public one: a plan, and not reported.
const shared = async (env, key) => /^[0-9a-f]{32}$/.test(key ?? "") ? await one(env, "SELECT m.* FROM links l JOIN matches m ON m.id = l.match JOIN clubs c ON c.id = m.club WHERE l.key = ?1 AND c.paid > ?2 AND (SELECT count(*) FROM reports r WHERE r.match = m.id) < 3", key, Date.now()) : null;
// Live here: YouTube has it, or the own pieces still come in. A phone that died is not live for ever.
const LIVE = "(m.live = 1 AND m.done = 0 AND m.at > ?2 - 21600000 AND (m.yt IS NOT NULL OR EXISTS (SELECT 1 FROM airs x WHERE x.match = m.id AND x.done = 0 AND x.at > ?2 - 600000)))";
const AIR = "EXISTS (SELECT 1 FROM airs x WHERE x.match = m.id)", READY = "(SELECT count(*) FROM films f WHERE f.match = m.id AND f.ready = 1)";
const VIEWS = "coalesce((SELECT n FROM totals x WHERE x.match = m.id), 0)", NOW = "(SELECT count(*) FROM views x WHERE x.match = m.id AND x.at > ?2 - 75000)";
const month = () => { const d = new Date(); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth()); };
const used = async (env, club) => (await one(env, "SELECT count(*) n FROM used WHERE club = ? AND at >= ?", club, month())).n;

/// Everything this person may see, in one answer.
async function me(env, u) {
  const mine = await all(env, "SELECT * FROM people WHERE user = ?", u.id), clubs = [];
  for (const c of await all(env, "SELECT * FROM clubs WHERE id IN (SELECT club FROM admins WHERE user = ?1 UNION SELECT t.club FROM people p JOIN teams t ON t.id = p.team WHERE p.user = ?1) ORDER BY made", u.id)) {
    const boss = !!await isAdmin(env, u, c.id), teams = [];
    for (const t of await all(env, "SELECT * FROM teams WHERE club = ? ORDER BY made", c.id)) {
      const p = mine.find(p => p.team === t.id), role = boss ? "admin" : p?.role;
      if (!role) continue;
      const base = { id: t.id, name: t.name, role, no: p?.no ?? "", waiting: !boss && (!p.ok || role === "parent" && !t.parents) };
      if (base.waiting) { teams.push(base); continue; }
      const staff = boss || role === "coach";
      base.matches = (await all(env, `SELECT m.*, max(${READY}, m.done AND ${AIR}) films, ${AIR} air, ${VIEWS} views, (SELECT key FROM links l WHERE l.match = m.id) link FROM matches m WHERE team = ? ORDER BY at DESC LIMIT 500`, t.id)).map(({ team, club, link, ...m }) => ({ ...m, ...staff && { link }, home: !!m.home, done: !!m.done, live: !!m.live, air: !!m.air, open: !!m.open }));
      base.open = !!t.open;
      if (staff) base.squad = await all(env, "SELECT id, no, name, pos FROM squad WHERE team = ?", t.id);      // who watches never gets the players
      if (staff) {
        const l = await all(env, "SELECT u.id, u.name, u.email, p.role, p.no, p.ok FROM people p JOIN users u ON u.id = p.user WHERE p.team = ? ORDER BY u.name", t.id), show = ({ ok, email, ...x }) => boss ? { ...x, email } : x;
        Object.assign(base, { parents: !!t.parents, first: !!t.first, people: l.filter(x => x.ok).map(show), asks: l.filter(x => !x.ok).map(show) });
      }
      teams.push(base);
    }
    const o = { id: c.id, name: c.name, colour: c.colour, admin: boss, teams };
    if (boss || teams.some(t => t.role === "coach" && !t.waiting)) Object.assign(o, { games: c.paid > Date.now() ? c.games : 0, used: await used(env, c.id) });      // who films must know whether there is room
    if (boss) Object.assign(o, { plan: c.plan, paid: c.paid, admins: await all(env, "SELECT u.id, u.name, u.email FROM admins a JOIN users u ON u.id = a.user WHERE a.club = ?", c.id) });
    clubs.push(o);
  }
  return { id: u.id, name: u.name, email: u.email, clubs };
}

// What there is to watch, for anybody: u is null without an account, then the app sends the teams it follows itself.
// First the own teams and the followed ones, then every public match. With a team: that team's page, with all its games. Planned games are not in it: strangers need not know where children play.
const follows = q => JSON.stringify((q.get("f") || "").split(",").filter(x => /^[\w-]{8,40}$/.test(x)).slice(0, 100));
async function feed(env, u, f, team = "", only = "") {
  const l = await all(env, `SELECT m.id, m.team, m.opp, m.at, m.home, m.us, m.them, m.done, ${LIVE} live, m.yt, ${AIR} air, t.name teamName, t.open AND m.open open, c.name club, c.colour, ${VIEWS} views, CASE WHEN ${LIVE} THEN ${NOW} END now,
      max(${READY}, m.done AND ${AIR}) films,
      (EXISTS (SELECT 1 FROM admins a WHERE a.club = c.id AND a.user = ?1) OR EXISTS (SELECT 1 FROM people p WHERE p.team = t.id AND p.user = ?1 AND p.ok = 1 AND (p.role <> 'parent' OR t.parents = 1))) mine,
      (EXISTS (SELECT 1 FROM follows f WHERE f.team = t.id AND f.user = ?1) OR t.id IN (SELECT value FROM json_each(?3))) follow
    FROM matches m JOIN teams t ON t.id = m.team JOIN clubs c ON c.id = m.club
    WHERE (m.yt IS NOT NULL OR films > 0 OR air) AND m.at < ?2 + 86400000 AND (${LIVE} OR m.done = 1 AND (?4 <> '' OR ?5 <> '' OR m.at > ?2 - 2592000000)) AND (?4 = '' OR t.id = ?4) AND (?5 = '' OR m.id = ?5)
      AND (mine OR ?5 <> '' OR ${PUBLIC} AND NOT EXISTS (SELECT 1 FROM reports r WHERE r.match = m.id AND r.user = ?1))
    ORDER BY ${LIVE} DESC, mine OR follow DESC, m.at DESC LIMIT 200`, u?.id ?? "", Date.now(), f, team, only);
  return l.map(({ mine, follow, ...m }) => ({ ...m, home: !!m.home, done: !!m.done, live: !!m.live, air: !!m.air, open: !!m.open, mine: !!mine, following: !!(mine || follow) }));
}
// Public teams: found by a part of the name of the club or team, or the ones somebody follows.
async function teams(env, u, f, find) {
  const w = find == null ? null : "%" + text(find, 40, false).replace(/[\\%_]/g, "\\$&") + "%";
  if (w && w.length < 4) return [];
  return (await all(env, `SELECT t.id, t.name, c.name club, c.colour, (EXISTS (SELECT 1 FROM follows f WHERE f.team = t.id AND f.user = ?1) OR t.id IN (SELECT value FROM json_each(?3))) following
    FROM teams t JOIN clubs c ON c.id = t.club WHERE t.open = 1 AND c.paid > ?2 AND (?4 IS NULL AND following OR c.name || ' ' || t.name LIKE ?4 ESCAPE '\\') ORDER BY c.name, t.name LIMIT 30`, u?.id ?? "", Date.now(), f, w)).map(t => ({ ...t, following: !!t.following }));
}
async function page(env, u, f, id) {
  const t = await one(env, "SELECT t.id, t.name, t.open, c.name club, c.colour, c.id cid, c.paid FROM teams t JOIN clubs c ON c.id = t.club WHERE t.id = ?", uid(id)) ?? no(404, "team");
  const mine = !!u && !!(await isAdmin(env, u, t.cid) || await one(env, "SELECT 1 x FROM people p WHERE team = ? AND user = ? AND ok = 1 AND (role <> 'parent' OR (SELECT parents FROM teams WHERE id = p.team) = 1)", t.id, u.id));
  if (!mine && !(t.open && t.paid > Date.now())) no(404, "team");
  const following = f.includes(`"${t.id}"`) || !!u && !!await one(env, "SELECT 1 x FROM follows WHERE user = ? AND team = ?", u.id, t.id);
  return { id: t.id, name: t.name, club: t.club, colour: t.colour, mine, following: mine || following, games: await feed(env, u, f, t.id) };
}

// What stands behind a private link. Before the match starts only when that is.
async function behind(env, u, f, key) {
  const m = await shared(env, key) ?? no(404, "link"), [game] = await feed(env, u, f, "", m.id);
  if (game) return { game };
  const t = await one(env, "SELECT t.name, c.name club FROM teams t JOIN clubs c ON c.id = t.club WHERE t.id = ?", m.team);
  return { soon: { club: t.club, teamName: t.name, opp: m.opp, home: !!m.home, at: m.at, done: !!m.done } };
}
// How many watch. Whoever watches says so every half a minute, with a number their phone or browser made up: no name, no address. After two days only the total is left.
async function seen(env, m, who) {
  const now = Date.now();
  if (who != null) {
    if (!/^[0-9a-f]{32}$/.test(who)) no(400, "bad id");
    const old = await one(env, "SELECT 1 x FROM views WHERE match = ? AND who = ?", m.id, who);
    await run(env, "INSERT INTO views VALUES (?1, ?2, ?3) ON CONFLICT (match, who) DO UPDATE SET at = ?3", m.id, who, now);
    if (!old) { await run(env, "INSERT INTO totals VALUES (?, 1) ON CONFLICT (match) DO UPDATE SET n = n + 1", m.id); await run(env, "DELETE FROM views WHERE at < ?", now - 2 * DAY); }
  }
  return { now: (await one(env, "SELECT count(*) n FROM views WHERE match = ? AND at > ?", m.id, now - 75000)).n, all: (await one(env, "SELECT n FROM totals WHERE match = ?", m.id))?.n ?? 0 };
}

async function wipe(env, where, ...v) {                   // the video files of matches that go away
  for (const f of await all(env, `SELECT f.id, f.upload, f.ready FROM films f JOIN matches m ON m.id = f.match WHERE ${where}`, ...v)) {
    if (!f.ready) await env.FILMS.resumeMultipartUpload("f/" + f.id, f.upload).abort().catch(() => {});
    await env.FILMS.delete("f/" + f.id);
  }
  for (const a of await all(env, `SELECT a.match FROM airs a JOIN matches m ON m.id = a.match WHERE ${where}`, ...v)) await clear(env, a.match);
}
async function clear(env, match) {                        // the pieces of a live match
  for (let l; !l || l.length === 1000;) { l = (await env.FILMS.list({ prefix: `l/${match}/` })).objects.map(o => o.key); if (l.length) await env.FILMS.delete(l); }
  await run(env, "DELETE FROM airs WHERE match = ?", match);
}

// ---- invites
async function invite(env, u, d) {
  if (d.team && !d.role) {                                // one link for the team chat; "renew" closes the old one
    const t = await runs(env, u, d.team);
    if (d.renew) await run(env, "DELETE FROM invites WHERE team = ? AND role IS NULL", t.id);
    const old = await one(env, "SELECT code FROM invites WHERE team = ? AND role IS NULL", t.id), code = old?.code ?? rand(10);
    if (!old) await run(env, "INSERT INTO invites VALUES (?, ?, ?, NULL, NULL, NULL)", code, t.club, t.id);
    return json({ code });
  }
  const club = uid(d.club), role = ["admin", "coach"].includes(d.role) ? d.role : no(400, "bad role");
  await admin(env, u, club);
  const team = role === "coach" ? (await one(env, "SELECT id FROM teams WHERE id = ? AND club = ?", uid(d.team), club) ?? no(404, "team")).id : null, code = rand(16);
  await run(env, "INSERT INTO invites VALUES (?, ?, ?, ?, ?, ?)", code, club, team, role, mail(d.email), Date.now() + 14 * DAY);
  return json({ code });
}
const invited = async (env, code) => await one(env, "SELECT i.*, c.name clubName, t.name teamName, t.parents, t.first FROM invites i JOIN clubs c ON c.id = i.club LEFT JOIN teams t ON t.id = i.team WHERE code = ? AND (until IS NULL OR until > ?)", /^[0-9a-f]{20,32}$/.test(code) ? code : "", Date.now()) ?? no(404, "invite");
async function join(env, u, d) {
  const i = await invited(env, d.code);
  if (i.role) {                                           // for one person: the email they signed in with has to be the invited one
    if (i.email !== u.email) no(403, "other email");
    if (i.role === "admin") await run(env, "INSERT OR IGNORE INTO admins VALUES (?, ?)", i.club, u.id);
    else await run(env, "INSERT INTO people VALUES (?, ?, 'coach', '', 1) ON CONFLICT (team, user) DO UPDATE SET role = 'coach', ok = 1", i.team, u.id);
    await run(env, "DELETE FROM invites WHERE code = ?", i.code);
    return json({ waiting: false });
  }
  const role = ["player", "parent"].includes(d.role) ? d.role : no(400, "bad role");
  if (role === "parent" && !i.parents) no(403, "no parents");
  if (await isAdmin(env, u, i.club)) return json({ waiting: false });
  // a second try corrects the role while waiting, and never changes somebody who is already in
  await run(env, "INSERT INTO people VALUES (?, ?, ?, ?, ?) ON CONFLICT (team, user) DO UPDATE SET role = excluded.role, no = excluded.no WHERE ok = 0", i.team, u.id, role, "", bit(!i.first));
  return json({ waiting: !(await one(env, "SELECT ok FROM people WHERE team = ? AND user = ?", i.team, u.id)).ok });
}

// ---- the plan: paid on the website with Stripe, counted here
async function stripe(env, method, path, body) {
  const r = await fetch((env.STRIPE_URL || "https://api.stripe.com") + "/v1/" + path, { method, headers: { Authorization: "Bearer " + secret(env, "STRIPE_KEY") }, body: body && new URLSearchParams(body) }).catch(() => null);
  return r?.ok ? r.json() : no(502, "stripe");
}
async function pay(env, u, club, d) {
  await admin(env, u, club);
  const c = await one(env, "SELECT * FROM clubs WHERE id = ?", club), back = secret(env, "SITE");
  if (c.sub && c.paid > Date.now()) return json({ url: (await stripe(env, "POST", "billing_portal/sessions", { customer: c.customer, return_url: back })).url });      // changing and ending: Stripe's own page
  if (!GAMES[d.plan]) no(400, "bad plan");
  const p = (await stripe(env, "GET", "prices?active=true&lookup_keys[]=" + d.plan + (d.year ? "_year" : "_month"))).data[0] ?? no(501, "price is not set up");
  const s = await stripe(env, "POST", "checkout/sessions", { mode: "subscription", "line_items[0][price]": p.id, "line_items[0][quantity]": "1", client_reference_id: club, "subscription_data[metadata][club]": club, success_url: back + "?paid=1", cancel_url: back,
    ...env.TAX === "1" && { "automatic_tax[enabled]": "true", "tax_id_collection[enabled]": "true", billing_address_collection: "required" }, ...c.customer ? { customer: c.customer, ...env.TAX === "1" && { "customer_update[address]": "auto", "customer_update[name]": "auto" } } : { customer_email: u.email } });
  return json({ url: s.url });
}
async function hook(req, env) {
  const body = await req.text(), sig = req.headers.get("Stripe-Signature") || "", t = sig.match(/(?:^|,)t=(\d+)/)?.[1], want = await hmac(secret(env, "STRIPE_HOOK"), `${t}.${body}`);
  if (!t || Math.abs(Date.now() / 1e3 - t) > 300 || ![...sig.matchAll(/v1=([0-9a-f]{64})/g)].some(m => same(m[1], want))) no(400, "signature");
  const e = JSON.parse(body), o = e.data.object, id = e.type.startsWith("customer.subscription.") ? o.id : e.type === "checkout.session.completed" ? o.subscription : null;
  if (!id) return json({ ok: true });
  // The messages can arrive late or in any order, so ask Stripe how it is now instead of believing the message.
  const s = await stripe(env, "GET", "subscriptions/" + encodeURIComponent(id)), club = s.metadata?.club, it = s.items?.data?.[0], plan = it?.price?.lookup_key?.split("_")[0];
  if (!club || !GAMES[plan]) return json({ ok: true });
  const on = ["active", "trialing", "past_due"].includes(s.status), until = (it.current_period_end ?? s.current_period_end) * 1e3;
  // three days on top: a card that fails once must not stop a match
  if (on) await run(env, "UPDATE clubs SET plan = ?, games = ?, paid = ?, customer = ?, sub = ? WHERE id = ?", plan, GAMES[plan], until + 3 * DAY, s.customer, s.id, club);
  else await run(env, "UPDATE clubs SET plan = NULL, games = 0, paid = 0, sub = NULL WHERE id = ? AND sub = ?", club, s.id);
  return json({ ok: true });
}

// ---- the recordings
async function counts(env, m) {                           // this match uses a game of the plan, once; in one step, so that two phones at once cannot go over it
  await run(env, "INSERT OR IGNORE INTO used SELECT ?1, c.id, ?2 FROM clubs c WHERE c.id = ?3 AND c.paid > ?2 AND (SELECT count(*) FROM used WHERE club = c.id AND at >= ?4) < c.games", m.id, Date.now(), m.club, month());
  if (!await one(env, "SELECT 1 x FROM used WHERE match = ?", m.id)) no(402, "no games left");
}
async function film(req, env, u, m, p) {                  // /matches/<id>/film/...
  await runs(env, u, m.team);
  if (p[0] === "new" && req.method === "POST") {
    const d = await req.json(), size = int(d.size, 1, MAX), n = int(d.n ?? 0, 0, 50);
    await counts(env, m);
    const old = await one(env, "SELECT * FROM films WHERE match = ? AND n = ?", m.id, n);
    if (old?.ready) return json({ id: old.id, ready: true });
    if (old && old.size === size) return json({ id: old.id });
    if (old) { await env.FILMS.resumeMultipartUpload("f/" + old.id, old.upload).abort().catch(() => {}); await run(env, "DELETE FROM films WHERE id = ?", old.id); }
    const id = rand(16), up = await env.FILMS.createMultipartUpload("f/" + id, { httpMetadata: { contentType: "video/mp4" } });
    await run(env, "INSERT INTO films VALUES (?, ?, ?, ?, ?, ?, 0)", id, m.id, n, size, int(d.seconds ?? 0, 0, 50000), up.uploadId);
    return json({ id });
  }
  const f = await one(env, "SELECT * FROM films WHERE id = ? AND match = ?", p[0] ?? "", m.id) ?? no(404, "film"), up = env.FILMS.resumeMultipartUpload("f/" + f.id, f.upload);
  try {
    if (req.method === "PUT" && /^[1-9]\d{0,3}$/.test(p[1])) {
      const n = Number(req.headers.get("Content-Length"));
      return n > 0 && n <= PIECE ? json({ etag: (await up.uploadPart(Number(p[1]), req.body)).etag }) : no(413, "bad piece");
    }
    if (req.method === "POST" && p[1] === "done") {
      if (!f.ready) {
        const o = await env.FILMS.head("f/" + f.id) ?? await up.complete((await req.json()).parts);
        if (o.size !== f.size) { await env.FILMS.delete("f/" + f.id); await run(env, "DELETE FROM films WHERE id = ?", f.id); no(410, "start again"); }
        await run(env, "UPDATE films SET ready = 1 WHERE id = ?", f.id);
      }
      return json({ ok: true });
    }
  } catch (e) {
    if (e instanceof Say) throw e;
    if (!/10024|10025|does not exist|could not be found/i.test(e.message)) no(503, "storage is busy");
    await run(env, "DELETE FROM films WHERE id = ?", f.id); no(410, "start again");
  }
  no(404, "not found");
}
// The own live: the phone cuts the match into pieces of about 4 seconds and puts them here, then the list of all pieces so far. Players ask for the list again and again (HLS).
// Afterwards the same pieces are the video of the match, until the better recording of the phone is here.
const RUN = "\\d{10,13}", ONE = new RegExp(`^${RUN}(\\.mp4|-\\d{1,5}\\.m4s)$`), LINE = new RegExp(`^(#EXTM3U|#EXT-X-(VERSION:\\d+|TARGETDURATION:\\d+|MEDIA-SEQUENCE:0|PLAYLIST-TYPE:EVENT|INDEPENDENT-SEGMENTS|DISCONTINUITY|ENDLIST|MAP:URI="${RUN}\\.mp4")|#EXTINF:\\d+(\\.\\d+)?,|${RUN}-\\d{1,5}\\.m4s)$`);
async function air(req, env, u, m, [name]) {              // /matches/<id>/air/<file>
  await runs(env, u, m.team);
  if (req.method === "DELETE" && !name) { await clear(env, m.id); return json({ ok: true }); }
  if (req.method !== "PUT" || m.done && !await one(env, "SELECT 1 x FROM airs WHERE match = ?", m.id)) no(404, "not found");
  const size = Number(req.headers.get("Content-Length"));
  if (name === "i.m3u8") {
    if (!(size > 0 && size < 1e6)) no(413, "too long");
    const t = (await req.text()).trim(), l = t.split("\n");
    if (l[0] !== "#EXTM3U" || !l.every(x => LINE.test(x))) no(400, "bad list");      // nothing in it can point anywhere else
    await env.FILMS.put(`l/${m.id}/${name}`, t + "\n");
    await run(env, "INSERT INTO airs VALUES (?1, ?2, ?3) ON CONFLICT (match) DO UPDATE SET at = ?2, done = ?3", m.id, Date.now(), bit(l.at(-1) === "#EXT-X-ENDLIST"));
    return json({ ok: true });
  }
  if (!ONE.test(name ?? "")) no(404, "not found");
  if (!(size > 0 && size < 12e6)) no(413, "bad piece");
  if (name.endsWith(".mp4")) await counts(env, m); else if (!await one(env, "SELECT 1 x FROM used WHERE match = ?", m.id)) no(402, "no games left");
  await env.FILMS.put(`l/${m.id}/${name}`, req.body);
  return json({ ok: true });
}
const airUrl = async (req, env, id) => { const until = Date.now() + 6 * H; return `${new URL(req.url).origin}/l/${id}/${until}/${(await hmac(secret(env, "SIGN"), "l" + id + until)).slice(0, 40)}/i.m3u8`; };
async function onAir(req, env, m) {
  const a = await one(env, "SELECT * FROM airs WHERE match = ?", m.id) ?? no(404, "not live");
  return json({ url: await airUrl(req, env, m.id), live: !a.done && a.at > Date.now() - 6e5 });
}
async function piece(req, env, [, id, until, sig, name]) {
  if (!/^[\w-]{8,40}$/.test(id) || !(Number(until) > Date.now()) || !same(String(sig), (await hmac(secret(env, "SIGN"), "l" + id + until)).slice(0, 40))) no(403, "this link is too old");
  const list = name === "i.m3u8", o = (list || ONE.test(name ?? "")) && await env.FILMS.get(`l/${id}/${name}`) || no(404, "not found");
  return new Response(req.method === "HEAD" ? null : o.body, { headers: { ...HEAD, "Content-Type": list ? "application/vnd.apple.mpegurl" : "video/mp4", "Cache-Control": list ? "no-cache" : "private, max-age=21600, immutable", "X-Robots-Tag": "noindex", ...!list && { "Content-Length": o.size } } });
}
async function look(req, env, m) {                        // addresses that work for six hours: a video player cannot send a sign-in
  const until = Date.now() + 6 * H, key = secret(env, "SIGN");
  const l = await Promise.all((await all(env, "SELECT id, seconds FROM films WHERE match = ? AND ready = 1 ORDER BY n", m.id)).map(async f => ({ seconds: f.seconds, url: `${new URL(req.url).origin}/v/${f.id}/${until}/${(await hmac(key, f.id + until)).slice(0, 40)}.mp4` })));
  if (!l.length && m.done && await one(env, "SELECT 1 x FROM airs WHERE match = ?", m.id)) l.push({ seconds: 0, url: await airUrl(req, env, m.id) });
  return json(l);
}
async function video(req, env, [, id, until, sig]) {
  if (!/^[0-9a-f]{32}$/.test(id) || !(Number(until) > Date.now()) || !same(String(sig), (await hmac(secret(env, "SIGN"), id + until)).slice(0, 40) + ".mp4")) no(403, "this link is too old");
  const key = "f/" + id, o = (req.method === "HEAD" ? await env.FILMS.head(key) : await env.FILMS.get(key, { range: req.headers }).catch(() => null)) ?? no(404, "not found");
  const h = new Headers({ ...HEAD, "Content-Type": "video/mp4", ETag: o.httpEtag, "Accept-Ranges": "bytes", "Cache-Control": "private, max-age=21600", "X-Robots-Tag": "noindex", "Content-Length": o.size });
  if (req.method === "HEAD" || !req.headers.has("Range") || !o.range) return new Response(req.method === "HEAD" ? null : o.body, { headers: h });
  const from = o.range.offset ?? o.size - o.range.suffix, n = o.range.length ?? o.size - from;
  h.set("Content-Range", `bytes ${from}-${from + n - 1}/${o.size}`); h.set("Content-Length", n);
  return new Response(o.body, { status: 206, headers: h });
}

// ---- everything the app asks; only the first four work without a sign-in
async function signedIn(req, env, p) {
  const token = (req.headers.get("Authorization") || "").replace(/^Bearer /, ""), hash = await sha(token);
  const u = token ? await one(env, "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user WHERE s.hash = ? AND s.until > ?", hash, Date.now()) : null;
  const [a, id, b, x] = p, go = req.method + " " + a + (id ? "/" + (b ?? "") : ""), q = new URL(req.url).searchParams, f = follows(q);
  if (!u && token) no(401, "sign in");
  switch (go) {                                           // like YouTube: watching what is public needs no account
    case "GET feed": return json(await feed(env, u, f));
    case "GET teams": return json(await teams(env, u, f, q.get("q")));
    case "GET teams/page": return json(await page(env, u, f, id));
    case "GET matches/air": return onAir(req, env, await watches(env, u, id, q.get("k")));
    case "GET matches/films": return look(req, env, await watches(env, u, id, q.get("k")));
    case "GET shared/": return json(await behind(env, u, f, id));
    case "GET matches/seen": return json(await seen(env, await watches(env, u, id, q.get("k"))));
    case "POST matches/seen": return json(await seen(env, await watches(env, u, id, q.get("k")), String((await req.json().catch(() => ({}))).who)));
  }
  if (!u) no(401, "sign in");
  if (a === "matches" && b === "film") return film(req, env, u, await oneMatch(env, id), p.slice(3));
  if (a === "matches" && b === "air") return air(req, env, u, await oneMatch(env, id), p.slice(3));
  const d = ["POST", "PUT", "PATCH"].includes(req.method) ? await req.json().catch(() => ({})) : {}, ok = json({ ok: true });
  switch (go) {
    case "GET me": return json(await me(env, u));
    case "PATCH me": await run(env, "UPDATE users SET name = ? WHERE id = ?", text(d.name, 60), u.id); return ok;
    case "DELETE me": {                                   // gone for good; a club must not be left without an admin
      if (await one(env, "SELECT 1 x FROM admins a WHERE user = ?1 AND NOT EXISTS (SELECT 1 FROM admins b WHERE b.club = a.club AND b.user <> ?1)", u.id)) no(409, "last admin");
      await run(env, "DELETE FROM users WHERE id = ?", u.id); return ok;
    }
    case "POST logout": await run(env, "DELETE FROM sessions WHERE hash = ?", hash); return ok;
    case "POST clubs": {
      if ((await one(env, "SELECT count(*) n FROM admins WHERE user = ?", u.id)).n >= 5) no(429, "too many clubs");
      const c = crypto.randomUUID();
      await env.DB.batch([db(env, "INSERT INTO clubs (id, name, colour, made) VALUES (?, ?, ?, ?)", c, text(d.name, 60), int(d.colour ?? 0, 0, 5), Date.now()), db(env, "INSERT INTO admins VALUES (?, ?)", c, u.id)]);
      return json({ id: c });
    }
    case "PATCH clubs/": await admin(env, u, id); await run(env, "UPDATE clubs SET name = ?, colour = ? WHERE id = ?", text(d.name, 60), int(d.colour, 0, 5), id); return ok;
    case "DELETE clubs/": {
      await admin(env, u, id);
      if ((await one(env, "SELECT sub FROM clubs WHERE id = ?", id)).sub) no(409, "end the plan first");
      await wipe(env, "m.club = ?", id); await run(env, "DELETE FROM clubs WHERE id = ?", id); return ok;
    }
    case "POST clubs/pay": return pay(env, u, id, d);
    case "DELETE clubs/admins": {
      await admin(env, u, id);
      const r = await run(env, "DELETE FROM admins WHERE club = ?1 AND user = ?2 AND (SELECT count(*) FROM admins WHERE club = ?1) > 1", id, uid(x));
      return r.meta.changes ? ok : no(409, "last admin");
    }
    case "PUT teams/": {
      const old = await one(env, "SELECT club FROM teams WHERE id = ?", uid(id));
      if (old) { await runs(env, u, id); await run(env, "UPDATE teams SET name = ?, parents = ?, first = ? WHERE id = ?", text(d.name, 40), bit(d.parents), bit(d.first), id); if (d.open != null && await isAdmin(env, u, old.club)) await run(env, "UPDATE teams SET open = ? WHERE id = ?", bit(d.open), id); }
      else { await admin(env, u, d.club); await run(env, "INSERT INTO teams VALUES (?, ?, ?, ?, ?, ?, ?)", id, d.club, text(d.name, 40), bit(d.parents), bit(d.first), Date.now(), bit(d.open)); }
      return ok;
    }
    case "DELETE teams/": { const t = await runs(env, u, id); await admin(env, u, t.club); await wipe(env, "m.team = ?", id); await run(env, "DELETE FROM teams WHERE id = ?", id); return ok; }
    case "PUT teams/follow": if (!await one(env, "SELECT 1 x FROM teams WHERE id = ? AND open = 1", id)) no(404, "team"); await run(env, "INSERT OR IGNORE INTO follows VALUES (?, ?)", u.id, id); return ok;
    case "DELETE teams/follow": await run(env, "DELETE FROM follows WHERE user = ? AND team = ?", u.id, id); return ok;
    case "POST matches/report": await oneMatch(env, id); await run(env, "INSERT OR IGNORE INTO reports VALUES (?, ?)", id, u.id); return ok;
    case "PUT teams/squad": {
      await runs(env, u, id);
      const r = await run(env, "INSERT INTO squad VALUES (?, ?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET no = excluded.no, name = excluded.name, pos = excluded.pos WHERE team = excluded.team", uid(x), id, shirt(d.no), text(d.name, 60, false), text(d.pos, 20, false));
      return r.meta.changes ? ok : no(403, "other team");
    }
    case "DELETE teams/squad": await runs(env, u, id); await run(env, "DELETE FROM squad WHERE id = ? AND team = ?", uid(x), id); return ok;
    case "PATCH teams/people": case "DELETE teams/people": {
      const t = await runs(env, u, id), p = await one(env, "SELECT * FROM people WHERE team = ? AND user = ?", id, uid(x)) ?? no(404, "person"), role = d.role ?? p.role;
      if (!["coach", "player", "parent"].includes(role)) no(400, "bad role");
      if (p.role === "coach" || role === "coach") await admin(env, u, t.club);        // only an admin makes or removes a coach
      if (req.method === "DELETE") await run(env, "DELETE FROM people WHERE team = ? AND user = ?", id, x);
      else await run(env, "UPDATE people SET role = ?, no = ?, ok = 1 WHERE team = ? AND user = ?", role, shirt(d.no ?? p.no), id, x);
      return ok;
    }
    case "PUT matches/": {
      const old = await one(env, "SELECT team, open FROM matches WHERE id = ?", uid(id)), t = await runs(env, u, d.team);
      if (old && old.team !== t.id) await runs(env, u, old.team);
      if (old && (await one(env, "SELECT club FROM matches WHERE id = ?", id)).club !== t.club) no(403, "other club");
      const yt = d.yt == null ? null : /^[\w-]{11}$/.test(d.yt) ? d.yt : no(400, "bad video"), goals = v => v == null ? null : int(v, 0, 99);
      await run(env, "INSERT INTO matches VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET team = excluded.team, opp = excluded.opp, at = excluded.at, home = excluded.home, comp = excluded.comp, us = excluded.us, them = excluded.them, done = excluded.done, yt = excluded.yt, live = excluded.live, open = excluded.open",
        id, t.id, t.club, text(d.opp, 60), int(d.at, 1, 1e13), bit(d.home), text(d.comp, 20, false), goals(d.us), goals(d.them), bit(d.done), yt, bit(d.live && !d.done), bit(d.open ?? old?.open ?? 1));
      if (d.link === null) await run(env, "DELETE FROM links WHERE match = ?", id);          // an older app does not know links and sends nothing: then it stays
      else if (d.link !== undefined) { if (!/^[0-9a-f]{32}$/.test(d.link)) no(400, "bad link"); await run(env, "INSERT INTO links VALUES (?, ?) ON CONFLICT (match) DO UPDATE SET key = excluded.key", id, d.link); }
      return ok;
    }
    case "DELETE matches/": { const m = await oneMatch(env, id); await runs(env, u, m.team); await wipe(env, "m.id = ?", id); await run(env, "DELETE FROM matches WHERE id = ?", id); return ok; }
    case "POST invites": return invite(env, u, d);
    case "GET invites/": { const i = await invited(env, id); return json({ club: i.clubName, team: i.teamName, role: i.role, parents: !!i.parents }); }
    case "POST join": return join(env, u, d);
  }
  no(404, "not found");
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: HEAD });
    const p = new URL(req.url).pathname.split("/").slice(1);
    try {
      if (p[0] === "v" && ["GET", "HEAD"].includes(req.method)) return await video(req, env, p);
      if (p[0] === "l" && ["GET", "HEAD"].includes(req.method)) return await piece(req, env, p);
      if (p[0] === "stripe" && req.method === "POST") return await hook(req, env);
      if (p[0] === "code" && req.method === "POST") return await sendCode(req, env, await req.json().catch(() => ({})));
      if (p[0] === "login" && req.method === "POST") return await login(req, env, await req.json().catch(() => ({})));
      return await signedIn(req, env, p);
    } catch (e) {
      if (e instanceof Say) return json({ error: e.message }, e.status);
      console.error(e.stack || e);
      return json({ error: "server" }, 500);
    }
  },
};
