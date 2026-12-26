// Checks of golive.js without an account: node cloud/test_golive.mjs   (a stand-in for Google and for the storage, one second)
import assert from "node:assert";
import { golive, hello, oauth } from "./golive.js";

const json = (d, status = 200) => ({ status, d }), no = (status, error) => json({ error }, status);
let files, env, calls, yt, vids, clock = 0;
const real = Date.now; Date.now = () => real() + clock;
const reset = () => {
  files = new Map(); calls = []; vids = {}; yt = { live: true, revoked: false, down: false }; clock += 36e5;
  env = { GOOGLE_ID: "id", GOOGLE_SECRET: "secret", MATCHES: { get: async k => files.has(k) ? { json: async () => JSON.parse(files.get(k)) } : null, put: async (k, v) => void files.set(k, v), delete: async k => void files.delete(k) } };
};
globalThis.fetch = async (u, o = {}) => {
  const url = new URL(u), p = url.pathname.replace("/youtube/v3/", ""), id = url.searchParams.get("id"), key = `${o.method || "GET"} ${p}`;
  const ans = (d, s = 200) => new Response(s === 204 ? null : JSON.stringify(d), { status: s }), err = (s, reason) => ans({ error: { errors: [{ reason }] } }, s);
  calls.push(key);
  if (yt.down) throw new Error("no answer");
  if (p === "/token") return yt.revoked ? ans({ error: "invalid_grant" }, 400) : ans({ access_token: "A", expires_in: 3600, ...o.body.get("code") && { refresh_token: "R" + clock, scope: yt.scope ?? "https://www.googleapis.com/auth/youtube" } });
  if (p === "/revoke") return ans({});
  if (p === "channels") return ans({ items: [{ id: "UC" + "a".repeat(22), snippet: { title: "Club" } }] });
  if (!yt.live) return err(403, "liveStreamingNotEnabled");
  if (key === "POST liveStreams") return ans({ id: "s", cdn: { ingestionInfo: { streamName: "the-secret-key" } } });
  if (key === "POST liveBroadcasts") { const i = "v" + Object.keys(vids).length; vids[i] = "ready"; return ans({ id: i }); }
  if (key === "POST liveBroadcasts/bind") return yt.badDoor ? err(404, "liveStreamNotFound") : ans({});
  if (key === "POST liveBroadcasts/transition") { if (vids[id] !== "live") return err(403, "invalidTransition"); vids[id] = "complete"; return ans({}); }
  if (key === "GET liveBroadcasts") return ans({ items: vids[id] ? [{ status: { lifeCycleStatus: vids[id] } }] : [] });
  if (key === "DELETE liveBroadcasts") { delete vids[id]; return ans({}, 204); }
  assert.fail("unknown call " + key);
};
const web = (method, path, body) => golive(new Request("https://club.dev/live" + path, { method, body: body && JSON.stringify(body) }), env, ["live", path.split("?")[0].slice(1)], json, no);
const cam = async d => (await hello(new Request("https://club.dev/cam/hello", { method: "POST", body: JSON.stringify({ recording: false, ...d }) }), env, json)).d;
const google = q => oauth(new Request("https://club.dev/oauth?" + q), env, async () => ({ keep: "website", channel: "" }));
const connect = async (extra = "&code=c") => { const { d } = await web("POST", "/connect", { back: "https://site.dev/app/dashboard.html?x=1#y" }); return google("state=" + new URL(d.url).searchParams.get("state") + extra); };

