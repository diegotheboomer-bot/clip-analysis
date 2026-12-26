// Go live from the website: the club signs in with Google once, after that one button starts the camera and the stream.
//
//   website  POST /live/connect  gives the address of Google's sign-in page; Google sends the person back to /oauth here
//   website  POST /live/start    makes the live video on the club's channel and leaves the order "start" for the camera
//   website  POST /live/stop     leaves the order "stop"
//   website  GET  /live          how the camera and the live video are doing
//   camera   POST /cam/hello     every few seconds: "this is how I am. Is there an order?"
//
// Kept in the private store, never given to a browser: yt.json (the club's permission from Google), now.json (the order, with the stream key).
// GOOGLE_ID and GOOGLE_SECRET are secrets of this server (README.md). GOOGLE is only for tests: a stand-in for Google.

const at = env => env.GOOGLE ? { auth: env.GOOGLE + "/auth", token: env.GOOGLE + "/token", revoke: env.GOOGLE + "/revoke", api: env.GOOGLE + "/yt" }
  : { auth: "https://accounts.google.com/o/oauth2/v2/auth", token: "https://oauth2.googleapis.com/token", revoke: "https://oauth2.googleapis.com/revoke", api: "https://www.googleapis.com/youtube/v3" };
const FRESH = 20e3, TAKE = 180e3, LOST = 60e3, OVER = 30 * 60e3;     // camera is here; an order is too old to start; stop without the camera; the camera went away for good
const get = async (env, k) => (await env.MATCHES.get(k))?.json() ?? null;
const put = (env, k, d) => env.MATCHES.put(k, JSON.stringify(d));
const id32 = () => crypto.randomUUID().replaceAll("-", "");
class Say extends Error { constructor(status, why) { super(why); this.status = status; } }

const tokens = new Map();                                 // short-lived, only in memory
async function token(env, yt) {
  const old = tokens.get(yt.refresh);
  if (old && old.until > Date.now()) return old.t;
  const r = await fetch(at(env).token, { method: "POST", body: new URLSearchParams({ client_id: env.GOOGLE_ID, client_secret: env.GOOGLE_SECRET, refresh_token: yt.refresh, grant_type: "refresh_token" }) }).catch(() => null);
  const d = await r?.json().catch(() => null);
  if (d?.error === "invalid_grant") { await env.MATCHES.delete("yt.json"); throw new Say(424, "reconnect"); }      // the club took the permission back, or it ran out
  if (!d?.access_token) throw new Say(502, "youtube");
  tokens.set(yt.refresh, { t: d.access_token, until: Date.now() + (d.expires_in - 120) * 1e3 });
  return d.access_token;
}
async function api(env, yt, method, path, query, body) {
  const r = await fetch(`${at(env).api}/${path}?${new URLSearchParams(query)}`, { method, headers: { Authorization: "Bearer " + await token(env, yt), ...body && { "Content-Type": "application/json" } }, body: body && JSON.stringify(body) }).catch(() => null);
  if (!r) throw new Say(502, "youtube");
  if (r.status === 204) return {};
  const d = await r.json().catch(() => ({}));
  if (r.ok) return d;
  const why = d.error?.errors?.[0]?.reason || "youtube";
  throw new Say(why === "liveStreamingNotEnabled" ? 422 : 502, why);
}

// The way into the channel for our camera: made once, used for every match.
async function door(env, yt) {
  if (yt.stream) return yt;
  yt.tried = Date.now();
  try {
    const s = await api(env, yt, "POST", "liveStreams", { part: "id,snippet,cdn,contentDetails" }, { snippet: { title: "Hauk Cam" }, cdn: { ingestionType: "rtmp", frameRate: "variable", resolution: "variable" }, contentDetails: { isReusable: true } });
    yt.stream = { id: s.id, key: s.cdn.ingestionInfo.streamName };
    yt.why = "";
  } catch (e) {
    if (e.message === "reconnect") throw e;
    yt.why = e.message;
  }
  await put(env, "yt.json", yt);
  return yt;
}

