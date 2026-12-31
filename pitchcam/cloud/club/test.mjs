// Checks of the accounts server on Cloudflare's local simulator, with stand-ins for the email, Google, Apple and Stripe. No account needed.
//   node test.mjs serve      leaves it running for trying the app; http://127.0.0.1:8792/code gives the last code that was sent by email, /paid?club=<id> gives a club a plan
//   node test.mjs            (takes npx wrangler; WRANGLER=/path/to/wrangler.js for one that is already there)
import assert from "node:assert"; import { spawn, execFileSync } from "node:child_process"; import crypto from "node:crypto"; import fs from "node:fs"; import http from "node:http"; import os from "node:os"; import path from "node:path";

const here = import.meta.dirname, dir = fs.mkdtempSync(path.join(os.tmpdir(), "hauk-club-")), W = process.env.WRANGLER ? ["node", process.env.WRANGLER] : ["npx", "wrangler"], P = 8791, Q = 8792, U = `http://127.0.0.1:${P}`, F = `http://127.0.0.1:${Q}`;
for (const f of ["worker.js", "wrangler.toml", "schema.sql"]) fs.copyFileSync(path.join(here, f), path.join(dir, f));
const vars = { MAIL_KEY: "mail-key-for-tests", MAIL_FROM: "Hauk <a@b.dev>", MAIL_URL: F + "/mail", SIGN: "a-long-secret-for-tests", STRIPE_KEY: "stripe-key-for-tests", STRIPE_HOOK: "stripe-hook-for-tests", STRIPE_URL: F, SITE: "https://site.dev/account", GOOGLE_KEYS: F + "/keys", APPLE_KEYS: F + "/keys", GOOGLE_AUD: "our-app", APPLE_AUD: "our-bundle" };
fs.writeFileSync(path.join(dir, ".dev.vars"), Object.entries(vars).map(([k, v]) => `${k}="${v}"`).join("\n"));

const pair = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 }), other = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 }), mails = [], subs = {}, asked = [];
const stand = http.createServer((q, r) => { let b = ""; q.on("data", d => b += d).on("end", () => {
  const u = new URL(q.url, F), say = d => { r.setHeader("Content-Type", "application/json"); r.end(JSON.stringify(d)); };
  if (u.pathname === "/mail") { mails.push(JSON.parse(b)); return say({ id: 1 }); }
  if (u.pathname === "/code") return say(mails.at(-1)?.text.match(/\d{6}/)[0] ?? "");
  if (u.pathname === "/paid") { const c = u.searchParams.get("club"), k = "sub_" + c; subs[k] = { id: k, customer: "cus_1", status: "active", metadata: { club: c }, items: { data: [{ current_period_end: Date.now() / 1e3 + 86400, price: { lookup_key: "team_month" } }] } }; return void hook(k).then(say); }
  if (u.pathname === "/keys") return say({ keys: [{ ...pair.publicKey.export({ format: "jwk" }), kid: "k1" }] });
  asked.push(q.method + " " + u.pathname + " " + b);
  if (u.pathname === "/v1/prices") return say({ data: [{ id: "price_" + u.searchParams.get("lookup_keys[]") }] });
  if (u.pathname === "/v1/checkout/sessions") return say({ url: "https://checkout.dev/" });
  if (u.pathname === "/v1/billing_portal/sessions") return say({ url: "https://portal.dev/" });
  if (u.pathname.startsWith("/v1/subscriptions/")) return say(subs[u.pathname.split("/")[3]]);
  r.statusCode = 404; r.end();
}); }).listen(Q);

