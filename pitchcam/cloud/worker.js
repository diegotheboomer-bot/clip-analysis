// The small server behind the club's website: takes finished matches from the cameras and shows them to the club.
// Runs on Cloudflare (Worker + R2 storage). Setup in five steps: README.md. The camera side is ../upload.py.
//
// Two codes, both kept as secrets, never in this file:
//   CAMERA_CODE  the camera may add matches, nothing else
//   CLUB_CODE    the website may list, watch and delete matches, and go live (golive.js)
// A video is opened by its own id, 32 random characters, because a video player cannot send a code.
//
// A club chooses where its matches stay: on the website, or on its own YouTube channel. With YouTube the camera does not send a match that was live
// from start to end; only its time is kept here (y/<name>), and the video is found in the channel's public list by that time.
//
// Two stores: MATCHES has the follow cams the club watches. FULL has the full view of both cameras, sent only when the club agreed, to train our
// software. Nothing in this file can read from FULL: it is opened from our own Cloudflare account only. When the club deletes a match,
// its full view goes too, and a mark stays behind so that a camera that was still sending does not bring it back.

import { golive, hello, oauth } from "./golive.js";

const PIECE = 16 << 20, MAX = 40e9;                       // piece size must be the same as in upload.py
const HEAD = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Authorization, Range, Content-Type", "Access-Control-Allow-Methods": "GET, HEAD, PUT, POST, DELETE",
  "Access-Control-Expose-Headers": "Content-Range, Content-Length", "X-Content-Type-Options": "nosniff" };
const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { ...HEAD, "Content-Type": "application/json", "Cache-Control": "no-store" } });
const no = (status, error) => json({ error }, status);

