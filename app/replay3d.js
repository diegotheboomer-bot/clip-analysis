// The match in 3D: figures at the real tracked positions on the black pitch, in step with the video.
// open(host, o) builds it, host is a positioned element. o: { size:[length, width], slots, near (+1 or -1: the touchline the camera stands on),
//   at(id, t) -> { x, y, vx, vy } in metres and m/s or null (x to the right as the camera sees it, y towards the camera), ball(t) -> [x, y] or null, time() -> seconds, playing() -> bool,
//   ink (other team's colour as [r, g, b]), no(id) -> text for the shirt or "", page (true inside a long page: the wheel keeps scrolling it), pick() -> id or null, choose(id), view(name) }
// Not measured by the camera, so not claimed: how high the ball is, and how arms and legs move. Those are drawn from the running speed.
import * as T from "./three.min.js";

const V = (x, y, z) => new T.Vector3(x, y, z), mix = (a, b, u) => a + (b - a) * u, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), ease = u => u * u * (3 - 2 * u), turnTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

// ---- one body, made of eleven smooth pieces. Every piece is drawn once for all players together
function lathe(profile, flat, seg = 20) { const g = new T.LatheGeometry(profile.map(([r, y]) => new T.Vector2(r, y)), seg); g.scale(1, 1, flat); g.computeVertexNormals(); return g; }
const limb = (r0, r1, len) => lathe([[.001, r0 * .75], [r0 * .72, r0 * .55], [r0, 0], [mix(r0, r1, .5) * 1.03, -len * .5], [r1, -len], [r1 * .7, -len - r1 * .5], [.001, -len - r1 * .7]].reverse(), 1, 16);
function join(list) {
  const p = [], n = [], ix = []; let o = 0;
  for (const g of list) { p.push(...g.attributes.position.array); n.push(...g.attributes.normal.array); const i = g.index ? g.index.array : [...Array(g.attributes.position.count).keys()]; for (const k of i) ix.push(k + o); o += g.attributes.position.count; }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(p, 3)); g.setAttribute("normal", new T.Float32BufferAttribute(n, 3)); g.setIndex(ix); return g;
}
function shapes() {
  const ball = (r, x, y, z, sx = 1, sy = 1, sz = 1) => { const g = new T.SphereGeometry(r, 16, 12); g.scale(sx, sy, sz); g.translate(x, y, z); return g; };
  return {
    torso: lathe([[.001, -.095], [.172, -.095], [.175, -.08], [.163, .01], [.148, .11], [.158, .24], [.182, .36], [.178, .43], [.13, .485], [.07, .51], [.001, .512]], .66, 32),
    head: join([lathe([[.052, -.13], [.05, -.05], [.055, 0]], 1, 14), (() => { const g = new T.SphereGeometry(.1, 36, 26); g.scale(.88, 1.16, 1); g.translate(0, .075, .008); return g; })(), ball(.05, 0, .01, .03, 1, .8, 1)]),
    hair: (() => { const g = new T.SphereGeometry(.106, 36, 26); g.scale(.9, 1.02, 1); g.translate(0, .105, -.013); return g; })(),
    sleeve: limb(.062, .056, .15), arm: limb(.045, .037, .27), fore: join([limb(.037, .027, .23), ball(.036, 0, -.285, .006, .62, 1.25, .95)]),
    hips: lathe([[.001, -.13], [.12, -.13], [.153, -.07], [.148, -.02], [.13, .04], [.001, .04]], .66, 32), short: limb(.09, .1, .23),
    thigh: limb(.08, .054, .42), shin: limb(.052, .036, .4), foot: join([ball(.05, 0, -.035, .062, .82, .62, 2.35), ball(.044, 0, -.012, -.012, .85, 1, 1)]),
  };
}
const PIECES = { torso:["shirt", 1], head:["skin", 1], hair:["hair", 1], sleeve:["shirt", 2], arm:["skin", 2], fore:["skin", 2], hips:["shorts", 1], short:["shorts", 2], thigh:["skin", 2], shin:["socks", 2], foot:["boots", 2] };