const b64 = o => Buffer.from(JSON.stringify(o)).toString("base64url");
const jwt = (d, k = pair) => { const s = b64({ alg: "RS256", kid: "k1" }) + "." + b64({ iss: "https://accounts.google.com", aud: "our-app", exp: Date.now() / 1e3 + 600, email_verified: true, ...d }); return s + "." + crypto.sign("sha256", Buffer.from(s), k.privateKey).toString("base64url"); };
let ip = 0;
const call = async (who, method, p, body) => { const r = await fetch(U + p, { method, headers: { "Content-Type": "application/json", "CF-Connecting-IP": "10.0.0." + ip++, ...who && { Authorization: "Bearer " + who } }, body: body && JSON.stringify(body) }); return { s: r.status, d: await r.json() }; };
const ok = async (...a) => { const r = await call(...a); assert.equal(r.s, 200, a.slice(1, 3).join(" ") + " " + JSON.stringify(r.d)); return r.d; };
const not = async (s, ...a) => { const r = await call(...a); assert.equal(r.s, s, a.slice(1, 3).join(" ") + " " + JSON.stringify(r.d)); return r.d; };
const google = async (email, name) => (await ok(null, "POST", "/login", { google: jwt({ email, name }) })).token;
const hook = async (sub, type = "customer.subscription.updated", key = vars.STRIPE_HOOK, t = Math.floor(Date.now() / 1e3)) => { const b = JSON.stringify({ type, data: { object: { id: sub, subscription: sub } } }); return (await fetch(U + "/stripe", { method: "POST", headers: { "Stripe-Signature": `t=${t},v1=${crypto.createHmac("sha256", key).update(t + "." + b).digest("hex")}` }, body: b })).status; };
const id = () => crypto.randomUUID().toUpperCase(), game = (team, x = {}) => ({ team, opp: "Westgate", at: Date.now(), home: true, comp: "League", ...x });
const s = {};

