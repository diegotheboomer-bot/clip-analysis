// Shop preview. All prices are here, in euros. Nothing is ordered, stored or sent.
const PRICE = { cam:999, once:750, match:20, case:80, tripod:300 };
const $ = id => document.getElementById(id), eur = n => "€" + n.toLocaleString("en-GB");
document.querySelectorAll("[data-price]").forEach(e => e.textContent = eur(PRICE[e.dataset.price]));
$("games").oninput = () => {
  const n = +$("games").value, even = PRICE.once / PRICE.match, mon = Math.ceil(even / n * 12); $("gamesN").textContent = n;
  $("hint").textContent = `Per match that is ${eur(n * PRICE.match)} every year. One payment pays for itself after ${Math.floor(even) + 1} matches, about ${mon < 24 ? mon + " months" : (mon / 12).toFixed(1).replace(".0", "") + " years"}.`;
};
$("games").oninput();

const cart = { plan:"once", case:false, tripod:false };
function total() {
  const once = cart.plan === "once";
  $("what").textContent = ["Hauk Cam", once ? "analysis" : "", cart.case ? "case" : "", cart.tripod ? "tripod" : ""].filter(Boolean).join(" + ");
  $("more").textContent = once ? "One payment" : `then ${eur(PRICE.match)} per analysed match`;
  $("total").textContent = eur(PRICE.cam + (once ? PRICE.once : 0) + (cart.case ? PRICE.case : 0) + (cart.tripod ? PRICE.tripod : 0));
}
document.querySelectorAll("[name=plan]").forEach(r => { r.checked = r.value === cart.plan; r.onchange = () => { cart.plan = r.value; total(); }; });
document.querySelectorAll("[data-add]").forEach(b => b.onclick = () => {
  const k = b.dataset.add, on = cart[k] = !cart[k]; b.setAttribute("aria-pressed", on); b.textContent = on ? "Remove" : "Add"; total(); });
$("order").onclick = () => { $("more").textContent = "Not on sale yet. Nothing was ordered."; };
total();

