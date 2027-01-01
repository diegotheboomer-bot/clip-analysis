// Shop preview. All prices are here, in euros. Nothing is ordered, stored or sent. Why these prices: docs/COSTS.md, "Plans".
const PRICE = { cam:999, case:80, tripod:300 };
const PLANS = [{ k:"starter", name:"Starter", games:5, month:29, year:290, who:"For one team", teams:"1 team", more:{ month:39, year:390, games:5 } },
  { k:"team", name:"Team", games:10, month:49, year:490, who:"For a team that films every game", teams:"2 teams", more:{ month:79, year:790, games:10 } },
  { k:"club", name:"Club", games:30, month:99, year:990, who:"One camera for the whole club", teams:"All your teams", more:{ month:79, year:790, games:10 } }];
const $ = id => document.getElementById(id), eur = n => "€" + n.toLocaleString("en-GB");
document.querySelectorAll("[data-price]").forEach(e => e.textContent = eur(PRICE[e.dataset.price]));

const cart = { plan:"team", every:"year", case:false, tripod:false };
$("plans").insertAdjacentHTML("beforeend", PLANS.map(p => `<label><input type="radio" name="plan" value="${p.k}"><span><b>${p.name}</b><em>${p.who}</em><strong></strong><small></small><i>${p.games} games a month</i><i>${p.teams}</i></span></label>`).join(""));
function total() {
  const p = PLANS.find(x => x.k === cart.plan), year = cart.every === "year";
  document.querySelectorAll("[name=plan]").forEach((r, i) => { const q = PLANS[i], box = r.nextElementSibling; r.checked = q === p;
    box.querySelector("strong").textContent = eur(q[cart.every]); box.querySelector("small").textContent = year ? `a year, ${eur(Math.round(q.year / q.games / 12 * 100) / 100)} a game` : `a month, ${eur(Math.round(q.month / q.games * 100) / 100)} a game`; });
  document.querySelectorAll("[data-every]").forEach(b => b.setAttribute("aria-pressed", b.dataset.every === cart.every));
  $("addOn").innerHTML = `+ ${eur(p.more[cart.every])} <small>a ${cart.every}, ${p.more.games} games a month</small>`;
  $("what").textContent = ["Hauk Cam", p.name, cart.case ? "case" : "", cart.tripod ? "tripod" : ""].filter(Boolean).join(" + ");
  $("more").textContent = `then ${eur(p[cart.every])} every ${cart.every}`;
  $("total").textContent = eur(PRICE.cam + p[cart.every] + (cart.case ? PRICE.case : 0) + (cart.tripod ? PRICE.tripod : 0));
}
$("games").oninput = () => { const n = +$("games").value; $("gamesN").textContent = n; cart.plan = PLANS.find(p => p.games >= n).k; total(); };
document.querySelectorAll("[name=plan]").forEach(r => r.onchange = () => { cart.plan = r.value; $("games").value = $("gamesN").textContent = PLANS.find(p => p.k === r.value).games; total(); });
document.querySelectorAll("[data-every]").forEach(b => b.onclick = () => { cart.every = b.dataset.every; total(); });
document.querySelectorAll("[data-add]").forEach(b => b.onclick = () => {
  const k = b.dataset.add, on = cart[k] = !cart[k]; b.setAttribute("aria-pressed", on); b.textContent = on ? "Remove" : "Add"; total(); });
$("order").onclick = () => { $("more").textContent = "Not on sale yet. Nothing was ordered."; };
$("games").oninput();