async function start(env, d) {
  let yt = await get(env, "yt.json");
  if (!yt) throw new Say(424, "reconnect");
  const cam = await get(env, "cam.json"), now = await get(env, "now.json");
  if (!cam || Date.now() - cam.at > FRESH) throw new Say(409, "camera");
  if (cam.recording) throw new Say(409, "recording");
  if (now && !now.done) {
    if (cam.id === now.id || Date.now() - now.at < TAKE) throw new Say(409, "live");
    await end(env, now);
  }
  yt = await door(env, yt);
  if (!yt.stream) throw new Say(yt.why === "liveStreamingNotEnabled" ? 422 : 502, yt.why);
  const b = await api(env, yt, "POST", "liveBroadcasts", { part: "id,snippet,status,contentDetails" }, {
    snippet: { title: String(d.title || "Match").replace(/[<>]/g, "").slice(0, 100), scheduledStartTime: new Date(Date.now() + 60e3).toISOString() },
    status: { privacyStatus: d.vis === "public" ? "public" : "unlisted", selfDeclaredMadeForKids: false },
    // It opens by itself when the picture arrives. It never closes by itself: YouTube would end the match after one minute without internet.
    contentDetails: { enableAutoStart: true, enableAutoStop: false, monitorStream: { enableMonitorStream: false } } });
  try {
    await api(env, yt, "POST", "liveBroadcasts/bind", { id: b.id, streamId: yt.stream.id, part: "id,contentDetails" });
  } catch (e) {
    if (e.status === 502) await put(env, "yt.json", { ...yt, stream: undefined });      // somebody may have deleted our way in on YouTube: make a new one next time
    await api(env, yt, "DELETE", "liveBroadcasts", { id: b.id }).catch(() => {});
    throw e;
  }
  const n = { id: id32(), on: true, at: Date.now(), key: yt.stream.key, yt: b.id, team: String(d.team || "").slice(0, 40), match: String(d.match || "").slice(0, 40) };
  await put(env, "now.json", n);
  return n;
}

// Closes the video on YouTube. When it never went live, there is nothing to keep.
async function end(env, now) {
  const yt = await get(env, "yt.json");
  if (yt) try {
    await api(env, yt, "POST", "liveBroadcasts/transition", { id: now.yt, broadcastStatus: "complete", part: "id,status" });
  } catch (e) {
    if (e.message === "youtube") return now;              // no answer: the next hello of the camera tries again
    const s = await api(env, yt, "GET", "liveBroadcasts", { id: now.yt, part: "status" }).then(l => l.items?.[0]?.status.lifeCycleStatus).catch(() => "");
    if (["created", "ready"].includes(s)) await api(env, yt, "DELETE", "liveBroadcasts", { id: now.yt }).catch(() => {});
  }
  const n = { ...now, on: false, done: true, key: undefined };
  await put(env, "now.json", n);
  return n;
}

export async function hello(req, env, json) {             // the camera, already checked
  const d = await req.json().catch(() => ({})), hex = x => /^[0-9a-f]{32}$/.test(x) ? x : "", text = x => String(x || "").slice(0, 160), n = x => Number.isFinite(x) ? x : null;
  await put(env, "cam.json", { at: Date.now(), id: hex(d.id), recording: d.recording === true, stream: text(d.stream), seconds: n(d.seconds), space: n(d.space), battery: n(d.battery), trouble: text(d.trouble), problem: text(d.problem) });
  let now = await get(env, "now.json");
  if (!now) return json({});
  if (!now.done && d.done && d.done === now.id) now = await end(env, now);
  if (d.id === now.id) return json({ id: now.id, on: now.on });
  return json(now.on && Date.now() - now.at < TAKE ? { id: now.id, on: true, key: now.key } : {});
}

async function state(env, check) {
  let yt = await get(env, "yt.json"), now = await get(env, "now.json"), why = "";
  const cam = await get(env, "cam.json"), ago = cam ? Date.now() - cam.at : null;
  try {
    if (yt && !yt.stream && Date.now() - (yt.tried || 0) > 60e3) yt = await door(env, yt);
    if (now && !now.done && ago > OVER) now = await end(env, now);
    if (yt && check && now?.on && !now.live) {
      const s = await api(env, yt, "GET", "liveBroadcasts", { id: now.yt, part: "status" });
      if (s.items?.[0]?.status.lifeCycleStatus === "live") {
        const last = await get(env, "now.json");           // read again: somebody may have pressed stop in the meantime
        if (last?.id === now.id && !last.done) await put(env, "now.json", now = { ...last, live: true });
      }
    }
  } catch (e) { why = e.message; if (why === "reconnect") yt = null; }
  return { google: !!(env.GOOGLE_ID && env.GOOGLE_SECRET), youtube: yt && { name: yt.name, ready: !!yt.stream, why: yt.why || "" }, why,
    camera: cam && { ...cam, id: undefined, at: undefined, ago, here: ago < FRESH, took: !!now && cam.id === now.id },
    now: now && { on: now.on, done: !!now.done, live: !!now.live, yt: now.yt, at: now.at, team: now.team, match: now.match } };
}

