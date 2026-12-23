// Player marker drawn on the grass, shared by the buy page and the match page: one ring per player, painted on the ground,
// brighter in front and fading out behind the legs. The chosen player also gets soft light and a line of text with number and speed.
const Rings = (() => {
  const RED = [234, 106, 71], WHITE = [255, 255, 255], rgba = (c, a) => `rgba(${c},${a})`;
  let shown = {}, seen = 0;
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
  function light(dark) {
    if (lights[dark]) return lights[dark]; const c = document.createElement("canvas"), w = c.width = 96, h = c.height = 192, x = c.getContext("2d"), I = x.createImageData(w, h), [r, g, b] = dark ? [240, 120, 84] : [255, 255, 255];
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const u = Math.abs((i + .5) / w * 2 - 1), q = (j + .5) / h, foot = 1 - .17 * (1 - Math.sqrt(1 - u * u)), side = Math.min(1, (1 - u) / .5), n = side * side * (3 - 2 * side) * (.55 + .45 * Math.min(1, u / .6));
      I.data.set([r, g, b, 255 * .5 * n * Math.pow(Math.min(1, q / .9), 3) * Math.max(0, Math.min(1, (foot - q) / .08))], (j * w + i) * 4); }
    x.putImageData(I, 0, 0); return lights[dark] = c;
  }
  // s: { x, y (feet), top (head), half (half width), r }; o: { me, dim, dark (the dark team), no, speed (km/h or null), still (video paused), S (size factor), font, id }
  function draw(x, s, o) {
    const S = o.S, C = o.dark ? RED : WHITE, rx = s.r * (o.me ? 1.12 : .94), ry = rx * .3;
    if (!o.me) { ring(x, s.x, s.y, rx, ry, Math.max(1.6, rx * .085), C, o.dim ? .42 : .9); return; }
    x.drawImage(light(o.dark), s.x - rx, s.top - s.r * .6, rx * 2, s.y + ry - s.top + s.r * .6);
    ring(x, s.x, s.y, rx, ry, Math.max(2.2, rx * .11), C, 1);
    const z = Math.max(12, Math.min(19 * S, rx * .5)), v = o.speed == null ? null : o.still ? Math.round((shown = { id:o.id, v:o.speed, at:0, text:Math.round(o.speed) }).v) : glide(o.id, o.speed), y = s.y + ry + z * 1.22;
    const bold = `650 ${z}px ${o.font}`, thin = `500 ${z}px ${o.font}`, a = String(o.no), b = v == null ? "" : v + " km/h"; x.save(); x.textBaseline = "alphabetic"; x.textAlign = "left"; x.font = bold; const wa = x.measureText(a).width; x.font = thin; const wb = b ? x.measureText(b).width : 0, gap = b ? z * .62 : 0, L = s.x - (wa + gap + wb) / 2;
    x.shadowColor = "rgba(0,0,0,.6)"; x.shadowBlur = z * .45 * (x.getTransform().a || 1); x.shadowOffsetY = 1;   // a soft shadow keeps it readable on bright grass
    x.font = bold; x.fillStyle = "#fff"; x.fillText(a, L, y); if (b) { x.font = thin; x.fillStyle = "#ffffffe0"; x.fillText(b, L + wa + gap, y); } x.restore();
  }
  // Calls fn(seconds) for every picture the video really shows, so the marks never run ahead of a slow seek.
  function follow(v, fn) {
    let on = true, at = 0; const paint = () => fn(at), next = v.requestVideoFrameCallback ? () => v.requestVideoFrameCallback((n, m) => { if (!on) return; at = m.mediaTime; paint(); next(); }) : () => requestAnimationFrame(() => { if (!on) return; if (!v.seeking && v.readyState > 1) { at = v.currentTime; paint(); } next(); });
    next(); return { paint, get at() { return at; }, stop() { on = false; } };
  }
  return { draw, follow };
})();

// Who is who: the shirt number once it is known (read from the video or typed by the coach), until then a temporary number.
const Shirts = (D, typed = {}) => { const own = p => typed[p] || D.shirt[p]; return { known:p => !!own(p) || p.startsWith("GK"), no:p => own(p) || (p.startsWith("GK") ? "GK" : D.temp[p]) }; };