// ---- the camera: 48 pictures, played forward to open it and backward to close it
const N = 48, cv = $("cam"), g = cv.getContext("2d"), pics = [], film = $("film"), says = [...document.querySelectorAll(".say")];
let at = 0, want = 0, drawn = "";
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), part = (p, a, b) => clamp((p - a) / (b - a));
const load = i => { const m = pics[i] = new Image(); m.onload = () => { drawn = ""; tick(); }; m.src = `shop/cam/${String(i).padStart(2, "0")}.webp`; return m; };
load(0).addEventListener("load", () => { for (let i = 1; i < N; i++) load(i); }, { once:true });
function draw(i) {
  while (i > 0 && !(pics[i] && pics[i].complete && pics[i].naturalWidth)) i--;
  const m = pics[i], r = Math.min(2, devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight, key = [i, w, h].join();
  if (!m || !m.naturalWidth || key === drawn) return; drawn = key;
  if (cv.width !== Math.round(w * r) || cv.height !== Math.round(h * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
  const s = Math.min(h * 1.02 / m.naturalHeight, w * (w < 800 ? 1.3 : .92) / m.naturalWidth), W = m.naturalWidth * s, H = m.naturalHeight * s;
  g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); g.drawImage(m, (w - W) / 2, (h - H) / 2 + (w < 800 ? -h * .04 : h * .03), W, H);
}
let busy = false;
function tick() { if (!busy) { busy = true; requestAnimationFrame(step); } }
function step() {
  busy = false;
  const p = clamp(scrollY / Math.max(1, film.offsetHeight - innerHeight));
  want = (part(p, .08, .56) - part(p, .68, .94)) * (N - 1); at += (want - at) * .22; if (Math.abs(want - at) < .05) at = want;
  draw(Math.round(at));
  const out = part(p, .03, .16); $("name").style.opacity = 1 - out; $("name").style.transform = `scale(${1 + out * .12})`;
  $("intro").style.opacity = 1 - part(p, .02, .08); $("intro").style.visibility = p > .08 ? "hidden" : "visible";
  says.forEach(s => s.classList.toggle("on", p >= +s.dataset.in && p < +s.dataset.out));
  $("bar").classList.toggle("on", $("buy").getBoundingClientRect().top < innerHeight * .55);
  if (at !== want) tick();
}
addEventListener("scroll", tick, { passive:true }); addEventListener("resize", () => { drawn = ""; tick(); }); tick();

// ---- the analysed clip: everything below is read from shop/demo.json, made from the real tracking of this clip
(async () => {
  const D = await fetch("shop/demo.json").then(r => r.ok ? r.json() : null).catch(() => null); if (!D) return;
  const v = $("clip"), mk = $("marks"), mp = $("map"), wipe = $("wipe"), css = getComputedStyle(document.body), RED = css.getPropertyValue("--a2").trim(), font = css.fontFamily, still = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const fit = c => { const r = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r)) c.width = Math.round(w * r); if (c.height !== Math.round(h * r)) c.height = Math.round(h * r); const x = c.getContext("2d"); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, h); return [x, w, h]; };
  const team = p => p.includes("A") ? "#fff" : RED, set = (id, t) => { t = String(t); if ($(id).textContent !== t) $(id).textContent = t; };
  let touched = false, seen = 0, shown = false;
  wipe.oninput = () => { touched = true; };
  function marks(F, N, u, f) {
    const [x, w, h] = fit(mk), cut = w * wipe.value / 100, small = w < 600; $("edge").style.left = wipe.value + "%";
    x.save(); x.beginPath(); x.rect(cut, 0, w - cut, h); x.clip(); x.fillStyle = "rgba(8,8,10,.3)"; x.fillRect(0, 0, w, h);
    const next = Object.fromEntries((N || F).b.map(b => [b[0], b])), sp = Object.fromEntries(F.p.map(p => [p[0], p[3]]));
    const own = D.touch.filter(t => t[0] <= f).pop(), holder = own && f - own[1] < 6 ? own[2] : null, fast = F.b.map(b => b[0]).filter(p => p !== holder && sp[p] >= 15).sort((a, b) => sp[b] - sp[a])[0];
    for (const b of F.b) {
      const q = next[b[0]] || b, [x0, y0, x1, y1] = [1, 2, 3, 4].map(i => (b[i] + (q[i] - b[i]) * u) / 9999 * (i % 2 ? w : h)), p = small ? 1.5 : 4, on = b[0] === holder || b[0] === fast, L = x0 - p, T = y0 - p, W = x1 - x0 + 2 * p, H = y1 - y0 + 2 * p;
      x.strokeStyle = team(b[0]); x.lineWidth = on ? (small ? 1.6 : 2.5) : (small ? .8 : 1.3); x.globalAlpha = on ? 1 : .8; x.strokeRect(L, T, W, H); x.globalAlpha = 1;
      if (!on) continue;
      const t = b[0] === holder ? `On the ball  ${sp[b[0]] || 0} km/h` : `${sp[b[0]]} km/h`; x.font = `600 ${small ? 10 : 14}px ${font}`; const tw = x.measureText(t).width + (small ? 10 : 18), th = small ? 17 : 26, lx = Math.min(w - tw - 4, Math.max(4, L + W / 2 - tw / 2)), ly = Math.max(4, T - th - 5);
      x.fillStyle = team(b[0]); x.beginPath(); x.roundRect(lx, ly, tw, th, 5); x.fill(); x.fillStyle = "#111"; x.textBaseline = "middle"; x.fillText(t, lx + (small ? 5 : 9), ly + th / 2 + .5);
    }
    x.restore();
  }
  function map(F, N, u, f) {
    const [x, w, h] = fit(mp), [L, W] = D.size, k = Math.min((w - 6) / L, (h - 6) / W), X = a => w / 2 + a * k, Y = b => h / 2 + b * k, box = (a, b, c, d) => x.strokeRect(X(a), Y(b), (c - a) * k, (d - b) * k);
    x.strokeStyle = "#ffffff38"; x.lineWidth = 1.2; box(-L / 2, -W / 2, L / 2, W / 2); x.beginPath(); x.moveTo(X(0), Y(-W / 2)); x.lineTo(X(0), Y(W / 2)); x.stroke(); x.beginPath(); x.arc(X(0), Y(0), 9.15 * k, 0, 7); x.stroke();
    for (const s of [-1, 1]) for (const [d, e] of [[16.5, 20.16], [5.5, 9.16]]) { const a = s * L / 2; box(Math.min(a, a - s * d), -e, Math.max(a, a - s * d), e); }
    x.lineCap = "round"; const past = D.passes.filter(p => p.s <= f);
    past.forEach((p, i) => { const g = Math.min(1, (f - p.s) / Math.max(1, p.f - p.s)), last = i === past.length - 1; x.strokeStyle = last ? "#fff" : "#ffffff70"; x.lineWidth = last ? 3 : 2; x.beginPath(); x.moveTo(X(p.a[0]), Y(p.a[1])); x.lineTo(X(p.a[0] + (p.b[0] - p.a[0]) * g), Y(p.a[1] + (p.b[1] - p.a[1]) * g)); x.stroke(); });
    const nx = Object.fromEntries((N || F).p.map(p => [p[0], p])), R = w < 420 ? 3.6 : 5.5;
    for (const p of F.p) { const q = nx[p[0]] || p; x.fillStyle = team(p[0]); x.beginPath(); x.arc(X(p[1] + (q[1] - p[1]) * u), Y(p[2] + (q[2] - p[2]) * u), R, 0, 7); x.fill(); }
    if (F.ball) { const q = N && N.ball || F.ball; x.fillStyle = "#ffd23f"; x.beginPath(); x.arc(X(F.ball[0] + (q[0] - F.ball[0]) * u), Y(F.ball[1] + (q[1] - F.ball[1]) * u), R * .72, 0, 7); x.fill(); }
  }
  function paint() {
    const f = v.currentTime * D.fps, g = Math.max(0, (f - D.first) / D.step), i = Math.min(D.frames.length - 1, Math.floor(g)), F = D.frames[i], N = D.frames[i + 1];
    marks(F, N, g - i, f); map(F, N, g - i, f);
    set("pa", F.a + "%"); set("pb", 100 - F.a + "%"); $("pbar").style.width = F.a + "%"; set("np", D.passes.filter(p => p.f <= f).length); set("ni", D.cuts.filter(c => c <= f).length); set("nd", F.d.toLocaleString("en-GB")); set("nt", F.t.toFixed(1));
  }
  function loop(now) {
    if (!shown) return;
    if (!touched) { seen = seen || now; const u = clamp((now - seen - 700) / 1900); wipe.value = still ? 25 : 100 - 78 * (u * u * (3 - 2 * u)); }
    paint(); requestAnimationFrame(loop);
  }
  wipe.step = "any"; if (still) { v.autoplay = false; v.pause(); }
  new IntersectionObserver(e => { const on = e[0].isIntersecting; if (on && !shown) { shown = true; if (!still) v.play().catch(() => {}); requestAnimationFrame(loop); } else if (!on) { shown = false; v.pause(); } }, { threshold: .15 }).observe($("analysis"));
  paint();
})();
