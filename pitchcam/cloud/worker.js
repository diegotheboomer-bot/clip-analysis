// The small server behind the club's website: takes finished matches from the cameras and shows them to the club.
// Runs on Cloudflare (Worker + R2 storage). Setup in five steps: README.md. The camera side is ../upload.py.
//
// Two codes, both kept as secrets, never in this file:
//   CAMERA_CODE  the camera may add matches, nothing else
//   CLUB_CODE    the website may list, watch and delete matches
// A video is opened by its own id, 32 random characters, because a video player cannot send a code.

const PIECE = 16 << 20, MAX = 40e9;                       // piece size must be the same as in upload.py
const HEAD = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Authorization, Range", "Access-Control-Allow-Methods": "GET, HEAD, DELETE",
  "Access-Control-Expose-Headers": "Content-Range, Content-Length", "X-Content-Type-Options": "nosniff" };
const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { ...HEAD, "Content-Type": "application/json", "Cache-Control": "no-store" } });
const no = (status, error) => json({ error }, status);

async function allowed(req, code) {
  const given = (req.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (!code || code.length < 20) return false;            // a missing or short secret must never open the door
  const [a, b] = await Promise.all([given, code].map(t => crypto.subtle.digest("SHA-256", new TextEncoder().encode(t))));
  return crypto.subtle.timingSafeEqual(a, b);
}

async function camera(req, env, path) {
  if (!await allowed(req, env.CAMERA_CODE)) return no(401, "unknown camera");
  if (req.method === "POST" && path[1] === "new") {
    const d = await req.json().catch(() => ({}));
    if (!/^20\d\d-\d\d-\d\d_\d\d-\d\d-\d\d$/.test(d.name) || !(d.size > 0 && d.size < MAX) || !(d.seconds >= 0)) return no(400, "bad match");
    const id = crypto.randomUUID().replaceAll("-", "");
    const up = await env.MATCHES.createMultipartUpload(`m/${id}.mp4`, { httpMetadata: { contentType: "video/mp4" }, customMetadata: { name: d.name, seconds: String(Math.round(d.seconds)) } });
    return json({ id, upload: up.uploadId });
  }
  const [, id, upload, what] = path;
  if (!/^[0-9a-f]{32}$/.test(id) || !upload) return no(400, "bad address");
  const key = `m/${id}.mp4`, up = env.MATCHES.resumeMultipartUpload(key, upload);
  try {
    if (req.method === "PUT" && /^[1-9]\d{0,3}$/.test(what)) {
      const n = Number(req.headers.get("Content-Length"));
      if (!(n > 0 && n <= PIECE)) return no(413, "bad piece");
      return json({ etag: (await up.uploadPart(Number(what), req.body)).etag });
    }
    if (req.method === "POST" && what === "done") {
      const done = await env.MATCHES.head(key);           // the camera may ask again when our first answer got lost
      if (done) return json({ size: done.size });
      return json({ size: (await up.complete((await req.json()).parts)).size });
    }
  } catch (e) {
    // 10024: this upload does not exist (any more). 10025: a piece is missing. In both cases the camera starts this match again.
    if (/10024|10025|does not exist|could not be found/i.test(e.message)) return no(410, "start again");
    return no(503, "storage is busy");
  }
  return no(404, "not found");
}

async function club(req, env, path) {
  if (!await allowed(req, env.CLUB_CODE)) return no(401, "wrong code");
  if (req.method === "DELETE" && /^[0-9a-f]{32}$/.test(path[1])) {
    await env.MATCHES.delete(`m/${path[1]}.mp4`);
    return json({ ok: true });
  }
  if (req.method !== "GET") return no(405, "not allowed");
  const out = [];
  let cursor;
  do {
    const l = await env.MATCHES.list({ prefix: "m/", include: ["customMetadata"], cursor });
    for (const o of l.objects) out.push({ id: o.key.slice(2, -4), size: o.size, name: o.customMetadata?.name, seconds: Number(o.customMetadata?.seconds) });
    cursor = l.truncated ? l.cursor : null;
  } while (cursor);
  return json(out.sort((a, b) => (b.name > a.name) - (b.name < a.name)));
}

async function video(req, env, id) {
  if (!/^[0-9a-f]{32}$/.test(id)) return no(404, "not found");
  const key = `m/${id}.mp4`, o = req.method === "HEAD" ? await env.MATCHES.head(key) : await env.MATCHES.get(key, { range: req.headers }).catch(() => null);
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
    if (path[0] === "matches") return club(req, env, path);
    if (path[0] === "v" && (req.method === "GET" || req.method === "HEAD")) return video(req, env, (path[1] || "").replace(/\.mp4$/, ""));
    return no(404, "not found");
  },
};