const local = u => ["localhost", "127.0.0.1"].includes(u.hostname);
export async function golive(req, env, path, json, no) {  // the website, already checked
  const what = path[1] || "", url = new URL(req.url), here = url.origin;
  try {
    if (!what && req.method === "GET") return json(await state(env, url.searchParams.has("check")));
    if (what === "connect" && req.method === "POST") {
      if (!env.GOOGLE_ID || !env.GOOGLE_SECRET) return no(501, "google");
      const { back } = await req.json().catch(() => ({}));
      let b; try { b = new URL(back); } catch { return no(400, "back"); }
      if (b.protocol !== "https:" && !(b.protocol === "http:" && local(b))) return no(400, "back");
      const state = id32();
      await put(env, "oauth/" + state, { back: b.origin + b.pathname, until: Date.now() + 15 * 60e3 });
      return json({ url: at(env).auth + "?" + new URLSearchParams({ client_id: env.GOOGLE_ID, redirect_uri: here + "/oauth", response_type: "code", scope: "https://www.googleapis.com/auth/youtube", access_type: "offline", prompt: "consent select_account", state }) });
    }
    if (what === "connect" && req.method === "DELETE") {
      const yt = await get(env, "yt.json"), now = await get(env, "now.json");
      if (now && !now.done) return no(409, "live");
      if (yt) await fetch(at(env).revoke, { method: "POST", body: new URLSearchParams({ token: yt.refresh }) }).catch(() => {});
      await env.MATCHES.delete("yt.json");
      return json({ ok: true });
    }
    if (what === "start" && req.method === "POST") { const n = await start(env, await req.json().catch(() => ({}))); return json({ yt: n.yt, at: n.at }); }
    if (what === "stop" && req.method === "POST") {
      let now = await get(env, "now.json");
      if (!now || now.done) return json({ ok: true });
      await put(env, "now.json", now = { ...now, on: false });
      const cam = await get(env, "cam.json");
      if (!cam || cam.id !== now.id || Date.now() - cam.at > LOST) await end(env, now);      // the camera cannot tell us that it has stopped
      return json({ ok: true });
    }
  } catch (e) {
    if (e instanceof Say) return no(e.status, e.message);
    throw e;
  }
  return no(404, "not found");
}

// Google sends the person back here with a one-time code. The long "state" was made for one person who had the club code, and works once.
export async function oauth(req, env, settings) {
  const q = new URL(req.url).searchParams, k = "oauth/" + q.get("state"), go = /^oauth\/[0-9a-f]{32}$/.test(k) && await get(env, k);
  if (!go || go.until < Date.now()) return new Response("This sign-in is too old. Go back to your club website and press Connect YouTube again.", { status: 400, headers: { "Content-Type": "text/plain; charset=utf-8" } });
  await env.MATCHES.delete(k);
  const back = r => new Response(null, { status: 302, headers: { Location: `${go.back}?youtube=${r}#live`, "Referrer-Policy": "no-referrer", "Cache-Control": "no-store" } });
  if (!q.get("code")) return back("no");
  const r = await fetch(at(env).token, { method: "POST", body: new URLSearchParams({ client_id: env.GOOGLE_ID, client_secret: env.GOOGLE_SECRET, code: q.get("code"), grant_type: "authorization_code", redirect_uri: new URL(req.url).origin + "/oauth" }) }).catch(() => null);
  const d = await r?.json().catch(() => null);
  if (!d?.refresh_token) return back("failed");
  if (!String(d.scope).split(" ").includes("https://www.googleapis.com/auth/youtube")) return back("no");      // the box for YouTube was not ticked
  try {
    const yt = { refresh: d.refresh_token }, c = (await api(env, yt, "GET", "channels", { part: "snippet", mine: "true" })).items?.[0];
    if (!c) return back("nochannel");
    Object.assign(yt, { name: String(c.snippet.title).slice(0, 80), channel: c.id });
    await put(env, "yt.json", yt);
    const s = await settings(env);
    await put(env, "club.json", { ...s, channel: c.id });       // the matches that stay on YouTube are looked for on this channel
    await door(env, yt);
    return back("ok");
  } catch { return back("failed"); }
}