const tests = {
  async "connect once, address and state are checked"() {
    assert.equal((await web("POST", "/connect", { back: "javascript:alert(1)" })).status, 400);
    assert.equal((await web("POST", "/connect", { back: "http://evil.dev/" })).status, 400);
    const { d } = await web("POST", "/connect", { back: "https://site.dev/a?b#c" }), q = new URL(d.url).searchParams;
    assert.equal(q.get("redirect_uri"), "https://club.dev/oauth");
    assert.equal((await google("code=c&state=" + "0".repeat(32))).status, 400);
    const r = await google("code=c&state=" + q.get("state"));
    assert.equal(r.headers.get("Location"), "https://site.dev/a?youtube=ok#live");
    assert.equal((await google("code=c&state=" + q.get("state"))).status, 400, "works once");
    assert.equal(JSON.parse(files.get("club.json")).channel.slice(0, 2), "UC");
  },
  async "old sign-in, no from the person, box not ticked"() {
    const { d } = await web("POST", "/connect", { back: "https://site.dev/" }); clock += 16 * 6e4;
    assert.equal((await google("code=c&state=" + new URL(d.url).searchParams.get("state"))).status, 400);
    assert.match((await connect("&error=access_denied")).headers.get("Location"), /youtube=no#/);
    yt.scope = "openid"; assert.match((await connect()).headers.get("Location"), /youtube=no#/);
    assert.ok(!files.has("yt.json"));
  },
  async "a whole match, and the key never goes to the website"() {
    await connect(); assert.deepEqual(await cam(), {});
    const s = await web("POST", "/start", { title: "A <b> v C", vis: "public", team: "t", match: "m" });
    assert.equal(s.status, 200); const o = await cam(); assert.equal(o.key, "the-secret-key");
    assert.deepEqual(await cam({ id: o.id, recording: true }), { id: o.id, on: true });
    vids.v0 = "live"; const st = await web("GET", "?check"); assert.ok(st.d.now.live && st.d.camera.took && st.d.camera.here);
    assert.ok(!JSON.stringify([s, st]).includes("secret-key"));
    await web("POST", "/stop"); assert.equal(vids.v0, "live", "the camera ends first");
    assert.deepEqual(await cam({ id: o.id, recording: true }), { id: o.id, on: false });
    await cam({ id: o.id, done: o.id }); assert.equal(vids.v0, "complete"); assert.ok(!files.get("now.json").includes("secret-key"));
    assert.equal((await web("POST", "/start", {})).status, 200, "the next match");
  },
  async "start is refused when it cannot work"() {
    assert.equal((await web("POST", "/start", {})).d.error, "reconnect"); await connect();
    assert.equal((await web("POST", "/start", {})).d.error, "camera"); await cam({ recording: true });
    assert.equal((await web("POST", "/start", {})).d.error, "recording"); await cam(); await web("POST", "/start", {});
    assert.equal((await web("POST", "/start", {})).d.error, "live"); assert.equal(Object.keys(vids).length, 1);
  },
  async "an old order does not start a camera"() {
    await connect(); await cam(); await web("POST", "/start", {}); clock += 4 * 6e4;
    assert.deepEqual(await cam(), {}); assert.equal((await web("POST", "/start", {})).status, 200); assert.equal(Object.keys(vids).length, 1, "the unused video is gone");
  },
  async "stop when the camera is gone"() {
    await connect(); await cam(); await web("POST", "/start", {}); const o = await cam(); await cam({ id: o.id, recording: true }); vids.v0 = "live"; clock += 2 * 6e4;
    await web("POST", "/stop"); assert.equal(vids.v0, "complete"); assert.equal((await cam({ id: o.id, recording: true })).on, false, "and it stops when it is back");
  },
  async "ten minutes without internet do not end the match, a camera that never comes back does"() {
    await connect(); await cam(); await web("POST", "/start", {}); const o = await cam(); await cam({ id: o.id, recording: true }); vids.v0 = "live"; clock += 10 * 6e4;
    assert.ok(!(await web("GET", "")).d.now.done); assert.equal((await cam({ id: o.id, recording: true })).on, true); clock += 31 * 6e4;
    assert.ok((await web("GET", "")).d.now.done); assert.equal(vids.v0, "complete");
  },
  async "YouTube does not answer at the end: tried again"() {
    await connect(); await cam(); await web("POST", "/start", {}); const o = await cam(); vids.v0 = "live"; yt.down = true;
    await cam({ id: o.id, done: o.id }); assert.ok(!JSON.parse(files.get("now.json")).done); yt.down = false;
    await cam({ id: o.id, done: o.id }); assert.equal(vids.v0, "complete");
  },
  async "live not switched on yet, permission taken back, way in deleted"() {
    yt.live = false; assert.match((await connect()).headers.get("Location"), /=ok#/); let s = (await web("GET", "")).d;
    assert.deepEqual([s.youtube.ready, s.youtube.why], [false, "liveStreamingNotEnabled"]); yt.live = true; clock += 61e3; assert.ok((await web("GET", "")).d.youtube.ready);
    await cam(); yt.badDoor = true; assert.equal((await web("POST", "/start", {})).status, 502); assert.equal(Object.keys(vids).length, 0); yt.badDoor = false;
    assert.equal((await web("POST", "/start", {})).status, 200); await web("POST", "/stop"); clock += 36e5; await web("GET", ""); yt.revoked = true; await cam();
    assert.equal((await web("POST", "/start", {})).d.error, "reconnect"); assert.equal((await web("GET", "")).d.youtube, null);
  },
};
let bad = 0;
for (const [name, t] of Object.entries(tests)) { reset(); try { await t(); console.log("ok   " + name); } catch (e) { bad++; console.log("FAIL " + name + "\n" + e.stack.split("\n").slice(0, 6).join("\n")); } }
process.exit(bad ? 1 : 0);
