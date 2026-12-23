// Player marker drawn on the grass, shared by the buy page and the match page: one ring per player, painted on the ground,
// brighter in front and fading out behind the legs. The chosen player also gets soft light, the number on a small disc at the front of the ring, and the speed under it.
const Rings = (() => {
  const RED = [240, 78, 36], WHITE = [255, 255, 255], rgba = (c, a) => `rgba(${c},${a})`;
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
    if (lights[dark]) return lights[dark]; const c = document.createElement("canvas"), w = c.width = 96, h = c.height = 192, x = c.getContext("2d"), I = x.createImageData(w, h), [r, g, b] = dark ? [240, 90, 48] : [255, 255, 255];
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const u = Math.abs((i + .5) / w * 2 - 1), q = (j + .5) / h, foot = 1 - .17 * (1 - Math.sqrt(1 - u * u)), side = Math.min(1, (1 - u) / .5), n = side * side * (3 - 2 * side) * (.55 + .45 * Math.min(1, u / .6));
      I.data.set([r, g, b, 255 * .5 * n * Math.pow(Math.min(1, q / .9), 3) * Math.max(0, Math.min(1, (foot - q) / .08))], (j * w + i) * 4); }
    x.putImageData(I, 0, 0); return lights[dark] = c;
  }
  // s: { x, y (feet), top (head), half (half width), r }; o: { me, dim, dark (the dark team), no, known (shirt number, not a temporary one), speed (km/h or null), still (video paused), S (size factor), font, id }
  function draw(x, s, o) {
    const S = o.S, C = o.dark ? RED : WHITE, rx = s.r * (o.me ? 1.12 : .94), ry = rx * .3;
    if (!o.me) { ring(x, s.x, s.y, rx, ry, Math.max(1.6, rx * .085), C, o.dim ? .42 : .9); return; }
    x.drawImage(light(o.dark), s.x - rx, s.top - s.r * .6, rx * 2, s.y + ry - s.top + s.r * .6);
    ring(x, s.x, s.y, rx, ry, Math.max(2.2, rx * .11), C, 1);
    // the number hangs from the front of the ring: filled for a shirt number, dark for a temporary one, the same as everywhere else on the page
    const z = Math.max(11, Math.min(19 * S, rx * .5)), q = Math.max(8, z * .68), cy = s.y + ry + q * .3, text = (t, X, Y, size, weight, c, al) => { x.font = `${weight} ${size}px ${o.font}`; x.letterSpacing = -size * .03 + "px"; x.fillStyle = c; x.textAlign = al || "left"; x.fillText(t, X, Y); };
    x.save(); x.textBaseline = "alphabetic"; x.beginPath(); x.arc(s.x, cy, q, 0, 7); x.fillStyle = o.known ? rgba(C, 1) : "#141416"; x.shadowColor = "rgba(0,0,0,.35)"; x.shadowBlur = q * .5 * (x.getTransform().a || 1); x.fill(); x.shadowColor = "transparent"; if (!o.known) { x.lineWidth = Math.max(1.5, q * .15); x.strokeStyle = rgba(C, 1); x.beginPath(); x.arc(s.x, cy, q - x.lineWidth / 2, 0, 7); x.stroke(); }
    const n = String(o.no), ns = q * (n.length > 1 ? 1.02 : 1.24); text(n, s.x, cy + ns * .36, ns, 700, o.known && !o.dark ? "#111" : "#fff", "center");
    if (o.speed != null) {
      const v = String(o.still ? Math.round((shown = { id:o.id, v:o.speed, at:0, text:Math.round(o.speed) }).v) : glide(o.id, o.speed)), big = z * 1.25, unit = z * .74, gap = z * .2, Y = cy + q + big * .9;
      x.font = `700 ${big}px ${o.font}`; const wv = x.measureText(v).width; x.font = `600 ${unit}px ${o.font}`; const L = s.x - (wv + gap + x.measureText("km/h").width) / 2;
      x.shadowColor = "rgba(0,0,0,.45)"; x.shadowBlur = z * .4 * (x.getTransform().a || 1); text(v, L, Y, big, 700, "#fff"); text("km/h", L + wv + gap, Y, unit, 600, "#fff");
    }
    x.restore();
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