async function allowed(req, code) {
  const given = (req.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (!code || code.length < 20) return false;            // a missing or short secret must never open the door
  const [a, b] = await Promise.all([given, code].map(t => crypto.subtle.digest("SHA-256", new TextEncoder().encode(t))));
  return crypto.subtle.timingSafeEqual(a, b);
}

const CAM = /^[0-9a-f]{8}$/, NAME = /^20\d\d-\d\d-\d\d_\d\d-\d\d-\d\d$/, FILE = /^(part\d+-)?((left|right)_\d+\.mkv|rig\.json)$/;

async function pieces(req, up, store, key, what) {
  try {
    if (req.method === "PUT" && /^[1-9]\d{0,3}$/.test(what)) {
      const n = Number(req.headers.get("Content-Length"));
      if (!(n > 0 && n <= PIECE)) return no(413, "bad piece");
      return json({ etag: (await up.uploadPart(Number(what), req.body)).etag });
    }
    if (req.method === "POST" && what === "done") {
      const { parts } = await req.json(), done = await store.head(key);           // the camera may ask again when our first answer got lost
      if (done) return json({ size: done.size });
      return json({ size: (await up.complete(parts)).size });
    }
  } catch (e) {
    // 10024: this upload does not exist (any more). 10025: a piece is missing. In both cases the camera starts this file again.
    if (/10024|10025|does not exist|could not be found/i.test(e.message)) return no(410, "start again");
    return no(503, "storage is busy");
  }
  return no(404, "not found");
}

// ---- YouTube
const YT = /^[\w-]{11}$/, CHANNEL = /^UC[\w-]{22}$/, NEAR = 45 * 6e4;
const youtube = (env, path) => fetch((env.YOUTUBE || "https://www.youtube.com") + path, { headers: { "Accept-Language": "en" } }).catch(() => null);
const settings = async env => (await env.MATCHES.get("club.json"))?.json() ?? { keep: "website", channel: "" };
const live = (env, key, meta) => env.MATCHES.put(key, "", { customMetadata: meta });

async function channelOf(env, text) {                     // a channel link, its id, or @name
  const id = text.match(/UC[\w-]{22}/)?.[0], name = text.match(/@[\w.\u00B7-]{3,30}/)?.[0];
  if (id || !name) return id || "";
  const page = await (await youtube(env, "/" + name))?.text() || "";
  return page.match(/"externalId":"(UC[\w-]{22})"/)?.[1] || page.match(/channel_id=(UC[\w-]{22})/)?.[1] || "";
}

async function sameLive(env, start) {                    // started from the website: then we know which video it is, unlisted ones too
  const now = await (await env.MATCHES.get("now.json"))?.json();
  return now?.live && Math.abs(now.at - start) < 5 * 6e4 ? { yt: now.yt } : {};
}

async function findVideos(env, open) {                    // gives each match without a video the one that went on the channel at that time
  const { channel } = await settings(env);
  if (!open.length || !CHANNEL.test(channel)) return;
  const feed = await (await youtube(env, "/feeds/videos.xml?channel_id=" + channel))?.text() || "", videos = [];
  for (const [, e] of feed.matchAll(/<entry>([\s\S]*?)<\/entry>/g)) {
    const yt = e.match(/<yt:videoId>([\w-]{11})</)?.[1], at = Date.parse(e.match(/<published>([^<]+)</)?.[1]);
    if (yt && at) videos.push({ yt, at });
  }
  for (const f of open) {
    const off = v => Math.abs(v.at - f.start), v = videos.filter(v => off(v) <= NEAR).sort((a, b) => off(a) - off(b))[0];
    if (!v) continue;
    videos.splice(videos.indexOf(v), 1);
    f.yt = v.yt;
    await live(env, "y/" + f.name, { ...f.meta, yt: v.yt });
  }
}

async function full(req, env, path) {
  if (!await allowed(req, env.CAMERA_CODE)) return no(401, "unknown camera");
  if (!env.FULL) return no(501, "no store for the full view");
  if (req.method === "POST" && path[1] === "new") {
    const d = await req.json().catch(() => ({}));
    if (!CAM.test(d.camera) || !NAME.test(d.name) || !FILE.test(d.file) || !(d.size > 0 && d.size < MAX)) return no(400, "bad file");
    if (await env.FULL.head(`x/${d.camera}/${d.name}`)) return no(409, "the club deleted this match");
    const id = `${d.camera}/${d.name}/${d.file}`, up = await env.FULL.createMultipartUpload("f/" + id);
    return json({ id, upload: up.uploadId });
  }
  const [, cam, name, file, upload, what] = path;
  if (!CAM.test(cam) || !NAME.test(name) || !FILE.test(file) || !upload) return no(400, "bad address");
  if (await env.FULL.head(`x/${cam}/${name}`)) return no(409, "the club deleted this match");
  const key = `f/${cam}/${name}/${file}`;
  return pieces(req, env.FULL.resumeMultipartUpload(key, upload), env.FULL, key, what);
}

async function camera(req, env, path) {
  if (!await allowed(req, env.CAMERA_CODE)) return no(401, "unknown camera");
  if (req.method === "POST" && path[1] === "hello") return hello(req, env, json);
  if (req.method === "POST" && path[1] === "new") {
    const d = await req.json().catch(() => ({}));
    if (!NAME.test(d.name) || !(d.size > 0 && d.size < MAX) || !(d.seconds >= 0)) return no(400, "bad match");
    const id = crypto.randomUUID().replaceAll("-", "");
    const up = await env.MATCHES.createMultipartUpload(`m/${id}.mp4`, { httpMetadata: { contentType: "video/mp4" }, customMetadata: { name: d.name, seconds: String(Math.round(d.seconds)), camera: CAM.test(d.camera) ? d.camera : "" } });
    return json({ id, upload: up.uploadId });
  }
  if (req.method === "POST" && path[1] === "live") {      // "this match was live from start to end: do you want the film as well?"
    const d = await req.json().catch(() => ({}));
    if (!NAME.test(d.name) || !(d.seconds >= 0) || !(d.start > 0)) return no(400, "bad match");
    if ((await settings(env)).keep !== "youtube") return json({ skip: false });
    if (!await env.MATCHES.head("y/" + d.name)) await live(env, "y/" + d.name, { seconds: String(Math.round(d.seconds)), start: String(Math.round(d.start)), camera: CAM.test(d.camera) ? d.camera : "", ...await sameLive(env, d.start * 1e3) });
    return json({ skip: true });
  }
  const [, id, upload, what] = path;
  if (!/^[0-9a-f]{32}$/.test(id) || !upload) return no(400, "bad address");
  const key = `m/${id}.mp4`;
  if (req.method === "PUT" && upload === "still") {       // one picture of the match, for the list
    const n = Number(req.headers.get("Content-Length"));
    if (!(n > 0 && n <= 4e5)) return no(413, "bad picture");
    if (!await env.MATCHES.head(key)) return no(410, "start again");
    await env.MATCHES.put(`p/${id}.jpg`, req.body, { httpMetadata: { contentType: "image/jpeg" } });
    return json({ ok: true });
  }
  return pieces(req, env.MATCHES.resumeMultipartUpload(key, upload), env.MATCHES, key, what);
}

async function club(req, env, path) {
  if (!await allowed(req, env.CLUB_CODE)) return no(401, "wrong code");
  const id = path[1] || "", film = /^[0-9a-f]{32}$/.test(id), tube = NAME.test(id), key = film ? `m/${id}.mp4` : "y/" + id;
  if (req.method === "PUT" && (film || tube)) {             // keep this match on YouTube only: our copy goes, but never before the video is really there
    const { yt } = await req.json().catch(() => ({})), o = await env.MATCHES.head(key);
    if (!o || !YT.test(yt)) return no(400, "bad match");
    if (!(await youtube(env, "/oembed?format=json&url=" + encodeURIComponent("https://www.youtube.com/watch?v=" + yt)))?.ok) return no(422, "YouTube does not have this video, or it is private");
    const { name = id, ...meta } = o.customMetadata;
    await live(env, "y/" + name, { ...meta, yt });
    if (film) await env.MATCHES.delete([key, `p/${id}.jpg`]);
    return json({ ok: true, id: name });
  }
  if (req.method === "DELETE" && (film || tube)) {
    const { camera: cam, name = id } = (await env.MATCHES.head(key))?.customMetadata || {};
    if (env.FULL && CAM.test(cam) && NAME.test(name)) {
      await env.FULL.put(`x/${cam}/${name}`, "");
      for (let l = { truncated: true }; l.truncated;) {
        l = await env.FULL.list({ prefix: `f/${cam}/${name}/` });
        if (l.objects.length) await env.FULL.delete(l.objects.map(o => o.key));
      }
    }
    await env.MATCHES.delete(film ? [key, `p/${id}.jpg`] : key);
    return json({ ok: true });
  }
  if (req.method !== "GET") return no(405, "not allowed");
  const out = [];
  for (const prefix of ["m/", "y/"]) {
    let cursor;
    do {
      const l = await env.MATCHES.list({ prefix, include: ["customMetadata"], cursor });
      for (const o of l.objects) {
        const m = o.customMetadata || {}, seconds = Number(m.seconds);
        out.push(prefix === "m/" ? { id: o.key.slice(2, -4), size: o.size, name: m.name, seconds } : { id: o.key.slice(2), size: 0, name: o.key.slice(2), seconds, yt: m.yt || "", start: Number(m.start) * 1e3, meta: m });
      }
      cursor = l.truncated ? l.cursor : null;
    } while (cursor);
  }
  await findVideos(env, out.filter(f => f.yt === ""));
  for (const f of out) { delete f.meta; delete f.start; }
  return json(out.sort((a, b) => (b.name > a.name) - (b.name < a.name)));
}

async function choice(req, env) {                          // where the matches stay
  if (!await allowed(req, env.CLUB_CODE)) return no(401, "wrong code");
  if (req.method === "GET") return json(await settings(env));
  if (req.method !== "PUT") return no(405, "not allowed");
  const d = await req.json().catch(() => ({})), channel = await channelOf(env, String(d.channel || "").slice(0, 200));
  if (!["website", "youtube"].includes(d.keep)) return no(400, "bad choice");
  if (d.keep === "youtube" && !channel) return no(422, "channel not found");
  const s = { keep: d.keep, channel };
  await env.MATCHES.put("club.json", JSON.stringify(s));
  return json(s);
}

async function video(req, env, file) {
  const [, id, still] = file.match(/^([0-9a-f]{32})(?:\.mp4|(\.jpg))?$/) || [];
  if (!id) return no(404, "not found");
  const key = still ? `p/${id}.jpg` : `m/${id}.mp4`, o = req.method === "HEAD" ? await env.MATCHES.head(key) : await env.MATCHES.get(key, { range: req.headers }).catch(() => null);
  if (!o) return no(404, "not found");
  const h = new Headers(HEAD);
  o.writeHttpMetadata(h);
  h.set("ETag", o.httpEtag); h.set("Accept-Ranges", "bytes"); h.set("Cache-Control", "private, max-age=86400"); h.set("X-Robots-Tag", "noindex");
  if (new URL(req.url).searchParams.has("save")) h.set("Content-Disposition", `attachment; filename="match-${(o.customMetadata?.name || id).replace(/[^\w-]/g, "")}.mp4"`);
  if (req.method === "HEAD") { h.set("Content-Length", o.size); return new Response(null, { headers: h }); }
  if (req.headers.has("Range") && o.range) {
    const from = o.range.offset ?? o.size - o.range.suffix, n = o.range.length ?? o.size - from;
    h.set("Content-Range", `bytes ${from}-${from + n - 1}/${o.size}`); h.set("Content-Length", n);
    return new Response(o.body, { status: 206, headers: h });
  }
  h.set("Content-Length", o.size);
  return new Response(o.body, { headers: h });
}

export default {
  async fetch(req, env) {
    const path = new URL(req.url).pathname.split("/").slice(1);
    if (req.method === "OPTIONS") return new Response(null, { headers: HEAD });
    if (path[0] === "cam") return camera(req, env, path);
    if (path[0] === "full") return full(req, env, path);
    if (path[0] === "matches") return club(req, env, path);
    if (path[0] === "club") return choice(req, env);
    if (path[0] === "live") return await allowed(req, env.CLUB_CODE) ? golive(req, env, path, json, no) : no(401, "wrong code");
    if (path[0] === "oauth" && req.method === "GET") return oauth(req, env, settings);
    if (path[0] === "v" && (req.method === "GET" || req.method === "HEAD")) return video(req, env, path[1] || "");
    return no(404, "not found");
  },
};
