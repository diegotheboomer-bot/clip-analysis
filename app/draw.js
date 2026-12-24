// Drawing on a paused moment: arrow, circle or free line, then send it as a picture. On the video it is drawn on the picture; in 3D it lies on the pitch
// and stays there when the camera moves. Everything is wiped when the match plays on.
// Pen(pic, o): pic is the picture's box. o: { v: the video, canvases() -> what to put in the picture, engine() -> the 3D view or null, label: small text in the sent picture, name: file name }
// A phone opens its share menu, a computer saves the file
async function sendPicture(c, name) {
  const blob = await new Promise(r => c.toBlob(r, "image/jpeg", .92)); if (!blob) return toast("The picture could not be made"); const f = new File([blob], name + ".jpg", { type:"image/jpeg" });
  if (navigator.canShare?.({ files:[f] }) && matchMedia("(pointer:coarse)").matches) { try { await navigator.share({ files:[f] }); } catch {} return; }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); toast("Picture saved");
}
const Pen = (() => {
  const INK = "#e25a1f", SHAPES = [["arrow", "Arrow"], ["ring", "Circle"], ["free", "Line"]];
  // one drawing on a flat canvas, w is the thickness
  function flat(x, m, W, H, w) {
    const p = m.p.map(q => [q[0] * W, q[1] * H]), [a, b] = [p[0], p[p.length - 1]]; x.save(); x.strokeStyle = x.fillStyle = INK; x.lineWidth = w; x.lineCap = x.lineJoin = "round"; x.shadowColor = "rgba(0,0,0,.45)"; x.shadowBlur = w * 1.4; x.beginPath();
    if (m.k === "ring") { const r = Math.max(w * 2, Math.hypot(b[0] - a[0], (b[1] - a[1]) / .42)); x.ellipse(a[0], a[1], r, r * .42, 0, 0, 7); x.stroke(); }
    else if (m.k === "arrow") { const d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = [(b[0] - a[0]) / d, (b[1] - a[1]) / d], h = Math.min(w * 4.2, d * .6), c = [b[0] - u[0] * h, b[1] - u[1] * h]; x.moveTo(...a); x.lineTo(...c); x.stroke(); x.beginPath(); x.moveTo(...b); x.lineTo(c[0] - u[1] * h * .55, c[1] + u[0] * h * .55); x.lineTo(c[0] + u[1] * h * .55, c[1] - u[0] * h * .55); x.closePath(); x.fill(); }
    else { x.moveTo(...a); for (let i = 1; i < p.length - 1; i++) x.quadraticCurveTo(...p[i], (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2); x.lineTo(...b); x.stroke(); }
    x.restore();
  }
  return (pic, o) => {
    const cv = document.createElement("canvas"), bar = document.createElement("div"), btn = document.createElement("button"); cv.className = "pen"; bar.className = "cams pens"; btn.className = "penB"; btn.textContent = "Draw"; btn.setAttribute("aria-pressed", "false"); bar.hidden = true;
    bar.innerHTML = SHAPES.map(([k, n], i) => `<button data-k="${k}" aria-pressed="${!i}">${n}</button>`).join("") + '<button data-do="undo">Undo</button><button data-do="send" class="send" aria-label="Send this picture">Send</button>'; pic.append(cv, bar, btn);
    let on = false, kind = "arrow", marks = [], now = null;
    function paint() {
      const E = o.engine(), l = now ? [...marks, now] : marks; E?.marks(l.filter(m => m.g)); const r = Math.min(2, devicePixelRatio || 1), W = pic.clientWidth, H = pic.clientHeight; if (cv.width !== W * r || cv.height !== H * r) { cv.width = W * r; cv.height = H * r; } const x = cv.getContext("2d"); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, W, H); for (const m of l) if (!m.g) flat(x, m, W, H, Math.max(3.5, W / 210));
      bar.querySelector('[data-do="undo"]').disabled = !marks.length;
    }
    function set(v) { on = v; if (on) o.v.pause(); pic.classList.toggle("penning", on); bar.hidden = !on; btn.textContent = on ? "Done" : "Draw"; btn.setAttribute("aria-pressed", on); paint(); }
    function wipe() { marks = []; now = null; if (on) set(false); else paint(); }
    const spot = e => { const E = o.engine(); if (E) return E.spotAt(e.clientX, e.clientY); const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
    cv.onpointerdown = e => { const p = spot(e); if (!p) return; cv.setPointerCapture(e.pointerId); now = { k:kind, g:!!o.engine(), p:[p, p], at:[e.clientX, e.clientY] }; };
    cv.onpointermove = e => { if (!now) return; const p = spot(e); if (!p) return; if (now.k === "free") { if (Math.hypot(e.clientX - now.at[0], e.clientY - now.at[1]) > 5) { now.p.push(p); now.at = [e.clientX, e.clientY]; } } else now.p[1] = p; paint(); };
    cv.onpointerup = cv.onpointercancel = e => { if (!now) return; const q = now, a = q.p[0], b = q.p[q.p.length - 1], d = Math.hypot(a[0] - b[0], a[1] - b[1]); now = null; if (e.type === "pointerup" && (q.k === "free" ? q.p.length > 3 : d > (q.g ? .8 : .012))) marks.push(q); paint(); };
    btn.onclick = () => set(!on); bar.onclick = e => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.k) { kind = b.dataset.k; for (const q of bar.querySelectorAll("[data-k]")) q.setAttribute("aria-pressed", q === b); } else if (b.dataset.do === "undo") { marks.pop(); paint(); } else send(); };
    async function send() {
      const W = 1920, H = Math.round(W * pic.clientHeight / pic.clientWidth), c = document.createElement("canvas"); c.width = W; c.height = H; const x = c.getContext("2d"); x.fillStyle = "#000"; x.fillRect(0, 0, W, H); paint();
      for (const [q, w, h] of o.canvases()) { const s = Math.max(W / w, H / h); x.drawImage(q, (W - w * s) / 2, (H - h * s) / 2, w * s, h * s); } for (const m of marks) if (!m.g) flat(x, m, W, H, W / 210);
      const L = new Image(); L.src = "hauk-wordmark.svg"; await L.decode().catch(() => {}); const big = H > W ? 1.5 : 1, h = 34 * big, w = L.naturalWidth ? h * L.naturalWidth / L.naturalHeight : 0; x.shadowColor = "rgba(0,0,0,.6)"; x.shadowBlur = 14; if (w) x.drawImage(L, W - w - 40, H - h - 36, w, h); x.fillStyle = "#fff"; x.font = `600 ${30 * big}px Archivo, sans-serif`; x.textBaseline = "bottom"; x.fillText(o.label(), 40, H - 34);
      await sendPicture(c, o.name);
    }
    paint(); return { wipe, paint, get on() { return on; } };
  };
})();
