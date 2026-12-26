// The camera in 3D on the shop page: turn it with a finger, open it with the slider, tap a part to see what it is.
// Shapes come from shop/cam3d.json, made from the final camera's drawing. x is sideways, z is up, the lenses look towards -y.
import * as T from "./three.min.js";

// what people see when they tap: [name, one sentence, groups of the drawing, best side to look from]
const PARTS = [
  ["Two 4K cameras", "Side by side they cover the whole pitch. F1.0 lenses, picked for evening matches.", ["cams", "lens", "windows", "ribbon", "bracket"], "front"],
  ["Power button", "On top, one press.", ["key"], "home"],
  ["Lid", "White, so it stays cooler in the sun. No screws to see: they are all underneath.", ["lid"], "home"],
  ["Sun shield", "Keeps the heat of a sunny lid away from the inside.", ["foam"], "home"],
  ["Rain seal", "One soft cord, all the way around the lid.", ["cord"], "home"],
  ["USB-C, SIM card and lights", "All on the back, under one rubber cover that stays attached.", ["usb", "sim", "lights", "rubber"], "back"],
  ["Our own board", "Cut to the shape of the case. Everything plugs straight into it.", ["board", "power", "logic", "sockets"], "home"],
  ["Computer", "Follows the play, records and streams, all inside the camera.", ["module"], "home"],
  ["4G and Wi-Fi", "Live from any pitch with a SIM card, upload over Wi-Fi.", ["lte", "wifi", "aer4g", "aerwifi"], "home"],
  ["Battery", "75 Wh. About 4 hours of filming, calculated, not measured yet.", ["battery", "lead", "plate", "cover"], "home"],
  ["Heatsink", "One block of aluminium cools everything that gets warm.", ["sink"], "home"],
  ["Fan", "Just one, underneath, in its own room. Rain cannot reach the electronics.", ["fan"], "low"],
  ["Two microphones", "One on each side, behind a pinhole.", ["mics"], "front"],
  ["Tripod thread", "Standard 1/4 inch, in metal, right at the balance point.", ["tripod"], "low"],
  ["Case", "Weatherproof shell with the vents low on the sides.", ["shell", "front", "bolts"], "home"],
];
const VIEW = { home:[-.62, .42], front:[0, .16], back:[Math.PI - .5, .4], low:[-.5, -.62] }, OPEN = [-.6, .3], mix = (a, b, u) => a + (b - a) * u, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), round = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

