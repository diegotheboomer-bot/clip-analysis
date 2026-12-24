// Player marker drawn on the grass, shared by the buy page and the match page: one ring per player, painted on the ground,
// brighter in front and fading out behind the legs. The chosen player also gets soft light and a small tag with number and speed.
// The tag grows and shrinks with the player and sits above the head, or beside the player when it would cover somebody else there.
const Rings = (() => {
  const WHITE = [255, 255, 255], rgba = (c, a) => `rgba(${c},${a})`;
  let shown = {}, seen = 0, tagAt = {};
  // the speed glides to the measured value and the text changes at most three times a second, so it can be read
  const glide = (id, v) => { const now = performance.now(), dt = Math.min(200, now - (seen || now)), same = shown.id === id, p = same ? shown.v : v; seen = now; const n = p + (v - p) * (1 - Math.exp(-dt / 250)), late = !same || now - shown.at > 330; shown = { id, v:n, at:late ? now : shown.at, text:late ? Math.round(n) : shown.text }; return shown.text; };
  // a flat band on the ground: thicker in front than behind, as the camera sees it
  function band(x, X, Y, rx, ry, w, fill) {
    x.beginPath(); x.ellipse(X, Y, rx, ry, 0, 0, 7); x.ellipse(X, Y - w * .16, rx - w, ry - w * .52, 0, 0, 7); x.fillStyle = fill; x.fill("evenodd");
  }
  function ring(x, X, Y, rx, ry, w, c, a) {
    const g = x.createLinearGradient(0, Y - ry, 0, Y + ry); g.addColorStop(0, rgba(c, 0)); g.addColorStop(.22, rgba(c, .12 * a)); g.addColorStop(.6, rgba(c, .8 * a)); g.addColorStop(1, rgba(c, a));
    band(x, X, Y + w * .45, rx + w * .2, ry + w * .2, w * 1.3, `rgba(0,0,0,${.2 * a})`); band(x, X, Y, rx, ry, w, g);
  }
  // light on the chosen player: a glow on the grass that rises and is gone at the shoulders
  const lights = {};
  function light(C) {
    if (lights[C]) return lights[C]; const c = document.createElement("canvas"), w = c.width = 96, h = c.height = 192, x = c.getContext("2d"), I = x.createImageData(w, h), [r, g, b] = C;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const u = Math.abs((i + .5) / w * 2 - 1), q = (j + .5) / h, foot = 1 - .17 * (1 - Math.sqrt(1 - u * u)), side = Math.min(1, (1 - u) / .5), n = side * side * (3 - 2 * side) * (.55 + .45 * Math.min(1, u / .6));
      I.data.set([r, g, b, 255 * .5 * n * Math.pow(Math.min(1, q / .9), 3) * Math.max(0, Math.min(1, (foot - q) / .08))], (j * w + i) * 4); }
    x.putImageData(I, 0, 0); return lights[C] = c;
  }
  // s: { x, y (feet), top (head), half (half width), r }; o: { me, dim, col (the other team's colour, nothing = white), no, known (shirt number, not a temporary one), speed (km/h or null), still (video paused), S (size factor), font, id, all (every player in the picture), box [left, right, bottom] of the picture }
  function draw(x, s, o) {
    const S = o.S, C = o.col || WHITE, rx = s.r * (o.me ? 1.12 : .94), ry = rx * .3;
    if (!o.me) { ring(x, s.x, s.y, rx, ry, Math.max(1.6, rx * .085), C, o.dim ? .42 : .9); return; }
    x.drawImage(light(C), s.x - rx, s.top - s.r * .6, rx * 2, s.y + ry - s.top + s.r * .6);
    ring(x, s.x, s.y, rx, ry, Math.max(2.2, rx * .11), C, 1);
    tag(x, s, o, C, rx, ry);
  }
  function tag(x, s, o, C, rx, ry) {
    const [l, r, b] = o.box, f = Math.max(r > 700 ? 10.5 : 8, Math.min(15 * o.S, (s.y - s.top) * .15)), h = f * 1.75, q = h / 2 - f * .16, u = f * .8, gap = f * .3, n = String(o.no);
    const v = o.speed == null ? "" : String(o.still ? Math.round((shown = { id:o.id, v:o.speed, at:0, text:Math.round(o.speed) }).v) : glide(o.id, o.speed)), font = (w, z) => { x.font = `${w} ${z}px ${o.font}`; };
    x.save(); font(700, f); const wv = x.measureText(v.replace(/\d/g, "0")).width; font(600, u); const w = v ? h + gap * .6 + wv + gap * .7 + x.measureText("km/h").width + f * .65 : h, side = Math.max(s.half, rx) + f * .4 + w / 2, up = s.top + h / 2;
    // the first free place wins; the place in use is kept unless another one is clearly better, so the tag does not jump around
    const spots = [["above", s.x, s.top - f * .45 - h / 2, 0], ["right", s.x + side, up, .06], ["left", s.x - side, up, .08], ["below", s.x, s.y + ry + f * .5 + h / 2, .16]].map(([k, X, Y, c]) => { const X0 = X - w / 2, Y0 = Y - h / 2;
      if (X0 < l + 3 || X0 + w > r - 3 || Y0 < 3 || Y0 + h > b - 3) c += 2; if (k === tagAt.k && o.id === tagAt.id) c -= .7;
      for (const p of o.all) if (p.id !== o.id) c += 3 * Math.max(0, Math.min(X0 + w, p.x + p.half) - Math.max(X0, p.x - p.half)) * Math.max(0, Math.min(Y0 + h, p.y) - Math.max(Y0, p.top - 2)) / Math.min(w * h, 2 * p.half * (p.y - p.top)); return { k, X, Y, c }; }), best = spots.reduce((a, b) => b.c < a.c ? b : a);
    const now = performance.now(), dx = best.X - s.x, dy = best.Y - s.top, e = o.still || tagAt.id !== o.id ? 1 : 1 - Math.exp(-Math.min(200, now - tagAt.t) / 90); tagAt = { id:o.id, k:best.k, t:now, x:e === 1 ? dx : tagAt.x + (dx - tagAt.x) * e, y:e === 1 ? dy : tagAt.y + (dy - tagAt.y) * e };
    const L = Math.max(l + 3, Math.min(r - 3 - w, s.x + tagAt.x - w / 2)), Y = Math.max(3, Math.min(b - 3 - h, s.top + tagAt.y - h / 2)) + h / 2, cx = L + h / 2, put = (t, X, z, wt, c, al) => { font(wt, z); x.fillStyle = c; x.textAlign = al; x.fillText(t, X, Y + z * .36); };
    x.textBaseline = "alphabetic"; x.beginPath(); x.roundRect(L, Y - h / 2, w, h, h / 2); x.fillStyle = "rgba(14,14,16,.74)"; x.fill();
    x.beginPath(); x.arc(cx, Y, o.known ? q : q - f * .06, 0, 7); if (o.known) { x.fillStyle = rgba(C, 1); x.fill(); } else { x.lineWidth = f * .12; x.strokeStyle = rgba(C, 1); x.stroke(); }
    put(n, cx, f * (n.length > 1 ? .8 : .95), 700, o.known && !o.col ? "#111" : "#fff", "center"); if (v) { put(v, L + h + gap * .6, f, 700, "#fff", "left"); put("km/h", L + h + gap * .6 + wv + gap * .7, u, 600, "#ffffffd0", "left"); }
    x.restore();
  }
  // Calls fn(seconds) for every picture the video really shows, so the marks never run ahead of a slow seek.
  function follow(v, fn) {
    let on = true, at = 0; const paint = () => fn(at), next = v.requestVideoFrameCallback ? () => v.requestVideoFrameCallback((n, m) => { if (!on) return; at = m.mediaTime; paint(); next(); }) : () => requestAnimationFrame(() => { if (!on) return; if (!v.seeking && v.readyState > 1) { at = v.currentTime; paint(); } next(); });
    next(); return { paint, get at() { return at; }, stop() { on = false; } };
  }
  // The other team is drawn in its own shirt colour, brightened for the dark pitch. Grey when that would look like our white or our orange.
  function ink(hex) {
    const [r, g, b] = (hex || "#000000").match(/\w\w/g).map(q => parseInt(q, 16) / 255), hi = Math.max(r, g, b), lo = Math.min(r, g, b), d = hi - lo; if (d < .12 || d / hi < .3) return [152, 152, 157];
    const h = 60 * (hi === r ? ((g - b) / d + 6) % 6 : hi === g ? (b - r) / d + 2 : (r - g) / d + 4), off = Math.abs((h - 17 + 540) % 360 - 180); if (off < 22) return [152, 152, 157];
    const s = .74, l = .54, a = s * Math.min(l, 1 - l), f = n => { const k = (n + h / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); }; return [f(0), f(8), f(4)];
  }
  return { draw, follow, ink, tag:(x, s, o) => tag(x, s, o, o.col || WHITE, s.r, s.r * .3) };
})();

// Who is who: the shirt number once it is known (read from the video or typed by the coach), until then a temporary number.
const Shirts = (D, typed = {}) => { const own = p => typed[p] || D.shirt[p]; return { known:p => !!own(p) || p.startsWith("GK"), no:p => own(p) || (p.startsWith("GK") ? "GK" : D.temp[p]) }; };
