// The phone app: matches, one match with our own player, team, camera and going live. The video is the real match of 11 December.
(async () => {
  const $ = id => document.getElementById(id), E = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, u) => a + (b - a) * u;
  const mm = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`, ic = (d, s = 24) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`, solid = (d, s = 24) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">${d}</svg>`;
  const I = { back:ic('<path d="M15 5l-7 7 7 7"/>'), x:ic('<path d="M6 6l12 12M18 6L6 18"/>', 20), share:ic('<path d="M12 15V4M8 7.5L12 3.5l4 4M6 11.5v7.5h12v-7.5"/>', 22), play:solid('<path d="M8 5.2v13.6a1 1 0 0 0 1.5.9l11-6.8a1 1 0 0 0 0-1.800l-11-6.800A1 1 0 0 0 8 5.200z"/>'), pause:solid('<rect x="6" y="5" width="4.400" height="14" rx="1.400"/><rect x="13.600" y="5" width="4.400" height="14" rx="1.400"/>'), end:solid('<rect x="6" y="6" width="12" height="12" rx="3"/>', 22),
    match:ic('<rect x="3" y="5.500" width="18" height="13" rx="3.200"/><path d="M10.200 9.400v5.200l4.400-2.600z" fill="currentColor"/>'), team:ic('<circle cx="9" cy="8.500" r="3.200"/><path d="M3.200 19c.4-3.400 2.700-5.200 5.800-5.200s5.400 1.800 5.800 5.200M15.600 5.700a3 3 0 0 1 0 5.600M17.400 14.300c2 .7 3.200 2.300 3.500 4.700"/>'), cam:ic('<rect x="3.500" y="7" width="17" height="10.500" rx="3.400"/><circle cx="8.600" cy="12.300" r="1.900"/><circle cx="15.400" cy="12.300" r="1.900"/>'), live:ic('<circle cx="12" cy="12" r="3" fill="currentColor"/><path d="M7.200 7.200a6.800 6.800 0 0 0 0 9.600M16.800 7.200a6.800 6.800 0 0 1 0 9.600"/>', 28),
    full:ic('<path d="M4 9V6a2 2 0 0 1 2-2h3M15 4h3a2 2 0 0 1 2 2v3M20 15v3a2 2 0 0 1-2 2h-3M9 20H6a2 2 0 0 1-2-2v-3"/>', 22), small:ic('<path d="M9 4v3a2 2 0 0 1-2 2H4M15 4v3a2 2 0 0 0 2 2h3M20 15h-3a2 2 0 0 0-2 2v3M4 15h3a2 2 0 0 1 2 2v3"/>', 22), close:ic('<circle cx="10.500" cy="10.500" r="6.500"/><path d="M15.300 15.300L20 20M10.500 8v5M8 10.500h5"/>', 22), pen:ic('<path d="M5 19l1-4L16.500 4.500l3 3L9 18z"/>', 18),
    bk:`<svg width="38" height="38" viewBox="0 0 38 38" fill="none" stroke="currentColor" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9.500A13 13 0 1 1 6 20M12.500 4.500L11.500 10l5.500 1"/><text x="19" y="24" text-anchor="middle" font-size="11.500" font-weight="700" fill="currentColor" stroke="none">10</text></svg>`, mic:ic('<rect x="9" y="3.500" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v2.500"/>'), mute:ic('<path d="M9 9V6.500a3 3 0 0 1 6 0V11M15 14a3 3 0 0 1-6-1.500M5.500 11.500a6.500 6.500 0 0 0 10.500 5M12 18v2.500M4 4l16 16"/>') };
  I.fw = `<span style="transform:scaleX(-1)">${I.bk.replace('<text x="19"', '<text transform="scale(-1 1)" x="-19"')}</span>`;

  // ---- what the app remembers on this phone
  const KEY = "hauk.phone.1", save = () => { try { localStorage.setItem(KEY, JSON.stringify(M)); } catch {} };
  const M = { names:{ GK:"Theo Brandt", 12:"Adam Kerr", 20:"Kai Jensen", 28:"Luis Ramos", 35:"Rohan Nair", 36:"Finn Becker", 37:"Ben Clarke", 40:"Daniel Osei", 43:"Mateo Cruz", 65:"Eli Novak", 82:"Nils Lindqvist", 84:"Jonas Weber" }, seg:[], at:0, ask:true, near:true };
  try { Object.assign(M, JSON.parse(localStorage.getItem(KEY)) || {}); } catch {}
  let tt; const toast = s => { $("toast").textContent = s; $("toast").hidden = false; clearTimeout(tt); tt = setTimeout(() => $("toast").hidden = true, 2000); };
  const share = async (title, url) => { try { if (navigator.share) return await navigator.share({ title, url }); await navigator.clipboard.writeText(url); toast("Link copied"); } catch (e) { if (e?.name !== "AbortError") toast("Could not share"); } };

  const NEXT = { day:"31", mon:"Dec", opp:"Westgate Colts", when:"Thursday, 11:00" }, HERE = { opp:"Riverside Rovers", score:"1–1", when:"Thursday 17 December" }, OLD = [["Brookfield", "2–1", "10 Dec", "g2"], ["St. Aldric", "3–0", "3 Dec", "g4"], ["Harbour Town", "0–2", "26 Nov", "g6"], ["Elm Park", "4–2", "19 Nov", "g5"]];
  let up = "On the club page", off = false;

  // ---- pages without data first, so the app is there at once
  const thumb = n => `thumbs/${n}.jpg`;
  $("matches").innerHTML = `<div class="head"><h1>Matches</h1><span class="s">U13 Boys</span></div>
    <button class="hero" id="hero"><img src="shop/last2.webp" alt=""><span class="g"><span class="grow"><b>${HERE.opp}</b><small>${HERE.when}</small></span><span class="score">${HERE.score}</span><span class="round">${I.play}</span></span></button>
    <h2>Next</h2><div class="card next"><span class="day"><b>${NEXT.day}</b><small>${NEXT.mon}</small></span><span class="grow"><b>${NEXT.opp}</b><small>${NEXT.when}</small></span><button class="pill" id="setUp">Set up</button></div>
    <h2>Earlier</h2><div class="old">${OLD.map(m => `<button><img src="${thumb(m[3])}" alt="" loading="lazy"><span>${m[0]}<i style="font-style:normal">${m[1]}</i></span><small>${m[2]}</small></button>`).join("")}</div>
    <p class="foot">Demo. The match on top is real, filmed on 11 December with our first camera. Names, dates and scores are samples.</p>`;
  $("matches").querySelector(".old").onclick = e => e.target.closest("button") && toast("Sample, only the top match has video");
  const team = () => { $("team").innerHTML = `<div class="head"><h1>Team</h1><button class="g pill" id="inv">Invite</button></div>${M.ask ? `<div class="card ask"><b>Maya Lindqvist wants to join</b><small>Parent of number 82</small><div class="duo"><button class="btn" id="no">Not now</button><button class="btn w" id="yes">Let in</button></div></div>` : ""}<h2>Squad</h2><div style="margin-top:6px">${Object.keys(M.names).sort((a, b) => (b === "GK") - (a === "GK") || a - b).map(n => `<label class="sq"><span>${n}</span><input data-n="${n}" value="${E(M.names[n])}" placeholder="Add a name" aria-label="Name of ${n === "GK" ? "the goalkeeper" : "number " + n}" enterkeyhint="done" autocomplete="off" maxlength="40">${I.pen}</label>`).join("")}</div>`;
    $("inv").onclick = () => share("Join U13 Boys", new URL("join.html", location.href).href); if (M.ask) { $("yes").onclick = () => { M.ask = false; save(); team(); toast("Maya can watch now"); }; $("no").onclick = () => { M.ask = false; save(); team(); }; } };
  $("team").addEventListener("change", e => { if (e.target.dataset.n) { M.names[e.target.dataset.n] = e.target.value.trim(); save(); toast("Saved"); } }); $("app").addEventListener("keydown", e => { if (e.key === "Enter" && e.target.tagName === "INPUT") e.target.blur(); });
  let peek = false; const LIVE = "../watch/v2/follow_003.mp4";
  const camera = () => { $("camera").innerHTML = `<div class="head"><h1>Camera</h1><b><i class="dot" style="background:${off ? "#7d828b" : "#62c98a"}"></i>${off ? "Off" : "Ready"}</b></div><div class="cam">${peek ? `<video src="${LIVE}" muted playsinline autoplay loop aria-label="What the camera sees"></video>` : `<img src="phone/cam.webp" alt="The Hauk camera">`}<button class="g pill" id="pk" ${off ? "hidden" : ""}>${peek ? "Show camera" : "Check picture"}</button></div>
    <div class="pair"><div class="card"><small>Battery</small><b>82%</b><i style="--p:82%"></i></div><div class="card"><small>Room to record</small><b>2 h 40</b><i style="--p:88%"></i></div></div><div class="card rows"><p><span>Internet</span><span>Phone hotspot</span></p><p><span>Heat</span><span>Normal</span></p><p><span>Last match</span><span>${up}</span></p></div><button class="btn" id="pw" style="margin-top:12px">${off ? "Switch on again" : "Save and switch off"}</button><p class="foot">Demo. No camera is connected yet, so these numbers are samples.</p>`;
    $("pk").onclick = () => { peek = !peek; camera(); }; $("pw").onclick = () => { off = !off; peek = false; camera(); toast(off ? "Now press the button out" : "Camera is ready"); }; };

  // ---- getting around: the address holds the place, so the back swipe of the phone works
  let S = null; const go = h => { location.hash = h; }, NAV = ["matches", "team", "camera"];
  $("main").querySelectorAll("button").forEach((b, i) => { b.innerHTML = [I.match, I.team, I.cam][i] + ["Matches", "Team", "Camera"][i]; b.onclick = () => go(NAV[i]); });
  function route() {
    const [v, at] = location.hash.slice(1).split("/"), view = [...NAV, "match", "live"].includes(v) ? v : "matches", was = $("app").dataset.view;
    if (view === "live" && !liveAt) return location.replace("#matches"); if (view !== "live" && liveAt) stopLive(); if (view !== "camera" && peek) peek = false; if (view === "team") team(); if (view === "camera") camera(); sheet(false);
    $("app").dataset.view = view; if (NAV.includes(view)) $("main").style.setProperty("--at", NAV.indexOf(view)); if (view === "match") S?.enter(at && was !== "match" ? +at : null); else S?.leave();
  }
  $("hero").onclick = () => go("match"); addEventListener("hashchange", route);

  // ---- going live (pretend: the real one runs through the club server, see cloud/golive.js)
  let pub = true, mic = true, liveAt = 0, liveT;
  function sheet(on) { $("veil").hidden = $("sheet").hidden = !on; if (!on) return;
    $("sheet").innerHTML = `<div class="h"><h2>Go live</h2><button class="rnd" id="sx" aria-label="Close">${I.x}</button></div><div class="rows"><p><span>Match</span><span>${NEXT.opp}</span></p><p><span>Camera</span><span>${off ? "Off" : "Ready, 82%"}</span></p></div><p>Who can watch</p><div class="seg two" style="--at:${pub ? 0 : 1}"><i></i><button aria-pressed="${pub}">Everyone</button><button aria-pressed="${!pub}">With the link</button></div><small id="wt"></small><button class="btn o" id="st">Go live</button>`;
    const say = () => { $("wt").textContent = pub ? "Shows on your YouTube channel and club page." : "Only people you send the link to can watch."; }, seg = $("sheet").querySelector(".seg"); say();
    seg.querySelectorAll("button").forEach((b, i) => b.onclick = () => { pub = !i; seg.style.setProperty("--at", i); seg.querySelectorAll("button").forEach((q, j) => q.setAttribute("aria-pressed", i === j)); say(); }); $("sx").onclick = () => sheet(false); $("st").onclick = () => { if (off) return toast("Switch the camera on first"); startLive(); }; }
  $("veil").onclick = () => sheet(false); $("goLive").innerHTML = I.live; $("goLive").onclick = $("setUp").onclick = () => sheet(true);
  function startLive() {
    liveAt = Date.now(); const btns = end => { $("lb").innerHTML = end ? '<button class="btn g" id="k">Keep going</button><button class="btn w" id="y">Yes, end it</button>' : `<button class="btn g" id="mc">${mic ? I.mic + "Sound on" : I.mute + "Sound off"}</button><button class="btn w" id="en">${I.end}End match</button>`; if (end) { $("k").onclick = () => btns(false); $("y").onclick = () => { up = "Uploading, 4%"; go("matches"); toast("Saved. Uploading now"); }; } else { $("mc").onclick = () => { mic = !mic; btns(false); }; $("en").onclick = () => btns(true); } };
    $("live").innerHTML = `<canvas class="bg" width="32" height="18" aria-hidden="true"></canvas><div class="top"><span class="g pill"><i class="dot"></i><span id="lt">Live 0:00</span></span><button class="g rnd" id="ls" aria-label="Share the live link">${I.share}</button></div><div class="c"><h1>Northvale<br>${NEXT.opp}</h1><video src="${LIVE}" muted playsinline autoplay loop></video><p>The camera follows the game by itself.<br>You can put your phone away.</p><p class="s" style="margin-top:8px">Demo, nothing is really sent.</p></div><div class="b"><div class="g st"><span><b>82%</b><small>Battery</small></span><span><b>Good</b><small>Internet</small></span><span><b>Normal</b><small>Heat</small></span></div><div class="duo" id="lb"></div></div>`;
    const v = $("live").querySelector("video"), x = $("live").querySelector("canvas").getContext("2d"); v.play().catch(() => {}); btns(false); $("ls").onclick = () => share("Northvale live", new URL("dashboard.html#club/u13", location.href).href);
    liveT = setInterval(() => { $("lt").textContent = "Live " + mm((Date.now() - liveAt) / 1000); if (v.readyState > 1) x.drawImage(v, 0, 0, 32, 18); }, 500); go("live");
  }
  function stopLive() { clearInterval(liveT); liveAt = 0; $("live").querySelector("video")?.pause(); $("live").innerHTML = ""; }

  route();

  // ---- the match
  let D, P; try { [D, P] = await Promise.all(["shop/match11.json", "phone/phone.json"].map(u => fetch(u).then(r => { if (!r.ok) throw 0; return r.json(); }))); } catch { $("body").innerHTML = "<p>This match could not be loaded. Check the internet and open the app again.</p>"; return; }
  const F = film(D, [$("va"), $("vb")]), OPP = Rings.ink(D.kit.B); document.documentElement.style.setProperty("--them", `rgb(${OPP})`);
  S = player();

  // The match is stored in two-minute files. Two video elements take turns: the next piece loads behind the picture and is only shown once it is ready, so there is no black in between.
  function film(D, els) {
    const pad = k => String(k).padStart(3, "0"), parts = D.halves.flatMap(([a, b], h) => D.starts["h" + (h + 1)].map((s, k, l) => ({ h, a:(a + s) / D.fps, b:(k + 1 < l.length ? a + l[k + 1] : b) / D.fps, src:`../watch/v${h + 1}/follow_${pad(k)}.mp4`, data:`../watch/c/h${h + 1}_${pad(k)}.json` })));
    const len = parts.at(-1).b, find = t => Math.max(0, parts.findLastIndex(p => t >= p.a)), has = [-1, -1], got = new Map(); let cur = 0, tok = 0, aim = null, on = false, rate = 1, tried = 0, next = 0; const api = { len, parts, find, onstate() {} };
    const give = (k, n) => { if (has[k] === n) return; has[k] = n; els[k].src = parts[n].src; els[k].load(); };
    const start = v => { v.playbackRate = rate; v.play().catch(e => { if (e?.name === "NotAllowedError" && v === els[cur]) { on = false; api.onstate(); } }); };
    function go(t) {
      t = clamp(t, 0, len - .3); const n = find(t), o = t - parts[n].a, my = ++tok; data(n);
      if (has[cur] === n && els[cur].readyState) { aim = t; const v = els[cur], done = () => { if (tok === my) { aim = null; api.onstate(); } }; v.addEventListener("seeked", done, { once:true }); v.currentTime = o; if (on) start(v); return api.onstate(); }
      const k = has[cur] === n || has[cur] < 0 ? cur : 1 - cur, v = els[k]; aim = t; next = k; give(k, n); if (on && k !== cur) v.play().catch(() => {}); api.onstate();
      const set = () => { if (tok !== my) return; if (Math.abs(v.currentTime - o) > .04) { v.addEventListener("seeked", ready, { once:true }); v.currentTime = o; } else v.readyState > 1 ? ready() : v.addEventListener("loadeddata", ready, { once:true }); };
      const ready = () => { if (tok !== my) return; if (k !== cur) { els[cur].pause(); els[cur].classList.remove("on"); cur = k; } v.classList.add("on"); aim = null; tried = 0; if (on) start(v); api.onstate(); };
      v.readyState ? set() : v.addEventListener("loadedmetadata", set, { once:true });
    }
    els.forEach((v, k) => { v.muted = true; v.onended = () => { if (k !== cur || aim != null) return; const n = has[k]; if (n + 1 < parts.length) go(parts[n + 1].a); else { on = false; api.onstate(); } }; v.onplaying = v.onwaiting = () => k === cur && api.onstate(); v.onpause = () => { if (k === cur && on && aim == null && !v.ended && document.hidden) { on = false; api.onstate(); } };
      v.onerror = () => { if (has[k] < 0) return; const n = has[k]; has[k] = -1; if (k === cur || aim != null) { if (++tried < 4) setTimeout(() => { if (has[k] < 0 && (aim != null || k === cur)) go(aim ?? parts[n].a); }, 1200 * tried); else { on = false; api.onstate(); toast("The video did not load. Check the internet"); tried = 0; } } }; });
    const now = () => aim ?? (has[cur] < 0 ? 0 : parts[has[cur]].a + els[cur].currentTime);
    function data(n) {      // where everybody is in the picture, in the same two-minute pieces
      if (!parts[n]) return Promise.resolve(null); if (got.has(n)) return got.get(n); if (got.size > 5) got.delete(got.keys().next().value);
      const p = fetch(parts[n].data).then(r => r.json()).then(c => { c.T = new Map(); c.bf.forEach((f, q) => { const a = c.b[q]; for (let j = 0; j < a.length; j += 6) { let t = c.T.get(a[j]); if (!t) c.T.set(a[j], t = { f:[], v:[] }); if (t.f.at(-1) !== f) { t.f.push(f); t.v.push(a.slice(j + 1, j + 6)); } } }); c.P = new Map(); c.pf.forEach((f, q) => { const a = c.p[q]; for (let j = 0; j < a.length; j += 4) { let t = c.P.get(a[j]); if (!t) c.P.set(a[j], t = { f:[], v:[] }); t.f.push(f); t.v.push([a[j + 1] / 10, a[j + 2] / 10, a[j + 3]]); } }); p.c = c; return c; }).catch(() => { got.delete(n); return null; });
      got.set(n, p); return p;
    }
    const at = (t, f, gap) => { let lo = 0, hi = t.f.length; while (lo < hi) { const m = (lo + hi) >> 1; t.f[m] <= f ? lo = m + 1 : hi = m; } const a = lo - 1, b = lo; if (a < 0 || f - t.f[a] > gap) return null; if (b >= t.f.length || t.f[b] - t.f[a] > gap) return t.v[a]; const u = (f - t.f[a]) / (t.f[b] - t.f[a]); return t.v[a].map((q, k) => mix(q, t.v[b][k], u)); };
    const who = (s, f) => { const w = D.who[s] || [], id = D.slots[s]; if (id.startsWith("GK")) return id; for (let j = 0; j < w.length; j += 3) if (w[j] <= f && f <= w[j + 1]) return w[j + 2]; return M.seg.find(q => q[0] === s && q[1] <= f && f <= q[2])?.[3] || id[0] + "?" + id.slice(1); };
    const view = (c, f) => { const [x0, y0, w] = c.path.slice(f * 3, f * 3 + 3); return q => [(q[0] - x0) / w, (q[1] - y0) / (w * 9 / 16), (q[2] - x0) / w, (q[3] - y0) / (w * 9 / 16)]; };
    function snap(t) {      // boxes 0..1 in the picture at time t
      const n = find(t), c = data(n).c || got.get(n)?.c; if (!c) return null; const f = clamp((t - parts[n].a) * D.fps, 0, c.n - 1), g = Math.round(t * D.fps), to = view(c, Math.round(f)), box = [];
      for (const [s, l] of c.T) { if (!D.slots[s] || D.slots[s] === "REF") continue; const q = at(l, f, 6); if (q && q[4] < .5) box.push([who(s, g), ...to(q), s]); }
      return { box, speed(s) { const l = c.P.get(s), a = l && at(l, Math.max(0, f - 15), 6), b = l && at(l, Math.min(c.n - 1, f + 15), 6), k = a && b && !a[2] && !b[2] ? Math.hypot(a[0] - b[0], a[1] - b[1]) * 3.6 : null; return k != null && k < 32 ? k : null; } };
    }
    els.forEach((v, k) => Rings.follow(v, t => { if (k === cur && has[k] >= 0 && aim == null) api.onframe?.(parts[has[k]].a + t); }));
    setInterval(() => { const n = has[cur]; if (!on || n < 0 || aim != null) return; if (parts[n].b - now() < 25 && n + 1 < parts.length) { give(1 - cur, n + 1); data(n + 1); } }, 1000);
    Object.defineProperties(api, { el:{ get:() => els[cur] }, playing:{ get:() => on }, busy:{ get:() => aim != null || (on && els[cur].readyState < 3) } });
    return Object.assign(api, { go, now, data, snap, view, who, at, play(y) { on = y; if (y) { els.forEach((v, k) => { if (k !== cur && has[k] >= 0 && v.paused) v.play().then(() => { if (k !== cur) v.pause(); }).catch(() => {}); }); if (now() > len - 1) go(0); else if (aim == null) start(els[cur]); else els[next].play().catch(() => {}); /* an iPhone may load nothing before this tap */ } else els.forEach(v => v.pause()); api.onstate(); }, speed(r) { rate = r; els[cur].playbackRate = r; } });
  }

  function player() {
    const stage = $("stage"), pic = $("pic"), lay = $("lay"), cv = $("ring"), moments = P.moments, frames = P.step, label = m => m.k === "shot" ? "Shot" : "Fast run", sub = m => m.k === "shot" ? (m.us ? "Ours" : HERE.opp) : `${M.names[m.p.slice(1)] || "Number " + m.p.slice(1)}, ${m.v} km/h`;
    let tab = 0, pick = null, near = M.near, zoom = near ? 1.6 : 1,  z = zoom, fx = .5, fy = .46, hand = null, W = 0, H = 0, bw = 0, bh = 0, big = false, turned = false, hideT, started = false, sel = "20", quiz = null, views = {}, lastS = 0;
    $("back").innerHTML = I.back; $("shareM").innerHTML = I.share; $("bk").innerHTML = I.bk; $("fw").innerHTML = I.fw; $("close").innerHTML = I.close; $("uiT").textContent = `${HERE.opp}  ${HERE.score}`; $("ticks").innerHTML = moments.map(m => `<s style="left:${m.t / F.len * 100}%"></s>`).join("");
    const tile = (el, t, w) => { const k = Math.round(clamp(t, 0, F.len) / frames), h = w * 9 / 16; el.style.backgroundImage = "url(phone/strip.webp)"; el.style.backgroundSize = `${w * P.cols}px ${h * P.rows}px`; el.style.backgroundPosition = `${-(k % P.cols) * w}px ${-Math.floor(k / P.cols) * h}px`; };

    // ---- size, turning and zoom
    function size() {
      const side = big && innerWidth < innerHeight; turned = side; if (big) { const w = side ? innerHeight : innerWidth, h = side ? innerWidth : innerHeight; stage.style.cssText = `width:${w}px;height:${h}px;transform:${side ? `translateX(${innerWidth}px) rotate(90deg)` : "none"}`; } else stage.style.cssText = "";
      W = pic.clientWidth; H = pic.clientHeight; if (!W) return; bw = Math.min(W, H * 16 / 9); bh = bw * 9 / 16; lay.style.width = bw + "px"; lay.style.height = bh + "px"; const d = Math.min(3, devicePixelRatio || 1); cv.width = W * d; cv.height = H * d; tile($("ph"), F.now(), bw); place(); draw();
    }
    const spot = () => { const w = bw * z, h = bh * z; return [w > W ? clamp(W / 2 - fx * w, W - w, 0) : (W - w) / 2, h > H ? clamp(H / 2 - fy * h, H - h, 0) : (H - h) / 2, w, h]; };
    const place = () => { const [x, y] = spot(); lay.style.transform = `translate(${x}px,${y}px) scale(${z})`; };
    function draw(s = F.snap(F.now())) {
      const x = cv.getContext("2d"), d = cv.width / (W || 1); x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, W, H); if (!s || !pick) return; const [X, Y, w, h] = spot();
      const all = s.box.map(([id, a, t, c, b, slot]) => ({ id, slot, x:X + (a + c) / 2 * w, y:Y + b * h, top:Y + t * h, half:(c - a) / 2 * w, r:Math.max(6, (b - t) * h * .36) })), q = all.find(q => q.id === pick); if (!q || q.x < -20 || q.x > W + 20) return; const known = !pick.includes("?");
      Rings.draw(x, q, { me:true, no:known ? pick.replace(/^GK./, "GK").replace(/^A/, "") : "?", known, speed:s.speed(q.slot), still:!F.playing, id:q.id, S:big ? .95 : .72, font:"Archivo, sans-serif", all, box:[0, W, H] });
    }
    const aimAt = () => { if (!hand) F.onframe(F.now()); };
    F.onframe = t => { const s = F.snap(t); if (!hand && s?.box.length > 3) { const c = s.box.filter(b => b[1] > .12 && b[3] < .88).map(b => (b[2] + b[4]) / 2); if (c.length > 2) fy += (clamp(c.reduce((a, b) => a + b, 0) / c.length + .04, .42, .68) - fy) * (F.playing ? .03 : 1); } place(); draw(s); };

    // ---- the picture of the controls
    const show = (y, ms = 2600) => { clearTimeout(hideT); stage.classList.toggle("show", y); if (y && F.playing) hideT = setTimeout(() => stage.classList.remove("show"), ms); };
    let waitT; F.onstate = () => { $("pp").innerHTML = F.playing ? I.pause : I.play; $("pp").setAttribute("aria-label", F.playing ? "Pause" : "Play"); clearTimeout(waitT); if (F.busy) waitT = setTimeout(() => { stage.classList.toggle("wait", F.busy); if (F.busy) stage.classList.add("show"); }, 350); else { stage.classList.remove("wait"); if (F.playing && stage.classList.contains("show")) show(true, 1800); else if (!F.playing) show(true); } };
    const bar = (t, big) => { const u = t / F.len * 100 + "%"; $("fill").style.width = $("knob").style.left = u; $("clk").innerHTML = `${mm(t)} <span>/ ${mm(F.len)}</span>`; const c = $("body").querySelector(".wave"); if (c) { c.querySelector(".lit").style.clipPath = `inset(-4px ${100 - t / F.len * 100}% -4px -4px)`; c.querySelector("u").style.left = u; } };
    let lit = -1, glowT = 0; const near2 = t => moments.findLastIndex(m => t >= m.t - 5 && t < m.t + 9);
    function tick(now) {
      if (!open) return; requestAnimationFrame(tick); if (!drag) bar(F.now()); if (Math.abs(z - zoom) > .002) { z += (zoom - z) * .16; place(); if (!F.playing) draw(); }
      const n = near2(F.now()); if (n !== lit) { lit = n; $("body").querySelectorAll(".mom button").forEach((b, i) => b.classList.toggle("on", i === n)); }
      if (now - glowT > 400) { glowT = now; const v = F.el; if (!big && v.readyState > 1) try { $("glow").getContext("2d").drawImage(v, 0, 0, 32, 18); } catch {} if (F.playing && now - lastS > 5000) { lastS = now; M.at = F.now(); save(); } }
    }
    const closer = () => big ? 1.35 : 1.6; let open = false; const jump = (t, play) => { tile($("ph"), t, bw); F.go(t); if (play && !F.playing) F.play(true); F.data(F.find(t)).then(() => { if (!F.playing) aimAt(); }); };

    // ---- scrubbing, from the line, the wave or the picture itself
    let drag = null, noteT; const note = (s, ms) => { $("note").textContent = s; $("note").classList.add("on"); clearTimeout(noteT); if (ms) noteT = setTimeout(() => $("note").classList.remove("on"), ms); }, quiet = () => $("note").classList.remove("on");
    const scrub = t => { t = clamp(t, 0, F.len - .5); if (!drag) stage.classList.add("drag"); drag = { t }; bar(t); const m = moments.find(m => Math.abs(m.t - t) < 9); tile($("peek").firstChild, t, 176); $("peek").lastChild.textContent = mm(t) + (m ? "  " + label(m) : ""); $("peek").style.left = clamp(t / F.len * W - 88, 10, W - 186) + "px"; };
    const drop = () => { if (!drag) return; const t = drag.t; drag = null; stage.classList.remove("drag"); jump(t); show(true); };
    $("bar").max = F.len; $("bar").oninput = e => { clearTimeout(hideT); scrub(+e.target.value); }; $("bar").onchange = drop; $("bar").onpointerup = $("bar").ontouchend = () => setTimeout(drop);

    // ---- fingers on the picture: tap, double tap, hold, slide, pinch
    const pts = new Map(), loc = e => { const r = pic.getBoundingClientRect(); return turned ? [e.clientY - r.top, r.right - e.clientX] : [e.clientX - r.left, e.clientY - r.top]; }; let g = null, last = { t:0 }, hold, hops = 0, hopT;
    const hop = (dir, el) => { clearTimeout(hopT); hops += 10; hopT = setTimeout(() => hops = 0, 700); el.textContent = `${hops} s`; el.classList.remove("on"); void el.offsetWidth; el.classList.add("on"); jump(F.now() + dir * 10); };
    const reach = () => { const [x, y, w, h] = spot(); fx = clamp((W / 2 - x) / w, 0, 1); fy = clamp((H / 2 - y) / h, 0, 1); };
    pic.addEventListener("pointerdown", e => { if (e.target.closest("button, input")) return; pic.setPointerCapture?.(e.pointerId); const p = loc(e); pts.set(e.pointerId, p); clearTimeout(hold);
      if (pts.size === 2) { const [a, b] = [...pts.values()]; const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], [X, Y, w, h] = spot(); g = { pinch:Math.hypot(a[0] - b[0], a[1] - b[1]), z0:z, u:(m[0] - X) / w, v:(m[1] - Y) / h }; hand = true; return; } if (pts.size > 2) return; g = { p, t0:F.now(), fx, fy }; hold = setTimeout(() => { if (g && !g.moved && F.playing) { g.fast = true; F.speed(2); note("2× speed"); stage.classList.remove("show"); } }, 420); });
    pic.addEventListener("pointermove", e => { if (!pts.has(e.pointerId) || !g) return; const p = loc(e); pts.set(e.pointerId, p);
      if (g.pinch) { if (pts.size < 2) return; const [a, b] = [...pts.values()]; z = zoom = clamp(g.z0 * Math.hypot(a[0] - b[0], a[1] - b[1]) / g.pinch, 1, 4); fx = g.u + (W / 2 - (a[0] + b[0]) / 2) / (bw * z); fy = g.v + (H / 2 - (a[1] + b[1]) / 2) / (bh * z); place(); draw(); return; }
      if (!g.p || g.fast) return; const dx = p[0] - g.p[0], dy = p[1] - g.p[1]; if (!g.moved && Math.hypot(dx, dy) > 9) { clearTimeout(hold); g.moved = hand && z > 1.05 ? "pan" : Math.abs(dx) > Math.abs(dy) * 1.3 ? "scrub" : "no"; g.p = p; if (g.moved === "pan") { reach(); g.fx = fx; g.fy = fy; } return; }
      if (g.moved === "scrub") scrub(g.t0 + (p[0] - g.p[0]) / W * 180); else if (g.moved === "pan") { fx = g.fx - (p[0] - g.p[0]) / (bw * z); fy = g.fy - (p[1] - g.p[1]) / (bh * z); reach(); place(); draw(); } });
    const lift = e => { if (!pts.delete(e.pointerId) || !g) return; clearTimeout(hold);
      if (g.pinch) { if (!pts.size) { g = null; reach(); if (zoom < 1.08) { zoom = 1; hand = null; fx = .5; near = false; aimAt(); } $("close").setAttribute("aria-pressed", zoom > 1.05); } return; }
      const k = g; g = null; if (k.fast) { F.speed(RATES[ri]); return quiet(); } if (k.moved) { if (k.moved === "scrub") drop(); return; } if (e.type === "pointercancel") return;
      const n = performance.now(), side = k.p[0] < W * .36 ? -1 : k.p[0] > W * .64 ? 1 : 0; if (side && n - last.t < 320 && last.side === side) { last = { t:n, side }; stage.classList.remove("show"); return hop(side, side < 0 ? $("hopL") : $("hopR")); } last = { t:n, side }; show(!stage.classList.contains("show")); };
    pic.addEventListener("pointerup", lift); pic.addEventListener("pointercancel", e => { if (drag) { drag = null; stage.classList.remove("drag"); } lift(e); });

    // ---- buttons
    const RATES = [1, 1.5, 2, .5]; let ri = 0; $("pp").onclick = () => { F.play(!F.playing); show(true, 900); }; $("bk").onclick = () => { jump(F.now() - 10); show(true); }; $("fw").onclick = () => { jump(F.now() + 10); show(true); };
    $("rate").onclick = () => { ri = (ri + 1) % 4; F.speed(RATES[ri]); $("rate").textContent = RATES[ri] === .5 ? "½×" : RATES[ri] + "×"; show(true); };
    $("close").setAttribute("aria-pressed", near); $("close").onclick = () => { const on = zoom <= 1.05; near = M.near = on; save(); hand = null; fx = .5; zoom = on ? closer() : 1; $("close").setAttribute("aria-pressed", on); aimAt(); note(on ? "Closer" : "Full picture", 900); show(true); };
    const setBig = y => { big = y; stage.classList.toggle("big", y); $("full").innerHTML = y ? I.small : I.full; $("full").setAttribute("aria-label", y ? "Leave full screen" : "Full screen"); $("back").setAttribute("aria-label", y ? "Leave full screen" : "Back to matches"); $("app").style.maxWidth = y ? "none" : ""; if (!hand && near) z = zoom = closer(); size(); aimAt(); show(true); };
    $("full").onclick = () => { setBig(!big); const el = document.documentElement; if (matchMedia("(min-width:700px) and (pointer:fine)").matches) big ? el.requestFullscreen?.().catch(() => {}) : document.fullscreenElement && document.exitFullscreen(); }; document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && big) setBig(false); });
    $("back").onclick = () => big ? $("full").click() : go("matches"); $("shareM").onclick = () => share(`${HERE.opp} ${mm(F.now())}`, `${location.href.split("#")[0]}#match/${Math.floor(F.now())}`);
    let was = innerWidth > innerHeight; addEventListener("resize", () => { const w = innerWidth > innerHeight; if (w !== was && innerHeight < 500 !== was && matchMedia("(pointer:coarse)").matches && open && !(document.activeElement?.tagName === "INPUT")) { if (w !== big || !w) { was = w; return setBig(w); } } was = w; size(); });
    addEventListener("keydown", e => { if (!open || /INPUT/.test(e.target.tagName) && e.target.type !== "range") return; if (e.key === " ") { e.preventDefault(); $("pp").click(); } else if (e.key === "ArrowLeft") jump(F.now() - 10); else if (e.key === "ArrowRight") jump(F.now() + 10); else if (e.key === "f") $("full").click(); else if (e.key === "Escape" && big) $("full").click(); });
    document.addEventListener("visibilitychange", () => { if (document.hidden && F.playing) F.play(false); });
    const setPick = p => { pick = p; $("unpick").hidden = !p; if (p) $("unpick").innerHTML = `${p.includes("?") ? "?" : E(p.replace(/^A/, ""))} ${I.x.replace(/"20"/g, '"14"')}`; $("unpick").setAttribute("aria-label", "Take the ring off"); draw(); }; $("unpick").onclick = () => { setPick(null); show(true); };

    // ---- under the video
    const N = 60, L = F.len * D.fps / N, share2 = Array.from({ length:N }, () => [0, 0]); for (let i = 0; i < D.spells.length; i += 3) { const [a, b, t] = D.spells.slice(i, i + 3); for (let k = Math.floor(a / L); k <= Math.min(N - 1, Math.floor(b / L)); k++) share2[k][t === "A" ? 0 : 1] += Math.max(0, Math.min(b, (k + 1) * L) - Math.max(a, k * L)); }
    const waves = j => share2.map((x, k) => `M${(k * 5.96 + 3.2).toFixed(1)} 42v${((j ? 1 : -1) * (3 + Math.min(1, x[j] / L) * 34)).toFixed(1)}`).join(""), both = c => `<svg class="${c}" viewBox="0 0 358 84" preserveAspectRatio="none" aria-hidden="true"><path class="a" d="${waves(0)}"/><path class="b" d="${waves(1)}"/></svg>`;
    const PITCH = '<g><rect x=".5" y=".5" width="106" height="71" rx="1.200"/><path d="M53.500 .5V71.500M.5 16H17V56H.5M106.500 16H90V56H106.500M.5 27H6V45H.5M106.500 27H101V45H106.500"/><circle cx="53.500" cy="36" r="9.100"/></g>', circle = (x, y, r) => `M${(x - r).toFixed(1)} ${y.toFixed(1)}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
    const heat = p => { const s = D.heat[p] || "", v = Array.from({ length:864 }, (_, i) => parseInt(s.substr(i * 2, 2), 36) || 0), m = [...v].sort((a, b) => b - a)[11] || 1; let o = ""; for (let y = 0; y < 24; y += 2) for (let x = 0; x < 36; x += 2) { const r = Math.min(1, (v[y * 36 + x] + v[y * 36 + x + 1] + v[y * 36 + 36 + x] + v[y * 36 + 37 + x]) / (m * 3.2)) ** .8 * 2.5; if (r > .3) o += circle(x * 3 + 3, y * 3 + 3, +r.toFixed(1)); } return o; };
    const count = (k, t) => D.events.filter(e => e[1] === k && e[2][0] === t).length, pos = D.share.A / (D.share.A + D.share.B), ids = Object.keys(D.players).filter(p => /^A\d/.test(p)).map(p => p.slice(1)).sort((a, b) => a - b);
    const HEAD = `<div class="ttl"><span>${HERE.opp}</span><span>${HERE.score}</span></div><small>${HERE.when}</small>`;
    function page(anim) {
      const b = $("body"), row = (n, k) => `<div class="r"><span>${count(k, "A")}</span><span>${n}</span><span class="t">${count(k, "B")}</span></div>`; let h = "";
      if (tab === 0) h = `<div class="h" style="margin-top:22px"><h2 style="margin:0">Who had the ball</h2><span class="s key"><span><i style="--c:var(--ink)"></i>Us</span><span><i style="--c:var(--them)"></i>Them</span></span></div><div class="wave" role="img" aria-label="Our spells on the ball point up, theirs point down">${both("dim")}${both("lit")}<u></u></div><h2>Moments</h2><div class="mom">${moments.map(m => `<button><img src="phone/${m.img}" alt=""><span class="grow"><b>${label(m)}</b><small>${E(sub(m))}</small></span><b>${mm(m.t)}</b></button>`).join("")}</div>`;
      if (tab === 1) h = `<div class="card vs"><div class="big2"><b>${Math.round(pos * 100)}%</b>Ball<b class="t">${100 - Math.round(pos * 100)}%</b></div><div class="two2"><i style="width:${pos * 100}%"></i><i></i></div>${row("Passes found", "pass")}${row("Balls won", "won")}${row("Shots found", "shot")}</div><h2>How we stood</h2><svg class="pitch" viewBox="0 0 107 72" role="img" aria-label="Average places of our outfield players in the first half, we attack to the right">${PITCH}<path d="${D.shape.A1.pos.map(([x, y]) => circle(53.5 + x, 36 + y, 1.9)).join("")}" fill="#f4f5f7"/></svg><p class="s" style="margin-top:10px">First half, average places. We attack to the right.</p>`;
      if (tab === 2) { h = `<div class="nums">${["?", ...ids].map(n => `<button data-n="${n}" aria-pressed="${n === sel}" aria-label="${n === "?" ? "Number not read" : "Number " + n}">${n}</button>`).join("")}</div>`;
        if (sel === "?") h += `<h2 style="margin-top:20px">Who has the ring?</h2><p class="s" style="margin-top:4px" id="qz">${quiz === 0 ? "Everybody has a number now." : "Finding a player without a number."}</p><div class="pickn">${ids.map(n => `<button data-a="${n}" aria-label="Number ${n}">${n}</button>`).join("")}</div><button class="btn" id="sk">Skip this one</button>`;
        else { const p = D.players["A" + sel], top = Math.max(0, ...p.runs.map(r => r[5])); h += `<div class="who"><input id="nm" value="${E(M.names[sel] || "")}" placeholder="Add a name" aria-label="Player name" enterkeyhint="done" autocomplete="off" maxlength="40"><span class="s">Number ${sel}</span></div><button class="btn w" id="see">${I.play}See in the video</button><svg class="pitch" style="margin-top:8px" viewBox="0 0 107 72" role="img" aria-label="Where this player was, bigger dots mean more time">${PITCH}<path d="${heat("A" + sel)}" fill="#f4f5f7"/></svg><div class="trio"><div class="card"><b>${(p.m / 1000).toFixed(1)}</b><small>km covered</small></div><div class="card"><b>${top ? Math.round(top) : "–"}</b><small>km/h top</small></div><div class="card"><b>${Math.round(p.sec / 60)}</b><small>min tracked</small></div></div>`; } }
      b.innerHTML = HEAD + `<div class="${anim ? "in" : ""}">${h}</div>`; lit = -1; bar(F.now()); $("tabs").style.setProperty("--at", tab); $("tabs").querySelectorAll("button").forEach((q, i) => q.setAttribute("aria-pressed", i === tab)); b.querySelector(".nums [aria-pressed=true]")?.scrollIntoView({ inline:"center", block:"nearest" });
      const wv = b.querySelector(".wave"); if (wv) { let on = null; const t = e => { const r = wv.getBoundingClientRect(); return (e.clientX - r.left) / r.width * F.len; }; wv.onpointerdown = e => { on = [e.clientX, e.clientY]; }; wv.onpointermove = e => { if (!on) return; if (!drag && Math.abs(e.clientX - on[0]) < 6) return; if (!drag) wv.setPointerCapture(e.pointerId); scrub(t(e)); }; wv.onpointerup = e => { if (!on) return; on = null; if (!drag) scrub(t(e)); drop(); }; wv.onpointercancel = () => { on = null; if (drag) { drag = null; stage.classList.remove("drag"); } }; }
    }
    $("tabs").onclick = e => { const k = e.target.dataset.t; if (k == null) return; tab = +k; if (pick?.includes("?") && tab !== 2) { setPick(null); sel = "20"; } page(true); $("body").scrollTop = 0; };
    $("body").addEventListener("change", e => { if (e.target.id === "nm") { M.names[sel] = e.target.value.trim(); save(); toast("Saved"); } });
    $("body").addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
      if (b.parentNode.classList.contains("mom")) { const m = moments[[...b.parentNode.children].indexOf(b)]; setPick(m.p || null); jump(m.t - (m.k === "shot" ? 5 : 2), true); show(false); }
      else if (b.dataset.n) { sel = b.dataset.n; const x = b.parentNode.scrollLeft; if (sel === "?") { quiz = null; page(); next(); } else { setPick("A" + sel); page(); } $("body").querySelector(".nums").scrollLeft = x; }
      else if (b.id === "see") { const l = D.views["A" + sel] || [], k = views[sel] = ((views[sel] ?? -1) + 1) % l.length; setPick("A" + sel); jump(l[k] / D.fps - 1, true); show(false); }
      else if (b.dataset.a && quiz) { M.seg.push([quiz.s, quiz.a, quiz.b, "A" + b.dataset.a]); save(); toast("Saved as number " + b.dataset.a); next(); } else if (b.id === "sk") next(); });

    // stretches where the shirt could not be read: the app looks for one where the player is well in the picture and shows it
    let left = null, asked = 0; async function next() {
      const my = ++asked; quiz = null; setPick(null); left ??= D.slots.flatMap((id, s) => { if (!/^A\d/.test(id)) return []; const w = D.who[s], o = []; let e = 0; for (let i = 0; i < w.length; i += 3) { if (w[i] - e > 240) o.push([s, e + 1, w[i] - 1]); e = w[i + 1]; } return o; }).filter(([s, a]) => F.who(s, a).includes("?"));
      const t0 = F.now() * D.fps; left.sort((a, b) => Math.abs(a[1] - t0) - Math.abs(b[1] - t0));
      while (left.length) { const [s, a, b] = left.shift(), n = F.find(a / D.fps + .1), q = F.parts[n], c = await F.data(n); if (my !== asked || sel !== "?") return; if (!c) { left = null; $("qz").textContent = "Could not load this. Check the internet."; return; } const l = c.T.get(s); if (!l) continue; let run = 0, best = null; for (let f = Math.max(0, a - q.a * D.fps); f < Math.min(c.n - 1, b - q.a * D.fps); f += 15) { const x = F.at(l, f, 6), r = x && x[4] < .5 && F.view(c, Math.round(f))(x); if (r && r[0] > .24 && r[2] < .76 && r[3] - r[1] > .07) { if (++run >= 6) { best = f - 75; break; } } else run = 0; }
        if (best == null) continue; quiz = { s, a, b }; setPick("A?" + D.slots[s].slice(1)); jump(q.a + best / D.fps, true); show(false); const e = $("qz"); if (e) e.textContent = "We could not read this shirt. Look at the ring and tap the number."; return; }
      quiz = 0; page();
    }

    $("full").innerHTML = I.full; page(); F.onstate();
    const api = { enter(at) { if (!open) { open = true; requestAnimationFrame(tick); } size(); if (!started || at != null) { started = true; jump(at ?? (M.at > F.len - 20 ? 0 : M.at)); } show(true); }, leave() { if (!open) return; open = false; if (F.playing) F.play(false); M.at = F.now(); save(); if (big) setBig(false); } };
    if ($("app").dataset.view === "match") { const at = location.hash.split("/")[1]; setTimeout(() => api.enter(at ? +at : null)); } return api;
  }
})();