// the joints. The same skeleton is posed for one player after the other and its matrices are copied
function skeleton() {
  const o = (p, x, y, z) => { const q = new T.Object3D(); q.position.set(x, y, z); p?.add(q); return q; }, root = o(null, 0, 0, 0), hip = o(root, 0, .92, 0), spine = o(hip, 0, .06, 0), head = o(spine, 0, .59, .008), J = { root, hip, spine, head, arm:[], elbow:[], leg:[], knee:[], ankle:[] };
  for (const s of [-1, 1]) { const a = o(spine, s * .188, .415, 0), e = o(a, 0, -.275, 0), l = o(hip, s * .088, -.02, 0), k = o(l, 0, -.42, 0), f = o(k, 0, -.42, 0); J.arm.push(a); J.elbow.push(e); J.leg.push(l); J.knee.push(k); J.ankle.push(f); }
  J.of = { torso:[spine], head:[head], hair:[head], sleeve:J.arm, arm:J.arm, fore:J.elbow, hips:[hip], short:J.leg, thigh:J.leg, shin:J.knee, foot:J.ankle }; return J;
}
// legs and arms for a running speed. phase goes round once for a left and a right step
function pose(J, s) {
  const v = s.v, run = clamp((v - 1.6) / 2.4, 0, 1), go = clamp(v / 1.1, 0, 1), A = go * mix(.36, mix(.56, .92, clamp((v - 3) / 4.5, 0, 1)), run), K = go * mix(.75, mix(1.35, 1.95, clamp((v - 3) / 4.5, 0, 1)), run), fwd = Math.cos(s.rel), side = Math.sin(s.rel);
  let low = 0; const lean = go * mix(.03, mix(.1, .24, clamp((v - 3) / 4.5, 0, 1)), run) * fwd;
  for (const i of [0, 1]) {
    const f = s.phase + i * Math.PI, sn = Math.sin(f), cs = Math.cos(f), hip = A * (sn + .12 * run) * fwd, knee = .1 + .06 * run + K * Math.max(0, cs) ** 1.4 * (fwd < 0 ? .6 : 1), q = i ? 1 : -1;
    J.leg[i].rotation.set(-hip - lean * .4, 0, q * .045 + A * .5 * sn * side); J.knee[i].rotation.x = knee; J.ankle[i].rotation.x = clamp(hip - knee + lean * .4, -.75, .35) * -.55;
    low = Math.max(low, .42 * Math.cos(hip + lean * .4) + .42 * Math.cos(hip + lean * .4 - knee));
    const g = f + Math.PI, sw = A * mix(.75, .95, run) * Math.sin(g) * fwd; J.arm[i].rotation.set(-sw - .05, 0, q * mix(.13, .2, run)); J.elbow[i].rotation.x = -mix(.22 + .25 * go, 1.5 + .25 * Math.sin(g), run);
  }
  const still = 1 - go; J.hip.position.y = low + .085 + run * .035 * Math.abs(Math.cos(s.phase)) + still * .003 * Math.sin(s.clock * 1.7 + s.seed); J.hip.rotation.set(lean * .4, A * .16 * Math.sin(s.phase) * fwd, 0);
  J.spine.rotation.set(lean * .75 + still * .03, -A * .34 * Math.sin(s.phase) * fwd, 0); J.head.rotation.set(-lean * .8, clamp(s.look, -1, 1), 0);
}

