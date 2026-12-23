// Player marker drawn on the grass, shared by the buy page and the match page:
// a ring under every player; the chosen one also gets a light beam, his number set into the ring, a speed meter around the front and the speed.
const Rings = (() => {
  const RED = "#ea6a47", WHITE = "#fff", FULL = 30, PI = Math.PI;   // the meter is full at 30 km/h
  let shown = {}, seen = 0;
  // speed on screen glides to the measured value, so the meter does not jump
  const glide = (id, v) => { const now = performance.now(), dt = Math.min(200, now - (seen || now)), p = shown.id === id ? shown.v : v; seen = now; shown = { id, v:p + (v - p) * (1 - Math.exp(-dt / 180)) }; return shown.v; };
  const words = (x, t, cx, cy, size, font, fill, align = "center") => {   // slightly flattened, as if painted on the pitch
    x.save(); x.translate(cx, cy); x.transform(1, 0, -.12, .88, 0, 0); x.font = `800 ${size}px ${font}`; x.textAlign = align; x.textBaseline = "alphabetic";
    x.lineJoin = "round"; x.lineWidth = size * .2; x.strokeStyle = "rgba(0,0,0,.42)"; x.strokeText(t, 0, 0); x.fillStyle = fill; x.fillText(t, 0, 0); x.restore();
  };
  // the light on the chosen player: strongest on the grass, gone above the head, soft at the sides and thinner in the middle so the shirt stays clear
  const lights = {};
  function light(dark) {
    if (lights[dark]) return lights[dark]; const c = document.createElement("canvas"), w = c.width = 96, h = c.height = 192, x = c.getContext("2d"), I = x.createImageData(w, h), [r, g, b] = dark ? [240, 120, 84] : [255, 255, 255];
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const u = Math.abs((i + .5) / w * 2 - 1), q = (j + .5) / h, foot = 1 - .17 * (1 - Math.sqrt(1 - u * u)), side = Math.min(1, (1 - u) / .42), n = side * side * (3 - 2 * side) * (.62 + .38 * Math.min(1, u / .6));
      I.data.set([r, g, b, 255 * .62 * n * Math.pow(Math.min(1, q / .9), 2.1) * Math.max(0, Math.min(1, (foot - q) / .06))], (j * w + i) * 4); }
    x.putImageData(I, 0, 0); return lights[dark] = c;
  }
  // s: { x, y (feet), top (head), half (half width), r }; o: { me, dim, dark (the dark team), no, speed (km/h or null), still (video paused), S (size factor), font, id }
  function draw(x, s, o) {
    const S = o.S, C = o.dark ? RED : WHITE, rx = s.r * (o.me ? 1.18 : 1), ry = rx * .3, gap = Math.min(1.2, Math.asin(Math.min(.95, s.half * .8 / rx)));
    const arc = (a, b, X, Y, col, w, back) => { x.strokeStyle = col; x.lineWidth = w; x.beginPath(); x.ellipse(s.x, s.y, X, Y, 0, a, b, back); x.stroke(); };
    x.lineCap = "round"; x.globalAlpha = o.dim ? .5 : 1;
    if (!o.me) {   // the back of the ring is hidden where the player stands in front of it
      arc(-PI / 2 + gap, PI * 1.5 - gap, rx, ry, "rgba(0,0,0,.45)", 4 * S); arc(-PI / 2 + gap, PI * 1.5 - gap, rx, ry, C, 2.2 * S); x.globalAlpha = 1; return;
    }
    x.drawImage(light(o.dark), s.x - rx, s.top - s.r * 1.3, rx * 2, s.y + ry - s.top + s.r * 1.3);
    const z = Math.max(11.5, Math.min(24 * S, rx * .5)), n = String(o.no), cut = Math.asin(Math.min(.86, (z * .33 * n.length + z * .34) / rx));
    for (const [c, w] of [["rgba(0,0,0,.45)", 6 * S], [C, 4 * S]]) { arc(-PI / 2 + gap, PI / 2 - cut, rx, ry, c, w); arc(PI / 2 + cut, PI * 1.5 - gap, rx, ry, c, w); }
    words(x, n, s.x, s.y + ry + z * .32, z, o.font, C);
    if (o.speed == null) return;
    const v = o.still ? (shown = { id:o.id, v:o.speed }).v : glide(o.id, o.speed), X = rx * 1.3 + 4 * S, Y = ry + Math.max(ry * .42, z * .62) + 3 * S, a = PI * .93, b = PI * .07, u = Math.min(1, v / FULL);
    arc(a, b, X, Y, "rgba(0,0,0,.4)", 5.5 * S, true); arc(a, b, X, Y, "rgba(255,255,255,.32)", 2.6 * S, true); if (u > .02) arc(a, a + (b - a) * u, X, Y, o.dark ? WHITE : RED, 4 * S, true);
    const big = z * 1.35, small = Math.max(8.5, big * .42), t = String(Math.round(v)); x.font = `800 ${big}px ${o.font}`; const w1 = x.measureText(t).width; x.font = `800 ${small}px ${o.font}`; const w2 = x.measureText("km/h").width, L = s.x - (w1 + w2 + small * .4) / 2, base = s.y + Y + big * .98;
    words(x, t, L, base, big, o.font, WHITE, "left"); words(x, "km/h", L + w1 + small * .4, base, small, o.font, "#ffffffd9", "left");
  }
  // Calls fn(seconds) for every picture the video really shows, so the marks never run ahead of a slow seek.
  function follow(v, fn) {
    let on = true, at = 0; const paint = () => fn(at), next = v.requestVideoFrameCallback ? () => v.requestVideoFrameCallback((n, m) => { if (!on) return; at = m.mediaTime; paint(); next(); }) : () => requestAnimationFrame(() => { if (!on) return; if (!v.seeking && v.readyState > 1) { at = v.currentTime; paint(); } next(); });
    next(); return { paint, get at() { return at; }, stop() { on = false; } };
  }
  return { draw, follow };
})();
