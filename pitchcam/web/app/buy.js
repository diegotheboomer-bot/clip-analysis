// Shop preview. All prices are here, in euros. Nothing is ordered, stored or sent.
const PRICE = { cam:999, once:750, match:20, case:80, tripod:300 };
const $ = id => document.getElementById(id), eur = n => "€" + n.toLocaleString("en-GB");
document.querySelectorAll("[data-price]").forEach(e => e.textContent = eur(PRICE[e.dataset.price]));
$("hint").textContent = `One payment is cheaper from ${Math.floor(PRICE.once / PRICE.match) + 1} matches.`;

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