// ---- the pitch, painted once: black, rounded, thin white lines, a hint of mowing stripes
function pitchTexture(L, W, M, px) {
  const c = document.createElement("canvas"), k = px / (L + 2 * M); c.width = px; c.height = Math.round((W + 2 * M) * k); const x = c.getContext("2d"), X = v => (v + L / 2 + M) * k, Y = v => (v + W / 2 + M) * k;
  x.fillStyle = "#1a1a1c"; x.fillRect(0, 0, c.width, c.height); const n = 18; for (let i = 0; i < n; i++) if (i % 2) { x.fillStyle = "#212123"; x.fillRect(X(-L / 2 + L / n * i), 0, L / n * k, c.height); }
  x.strokeStyle = x.fillStyle = "#e9e9ea"; x.lineWidth = Math.max(2, .13 * k); x.beginPath(); x.rect(X(-L / 2), Y(-W / 2), L * k, W * k); x.moveTo(X(0), Y(-W / 2)); x.lineTo(X(0), Y(W / 2)); x.stroke(); x.beginPath(); x.arc(X(0), Y(0), 9.15 * k, 0, 7); x.stroke(); x.beginPath(); x.arc(X(0), Y(0), .2 * k, 0, 7); x.fill();
  for (const s of [-1, 1]) { const g = s * L / 2; for (const [d, e] of [[16.5, 20.16], [5.5, 9.16]]) { x.beginPath(); x.moveTo(X(g), Y(-e)); x.lineTo(X(g - s * d), Y(-e)); x.lineTo(X(g - s * d), Y(e)); x.lineTo(X(g), Y(e)); x.stroke(); }
    x.beginPath(); x.arc(X(g - s * 11), Y(0), .2 * k, 0, 7); x.fill(); const q = .926, a = s > 0 ? Math.PI : 0; x.beginPath(); x.arc(X(g - s * 11), Y(0), 9.15 * k, a - q, a + q); x.stroke();
    for (const e of [-1, 1]) { x.beginPath(); const a0 = s < 0 ? (e < 0 ? 0 : -Math.PI / 2) : (e < 0 ? Math.PI / 2 : Math.PI); x.arc(X(g), Y(e * W / 2), k, a0, a0 + Math.PI / 2); x.stroke(); } }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 16; return t;
}
function rounded(w, h, r) { const s = new T.Shape(), a = w / 2, b = h / 2; s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.absarc(a - r, -b + r, r, -Math.PI / 2, 0); s.lineTo(a, b - r); s.absarc(a - r, b - r, r, 0, Math.PI / 2); s.lineTo(-a + r, b); s.absarc(-a + r, b - r, r, Math.PI / 2, Math.PI); s.lineTo(-a, -b + r); s.absarc(-a + r, -b + r, r, Math.PI, Math.PI * 1.5); return s; }
function goal(s, L) {
  const g = new T.Group(), white = new T.MeshStandardMaterial({ color:0xf4f4f4, roughness:.5, emissive:0x555555 }), tube = (a, b, r = .06) => { const d = b.clone().sub(a), m = new T.Mesh(new T.CylinderGeometry(r, r, d.length(), 12), white); m.position.copy(a).addScaledVector(d, .5); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); g.add(m); };
  const h = 2.44, w = 3.66, d = 2.1, dt = .9; tube(V(0, 0, -w), V(0, h, -w)); tube(V(0, 0, w), V(0, h, w)); tube(V(0, h, -w - .06), V(0, h, w + .06)); for (const e of [-w, w]) { tube(V(0, h, e), V(dt, h, e), .025); tube(V(dt, h, e), V(d, 0, e), .025); tube(V(0, .02, e), V(d, .02, e), .025); } tube(V(d, .02, -w), V(d, .02, w), .025);
  const p = [], add = (...q) => p.push(...q), back = u => u < dt / (dt + 2.7) ? [u * (dt + 2.7), h] : [mix(dt, d, (u * (dt + 2.7) - dt) / 2.7), mix(h, 0, (u * (dt + 2.7) - dt) / 2.7)];
  for (let i = 0; i <= 36; i++) { const z = mix(-w, w, i / 36); let q = back(0); for (let j = 1; j <= 18; j++) { const r = back(j / 18); add(q[0], q[1], z, r[0], r[1], z); q = r; } }
  for (let j = 0; j <= 18; j++) { const r = back(j / 18); add(r[0], r[1], -w, r[0], r[1], w); for (const e of [-w, w]) add(0, r[1], e, r[0], r[1], e); }
  for (const e of [-w, w]) for (let i = 1; i < 11; i++) { const x = d * i / 11, top = x < dt ? h : h * (1 - (x - dt) / (d - dt)); add(x, 0, e, x, top, e); }
  const q = new T.BufferGeometry(); q.setAttribute("position", new T.Float32BufferAttribute(p, 3)); g.add(new T.LineSegments(q, new T.LineBasicMaterial({ color:0xffffff, transparent:true, opacity:.2, depthWrite:false })));
  g.position.x = s * L / 2; g.scale.x = s; return g;
}
function glow() { const c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d"), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(.1, "rgba(255,252,244,.55)"); g.addColorStop(.35, "rgba(255,250,238,.1)"); g.addColorStop(1, "rgba(255,250,238,0)"); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c); }

export function open(host, o) {
  const [L, W] = o.size, phone = innerWidth < 760, M = 4.5, near = o.near || 1, calm = matchMedia("(prefers-reduced-motion:reduce)").matches, cv = document.createElement("canvas"), over = document.createElement("canvas"); let dirty = 9; cv.className = "d3"; over.className = "d3o"; host.append(cv, over);
  let R; try { R = new T.WebGLRenderer({ canvas:cv, antialias:true, stencil:true, powerPreference:"high-performance" }); } catch { cv.remove(); over.remove(); return null; }
  R.setClearColor(0x000000); R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = 1.15;
  const sc = new T.Scene(), cam = new T.PerspectiveCamera(30, 16 / 9, .1, 600), bin = [], keep = q => (bin.push(q), q); sc.fog = new T.Fog(0x000000, 130, 330);

  // four floodlights in the corners: they light the players and throw four soft shadows, as on a real evening pitch
  const masts = [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => V(a * (L / 2 + 9), 30, b * (W / 2 + 13))), halo = keep(glow());
  sc.add(new T.HemisphereLight(0xe8edf6, 0x2a2a30, 1.15)); for (const m of masts) { const l = new T.DirectionalLight(0xffffff, 1.15); l.position.copy(m); sc.add(l); }
  const pole = keep(new T.CylinderGeometry(.22, .4, 30, 10)), poleM = keep(new T.MeshStandardMaterial({ color:0x2c2c30, roughness:.8 })), bank = keep(new T.BoxGeometry(5.2, 2.6, .35)), bankM = keep(new T.MeshBasicMaterial({ color:0x18181a })), lamp = keep(new T.CircleGeometry(.5, 20)), lampM = keep(new T.MeshBasicMaterial({ color:0xffffff, fog:false }));
  for (const m of masts) { const p = new T.Mesh(pole, poleM); p.position.set(m.x, 15, m.z); const b = new T.Group(); b.position.copy(m); b.lookAt(0, 0, 0); b.add(new T.Mesh(bank, bankM)); for (let i = 0; i < 8; i++) { const q = new T.Mesh(lamp, lampM); q.position.set((i % 4 - 1.5) * 1.25, i < 4 ? .62 : -.62, .2); b.add(q); } const h = new T.Sprite(new T.SpriteMaterial({ map:halo, blending:T.AdditiveBlending, depthWrite:false, fog:false, opacity:.75 })); h.scale.set(19, 19, 1); h.position.z = 1; b.add(h); sc.add(p, b); }

  // boards round the pitch and a dark stand behind them, so the pitch stands somewhere
  const wm = document.createElement("canvas"); wm.width = 2048; wm.height = 128; const wt = keep(new T.CanvasTexture(wm)); wt.colorSpace = T.SRGBColorSpace; wt.wrapS = T.RepeatWrapping; wt.anisotropy = 16;
  const logo = new Image(), boardG = []; { const x = wm.getContext("2d"), paint = () => { x.fillStyle = "#0b0b0c"; x.fillRect(0, 0, 2048, 128); if (logo.naturalWidth) for (let i = 0; i < 4; i++) { const h = 46, w = h * logo.naturalWidth / logo.naturalHeight; x.drawImage(logo, i * 512 + 256 - w / 2, 64 - h / 2, w, h); } x.fillStyle = "#e25a1f"; x.fillRect(0, 118, 2048, 10); wt.needsUpdate = true; for (const t of boardG) t.needsUpdate = true; dirty = 9; }; paint(); logo.onload = paint; logo.src = "hauk-wordmark.svg"; }
  const board = (len, x, z, turn) => { const t = wt.clone(); t.repeat.x = len / 24; t.needsUpdate = true; bin.push(t); boardG.push(t); const m = new T.Mesh(keep(new T.PlaneGeometry(len, .95)), keep(new T.MeshBasicMaterial({ map:t }))); m.position.set(x, .475, z); m.rotation.y = turn; sc.add(m); const k = new T.Mesh(keep(new T.BoxGeometry(len, .95, .1)), poleM); k.position.set(x - Math.sin(turn) * .07, .475, z - Math.cos(turn) * .07); k.rotation.y = turn; sc.add(k); };
  const bx = L / 2 + M + 1, bz = W / 2 + M + .6; board(L + 6, 0, -near * bz, near > 0 ? 0 : Math.PI); for (const s of [-1, 1]) for (const e of [-1, 1]) board(W / 2 - 1, s * bx, e * (W / 4 + 2.2), -s * Math.PI / 2);
  const stepM = keep(new T.MeshStandardMaterial({ color:0x26262a, roughness:.95 })), seats = new T.InstancedMesh(keep(new T.BoxGeometry(L * .9, .5, .85)), stepM, 11); for (let i = 0; i < 11; i++) seats.setMatrixAt(i, new T.Matrix4().makeTranslation(0, .9 + i * .5, -near * (bz + 5 + i * .85))); sc.add(seats);

  const tex = keep(pitchTexture(L, W, M, Math.min(phone ? 3072 : 4096, R.capabilities.maxTextureSize))), PW = L + 2 * M, PH = W + 2 * M, sg = keep(new T.ShapeGeometry(rounded(PW, PH, 7), 12)); { const p = sg.attributes.position, u = sg.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / PW + .5, p.getY(i) / PH + .5); }
  const ground = new T.Mesh(sg, keep(new T.MeshLambertMaterial({ map:tex }))); ground.rotation.x = -Math.PI / 2; sc.add(ground, goal(-1, L), goal(1, L));

  // ---- the players
  const ids = o.slots, N = ids.length, side = p => p.startsWith("GK") ? p[2] : p[0], opp = new T.Color(`rgb(${o.ink})`), dark = new T.Color(0x1d1d20), white = new T.Color(0xf4f4f4), grey = new T.Color(0x9a9aa0);
  const look = p => p === "REF" ? { shirt:new T.Color(0x4a4a50), shorts:dark, socks:new T.Color(0x4a4a50) } : p.startsWith("GK") ? { shirt:side(p) === "A" ? grey : opp.clone().lerp(new T.Color(0), .55), shorts:dark, socks:side(p) === "A" ? grey : dark } : side(p) === "A" ? { shirt:white, shorts:dark, socks:white } : { shirt:opp, shorts:dark, socks:opp };
  const G = shapes(), J = skeleton(), mats = { shirt:.82, shorts:.8, socks:.85, skin:.62, hair:.9, boots:.45 }, inst = {}, shadow = [], skin = new T.Color(0xb98d70), hair = new T.Color(0x1d1815), boots = new T.Color(0x101012);
  const shade = keep(new T.MeshBasicMaterial({ color:0x000000, fog:false, transparent:true, opacity:.42, depthWrite:false, stencilWrite:true, stencilFunc:T.EqualStencilFunc, stencilZPass:T.IncrementStencilOp, polygonOffset:true, polygonOffsetFactor:-2 }));
  for (const [k, [what, n]] of Object.entries(PIECES)) {
    keep(G[k]); const m = new T.InstancedMesh(G[k], keep(new T.MeshStandardMaterial({ roughness:mats[what] })), N * n); m.frustumCulled = false; inst[k] = m; sc.add(m);
    ids.forEach((p, i) => { const c = { skin, hair, boots }[what] || look(p)[what]; for (let j = 0; j < n; j++) m.setColorAt(i * n + j, c); });
  }
  // a floodlight's shadow is the body pressed flat on the ground, away from that light. Drawn light by light so no spot gets darker twice from the same lamp
  masts.forEach((l, li) => { const S = new T.Matrix4().set(l.y, -l.x, 0, 0, 0, 0, 0, .012 * l.y, 0, -l.z, l.y, 0, 0, -1, 0, l.y); for (const k of Object.keys(PIECES)) { if (k === "hair") continue; const m = new T.InstancedMesh(G[k], shade, inst[k].count); m.instanceMatrix = inst[k].instanceMatrix; m.frustumCulled = false; m.matrixAutoUpdate = false; m.matrix.copy(S); m.renderOrder = 2 + li; m.onBeforeRender = k === "torso" ? r => r.clearStencil() : () => {}; shadow.push(m); sc.add(m); } });

  // the number on the back
  const backs = {}; const plate = keep(new T.CylinderGeometry(.1835, .165, .24, 14, 1, true, Math.PI - .72, 1.44)); plate.scale(1.02, 1, .69); plate.translate(0, .285, 0);
  function number(p) {
    const t = o.no(p), b = backs[p] ||= { t:null }; if (b.t === t) return b; b.t = t; if (b.m) { b.m.material.map.dispose(); b.m.material.dispose(); sc.remove(b.m); b.m = null; } if (!t || t === "GK" || t === "?") return b;
    const c = document.createElement("canvas"); c.width = 160; c.height = 144; const x = c.getContext("2d"); x.font = `800 128px ${o.font || "sans-serif"}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillStyle = side(p) === "A" ? "#141416" : "#fff"; x.fillText(t, 80, 78, 150); const q = new T.CanvasTexture(c); q.colorSpace = T.SRGBColorSpace; q.anisotropy = 8;
    b.m = new T.Mesh(plate, new T.MeshStandardMaterial({ map:q, transparent:true, roughness:.8, polygonOffset:true, polygonOffsetFactor:-1 })); b.m.matrixAutoUpdate = false; b.m.frustumCulled = false; sc.add(b.m); return b;
  }

  // ring under the chosen player, ball and its trail, team shape
  const ring = new T.Mesh(keep(new T.RingGeometry(.66, .74, 64)), keep(new T.MeshBasicMaterial({ color:0xffffff, transparent:true, opacity:.95, depthWrite:false }))); ring.rotation.x = -Math.PI / 2; ring.position.y = .03; ring.renderOrder = 9; sc.add(ring);
  const ball = new T.Mesh(keep(new T.SphereGeometry(.15, 20, 14)), keep(new T.MeshStandardMaterial({ color:0xffd23f, roughness:.4, emissive:0x5a4a16 }))); sc.add(ball);
  const TR = 26, trailP = new Float32Array((TR + 1) * 6), trailC = new Float32Array((TR + 1) * 8), trailG = keep(new T.BufferGeometry()); trailG.setAttribute("position", new T.BufferAttribute(trailP, 3)); trailG.setAttribute("color", new T.BufferAttribute(trailC, 4)); trailG.setIndex([...Array(TR).keys()].flatMap(i => [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2])); const trail = new T.Mesh(trailG, keep(new T.MeshBasicMaterial({ vertexColors:true, transparent:true, depthWrite:false, side:T.DoubleSide }))); trail.frustumCulled = false; trail.renderOrder = 8; sc.add(trail);
  const hullG = keep(new T.BufferGeometry()), hullM = keep(new T.MeshBasicMaterial({ color:0xffffff, transparent:true, opacity:.1, depthWrite:false, side:T.DoubleSide })), hull = new T.Mesh(hullG, hullM); hull.renderOrder = 7; hull.frustumCulled = false; hull.visible = false; hullG.setAttribute("position", new T.BufferAttribute(new Float32Array(36 * 3), 3)); sc.add(hull);
  const lineG = keep(new T.BufferGeometry()), line = new T.LineLoop(lineG, keep(new T.LineBasicMaterial({ color:0xffffff, transparent:true, opacity:.75 }))); lineG.setAttribute("position", new T.BufferAttribute(new Float32Array(12 * 3), 3)); line.frustumCulled = false; line.visible = false; sc.add(line);

  // ---- where everybody is now
  const st = ids.map((p, i) => ({ p, i, on:false, x:0, z:0, v:0, h:0, rel:0, phase:i * 1.7, seed:i * 2.3, look:0, clock:0 })), B = { x:0, z:0, seen:-9, on:false }; let lastT = null, shape = false, team = "A";
  function step(t, dt) {
    const jump = lastT === null || t < lastT - .05 || t - lastT > 1; const gone = jump ? 0 : Math.max(0, t - lastT); lastT = t;
    const b = o.ball(t); if (b) { const k = jump || !B.on ? 1 : 1 - Math.exp(-dt * 22); B.x = mix(B.x, b[0], k); B.z = mix(B.z, b[1], k); B.seen = t; B.on = true; } else if (jump || t - B.seen > 1.5) B.on = false;
    for (const s of st) {
      const q = o.at(s.p, t); s.clock += dt; if (!q) { if (jump) s.on = false; continue; }
      const ox = s.x, oz = s.z, fresh = !s.on || jump; if (fresh) { s.x = q.x; s.z = q.y; } else { const dx = q.x - s.x, dz = q.y - s.z, d = Math.hypot(dx, dz), m = Math.max(gone, .001) * 11, k = d > m ? m / d : 1; s.x += dx * k; s.z += dz * k; }
      s.on = true; const v = Math.min(9.5, Math.hypot(q.vx, q.vy)), a = fresh ? 1 : 1 - Math.exp(-gone * 7); s.v = mix(s.v, v, a);
      const toBall = Math.atan2(B.x - s.x, B.z - s.z), way = v > .3 ? Math.atan2(q.vx, q.vy) : s.h, u = ease(clamp((s.v - 1.4) / 2.2, 0, 1)), want = toBall + turnTo(toBall, way) * u; s.h = fresh ? want : s.h + clamp(turnTo(s.h, want), -7 * gone, 7 * gone);
      s.rel = v > .3 ? turnTo(s.h, way) : 0; s.look = mix(s.look, clamp(turnTo(s.h, toBall), -.9, .9), fresh ? 1 : 1 - Math.exp(-gone * 5)); if (!fresh) s.phase += Math.PI * Math.hypot(s.x - ox, s.z - oz) / (.5 + .2 * s.v);
    }
  }
  const zero = new T.Matrix4().makeScale(0, 0, 0);
  function place(hide) {
    for (const s of st) {
      const off = !s.on || s.p === hide, b = number(s.p); if (!off) { J.root.position.set(s.x, 0, s.z); J.root.rotation.y = s.h; pose(J, s); J.root.updateMatrixWorld(true); }
      for (const k in PIECES) { const n = PIECES[k][1]; for (let j = 0; j < n; j++) inst[k].setMatrixAt(s.i * n + j, off ? zero : J.of[k][j].matrixWorld); } if (b.m) { b.m.visible = !off; if (!off) { b.m.matrix.copy(J.spine.matrixWorld); b.m.matrixWorldNeedsUpdate = true; } }
    }
    for (const k in PIECES) inst[k].instanceMatrix.needsUpdate = true;
  }
  function extras(t) {
    const me = st.find(s => s.p === o.pick()); ring.visible = !!me?.on && mode !== "eyes"; if (ring.visible) { ring.position.set(me.x, .03, me.z); ring.material.color.set(side(me.p) === "A" ? 0xffffff : opp); }
    ball.visible = B.on; ball.position.set(B.x, .15, B.z); trail.visible = B.on; let px = B.x, pz = B.z;
    for (let i = 0; i <= TR; i++) { const q = o.ball(t - i * .045) || [px, pz], x = i ? q[0] : B.x, z = i ? q[1] : B.z, dx = px - x, dz = pz - z, d = Math.hypot(dx, dz) || 1, w = .11 * (1 - i / TR), nx = -dz / d * w, nz = dx / d * w; trailP.set([x + nx, .05, z + nz, x - nx, .05, z - nz], i * 6); const a = .8 * (1 - i / TR) ** 1.5; trailC.set([1, .82, .25, a, 1, .82, .25, a], i * 8); px = x; pz = z; }
    trailG.attributes.position.needsUpdate = trailG.attributes.color.needsUpdate = true;
    hull.visible = line.visible = shape; S.shape = null; if (!shape) return;
    const P = st.filter(s => s.on && side(s.p) === team && s.p[0] !== "G" && s.p !== "REF").map(s => [s.x, s.z]).sort((a, b) => a[0] - b[0] || a[1] - b[1]); if (P.length < 3) { hull.visible = line.visible = false; return; }
    const half = l => { const h = []; for (const p of l) { while (h.length > 1 && (h[h.length - 1][0] - h[h.length - 2][0]) * (p[1] - h[h.length - 2][1]) - (h[h.length - 1][1] - h[h.length - 2][1]) * (p[0] - h[h.length - 2][0]) <= 0) h.pop(); h.push(p); } h.pop(); return h; }, H = [...half(P), ...half([...P].reverse())];
    const hp = hullG.attributes.position, lp = lineG.attributes.position; let n = 0; for (let i = 1; i + 1 < H.length && n < 34; i++) for (const q of [H[0], H[i], H[i + 1]]) hp.setXYZ(n++, q[0], .02, q[1]); hullG.setDrawRange(0, n); H.slice(0, 12).forEach((q, i) => lp.setXYZ(i, q[0], .035, q[1])); lineG.setDrawRange(0, Math.min(12, H.length)); hp.needsUpdate = lp.needsUpdate = true;
    hullM.color.set(team === "A" ? 0xffffff : opp); line.material.color.copy(hullM.color); const xs = P.map(p => p[0]), zs = P.map(p => p[1]); S.shape = { x0:Math.min(...xs), x1:Math.max(...xs), z0:Math.min(...zs), z1:Math.max(...zs) };
  }

  // ---- cameras. tv: beside the pitch, follows the ball. above. goal: behind the goal that is attacked. eyes: what the chosen player sees. free: after a drag
  let mode = "tv", cut = 1; const focus = V(0, 0, 0), eyeL = V(0, 1, 0), from = { p:V(0, 0, 0), q:new T.Quaternion(), f:30 }, orb = { a:0, e:.4, d:30, t:V(0, 0, 0) }, tmp = new T.PerspectiveCamera(), S = {}; let slow = V(0, 0, 0), end = 1;
  function shot(dt, jump) {
    const bx = B.on || B.x || B.z ? B.x : 0, bz = B.on || B.x || B.z ? B.z : 0, k = jump ? 1 : 1 - Math.exp(-dt * 1.7); slow.x = mix(slow.x, bx, k); slow.z = mix(slow.z, bz, k); const C = tmp, tall = cam.aspect < 1.2 ? 1.25 : 1;
    if (mode === "tv") { const lz = slow.z * .78 - near * 3.5; C.position.set(clamp(slow.x * .8, -L / 2 + 10, L / 2 - 10), 9.5, near * (W / 2 + 19)); const d = Math.hypot(C.position.x - slow.x, C.position.y, C.position.z - lz); C.fov = clamp(2 * Math.atan(8 / d) / Math.PI * 180, 12, 32) * tall; C.lookAt(slow.x, .4, lz); }
    else if (mode === "above") { C.position.set(slow.x * .62, 50 * (cam.aspect < 1.2 ? 1.5 : 1), slow.z * .5 + near * 24); C.fov = 38; C.lookAt(slow.x * .62, 0, slow.z * .5 + near * 1.5); }
    else if (mode === "goal") { if (jump || Math.abs(slow.x) > 14) end = slow.x < 0 ? -1 : 1; C.position.set(end * (L / 2 + 11), 5.2, slow.z * .3); const d = Math.hypot(C.position.x - slow.x, C.position.z - slow.z); C.fov = clamp(2 * Math.atan(9.5 / d) / Math.PI * 180, 15, 40) * (tall > 1 ? .95 : 1); C.lookAt(slow.x, .8, slow.z); C.rotateX(-C.fov * .0021); }
    else if (mode === "eyes") { const s = who(); if (!s) return; const y = 1.66 + .025 * Math.sin(s.phase * 2) * clamp(s.v / 4, 0, 1), near2 = Math.hypot(bx - s.x, bz - s.z) < 1.2; C.position.set(s.x + Math.sin(s.h) * .16, y, s.z + Math.cos(s.h) * .16); eyeL.lerp(near2 ? V(s.x + Math.sin(s.h) * 14, 1, s.z + Math.cos(s.h) * 14) : V(bx, .9, bz), jump ? 1 : 1 - Math.exp(-dt * 5)); C.fov = cam.aspect < 1.2 ? 66 : 50; C.lookAt(eyeL); }
    else { const s = o.pick() && who(), tx = s ? s.x : slow.x, tz = s ? s.z : slow.z; const e = jump ? 1 : 1 - Math.exp(-dt * (s ? 10 : 2.2)); orb.t.x = mix(orb.t.x, tx, e); orb.t.z = mix(orb.t.z, tz, e); C.position.set(orb.t.x + Math.sin(orb.a) * Math.cos(orb.e) * orb.d, Math.max(.5, 1 + Math.sin(orb.e) * orb.d), orb.t.z + Math.cos(orb.a) * Math.cos(orb.e) * orb.d); C.fov = 36; C.lookAt(orb.t.x, 1, orb.t.z); }
    if (cut < 1) { cut = Math.min(1, cut + dt / (calm ? .01 : 1.1)); const u = ease(cut); cam.position.lerpVectors(from.p, C.position, u); cam.quaternion.slerpQuaternions(from.q, C.quaternion, u); cam.fov = mix(from.f, C.fov, u); } else { cam.position.copy(C.position); cam.quaternion.copy(C.quaternion); cam.fov = C.fov; }
    cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  }
  const who = () => { const p = o.pick(); let s = p && st.find(q => q.p === p && q.on); if (!s) { let d = 1e9; for (const q of st) if (q.on && q.p !== "REF") { const e = Math.hypot(q.x - B.x, q.z - B.z) - (q.p === S.eye ? 5 : 0); if (e < d) { d = e; s = q; } } S.eye = s?.p; } return s; };
  function go(m) { if (m === mode) return; from.p.copy(cam.position); from.q.copy(cam.quaternion); from.f = cam.fov; mode = m; cut = 0; if (m === "eyes") { const f = V(0, 0, -20).applyQuaternion(cam.quaternion).add(cam.position); eyeL.copy(f); } dirty = 90; o.view?.(m); }

  // drag to look around, wheel or two fingers to come closer, tap a player to choose
  const down = new Map(); let moved = 0, pinch = 0; const free = () => { if (mode === "free") return; const s = o.pick() && who(); orb.t.set(s ? s.x : slow.x, 0, s ? s.z : slow.z); const d = cam.position.clone().sub(orb.t); orb.d = clamp(d.length(), 5, 110); orb.a = Math.atan2(d.x, d.z); orb.e = clamp(Math.asin(clamp((d.y - 1) / orb.d, -1, 1)), .03, 1.5); go("free"); };
  over.onpointerdown = e => { over.setPointerCapture(e.pointerId); down.set(e.pointerId, [e.clientX, e.clientY]); if (down.size === 1) moved = 0; pinch = 0; };
  over.onpointermove = e => { const q = down.get(e.pointerId); if (!q) return; const dx = e.clientX - q[0], dy = e.clientY - q[1]; if (down.size === 1) { moved += Math.abs(dx) + Math.abs(dy); if (moved > 6) { free(); orb.a -= dx * .006; orb.e = clamp(orb.e + dy * .005, .02, 1.5); } } down.set(e.pointerId, [e.clientX, e.clientY]); if (down.size === 2) { const [a, b] = [...down.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) { free(); orb.d = clamp(orb.d * pinch / d, 4, 120); } pinch = d; moved = 99; } dirty = 30; };
  over.onpointerup = over.onpointercancel = e => { down.delete(e.pointerId); pinch = 0; if (moved <= 6 && e.type === "pointerup") { const r = over.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, bd = 26; for (const s of st) { if (!s.on || s.p === "REF") continue; const a = scr(s.x, 0, s.z, r), b = scr(s.x, 1.8, s.z, r); if (!a || !b) continue; const u = clamp(((y - b[1]) / ((a[1] - b[1]) || 1)), 0, 1), d = Math.hypot(x - mix(b[0], a[0], u), y - mix(b[1], a[1], u)); if (d < bd) { bd = d; best = s; } } if (best) o.choose(best.p); } dirty = 30; };
  if (!o.page) over.addEventListener("wheel", e => { e.preventDefault(); free(); orb.d = clamp(orb.d * Math.exp(e.deltaY * .001), 4, 120); dirty = 30; }, { passive:false });
  const pv = V(0, 0, 0), scr = (x, y, z, r) => { pv.set(x, y, z).project(cam); return pv.z > 1 ? null : [(pv.x * .5 + .5) * r.width, (.5 - pv.y * .5) * r.height]; };

  // text on top: the chosen player's tag, and metres for the team shape
  function words() {
    const r = { width:over.clientWidth, height:over.clientHeight }, d = Math.min(2, devicePixelRatio || 1); if (over.width !== Math.round(r.width * d) || over.height !== Math.round(r.height * d)) { over.width = Math.round(r.width * d); over.height = Math.round(r.height * d); } const x = over.getContext("2d"); x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, r.width, r.height);
    const me = st.find(s => s.p === o.pick()); if (me?.on && mode !== "eyes") { const a = scr(me.x, 0, me.z, r), b = scr(me.x, 1.86, me.z, r); if (a && b && a[0] > 0 && a[0] < r.width && b[1] > 0 && a[1] < r.height + 20) o.tag?.(x, { x:a[0], y:a[1], top:b[1], half:(a[1] - b[1]) * .16, r:(a[1] - b[1]) * .4 }, me.p, r); }
    if (B.on) { const a = scr(B.x, .15, B.z, r), b = scr(B.x, .5, B.z, r); if (a && b) { const q = Math.max(3.6, (a[1] - b[1]) * .5); if (q < 4.2) { x.beginPath(); x.arc(a[0], a[1], q, 0, 7); x.fillStyle = "#ffd23f"; x.fill(); } } }
    if (mode === "above") for (const s of st) if (s.on && s.p !== "REF" && s.p !== o.pick()) { const a = scr(s.x, 1.9, s.z, r); if (!a) continue; const q = r.width > 700 ? 11 : 9, t = o.no(s.p) || "?", us = side(s.p) === "A", Y = a[1] - q - 3; x.beginPath(); x.arc(a[0], Y, q, 0, 7); x.fillStyle = t === "?" ? "#0e0e10" : us ? "#f2f2f2" : `rgb(${o.ink})`; x.fill(); if (t === "?") { x.lineWidth = 1.6; x.strokeStyle = us ? "#f2f2f2" : `rgb(${o.ink})`; x.stroke(); } x.fillStyle = t === "?" ? x.strokeStyle : us ? "#111" : "#fff"; x.font = `700 ${q * (t.length > 1 ? 1 : 1.2)}px ${o.font}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(t, a[0], Y + .8); }
    if (S.shape) { const q = S.shape, put = (t, X, y, Z) => { const p = scr(X, y, Z, r); if (!p) return; x.font = `700 ${r.width > 700 ? 17 : 14}px ${o.font}`; const w = x.measureText(t).width + 18; x.beginPath(); x.roundRect(clamp(p[0] - w / 2, 6, r.width - w - 6), p[1] - 14, w, 28, 14); x.fillStyle = "rgba(14,14,16,.78)"; x.fill(); x.fillStyle = "#fff"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(t, clamp(p[0], w / 2 + 6, r.width - w / 2 - 6), p[1] + 1); }; put(Math.round(q.x1 - q.x0) + " m long", (q.x0 + q.x1) / 2, 0, near > 0 ? q.z1 + 2.5 : q.z0 - 2.5); put(Math.round(q.z1 - q.z0) + " m wide", q.x1 + 2.5, 0, (q.z0 + q.z1) / 2); }
  }
  function fit() { const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return; const d = Math.min(phone ? 2 : 1.75, devicePixelRatio || 1); if (S.w !== w || S.h !== h || S.d !== d) { S.w = w; S.h = h; S.d = d; R.setPixelRatio(d); R.setSize(w, h, false); cam.aspect = w / h; dirty = 9; } }
  let raf = 0, was = performance.now(), slowN = 0;
  function frame(now) {
    raf = requestAnimationFrame(frame); const dt = Math.min(.1, (now - was) / 1000); was = now; fit(); const t = o.time(), run = o.playing(); if (!run && t === lastT && !dirty && cut >= 1) return; if (dirty) dirty--;
    const jump = lastT === null || Math.abs(t - lastT) > 1; step(t, dt); shot(dt, jump); place(mode === "eyes" ? who()?.p : null); extras(t); R.render(sc, cam); words();
    if (dt > .045 && run) { if (++slowN > 40 && shadow[0].visible) shadow.forEach((m, i) => m.visible = i < shadow.length / 4); } else if (slowN > 0) slowN--;   // a slow phone keeps one shadow instead of four
  }
  raf = requestAnimationFrame(frame);
  // drawings that lie on the pitch: arrow, circle, free line. Points in metres
  const drawn = new T.Group(), ink = keep(new T.MeshBasicMaterial({ color:0xe25a1f, transparent:true, opacity:.96, depthWrite:false, side:T.DoubleSide, toneMapped:false, fog:false })); sc.add(drawn);
  function strip(p, w) { const v = [], ix = []; p.forEach((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / d * w / 2, nz = (b[0] - a[0]) / d * w / 2; v.push(q[0] + nx, .05, q[1] + nz, q[0] - nx, .05, q[1] - nz); if (i) ix.push(i * 2 - 2, i * 2 - 1, i * 2, i * 2 - 1, i * 2 + 1, i * 2); }); return [v, ix]; }
  function marks(l) {
    for (const m of [...drawn.children]) { m.geometry.dispose(); drawn.remove(m); }
    for (const m of l) { const a = m.p[0], b = m.p[m.p.length - 1], d = Math.hypot(b[0] - a[0], b[1] - a[1]); let v, ix;
      if (m.k === "ring") [v, ix] = strip(Array.from({ length:65 }, (_, i) => [a[0] + Math.cos(i / 32 * Math.PI) * Math.max(.6, d), a[1] + Math.sin(i / 32 * Math.PI) * Math.max(.6, d)]), .28);
      else if (m.k === "arrow") { if (d < .1) continue; const u = [(b[0] - a[0]) / d, (b[1] - a[1]) / d], h = Math.min(1.9, d * .6), c = [b[0] - u[0] * h, b[1] - u[1] * h]; [v, ix] = strip([a, c], .42); const n = v.length / 3; v.push(b[0], .05, b[1], c[0] - u[1] * h * .5, .05, c[1] + u[0] * h * .5, c[0] + u[1] * h * .5, .05, c[1] - u[0] * h * .5); ix.push(n, n + 1, n + 2); }
      else { let p = m.p; for (let k = 0; k < 2; k++) p = p.flatMap((q, i) => i ? [[p[i - 1][0] * .75 + q[0] * .25, p[i - 1][1] * .75 + q[1] * .25], [p[i - 1][0] * .25 + q[0] * .75, p[i - 1][1] * .25 + q[1] * .75]] : [q]); [v, ix] = strip(p, .34); }
      const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(v, 3)); g.setIndex(ix); const q = new T.Mesh(g, ink); q.renderOrder = 7; q.frustumCulled = false; drawn.add(q); }
    dirty = 9;
  }
  function spotAt(cx, cy) { const r = over.getBoundingClientRect(), p = V((cx - r.left) / r.width * 2 - 1, 1 - (cy - r.top) / r.height * 2, .5).unproject(cam).sub(cam.position); if (p.y > -.002) return null; const k = -cam.position.y / p.y; return [clamp(cam.position.x + p.x * k, -L / 2 - 4, L / 2 + 4), clamp(cam.position.z + p.z * k, -W / 2 - 4, W / 2 + 4)]; }
  return { marks, spotAt, picture() { R.render(sc, cam); return [cv, over]; }, go, get mode() { return mode; }, poke() { dirty = 9; }, shape(on, t) { shape = on; team = t; dirty = 9; }, close() { cancelAnimationFrame(raf); for (const q of bin) q.dispose?.(); for (const p in backs) backs[p].m?.material.map.dispose(); R.dispose(); R.forceContextLoss?.(); cv.remove(); over.remove(); } };
}