const tests = {
  async "a code by email, wrong codes, too many tries"() {
    await not(400, null, "POST", "/code", { email: "nobody" }); await ok(null, "POST", "/code", { email: "Boss@Club.dev " });
    const code = mails.at(-1).text.match(/\d{6}/)[0], bad = code === "000000" ? "111111" : "000000"; assert.deepEqual(mails.at(-1).to, ["boss@club.dev"]);
    await not(401, null, "POST", "/login", { email: "boss@club.dev", code: bad });
    s.boss = (await ok(null, "POST", "/login", { email: "boss@club.dev", code, name: "Alex" })).token;
    await not(401, null, "POST", "/login", { email: "boss@club.dev", code });
    await ok(null, "POST", "/code", { email: "x@y.dev" }); const c = mails.at(-1).text.match(/\d{6}/)[0], w = c === "000000" ? "111111" : "000000";
    for (let i = 0; i < 5; i++) await not(401, null, "POST", "/login", { email: "x@y.dev", code: w });
    await not(401, null, "POST", "/login", { email: "x@y.dev", code: c });
    for (let i = 0; i < 4; i++) await ok(null, "POST", "/code", { email: "x@y.dev" }); await not(429, null, "POST", "/code", { email: "x@y.dev" });
    await not(401, null, "GET", "/me"); await not(401, "0".repeat(64), "GET", "/me");
  },
  async "Google and Apple: only their signature, for our app"() {
    for (const t of [jwt({ email: "a@b.dev" }, other), jwt({ email: "a@b.dev", aud: "another-app" }), jwt({ email: "a@b.dev", exp: 1 }), jwt({ email: "a@b.dev", email_verified: false }), jwt({ email: "a@b.dev", iss: "https://evil.dev" }), "a.b.c", "x"]) await not(401, null, "POST", "/login", { google: t });
    await not(401, null, "POST", "/login", { apple: jwt({ email: "a@b.dev" }) });
    const t = (await ok(null, "POST", "/login", { apple: jwt({ email: "boss@club.dev", iss: "https://appleid.apple.com", aud: "our-bundle" }) })).token;
    assert.equal((await ok(t, "GET", "/me")).name, "Alex", "the same email is the same person"); await ok(t, "POST", "/logout"); await not(401, t, "GET", "/me");
  },
  async "a club, teams, squad, matches"() {
    s.club = (await ok(s.boss, "POST", "/clubs", { name: "Northvale <b>" })).id; s.t1 = id(); s.t2 = id(); s.m1 = id(); s.m2 = id(); s.kid = id();
    for (const [t, name] of [[s.t1, "U13"], [s.t2, "U18"]]) await ok(s.boss, "PUT", "/teams/" + t, { club: s.club, name, parents: true, first: true });
    await ok(s.boss, "PUT", `/teams/${s.t1}/squad/${s.kid}`, { no: "12", name: "Adam", pos: "Defender" }); await ok(s.boss, "PUT", `/teams/${s.t1}/squad/${id()}`, { no: "20", name: "Kai" });
    await ok(s.boss, "PUT", "/matches/" + s.m1, game(s.t1)); await ok(s.boss, "PUT", "/matches/" + s.m2, game(s.t2)); await ok(s.boss, "PUT", "/matches/" + s.m1, game(s.t1, { us: 2, them: 1, done: true }));
    await not(400, s.boss, "PUT", "/matches/" + s.m1, game(s.t1, { yt: "javascript:x" }));
    const c = (await ok(s.boss, "GET", "/me")).clubs[0]; assert.equal(c.name, "Northvale b"); assert.equal(c.teams.length, 2); assert.equal(c.teams[0].matches[0].us, 2); assert.equal(c.teams[0].squad.length, 2);
  },
  async "invites: a parent waits, a coach needs the invited email"() {
    const { code } = await ok(s.boss, "POST", "/invites", { team: s.t1 }); s.link = code; assert.equal((await ok(s.boss, "POST", "/invites", { team: s.t1 })).code, code);
    s.dad = await google("dad@home.dev", "Peter"); const i = await ok(s.dad, "GET", "/invites/" + code); assert.ok(!JSON.stringify(i).includes("Adam"), "no names of children in the link");
    await not(400, s.dad, "POST", "/join", { code, role: "admin" }); await not(400, s.dad, "POST", "/join", { code, role: "coach" });
    assert.ok((await ok(s.dad, "POST", "/join", { code, role: "parent", no: "12" })).waiting);
    let t = (await ok(s.dad, "GET", "/me")).clubs[0].teams; assert.equal(t.length, 1); assert.ok(t[0].waiting && !t[0].matches);
    await not(403, s.dad, "GET", `/matches/${s.m1}/films`);
    const c = await ok(s.boss, "POST", "/invites", { club: s.club, team: s.t1, role: "coach", email: "coach@club.dev" }); await not(403, s.dad, "POST", "/join", { code: c.code });
    s.coach = await google("coach@club.dev", "Sam"); await ok(s.coach, "POST", "/join", { code: c.code }); await not(404, s.coach, "POST", "/join", { code: c.code });
    s.dadId = (await ok(s.coach, "GET", "/me")).clubs[0].teams[0].asks[0].id; await ok(s.coach, "PATCH", `/teams/${s.t1}/people/${s.dadId}`, { no: "12" });
  },
  async "a supporter sees the matches, no players"() {
    const d = await ok(s.dad, "GET", "/me"), c = d.clubs[0], t = c.teams[0]; assert.equal(c.teams.length, 1); assert.ok(!t.squad && !/Adam/.test(JSON.stringify(d))); assert.equal(t.matches.length, 1);
    assert.ok(!t.people && !t.asks && !("plan" in c) && !c.admins && !/coach@|boss@|Kai|U18/.test(JSON.stringify(d)));
    for (const a of [["PUT", "/matches/" + s.m1, game(s.t1)], ["DELETE", "/matches/" + s.m1], ["PUT", "/teams/" + s.t1, { name: "x" }], ["DELETE", "/teams/" + s.t1], ["PUT", `/teams/${s.t1}/squad/${s.kid}`, { no: "1" }], ["PATCH", `/teams/${s.t1}/people/${s.dadId}`, { role: "coach" }], ["POST", "/invites", { team: s.t1 }], ["PATCH", "/clubs/" + s.club, { name: "x", colour: 1 }], ["POST", `/clubs/${s.club}/pay`, { plan: "team" }], ["POST", `/matches/${s.m1}/film/new`, { size: 5 }], ["GET", `/matches/${s.m2}/films`], ["PUT", "/teams/" + id(), { club: s.club, name: "x" }], ["DELETE", "/clubs/" + s.club]]) await not(403, s.dad, ...a);
    await ok(s.dad, "POST", "/join", { code: s.link, role: "player", no: "20" }); assert.equal((await ok(s.dad, "GET", "/me")).clubs[0].teams[0].no, "12", "the link changes nothing afterwards");
  },
  async "a coach runs the own team only"() {
    const c = (await ok(s.coach, "GET", "/me")).clubs[0]; assert.equal(c.teams.length, 1); assert.ok(!JSON.stringify(c).includes("dad@home.dev"));
    for (const a of [["PUT", "/matches/" + s.m2, game(s.t1)], ["PUT", "/matches/" + s.m1, game(s.t2)], ["DELETE", "/teams/" + s.t1], ["PATCH", `/teams/${s.t1}/people/${s.dadId}`, { role: "coach" }], ["POST", "/invites", { club: s.club, role: "admin", email: "a@b.dev" }], ["DELETE", `/clubs/${s.club}/admins/${id()}`]]) await not(403, s.coach, ...a);
    await ok(s.coach, "PUT", "/teams/" + s.t2.replace(/.$/, "") + "x", { club: s.club, name: "x" }).then(() => assert.fail("a coach made a team"), () => {});
    // another club's admin cannot take a player or a match by its id
    const evil = await google("evil@other.dev"), k = (await ok(evil, "POST", "/clubs", { name: "Other" })).id, t = id(); await ok(evil, "PUT", "/teams/" + t, { club: k, name: "E", parents: true });
    await not(403, evil, "PUT", `/teams/${t}/squad/${s.kid}`, { no: "9", name: "x" }); await not(403, evil, "PUT", "/matches/" + s.m1, game(t)); await not(403, evil, "GET", `/matches/${s.m1}/films`); await not(403, evil, "PUT", "/teams/" + s.t1, { club: k, name: "x" }); s.evil = evil;
  },
  async "live: the parent sees it at once"() {
    await ok(s.coach, "PUT", "/matches/" + s.m1, game(s.t1, { yt: "abcdefghijk", live: true })); let m = (await ok(s.dad, "GET", "/me")).clubs[0].teams[0].matches[0]; assert.ok(m.live && m.yt === "abcdefghijk");
    await ok(s.coach, "PUT", "/matches/" + s.m1, game(s.t1, { yt: "abcdefghijk", live: true, done: true })); m = (await ok(s.dad, "GET", "/me")).clubs[0].teams[0].matches[0]; assert.ok(!m.live);
  },
  async "the plan: only Stripe can switch it on, and it ends"() {
    await not(402, s.coach, "POST", `/matches/${s.m1}/film/new`, { size: 5 });
    await not(400, s.boss, "POST", `/clubs/${s.club}/pay`, { plan: "free" }); assert.equal((await ok(s.boss, "POST", `/clubs/${s.club}/pay`, { plan: "starter", year: true })).url, "https://checkout.dev/"); assert.ok(asked.at(-1).includes("price_starter_year") && asked.at(-1).includes(s.club));
    subs.sub_1 = { id: "sub_1", customer: "cus_1", status: "active", metadata: { club: s.club }, items: { data: [{ current_period_end: Date.now() / 1e3 + 86400, price: { lookup_key: "starter_year" } }] } };
    assert.equal(await hook("sub_1", undefined, "another-key"), 400); assert.equal(await hook("sub_1", undefined, undefined, 1000), 400); assert.equal((await ok(s.boss, "GET", "/me")).clubs[0].games, 0);
    assert.equal(await hook("sub_1", "checkout.session.completed"), 200); const c = (await ok(s.boss, "GET", "/me")).clubs[0]; assert.equal(c.plan, "starter"); assert.equal(c.games, 5);
    assert.equal((await ok(s.boss, "POST", `/clubs/${s.club}/pay`, {})).url, "https://portal.dev/"); await not(409, s.boss, "DELETE", "/clubs/" + s.club);
  },
  async "everything to watch: own and followed teams first, strangers only what a club shows"() {
    const fan = await google("fan@world.dev"), see = async t => (await ok(t, "GET", "/feed")).map(m => m.id), team = o => ({ name: "U13 Boys", parents: true, first: true, open: o });
    await ok(s.coach, "PUT", "/matches/" + s.m1, { ...game(s.t1, { yt: "abcdefghijk", live: true }), at: Date.now() }); assert.deepEqual(await see(fan), []); assert.deepEqual(await see(s.dad), [s.m1]); await not(404, fan, "PUT", `/teams/${s.t1}/follow`);
    await ok(s.coach, "PUT", "/teams/" + s.t1, team(true)); assert.deepEqual(await see(fan), [], "a coach cannot open it"); await ok(s.boss, "PUT", "/teams/" + s.t1, team(true)); let [m] = await ok(fan, "GET", "/feed"); assert.ok(m.live && !m.following && m.club === "Northvale b"); assert.ok(!/Adam|Kai|@/.test(JSON.stringify(m)));
    await ok(fan, "PUT", `/teams/${s.t1}/follow`); assert.ok((await ok(fan, "GET", "/feed"))[0].following); await ok(fan, "GET", `/matches/${s.m1}/films`); assert.equal((await ok(fan, "GET", "/teams"))[0].id, s.t1); await ok(fan, "DELETE", `/teams/${s.t1}/follow`);
    // without any account: the same public games, the page of the team, the search; following is kept by the app itself
    assert.deepEqual(await see(null), [s.m1]); assert.ok((await ok(null, "GET", "/feed?f=" + s.t1))[0].following); const pg = await ok(null, "GET", `/teams/${s.t1}/page`); assert.deepEqual([pg.name, pg.games.length, pg.mine, pg.following], ["U13 Boys", 1, false, false]); assert.ok(!/Adam|Kai|@|squad|people/.test(JSON.stringify(pg)));
    const find = async q => (await ok(null, "GET", "/teams?q=" + encodeURIComponent(q))).map(t => t.id); assert.deepEqual(await find("northvale b u13"), [s.t1]); for (const q of ["U18", "%%", "__", "x' OR 1=1", "n"]) assert.deepEqual(await find(q), []); assert.equal((await ok(null, "GET", "/teams?f=" + s.t1)).length, 1); await not(404, null, "GET", `/teams/${s.t2}/page`); await not(401, null, "GET", `/matches/${s.m2}/films`);
    for (const a of [["PUT", `/teams/${s.t1}/follow`], ["POST", `/matches/${s.m1}/report`], ["PUT", "/matches/" + s.m1, game(s.t1)], ["GET", "/me"], ["POST", "/clubs", { name: "x" }]]) await not(401, null, ...a);
    // one game only for the team, although the team is public; an app that does not send it changes nothing
    const g = { ...game(s.t1, { yt: "abcdefghijk", live: true }), at: Date.now() }; await ok(s.coach, "PUT", "/matches/" + s.m1, { ...g, open: false }); await ok(s.coach, "PUT", "/matches/" + s.m1, g); assert.deepEqual(await see(null), []); await not(401, null, "GET", `/matches/${s.m1}/films`); await not(403, fan, "GET", `/matches/${s.m1}/films`); assert.deepEqual(await see(s.dad), [s.m1]); await ok(s.coach, "PUT", "/matches/" + s.m1, { ...g, open: true });
    await ok(fan, "POST", `/matches/${s.m1}/report`); assert.deepEqual(await see(fan), []); const b = await google("b@world.dev"); assert.equal((await see(b)).length, 1); for (const e of ["c@world.dev", "d@world.dev"]) await ok(await google(e), "POST", `/matches/${s.m1}/report`); assert.deepEqual(await see(b), []); assert.deepEqual(await see(s.dad), [s.m1]);
    await not(401, null, "GET", `/matches/${s.m1}/films`); await ok(s.boss, "PUT", "/teams/" + s.t1, team(false)); await not(404, null, "GET", `/teams/${s.t1}/page`); assert.equal((await ok(s.dad, "GET", `/teams/${s.t1}/page`)).games.length, 1); await ok(s.coach, "PUT", "/matches/" + s.m1, game(s.t1));
  },
  async "a private link: whoever has it can watch, nobody finds it; the viewers are counted"() {
    const m = id(), k = crypto.randomBytes(16).toString("hex"), k2 = crypto.randomBytes(16).toString("hex"), g = { ...game(s.t1, {}), at: Date.now(), open: false }, on = { ...g, yt: "abcdefghijk", live: true }, evil = `/matches/${m}/films?k=`;
    await ok(s.coach, "PUT", "/matches/" + m, { ...g, link: k }); await not(400, s.coach, "PUT", "/matches/" + m, { ...g, link: "short" }); await not(403, s.dad, "PUT", "/matches/" + m, { ...g, link: k2 });
    const w = await ok(null, "GET", "/shared/" + k); assert.equal(w.soon.opp, g.opp, "before the match"); assert.ok(!w.game && !/Adam|Kai|@/.test(JSON.stringify(w)));
    await ok(s.coach, "PUT", "/matches/" + m, on); const x = (await ok(null, "GET", "/shared/" + k)).game; assert.ok(x.id === m && x.live && !x.mine, "an older app keeps the link"); assert.ok(!(await ok(null, "GET", "/feed")).some(x => x.id === m), "nobody finds it");
    await ok(null, "GET", evil + k); for (const b of [k2, "", "0".repeat(32)]) await not(401, null, "GET", evil + b); await not(404, null, "GET", "/shared/" + k2); await not(401, null, "GET", `/matches/${s.m1}/films?k=${k}`);
    const mine = async t => (await ok(t, "GET", "/me")).clubs[0].teams.find(t => t.id === s.t1).matches.find(x => x.id === m); assert.equal((await mine(s.coach)).link, k); assert.ok(!("link" in await mine(s.dad)), "only who runs the team gets the link");
    const see = (who, q = "?k=" + k) => ok(null, "POST", `/matches/${m}/seen${q}`, { who }), a = "a".repeat(32), b = "b".repeat(32); assert.deepEqual(await see(a), { now: 1, all: 1 }); await see(a); assert.deepEqual(await see(b), { now: 2, all: 2 });
    await not(401, null, "POST", `/matches/${m}/seen`, { who: a }); await not(400, null, "POST", `/matches/${m}/seen?k=${k}`, { who: "me" }); assert.deepEqual(await ok(s.coach, "GET", `/matches/${m}/seen`), { now: 2, all: 2 }); assert.equal((await mine(s.dad)).views, 2); const f = (await ok(s.dad, "GET", "/feed")).find(x => x.id === m); assert.deepEqual([f.views, f.now], [2, 2]);
    await ok(s.coach, "PUT", "/matches/" + m, { ...on, link: k2 }); await not(404, null, "GET", "/shared/" + k); await ok(null, "GET", evil + k2); await ok(s.coach, "PUT", "/matches/" + m, { ...on, link: null }); await not(401, null, "GET", evil + k2); await ok(s.coach, "DELETE", "/matches/" + m);
  },
  async "a recording: sent in pieces, watched, links run out"() {
    const film = crypto.randomBytes(6e6), P1 = 5 << 20, { id: f } = await ok(s.coach, "POST", `/matches/${s.m1}/film/new`, { size: film.length, seconds: 60 }), parts = [];
    assert.equal((await ok(s.coach, "POST", `/matches/${s.m1}/film/new`, { size: film.length, seconds: 60 })).id, f, "goes on after a break");
    for (const [i, x] of [film.subarray(0, P1), film.subarray(P1)].entries()) { const r = await fetch(`${U}/matches/${s.m1}/film/${f}/${i + 1}`, { method: "PUT", headers: { Authorization: "Bearer " + s.coach }, body: x }); assert.equal(r.status, 200); parts.push({ partNumber: i + 1, etag: (await r.json()).etag }); }
    assert.deepEqual(await ok(s.dad, "GET", `/matches/${s.m1}/films`), [], "not before it is complete");
    for (let i = 0; i < 2; i++) await ok(s.coach, "POST", `/matches/${s.m1}/film/${f}/done`, { parts });
    const [v] = await ok(s.dad, "GET", `/matches/${s.m1}/films`), r = await fetch(v.url, { headers: { Range: "bytes=100-199" } }); assert.equal(r.status, 206); assert.equal(r.headers.get("Content-Range"), `bytes 100-199/${film.length}`); assert.ok(Buffer.from(await r.arrayBuffer()).equals(film.subarray(100, 200))); assert.ok(Buffer.from(await (await fetch(v.url)).arrayBuffer()).equals(film));
    const [, , , , x, until, sig] = v.url.split("/"); for (const u of [`/v/${x}/${+until + 1}/${sig}`, `/v/${x}/1000/${sig}`, `/v/${x}/${until}/0.mp4`, `/v/${"0".repeat(32)}/${until}/${sig}`]) assert.equal((await fetch(U + u)).status, 403);
    await not(403, s.evil, "GET", `/matches/${s.m1}/films`); s.url = v.url;
  },
  async "own live: only the coach sends, viewers get a link, it is a video afterwards and then goes"() {
    const m = id(), run = "1767000000000", put = (who, n, body) => fetch(`${U}/matches/${m}/air/${n}`, { method: "PUT", headers: { Authorization: "Bearer " + who }, body }).then(r => r.status), g = game(s.t1, { live: true });
    const head = ["#EXTM3U", "#EXT-X-VERSION:7", "#EXT-X-TARGETDURATION:6", "#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-PLAYLIST-TYPE:EVENT", "#EXT-X-INDEPENDENT-SEGMENTS", `#EXT-X-MAP:URI="${run}.mp4"`], list = (...x) => [...head, ...x].join("\n");
    await ok(s.coach, "PUT", "/matches/" + m, g); assert.equal(await put(s.dad, run + ".mp4", "init"), 403); assert.equal(await put(s.coach, run + "-0.m4s", "zero"), 402, "not without a game of the plan");
    await not(404, s.dad, "GET", `/matches/${m}/air`); assert.ok(!(await ok(s.dad, "GET", "/feed")).some(x => x.id === m), "nothing to see yet");
    assert.equal(await put(s.coach, run + ".mp4", "init"), 200); assert.equal(await put(s.coach, run + "-0.m4s", "zero"), 200); assert.equal(await put(s.coach, "i.m3u8", list("#EXTINF:4.000,", run + "-0.m4s")), 200);
    for (const bad of ["https://evil.dev/a.m4s", "#EXTINF:4,\n../x", '#EXT-X-KEY:METHOD=AES-128,URI="https://evil.dev"', '#EXT-X-MAP:URI="https://evil.dev/x.mp4"']) assert.equal(await put(s.coach, "i.m3u8", list(bad)), 400); assert.equal(await put(s.coach, "../f/x", "x"), 404); assert.equal(await put(s.coach, "x.html", "x"), 404);
    let f = (await ok(s.dad, "GET", "/feed")).find(x => x.id === m); assert.ok(f.live && f.air && !f.yt && !f.films); await not(403, s.evil, "GET", `/matches/${m}/air`); await not(401, null, "GET", `/matches/${m}/air`);
    await ok(s.boss, "PUT", "/teams/" + s.t1, { name: "U13", parents: true, first: true, open: true }); await ok(null, "GET", `/matches/${m}/air`); assert.ok((await ok(null, "GET", "/feed")).find(x => x.id === m).live); await ok(s.boss, "PUT", "/teams/" + s.t1, { name: "U13", parents: true, first: true, open: false });
    const a = await ok(s.dad, "GET", `/matches/${m}/air`), r = await fetch(a.url); assert.ok(a.live && /mpegurl/.test(r.headers.get("Content-Type")) && (await r.text()).includes(run + "-0.m4s")); assert.equal(await (await fetch(new URL(run + "-0.m4s", a.url))).text(), "zero");
    assert.equal((await fetch(a.url.replace(m, s.m1))).status, 403, "a link is for one match"); assert.equal((await fetch(a.url.replace(/\/\d{13}\//, "/1000/"))).status, 403);
    assert.equal(await put(s.coach, "i.m3u8", list("#EXTINF:4.000,", run + "-0.m4s", "#EXT-X-ENDLIST")), 200); await ok(s.coach, "PUT", "/matches/" + m, { ...g, done: true, us: 1, them: 0 });
    f = (await ok(s.dad, "GET", "/feed")).find(x => x.id === m); assert.ok(!f.live && f.films === 1); assert.ok((await ok(s.dad, "GET", `/matches/${m}/films`))[0].url.endsWith("i.m3u8"));
    assert.equal((await ok(s.boss, "GET", "/me")).clubs[0].used, 2, "live and recording are one game"); await not(403, s.dad, "DELETE", `/matches/${m}/air`); await ok(s.coach, "DELETE", `/matches/${m}/air`); assert.equal((await fetch(a.url)).status, 404); assert.deepEqual(await ok(s.dad, "GET", `/matches/${m}/films`), []);
    assert.equal(await put(s.coach, run + "-1.m4s", "late"), 404, "not after it is over"); 
    const n = id(); await ok(s.coach, "PUT", "/matches/" + n, g); for (const x of [run + ".mp4", "i.m3u8"]) assert.equal((await fetch(`${U}/matches/${n}/air/${x}`, { method: "PUT", headers: { Authorization: "Bearer " + s.coach }, body: x === "i.m3u8" ? list() : "init" })).status, 200);
    const { url } = await ok(s.dad, "GET", `/matches/${n}/air`); assert.equal((await fetch(url)).status, 200); await ok(s.coach, "DELETE", "/matches/" + n); assert.equal((await fetch(url)).status, 404, "deleted with the match"); await ok(s.coach, "DELETE", "/matches/" + m);
  },
  async "five games in the plan, the sixth is refused, deleting gives none back"() {
    const l = [id(), id(), id(), id(), id(), id()]; for (const m of l) await ok(s.coach, "PUT", "/matches/" + m, game(s.t1));
    const r = await Promise.all(l.map(m => call(s.coach, "POST", `/matches/${m}/film/new`, { size: 5 }))); assert.deepEqual(r.map(x => x.s).sort(), [200, 200, 402, 402, 402, 402], "three of the five were used above");
    await ok(s.coach, "DELETE", "/matches/" + l[r.findIndex(x => x.s === 200)]); await not(402, s.coach, "POST", `/matches/${l[r.findIndex(x => x.s === 402)]}/film/new`, { size: 5 }); assert.equal((await ok(s.boss, "GET", "/me")).clubs[0].used, 5);
  },
  async "removed people, deleted matches, the end of the plan, deleting an account"() {
    await ok(s.coach, "PUT", "/teams/" + s.t1, { name: "U13", parents: false, first: true }); await not(403, s.dad, "GET", `/matches/${s.m1}/films`); await ok(s.coach, "PUT", "/teams/" + s.t1, { name: "U13", parents: true, first: true }); await ok(s.dad, "GET", `/matches/${s.m1}/films`);
    await ok(s.coach, "DELETE", "/matches/" + s.m1); assert.equal((await fetch(s.url)).status, 404, "the video is gone too");
    await ok(s.coach, "DELETE", `/teams/${s.t1}/people/${s.dadId}`); assert.equal((await ok(s.dad, "GET", "/me")).clubs.length, 0); const n = (await ok(s.coach, "POST", "/invites", { team: s.t1, renew: true })).code; await not(404, s.dad, "GET", "/invites/" + s.link); await ok(s.dad, "GET", "/invites/" + n);
    subs.sub_1.status = "canceled"; assert.equal(await hook("sub_1", "customer.subscription.deleted"), 200); assert.equal((await ok(s.boss, "GET", "/me")).clubs[0].games, 0);
    await not(409, s.boss, "DELETE", "/me"); const me = await ok(s.boss, "GET", "/me"); await not(409, s.boss, "DELETE", `/clubs/${s.club}/admins/${me.id}`);
    const a = await ok(s.boss, "POST", "/invites", { club: s.club, role: "admin", email: "coach@club.dev" }); await ok(s.coach, "POST", "/join", { code: a.code }); await ok(s.boss, "DELETE", "/me"); await not(401, s.boss, "GET", "/me"); await ok(s.coach, "DELETE", "/clubs/" + s.club); assert.equal((await ok(s.coach, "GET", "/me")).clubs.length, 0); await ok(s.coach, "DELETE", "/me");
  },
};

let dev, bad = 0, log = "";
try {
  const run = [...W.slice(1)], opt = { cwd: dir, env: { ...process.env, CI: "1", WRANGLER_SEND_METRICS: "false" } };
  for (let i = 0; i < 2; i++) execFileSync(W[0], [...run, "d1", "execute", "hauk-club", "--local", "--file", "schema.sql"], { ...opt, stdio: "pipe" });
  dev = spawn(W[0], [...run, "dev", "--local", "--port", String(P), "--ip", "127.0.0.1"], { ...opt, detached: true }); for (const o of [dev.stdout, dev.stderr]) o.on("data", d => log += d);
  for (let i = 0; ; i++) { if (await fetch(U + "/x").then(() => 1, () => 0)) break; if (i > 120) throw new Error("the simulator did not start\n" + log.slice(-2000)); await new Promise(r => setTimeout(r, 250)); }
  if (process.argv[2] === "serve") { console.log("ready", U); await new Promise(r => { for (const x of ["SIGINT", "SIGTERM"]) process.on(x, r); }); }
  else for (const [n, f] of Object.entries(tests)) try { await f(); console.log("ok  ", n); } catch (e) { bad++; console.log("FAIL", n, "\n", e.message, e.stack.split("\n").filter(l => l.includes("test.mjs")).slice(0, 4).join("\n")); }
} finally { if (dev) try { process.kill(-dev.pid); } catch {} stand.close(); stand.closeAllConnections(); fs.rmSync(dir, { recursive: true, force: true }); }
if (bad && log.includes("rror")) console.log(log.slice(-2500));
process.exit(bad ? 1 : 0);