// ---- the camera: a row of pictures, opened by scrolling down and closed again further down
const N = 71, CUT = [130, 160, 940, 672], cv = $("cam"), g = cv.getContext("2d"), pics = [], film = $("film"), stick = film.firstElementChild, says = [...document.querySelectorAll(".say")];
// how much each picture differs from the one before, so the camera moves at an even pace and never seems stuck
const GAP = [0.5,0.6,0.7,0.8,0.9,1,1.1,1.1,1.2,1.3,1.4,1.9,3,2.2,2.3,2.6,2.7,2.9,3.1,3.2,3.4,3.5,3.7,3.8,3.9,3.9,4,4,4,4,4,4,3.9,3.9,3.8,3.8,3.7,3.7,3.6,3.6,3.5,3.4,3.3,3.3,3.2,3.2,3.1,3.1,3,2.9,2.8,2.8,2.7,2.7,2.5,2.5,2.4,2.4,2.3,3.5,3.2,3,2.8,2.5,2.3,2,1.7,1.4,1.1,0.7], SUM = GAP.reduce((a, b) => [...a, a[a.length - 1] + b], [0]);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), part = (p, a, b) => clamp((p - a) / (b - a)), soft = t => t * t * (3 - 2 * t);
const frameAt = t => { const d = t * SUM[N - 1]; let i = 0; while (i < N - 2 && SUM[i + 1] < d) i++; return i + clamp((d - SUM[i]) / GAP[i]); };
const SMALL = innerWidth < 800 ? { resizeWidth:720, resizeHeight:Math.round(720 * CUT[3] / CUT[2]), resizeQuality:"high" } : {};
let at = -1, last = 0, busy = false, drawn = "";
async function load(i) {
  const m = new Image(); m.src = `shop/cam/${String(i).padStart(2, "0")}.webp?v=108`;
  try { await m.decode(); pics[i] = await createImageBitmap(m, ...CUT, SMALL); } catch { if (m.naturalWidth) { m.whole = true; pics[i] = m; } }
  drawn = ""; tick();
}
// rough steps first, then the ones between, so a quick scroll always has something to show
(async () => { await load(0); const seen = new Set([0]); for (const s of [8, 4, 2, 1]) { const l = []; for (let i = N - 1; i >= 0; i -= s) if (!seen.has(i)) { seen.add(i); l.push(load(i)); } await Promise.all(l); } })();
function near(i) { for (let d = 0; d < N; d++) { if (pics[i - d]) return i - d; if (pics[i + d]) return i + d; } return 0; }
function draw(p, f) {
  const w = cv.clientWidth, h = cv.clientHeight, r = Math.min(2, devicePixelRatio || 1), a = near(Math.round(f)), key = [p.toFixed(4), a, w, h].join(); if (key === drawn || !pics[a]) return; drawn = key;
  if (cv.width !== Math.round(w * r) || cv.height !== Math.round(h * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
  const phone = w < 800, open = soft(clamp((f / (N - 1) - .2) / .75));
  // stays large when open, and moves aside for the text
  const side = phone ? 0 : (soft(part(p, .08, .2)) - soft(part(p, .36, .5)) * 2 + soft(part(p, .62, .76)) * 2) * .1, k = Math.min(h * 1.02 / 1000, w * (phone ? 1.3 : .92) / 1200) * (1 + open * (phone ? .36 : .3)), x = w / 2 + side * w - (phone ? open * w * .02 : 0) - 600 * k, y = h * (phone ? .46 : .53) - 500 * k + open * h * (phone ? 0 : -.03);
  g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); g.imageSmoothingQuality = "high";
  const m = pics[a]; m.whole ? g.drawImage(m, x, y, 1200 * k, 1000 * k) : g.drawImage(m, x + CUT[0] * k, y + CUT[1] * k, CUT[2] * k, CUT[3] * k);
}
function tick() { if (!busy) { busy = true; requestAnimationFrame(step); } }
function step(now) {
  busy = false;
  const want = clamp(-film.getBoundingClientRect().top / Math.max(1, film.offsetHeight - stick.offsetHeight)), dt = Math.min(50, now - last); last = now;
  at = at < 0 ? want : at + (want - at) * (1 - Math.exp(-dt / 85)); if (Math.abs(want - at) < .0004) at = want;
  const p = at; draw(p, frameAt(part(p, .02, .52) - part(p, .58, .97)));
  const out = part(p, .02, .13); $("name").style.opacity = 1 - out; $("name").style.transform = `translateY(${-out * 6}vh)`;
  $("intro").style.opacity = 1 - part(p, .01, .06); $("intro").style.visibility = p > .06 ? "hidden" : "visible";
  says.forEach(s => { const a = +s.dataset.in, b = +s.dataset.out, v = soft(part(p, a, a + .07)) * (1 - soft(part(p, b - .05, b))); s.style.opacity = v; s.style.transform = `translateY(${(1 - part(p, a, a + .07)) * 36 - part(p, b - .05, b) * 24}px)`; s.style.visibility = v ? "visible" : "hidden"; });
  $("bar").classList.toggle("on", $("buy").getBoundingClientRect().top < innerHeight * .55);
  if (at !== want) tick();
}
addEventListener("scroll", tick, { passive:true }); addEventListener("resize", () => { drawn = ""; tick(); }); tick();

// ---- the analysed clip: everything below is read from shop/demo.json, made from the real tracking of this clip
(async () => {
  const D = await fetch("shop/demo.json?v=107").then(r => r.ok ? r.json() : null).catch(() => null); if (!D) return;
  const v = $("clip"), mk = $("marks"), mp = $("map"), wipe = $("wipe"), css = getComputedStyle(document.body), OPPc = Rings.ink(D.kit?.B), OPP = `rgb(${OPPc})`, OUR = css.getPropertyValue("--a2").trim(), font = css.fontFamily, still = matchMedia("(prefers-reduced-motion:reduce)").matches; document.body.style.setProperty("--opp", OPP);
  const isA = p => p.includes("A"), col = p => isA(p) ? "#fff" : OPP, { no, known } = Shirts(D), LEN = D.frames.length * D.step / D.fps, byId = l => Object.fromEntries(l.map(r => [r[0], r])), mix = (a, b, u) => a + (b - a) * u;
  const set = (id, t) => { t = String(t); if ($(id).textContent !== t) $(id).textContent = t; }, fit = c => { const r = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r)) c.width = Math.round(w * r); if (c.height !== Math.round(h * r)) c.height = Math.round(h * r); const x = c.getContext("2d"); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, h); return [x, w, h]; };
  let pick = null, tab = "live", touched = false, seen = 0, shown = false, spots = [], cardKey = "", mapKey = "";

  // ---- on the video: a ring on the grass under each player, a beam on the chosen one, passes drawn between them
  function tag(x, t, cx, y, w, s) { x.font = `600 ${s}px ${font}`; const tw = x.measureText(t).width + s * 1.2, h = s * 1.75, l = Math.min(w - tw - 4, Math.max(4, cx - tw / 2)); x.fillStyle = "#fff"; x.beginPath(); x.roundRect(l, y, tw, h, h * .24); x.fill(); x.fillStyle = "#111"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(t, l + tw / 2, y + h / 2 + .5); x.textAlign = "left"; }
  function marks(F, N, u, f) {
    if (mk.clientWidth < 40 || mk.clientHeight < 40) return; const [x, w, h] = fit(mk), cut = w * wipe.value / 100, S = Math.max(.5, Math.min(1, w / 1200)), nx = byId((N || F).b), sp = byId(F.p); $("edge").style.left = wipe.value + "%";
    x.save(); x.beginPath(); x.rect(cut, 0, w - cut, h); x.clip(); x.fillStyle = "rgba(8,8,10,.26)"; x.fillRect(0, 0, w, h);
    const own = D.touch.filter(t => t[0] <= f).pop(), holder = own && f - own[1] < 6 ? own[2] : null, on = pick || holder;
    spots = F.b.map(b => { const q = nx[b[0]] || b, [a, t, c, d] = [1, 2, 3, 4].map(i => mix(b[i], q[i], u) / 9999 * (i % 2 ? w : h)); return { id: b[0], x: (a + c) / 2, y: d, top: t, half: (c - a) / 2, r: Math.max(5, (d - t) * .36) }; });
    const at = Object.fromEntries(spots.map(s => [s.id, s])), pass = D.passes.find(p => f >= p.s && f <= p.f + 14);
    if (pass && at[pass.p] && at[pass.q]) { const a = at[pass.p], b = at[pass.q], g = Math.min(1, (f - pass.s) / Math.max(6, (pass.f - pass.s) * .5)), ex = mix(a.x, b.x, g), ey = mix(a.y, b.y, g);
      x.lineCap = "round"; x.strokeStyle = "rgba(0,0,0,.4)"; x.lineWidth = 6 * S; x.beginPath(); x.moveTo(a.x, a.y); x.lineTo(ex, ey); x.stroke(); x.strokeStyle = "#fff"; x.lineWidth = 3 * S; x.stroke(); }
    for (const s of spots.sort((a, b) => (a.id === on) - (b.id === on) || a.y - b.y)) {
      const me = s.id === on; Rings.draw(x, s, { me, dim:!me && pick, col:isA(s.id) ? null : OPPc, no:no(s.id), known:known(s.id), speed:sp[s.id] ? sp[s.id][3] : null, id:s.id, S, font, all:spots, box:[cut, w, h] });
    }
    if (pass && at[pass.p] && at[pass.q]) tag(x, pass.m + " m", (at[pass.p].x + at[pass.q].x) / 2, (at[pass.p].y + at[pass.q].y) / 2 - 12 * S, w, Math.max(10, 15 * S));
    x.restore();
  }

  // ---- the pitch: live, passing network, heatmap
  const [L, W] = D.size, avg = {}; for (const F of D.frames) for (const p of F.p) { const a = avg[p[0]] = avg[p[0]] || [0, 0, 0]; a[0] += p[1]; a[1] += p[2]; a[2]++; }
  const links = {}; for (const p of D.passes) { const k = [p.p, p.q].sort().join("|"); links[k] = (links[k] || 0) + 1; }
  const heat = document.createElement("canvas"); heat.width = 198; heat.height = 118; let heatKey = "";
  function warm() {
    const key = pick || "all"; if (key === heatKey) return; heatKey = key; const a = new Float32Array(198 * 118), R = pick ? 11 : 8;
    for (const F of D.frames) for (const p of F.p) { if (pick && p[0] !== pick) continue; const cx = (p[1] / L + .5) * 198, cy = (p[2] / W + .5) * 118; for (let y = Math.max(0, cy - R | 0); y < Math.min(118, cy + R); y++) for (let q = Math.max(0, cx - R | 0); q < Math.min(198, cx + R); q++) { const d = ((q - cx) ** 2 + (y - cy) ** 2) / R / R; if (d < 1) a[y * 198 + q] += (1 - d) ** 2; } }
    const top = [...a].sort((m, n) => n - m)[Math.round(198 * 118 * .004)] || 1, x = heat.getContext("2d"), I = x.createImageData(198, 118), stop = [[90, 20, 8, 0], [200, 55, 22, 190], [255, 150, 60, 230], [255, 238, 190, 255]];
    a.forEach((n, i) => { const t = Math.min(.999, Math.sqrt(n / top)) * 3, k = t | 0; for (let c = 0; c < 4; c++) I.data[i * 4 + c] = mix(stop[k][c], stop[k + 1][c], t - k); }); x.putImageData(I, 0, 0);
  }
  function map(F, N, u, f) {
    if (mp.clientWidth < 40 || mp.clientHeight < 40) return; const key = tab === "live" ? "" : [tab, pick, mp.clientWidth].join(); if (key && key === mapKey) return; mapKey = key;
    const [x, w, h] = fit(mp), k = Math.min((w - 4) / L, (h - 4) / W), X = a => w / 2 + a * k, Y = b => h / 2 + b * k, box = (a, b, c, d) => x.strokeRect(X(a), Y(b), (c - a) * k, (d - b) * k), R = Math.max(7.5, Math.min(13, w / 46));
    if (tab === "heat") { warm(); x.drawImage(heat, X(-L / 2), Y(-W / 2), L * k, W * k); }
    x.strokeStyle = "#ffffff42"; x.lineWidth = 1.3; x.beginPath(); x.roundRect(X(-L / 2), Y(-W / 2), L * k, W * k, 18); x.stroke(); x.beginPath(); x.moveTo(X(0), Y(-W / 2)); x.lineTo(X(0), Y(W / 2)); x.stroke(); x.beginPath(); x.arc(X(0), Y(0), 9.15 * k, 0, 7); x.stroke();
    for (const s of [-1, 1]) for (const [d, e] of [[16.5, 20.16], [5.5, 9.16]]) { const a = s * L / 2; box(Math.min(a, a - s * d), -e, Math.max(a, a - s * d), e); }
    const puck = (id, a, b, r) => { const me = id === pick, dim = pick && !me; x.globalAlpha = dim ? .6 : 1; x.fillStyle = isA(id) ? "#fff" : OPP; x.beginPath(); x.arc(X(a), Y(b), r, 0, 7); x.fill(); x.strokeStyle = me ? "#fff" : "#161618"; x.lineWidth = me ? 2 : 1.5; if (me) { x.beginPath(); x.arc(X(a), Y(b), r + 4, 0, 7); } x.stroke(); x.fillStyle = isA(id) ? "#111" : "#fff"; x.font = `650 ${r * (no(id).length > 1 ? .92 : 1.08)}px ${font}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(no(id), X(a), Y(b) + .5); x.globalAlpha = 1; x.textAlign = "left"; };
    x.lineCap = "round";
    if (tab === "net") {
      const t = pick ? isA(pick) : true; for (const l in links) { const [p, q] = l.split("|"); if (isA(p) !== t) continue; const a = avg[p], b = avg[q], on = !pick || pick === p || pick === q; x.strokeStyle = on ? OUR : "#ffffff22"; x.lineWidth = 2 + links[l] * 2.5; x.beginPath(); x.moveTo(X(a[0] / a[2]), Y(a[1] / a[2])); x.lineTo(X(b[0] / b[2]), Y(b[1] / b[2])); x.stroke(); }
      for (const p in avg) if (isA(p) === t) puck(p, avg[p][0] / avg[p][2], avg[p][1] / avg[p][2], R * 1.12);
    } else if (tab === "heat") { if (pick) { const a = avg[pick]; puck(pick, a[0] / a[2], a[1] / a[2], R); } }
    else {
      const past = D.passes.filter(p => p.s <= f); past.forEach((p, i) => { const g = Math.min(1, (f - p.s) / Math.max(1, p.f - p.s)), last = i === past.length - 1; x.strokeStyle = last ? "#fff" : "#ffffff55"; x.lineWidth = last ? 2.5 : 1.6; x.beginPath(); x.moveTo(X(p.a[0]), Y(p.a[1])); x.lineTo(X(mix(p.a[0], p.b[0], g)), Y(mix(p.a[1], p.b[1], g))); x.stroke(); });
      const nx = byId((N || F).p); for (const p of [...F.p].sort((a, b) => (a[0] === pick) - (b[0] === pick))) { const q = nx[p[0]] || p; puck(p[0], mix(p[1], q[1], u), mix(p[2], q[2], u), R * .92); }
      if (F.ball) { const q = N && N.ball || F.ball; x.fillStyle = "#ffd23f"; x.strokeStyle = "#111"; x.lineWidth = 1.5; x.beginPath(); x.arc(X(mix(F.ball[0], q[0], u)), Y(mix(F.ball[1], q[1], u)), R * .46, 0, 7); x.fill(); x.stroke(); }
    }
  }

  // ---- the card: the whole match, or the chosen player
  const row = (t, n, s = "") => `<div><dt>${t}</dt><dd>${n}${s && `<small>${s}</small>`}</dd></div>`;
  function card(F, f) {
    const P = pick && D.players[pick], key = pick || [F.a, F.d, F.t, D.passes.filter(p => p.f <= f).length, D.cuts.filter(c => c <= f).length].join(); if (key === cardKey) return; cardKey = key;
    $("poss").hidden = !!P; $("whoX").hidden = !P; set("whoN", P ? no(pick) : ""); $("whoN").className = P && !isA(pick) ? "b" : ""; set("whoT", P ? (no(pick) === "GK" ? "Goalkeeper" : (known(pick) ? "Number " : "Player ") + no(pick)) : "Both teams"); set("whoS", P ? (isA(pick) ? "White team" : "Dark team") + ", whole clip" : "Possession and numbers so far");
    $("nums").innerHTML = P ? row("Distance", P.m, "m") + row("Top speed", P.t.toFixed(1), "km/h") + row("Passes completed", P.done) + row("Passes received", P.got) + row("Balls won", P.won) + row("On the ball", P.ball.toFixed(1), "s")
      : row("Passes completed", D.passes.filter(p => p.f <= f).length) + row("Interceptions", D.cuts.filter(c => c <= f).length) + row("Distance, all players", F.d.toLocaleString("en-GB"), "m") + row("Top speed", F.t.toFixed(1), "km/h");
    set("pa", F.a + "%"); set("pb", 100 - F.a + "%"); $("pbar").style.width = F.a + "%";
  }
  function choose(p) { pick = p === pick ? null : p; document.querySelectorAll(".bench button").forEach(b => b.setAttribute("aria-pressed", b.dataset.p === pick)); if (pick) touched || (wipe.value = 0, touched = true); paint(); }
  for (const t of ["A", "B"]) { $("bench" + t).innerHTML = Object.keys(D.players).filter(p => isA(p) === (t === "A")).sort((a, b) => known(b) - known(a) || (parseInt(no(a)) || 0) - (parseInt(no(b)) || 0)).map(p => `<button data-p="${p}" aria-pressed="false" aria-label="${t === "A" ? "White" : "Dark"} team, ${no(p) === "GK" ? "goalkeeper" : "player " + no(p)}">${no(p)}</button>`).join(""); }
  document.querySelectorAll(".bench button").forEach(b => b.onclick = () => choose(b.dataset.p)); $("whoX").onclick = () => choose(pick);
  document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { tab = b.dataset.tab; document.querySelectorAll("[data-tab]").forEach(q => q.setAttribute("aria-pressed", q === b)); mapKey = ""; paint(); });
  mk.onclick = e => { const r = mk.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = spots.filter(s => Math.abs(s.x - x) < Math.max(18, s.r * 1.2) && y > s.top - 12 && y < s.y + 18).sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0]; if (s) choose(s.id); };

  // ---- the line on the video, play button and the row of moments
  const edge = $("edge"), slide = e => { const r = mk.getBoundingClientRect(); wipe.value = clamp((e.clientX - r.left) / r.width) * 100; touched = true; paint(); };
  edge.onpointerdown = e => { edge.setPointerCapture(e.pointerId); edge.onpointermove = slide; }; edge.onpointerup = edge.onpointercancel = () => { edge.onpointermove = null; }; wipe.step = "any"; wipe.oninput = () => { touched = true; paint(); };
  let hold = still; const btn = $("play"), face = () => { btn.innerHTML = v.paused ? '<svg viewBox="0 0 20 20"><path d="M5 2.5v15l12-7.5z"/></svg>' : '<svg viewBox="0 0 20 20"><path d="M4 3h4v14H4zM12 3h4v14h-4z"/></svg>'; btn.setAttribute("aria-label", v.paused ? "Play" : "Pause"); };
  btn.onclick = () => { hold = !v.paused; hold ? v.pause() : v.play().catch(() => {}); }; v.onplay = v.onpause = face; v.onseeked = () => paint(); face();
  const sync = Rings.follow(v, () => {});   // the time of the picture on screen, so rings and players stay together
  const ln = $("line"), go = t => { v.currentTime = Math.max(0, Math.min(LEN - .1, t)); };
  D.events.forEach(([f, n, p, q, m]) => { const b = document.createElement("button"); b.style.left = f / D.fps / LEN * 100 + "%"; b.className = isA(p) ? "" : "b"; b.dataset.t = n + (m ? `, ${m} m` : ""); b.dataset.f = f; b.setAttribute("aria-label", `${b.dataset.t}, player ${no(p)}`); b.onclick = e => { e.stopPropagation(); go(f / D.fps - .6); if (pick !== p) choose(p); }; ln.append(b); });
  ln.onpointerdown = e => { if (e.target.closest("button")) return; ln.setPointerCapture(e.pointerId); const mv = q => { const r = ln.getBoundingClientRect(); go(clamp((q.clientX - r.left) / r.width) * LEN); }; mv(e); ln.onpointermove = mv; }; ln.onpointerup = ln.onpointercancel = () => { ln.onpointermove = null; };

  function paint() {
    const at = sync.at, f = at * D.fps, g = Math.max(0, (f - D.first) / D.step), i = Math.min(D.frames.length - 1, Math.floor(g)), F = D.frames[i], N = D.frames[i + 1], u = N ? g - i : 0;
    marks(F, N, u, f); map(F, N, u, f); card(F, f); $("done").style.width = clamp(at / LEN) * 100 + "%"; set("clock", "0:" + String(Math.floor(at)).padStart(2, "0"));
    ln.querySelectorAll("button").forEach(b => b.classList.toggle("on", f >= b.dataset.f - 6 && f < +b.dataset.f + 30));
  }
  function loop(now) {
    if (!shown) return;
    if (!touched) { seen = seen || now; const u = clamp((now - seen - 700) / 1900); wipe.value = still ? 12 : 100 - 88 * (u * u * (3 - 2 * u)); }
    paint(); requestAnimationFrame(loop);
  }
  if (still) { v.autoplay = false; v.pause(); }
  new IntersectionObserver(e => { const on = e[e.length - 1].isIntersecting; if (on && !shown) { shown = true; if (!hold) v.play().catch(() => {}); requestAnimationFrame(loop); } else if (!on && shown) { shown = false; v.pause(); } }, { threshold: .1 }).observe($("analysis"));
  addEventListener("resize", () => { mapKey = ""; paint(); }); paint();
})();

// ---- the camera in 3D, loaded when it is nearly in view
{
  const stage = $("spin"), box = $("part"); let C = null;
  const say = p => { box.classList.toggle("on", !!p); if (p) { box.children[0].textContent = p[0]; box.children[1].textContent = p[1]; } };
  new IntersectionObserver((l, me) => { if (!l.some(e => e.isIntersecting)) return; me.disconnect(); import("./cam3d.js?v=107").then(m => m.start(stage, { say })).then(c => { C = c; if (!c) $("look").hidden = true; }).catch(() => $("look").hidden = true); }, { rootMargin:"900px" }).observe(stage);
  document.querySelectorAll("[data-side]").forEach(b => b.onclick = () => { C?.clear(); C?.go(b.dataset.side); }); $("open").oninput = e => C?.open(e.target.value / 100);
}

// ---- one real move in 3D, going round until somebody takes the camera
{
  const stage = $("walk"), cams = stage.querySelector(".cams"); let seen = false, t = 0, was = 0, who = null;
  new IntersectionObserver(l => seen = l.at(-1).isIntersecting).observe(stage);
  async function start() {
    const [m, D] = await Promise.all([import("./replay3d.js?v=107"), fetch("shop/play3d.json?v=107").then(r => r.json())]), end = (D.n - 2) / D.hz, OPP = Rings.ink(D.kit), font = "Archivo, sans-serif", num = p => p === "REF" ? "" : p.startsWith("GK") ? "1" : String(+p.slice(1) + 1);
    const at = (l, w, t) => { const f = Math.min(D.n - 2, Math.max(0, t * D.hz)), i = Math.floor(f), u = f - i; return Array.from({ length:w }, (_, k) => (l[i * w + k] * (1 - u) + l[(i + 1) * w + k] * u) / 10); };
    const time = () => { const n = performance.now(); if (seen) t += Math.min(.1, (n - was) / 1000); was = n; if (t > end) t = 0; return t; };
    const E = m.open(stage, { page:true, size:D.size, slots:D.slots, near:1, ink:OPP, font, at:(p, t) => { const [x, y, vx, vy] = at(D.p[D.slots.indexOf(p)], 4, t); return { x, y, vx, vy }; }, ball:t => t < 0 ? null : at(D.b, 2, t), time, playing:() => seen, no:num, pick:() => who, choose:p => { who = who === p ? null : p; },
      view:v => { for (const b of cams.children) b.setAttribute("aria-pressed", b.dataset.c === v); },
      tag:(x, q, p, r) => { const [, , vx, vy] = at(D.p[D.slots.indexOf(p)], 4, t); Rings.tag(x, q, { me:true, col:p[0] === "A" || p === "GKA" ? null : OPP, no:num(p), known:true, speed:Math.hypot(vx, vy) * 3.6, S:Math.max(.8, r.width / 1100), font, id:p, all:[], box:[0, r.width, r.height] }); } });
    if (!E) { $("again").hidden = true; return; } cams.onclick = e => { const b = e.target.closest("button"); if (b) E.go(b.dataset.c); };
  }
  new IntersectionObserver((l, me) => { if (!l.some(e => e.isIntersecting)) return; me.disconnect(); start().catch(() => $("again").hidden = true); }, { rootMargin:"900px" }).observe(stage);
}