export async function start(stage, o) {
  const M = await (await fetch("shop/cam3d.json?v=105")).json(), cv = document.createElement("canvas"); let R; try { R = new T.WebGLRenderer({ canvas:cv, antialias:true, alpha:true }); } catch { return null; } stage.prepend(cv);
  R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = .93; const sc = new T.Scene(), cam = new T.PerspectiveCamera(26, 1, 10, 5000); cam.up.set(0, 0, 1);
  // a dark photo studio: big soft lamps above and to the sides
  const room = new T.Scene(), box = (x, y, z, a, b, c, i) => { const q = new T.Mesh(new T.BoxGeometry(a, b, c), new T.MeshBasicMaterial({ color:new T.Color(i, i, i), side:a > 15 ? T.BackSide : T.FrontSide })); q.position.set(x, y, z); room.add(q); }; box(0, 0, 0, 20, 20, 20, .035); box(-2.5, 3, 9, 5, 5, .2, 7); box(-9, -3, 3, .2, 9, 8, 5); box(9, 4, 2, .2, 8, 7, 2.2); box(0, -9, 1, 9, .2, 5, 2.4); box(0, 9, 3, 8, .2, 4, 3);
  const pm = new T.PMREMGenerator(R); sc.environment = pm.fromScene(room, .04).texture; sc.environmentIntensity = .62; const key = new T.DirectionalLight(0xffffff, 1.15); key.position.set(-420, -260, 420); sc.add(key);
  const un = (s, A) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new A(u.buffer); }, G = {}, of = {}; PARTS.forEach((p, i) => p[2].forEach(g => of[g] = i));
  for (const q of M.parts) {
    const id = q.g === "cover" && q.k !== "metal" ? "rubber" : q.g, g = G[id] ||= Object.assign(new T.Group(), { userData:{ id, mv:new T.Vector3(...(id === "rubber" ? [0, 92, 0] : id === "cover" ? [-55, 0, 112] : M.mv[id] || [0, 0, 0])), a:1 } }); sc.add(g);
    const v = un(q.v, Uint16Array), pos = new Float32Array(v.length); for (let i = 0; i < v.length; i++) pos[i] = M.lo[i % 3] + v[i] * M.step; const geo = new T.BufferGeometry(); geo.setAttribute("position", new T.BufferAttribute(pos, 3)); geo.setAttribute("normal", new T.BufferAttribute(un(q.n, Int8Array), 3, true)); geo.setIndex(new T.BufferAttribute(un(q.i, q.w ? Uint32Array : Uint16Array), 1));
    const glass = q.k === "glass", c = new T.Color(glass ? "#1c1e21" : q.c), m = new T.MeshStandardMaterial({ color:c, roughness:q.k === "metal" ? .36 : glass ? .05 : .58, metalness:q.k === "metal" ? .85 : 0, side:T.DoubleSide }); m.userData = { base:glass ? .4 : 1, own:c.clone(), lit:.3 * c.r + .59 * c.g + .11 * c.b < .05 ? new T.Color("#5a5d64") : c.clone() }; g.add(new T.Mesh(geo, m));
  }
  const groups = Object.values(G), calm = matchMedia("(prefers-reduced-motion:reduce)").matches, size = new T.Vector3(), mid = new T.Vector3(), bb = new T.Box3();
  // where each state is best seen from: middle and size of all parts, closed and open
  const frame3 = k => { bb.makeEmpty(); for (const g of groups) { g.position.copy(g.userData.mv).multiplyScalar(k); g.updateMatrixWorld(true); bb.expandByObject(g); } return { c:bb.getCenter(new T.Vector3()), r:bb.getSize(size).length() / 2 }; }, SHUT = frame3(0), WIDE = frame3(1);
  const s = { a:VIEW.home[0], e:VIEW.home[1], ta:VIEW.home[0], te:VIEW.home[1], open:0, want:0, zoom:1, tz:1, pick:-1, spin:!calm, seen:false, c:SHUT.c.clone(), r:SHUT.r }; let dirty = 9, raf = 0, was = 0;
  const go = name => { const v = VIEW[name]; s.spin = false; s.ta = s.a + round(s.a, v[0]); s.te = v[1]; s.tz = 1; dirty = 9; };
  function pick(i) { s.pick = i === s.pick ? -1 : i; s.spin = false; dirty = 9; if (s.pick >= 0 && s.want < .35) go(PARTS[s.pick][3]); o.say(s.pick < 0 ? null : PARTS[s.pick]); }
  function draw(now) {
    raf = s.seen ? requestAnimationFrame(draw) : 0; const dt = Math.min(.05, (now - was) / 1000); was = now; const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
    if (s.w !== w || s.h !== h) { s.w = w; s.h = h; R.setPixelRatio(Math.min(2, devicePixelRatio || 1)); R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); dirty = 9; }
    const k = calm ? 1 : 1 - Math.exp(-dt * 7); if (s.spin && !down.size) { s.ta += dt * .22; dirty = 2; }
    for (const [x, t] of [["a", "ta"], ["e", "te"], ["open", "want"], ["zoom", "tz"]]) if (Math.abs(s[x] - s[t]) > .0004) { s[x] = mix(s[x], s[t], k); dirty = 2; } else s[x] = s[t];
    for (const g of groups) { const u = g.userData, on = s.pick < 0 ? 1 : of[u.id] === s.pick ? 1 : .07; if (Math.abs(u.a - on) > .004) { u.a = mix(u.a, on, k); dirty = 2; } else u.a = on; }
    if (dirty <= 0) return; dirty--;
    for (const g of groups) { const u = g.userData; g.position.copy(u.mv).multiplyScalar(s.open); for (const m of g.children) { const q = m.material, a = u.a * q.userData.base, t = a < .995; q.opacity = a; if (q.transparent !== t) { q.transparent = t; q.needsUpdate = true; } q.depthWrite = a > .5; m.renderOrder = t ? 2 : 1; q.color.copy(s.pick >= 0 && of[u.id] === s.pick ? q.userData.lit : q.userData.own); } }
    const c = mid.lerpVectors(SHUT.c, WIDE.c, s.open), r = mix(SHUT.r * .68, WIDE.r * .7, s.open), d = r / Math.tan(cam.fov / 2 * Math.PI / 180) / Math.min(1, cam.aspect * mix(.82, 1.5, s.open)) / s.zoom, ce = Math.cos(s.e); cam.position.set(c.x + Math.sin(s.a) * ce * d, c.y - Math.cos(s.a) * ce * d, c.z + Math.sin(s.e) * d); cam.lookAt(c); R.render(sc, cam);
  }
  // sideways drags turn it; up and down still scrolls the page on a phone
  const down = new Map(); let moved = 0, gap = 0; const ray = new T.Raycaster(), hit = e => { const b = cv.getBoundingClientRect(); ray.setFromCamera(new T.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), cam); const l = ray.intersectObjects(groups.filter(g => g.userData.a > .5).flatMap(g => g.children)); return l[0] ? of[l[0].object.parent.userData.id] ?? -1 : -1; };
  cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); down.set(e.pointerId, [e.clientX, e.clientY]); if (down.size === 1) moved = 0; gap = 0; };
  cv.onpointermove = e => { const q = down.get(e.pointerId); if (!q) return; const dx = e.clientX - q[0], dy = e.clientY - q[1]; moved += Math.abs(dx) + Math.abs(dy); down.set(e.pointerId, [e.clientX, e.clientY]); if (down.size === 1 && moved > 5) { s.spin = false; s.ta -= dx * .008; s.a -= dx * .006; s.te = clamp(s.te + dy * .006, -1.2, 1.35); } else if (down.size === 2) { const [a, b] = [...down.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (gap) s.tz = clamp(s.tz * d / gap, .7, 3); gap = d; moved = 99; } dirty = 9; };
  cv.onpointerup = cv.onpointercancel = e => { down.delete(e.pointerId); gap = 0; if (e.type === "pointerup" && moved <= 5) { const i = hit(e); if (i >= 0 || s.pick >= 0) pick(i < 0 ? s.pick : i); } };
  new IntersectionObserver(l => { s.seen = l.at(-1).isIntersecting; if (s.seen && !raf) { was = performance.now(); dirty = 9; raf = requestAnimationFrame(draw); } }, { rootMargin:"80px" }).observe(stage);
  return { go, pick, open(v) { s.want = v; s.spin = false; if (v > .02 && s.open < .05 && s.pick < 0) { s.ta = s.a + round(s.a, OPEN[0]); s.te = OPEN[1]; } dirty = 9; }, clear() { if (s.pick >= 0) pick(s.pick); } };
}
