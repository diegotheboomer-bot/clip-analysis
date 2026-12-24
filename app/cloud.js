// The real matches a camera has sent to the club's own storage (pitchcam/cloud). Nothing here is demo data.
// The website link ("https://address/#club code") stays in this browser. Follow cam only: the camera never sends a wide view.
const CLOUD = "hauk.cloud.v1";
const cloudLink = () => { try { return JSON.parse(localStorage.getItem(CLOUD)); } catch { return null; } };
const cloudAsk = (c, path, method = "GET") => fetch(c.at + path, { method, headers:{ Authorization:"Bearer " + c.code } });
const cloudBox = () => `<section class="cloud" id="cloud" aria-label="Matches from your camera"></section>`;
const cloudWhen = n => { const [d, t] = n.split("_"), at = new Date(`${d}T${t.replaceAll("-", ":")}`); return `${at.toLocaleDateString("en-GB", { weekday:"long", day:"numeric", month:"long" })}, ${t.slice(0, 5).replace("-", ":")}`; };
const cloudLong = s => s < 60 ? `${s} seconds` : `${Math.round(s / 60)} minutes`;

function cloudForm(note) {
  $("cloud").innerHTML = `<div class="box"><h2>Matches from your camera</h2><p>${note || "Once your camera is connected, every finished match shows up here by itself."}</p>
    <form class="ytRow"><input id="cloudIn" type="password" autocomplete="off" placeholder="Website link" aria-label="Website link"><button class="btn">Connect</button></form></div>`;
  $("cloud").querySelector("form").onsubmit = e => { e.preventDefault();
    const [at, code] = $("cloudIn").value.trim().split("#"), ok = /^https:\/\/[\w.-]+\/?$/.test(at) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/?$/.test(at);
    if (!ok || !/^[\w-]{20,}$/.test(code || "")) return toast("That is not a website link. Copy the whole line.");
    try { localStorage.setItem(CLOUD, JSON.stringify({ at:at.replace(/\/$/, ""), code })); } catch { return toast("This browser does not allow saving"); }
    drawCloud(); };
}
async function drawCloud() {
  if (!$("cloud")) return;
  const c = cloudLink(); if (!c) return cloudForm();
  const box = $("cloud"); box.innerHTML = `<div class="box"><h2>Matches from your camera</h2><p>Loading</p></div>`;
  let list;
  try { const r = await cloudAsk(c, "/matches"); if (r.status === 401) { localStorage.removeItem(CLOUD); return box.isConnected && cloudForm("That code is not right. Paste the website link again."); } if (!r.ok) throw 0; list = await r.json(); }
  catch { if (!box.isConnected) return; box.innerHTML = `<div class="box"><h2>Matches from your camera</h2><p>No connection to your matches right now. They are safe.</p><div class="rowBtns"><button class="btn" id="cloudTry">Try again</button></div></div>`; $("cloudTry").onclick = drawCloud; return; }
  if (!box.isConnected) return;
  list = list.filter(m => /^[0-9a-f]{32}$/.test(m.id) && /^20\d\d-\d\d-\d\d_\d\d-\d\d-\d\d$/.test(m.name));
  let on = list[0];
  const draw = play => {
    box.innerHTML = `<div class="box"><div class="hd2"><h2>Matches from your camera</h2><button class="textBtn" id="cloudOff">Disconnect</button></div>
      ${on ? `<div class="cloudIn"><video controls playsinline preload="metadata" src="${E(c.at)}/v/${on.id}.mp4"></video>
        <div class="cloudList">${list.map(m => `<button data-id="${m.id}" aria-pressed="${m === on}"><b>${cloudWhen(m.name)}</b><small>${cloudLong(+m.seconds || 0)}</small></button>`).join("")}</div></div>
        <div class="rowBtns"><a class="btn" href="${E(c.at)}/v/${on.id}.mp4?save">Download</a><button class="btn" id="cloudDel">Delete</button></div>` : "<p>Connected. The first match shows up here after it is played.</p>"}</div>`;
    if (play) box.querySelector("video").play().catch(() => {});
    $("cloudOff").onclick = () => { localStorage.removeItem(CLOUD); cloudForm(); };
    box.querySelectorAll("[data-id]").forEach(b => b.onclick = () => { on = list.find(m => m.id === b.dataset.id); draw(true); });
    if (on) $("cloudDel").onclick = async () => { if (!confirm(`Delete the match of ${cloudWhen(on.name)} from the website for everyone?`)) return;
      const r = await cloudAsk(c, "/matches/" + on.id, "DELETE").catch(() => null); if (!r || !r.ok) return toast("Could not delete it. Try again.");
      list = list.filter(m => m !== on); on = list[0]; draw(); toast("Match deleted"); };
  };
  draw();
}
