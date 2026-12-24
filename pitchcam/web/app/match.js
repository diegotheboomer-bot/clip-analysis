// The match page. Top: follow cam with player rings, the number bar, the pitch from above and the moments.
// Below: the full analysis of one team, everything visible at once, and one player at a time when a number is chosen.
// Data: shop/match11.json (whole match, made by ../match/build_app_match.py) plus the two-minute video and position files in ../watch.
// The coach's team is always white here and attacks to the right in the analysis; the other team has its own shirt colour.
// Orange is ours (buttons, the chosen thing): never a team, never something that went wrong.
const Match = (() => {
  let OPP = "#98989d", OPPc = [152, 152, 157];
  const INK = "#f2f2f2", WATCH = "../watch/", mix = (a, b, u) => a + (b - a) * u, team = p => p.startsWith("GK") ? p[2] : p[0], mine = p => team(p) === "A";
  let D = null, X = null, turns = 0;
  const load = () => D ? Promise.resolve(D) : fetch("shop/match11.json?v=102").then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => D = j);
  const CARDS = [["heat", "Heat map"], ["pass", "Passes"], ["with", "Shape with the ball"], ["without", "Shape without the ball"], ["won", "Balls won"], ["lost", "Balls lost"]];
  // Sample numbers, as a coach would have typed them. Everyone else is still a question mark.
  const SAMPLE = { A1:"3", A2:"5", A3:"7", A5:"10", A6:"4", A7:"2", A8:"8", A10:"9", B1:"4", B3:"10", B6:"9", B9:"7" };

  function page(T, m) {
    const [L, Q] = teams(m, T), [a, b] = scoreLR(m), side = (t, c) => `<div class="${c}">${HK.crest(t.n, t.k, 44)}<b>${E(t.n)}</b></div>`;
    const duo = `<button data-v="A" aria-pressed="true">${E(club().name)}</button><button class="b" data-v="B" aria-pressed="false">${E(m.opp)}</button>`;
    return `<header class="mTop"><a class="txt" href="${R.fan ? "#club/" + T.id : `#t/${T.id}/matches`}">${R.fan ? "Club page" : "All matches"}</a>
        <div class="mScore">${side(L, "l")}<button id="mEdit" aria-label="Edit score"><strong>${a}</strong><i></i><strong>${b}</strong></button>${side(Q, "r")}</div>
        <p>${[HK.fmtDate(m.at), m.comp].filter(Boolean).map(E).join(", ")}</p><div class="act"><button class="btn" id="mShare">Share</button><a class="btn" id="mDown" download>Download</a></div></header>
      <section class="watchRow"><div class="stage" id="stage"><div class="pic"><video id="gv" playsinline preload="auto"></video><canvas id="gm" aria-label="Players. Click one to see only that player."></canvas><button id="reel" hidden></button><div class="v3" id="mode3"><button aria-pressed="true">Video</button><button aria-pressed="false">3D</button></div>
            <div class="cams" id="cams" hidden>${[["tv", "Sideline"], ["above", "Above"], ["goal", "Goal"], ["eyes", "Player's view"]].map(([k, n]) => `<button data-c="${k}" aria-pressed="${k === "tv"}">${n}</button>`).join("")}<button id="shapeB" aria-pressed="false">Team shape</button></div><p class="wait3" id="wait3" hidden>Loading 3D</p></div>
          <div class="mBar"><button class="pp" id="pp" aria-label="Play"></button><span id="tm">0:00</span><div class="line" id="trk"><canvas id="band"></canvas><i id="fill"></i><div id="mks"></div></div>
            <button class="tool" id="slow" aria-label="Playback speed">1×</button><button class="tool" id="ringB" aria-pressed="true">Rings</button><button class="tool" id="full" aria-label="Full screen"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg></button></div>
          <div class="both" id="nums"></div></div>
        <aside class="side"><canvas id="lp" aria-label="The pitch from above, at this moment"></canvas><div class="in"><div id="side" aria-live="polite"></div></div></aside></section>
      <section class="ana"><div class="anaBar"><div class="duo" id="mSide">${duo}</div><div id="nums2"></div></div>
        <div id="tiles"></div>
        <figure class="flow"><header><h3>Who had the ball</h3><p>Tap a bar to watch that part</p></header><canvas id="fl"></canvas></figure>
        <div class="cards">${CARDS.map(([k, n]) => `<figure><header><h3>${n}</h3><p id="p_${k}"></p></header><canvas id="c_${k}"></canvas><div class="facts" id="f_${k}"></div></figure>`).join("")}</div></section>
      <section class="squadT"><div class="hd3"><h2>Players</h2><select id="statS" aria-label="Show"></select><div class="picks" id="stats"></div></div><div id="tab"></div></section>
      <footer>Demo. The video is a real match we filmed on 11 December with our first prototype. The numbers come from its automatic tracking, a test version: it misses many passes and can mix up players who cross. In 3D the places and speeds are measured; how arms and legs move and how high the ball is are drawn, not measured. Score, team names, player names and shirt numbers are samples.</footer>`;
  }

  // The match is stored in two-minute files. This makes them behave like one video, and holds the player positions that belong to each file.
  function film(v, ready) {
    const pad = k => String(k).padStart(3, "0"), parts = D.halves.flatMap(([a, b], h) => D.starts["h" + (h + 1)].map((s, k, l) => ({ h, a:(a + s) / D.fps, b:(k + 1 < l.length ? a + l[k + 1] : b) / D.fps, src:`${WATCH}v${h + 1}/follow_${pad(k)}.mp4`, data:`${WATCH}c/h${h + 1}_${pad(k)}.json` })));
    const len = parts[parts.length - 1].b, find = t => Math.max(0, parts.findLastIndex(p => t >= p.a)), got = new Map(); let i = -1, want = null;
    const part = (n, at, play) => { if (n !== i) { i = n; want = at; v.src = parts[n].src; v.load(); fetchData(n); } else v.currentTime = at; if (play) v.play().catch(() => {}); };
    v.onloadedmetadata = () => { if (want) v.currentTime = want; want = null; };
    v.onended = () => { if (i + 1 < parts.length) part(i + 1, 0, true); };
    function fetchData(n) {
      if (!parts[n] || got.has(n)) return; got.set(n, null); if (got.size > 6) got.delete(got.keys().next().value);
      fetch(parts[n].data).then(r => r.ok ? r.json() : null).then(c => { if (!c) return;
        c.T = new Map(); c.bf.forEach((f, q) => { const a = c.b[q]; for (let j = 0; j < a.length; j += 6) { let t = c.T.get(a[j]); if (!t) c.T.set(a[j], t = { f:[], v:[] }); if (t.f[t.f.length - 1] !== f) { t.f.push(f); t.v.push(a.slice(j + 1, j + 6)); } } });
        c.P = new Map(); c.pf.forEach((f, q) => { const a = c.p[q]; for (let j = 0; j < a.length; j += 4) { let t = c.P.get(a[j]); if (!t) c.P.set(a[j], t = { f:[], v:[] }); t.f.push(f); t.v.push([a[j + 1] / 10, a[j + 2] / 10, a[j + 3]]); } });
        c.B = { f:[], v:[] }; for (let j = 0; j < c.bm.length; j += 4) { c.B.f.push(c.bm[j]); c.B.v.push([c.bm[j + 1] / 10, c.bm[j + 2] / 10]); }
        got.set(n, c); ready(); }).catch(() => got.delete(n));
    }
    // one row at frame f, blended between its own neighbours; nothing across a gap
    const at = (t, f, gap) => { let lo = 0, hi = t.f.length; while (lo < hi) { const m = (lo + hi) >> 1; t.f[m] <= f ? lo = m + 1 : hi = m; } const a = lo - 1, b = lo; if (a < 0 || f - t.f[a] > gap) return null; if (b >= t.f.length || t.f[b] - t.f[a] > gap) return t.v[a]; const u = (f - t.f[a]) / (t.f[b] - t.f[a]); return t.v[a].map((q, k) => mix(q, t.v[b][k], u)); };
    function snap(t) {      // everything about one moment: boxes in the picture (0..1), positions in metres, ball, speeds
      const n = find(t), c = got.get(n); if (!c) { fetchData(n); return null; } const f = Math.max(0, Math.min(c.n - 1, (t - parts[n].a) * D.fps)); if (c.n - f < 900) fetchData(n + 1);
      const [x0, y0, w] = c.path.slice(Math.round(f) * 3, Math.round(f) * 3 + 3), h = w * 9 / 16, box = [], pos = [];
      for (const [s, l] of c.T) { const id = D.slots[s]; if (!id || id === "REF") continue; const q = at(l, f, 6); if (q && q[4] < .5) box.push([id, (q[0] - x0) / w, (q[1] - y0) / h, (q[2] - x0) / w, (q[3] - y0) / h]); }
      for (const [s, l] of c.P) { const id = D.slots[s]; if (!id || id === "REF") continue; const q = at(l, f, 9); if (q) pos.push([id, q[0], q[1]]); }
      const speed = p => { const l = c.P.get(D.slots.indexOf(p)), a = l && at(l, Math.max(0, f - 15), 6), b = l && at(l, Math.min(c.n - 1, f + 15), 6), k = a && b && !a[2] && !b[2] ? Math.hypot(a[0] - b[0], a[1] - b[1]) * 3.6 : null; return k != null && k < 32 ? k : null; };
      return { box, pos, ball:at(c.B, f, 9), speed, turn:D.turn[parts[n].h] };
    }
    // one player at time t, evened out over 0.8 s so the 3D figures run smoothly: position in metres and speed in m/s
    const WIN = [-12, -8, -4, 0, 4, 8, 12].map(d => [d, Math.exp(-d * d / 98)]);
    function where(id, t) {
      const n = find(t), c = got.get(n); if (!c) { fetchData(n); return null; } const l = c.P.get(D.slots.indexOf(id)); if (!l) return null; const f = (t - parts[n].a) * D.fps, q = []; let w = 0, x = 0, y = 0, dm = 0; if (c.n - f < 900) fetchData(n + 1);
      for (const [d, k] of WIN) { const p = at(l, Math.max(0, Math.min(c.n - 1, f + d)), 9); if (p) { q.push([d, k, p]); w += k; x += k * p[0]; y += k * p[1]; dm += k * d; } } if (!w) return null; x /= w; y /= w; dm /= w;
      let vx = 0, vy = 0, z = 0; for (const [d, k, p] of q) { vx += k * (d - dm) * (p[0] - x); vy += k * (d - dm) * (p[1] - y); z += k * (d - dm) ** 2; } if (z) { vx *= D.fps / z; vy *= D.fps / z; } return { x, y, vx, vy };
    }
    function ballAt(t) { const n = find(t), c = got.get(n); if (!c) return null; const f = (t - parts[n].a) * D.fps, q = [-4, 0, 4].map(d => at(c.B, f + d, 9)).filter(Boolean); return q.length ? [q.reduce((s, p) => s + p[0], 0) / q.length, q.reduce((s, p) => s + p[1], 0) / q.length] : null; }
    return { len, parts, snap, where, ballAt, now:() => (parts[i]?.a || 0) + (want ?? v.currentTime), base:() => parts[i]?.a || 0, get file() { return parts[i]?.src; }, go(t, play) { t = Math.max(0, Math.min(len - .2, t)); const n = find(t); part(n, t - parts[n].a, play || !v.paused); } };
  }

  async function open(T, m) {
    close(); const turn = turns; let bad = false; try { await load(); } catch { bad = true; } if (turn !== turns) return;   // the coach may have left while the numbers were loading
    const v = $("gv"), cv = $("gm"), lp = $("lp"); if (!v || !cv) return;
    if (bad) { $("side").innerHTML = '<p class="hint">This match could not be loaded. Check the internet and open the page again.</p>'; return; }
    OPPc = Rings.ink(D.kit?.B); OPP = `rgb(${OPPc})`; $("main").style.setProperty("--opp", OPP);
    const font = getComputedStyle(document.body).fontFamily, [L, W] = D.size, CV = "#c_";
    if (m.fix?.v !== 2) m.fix = { v:2, gone:[], who:{}, names:{}, nos:HK.demo ? { ...SAMPLE } : {} };
    const fix = m.fix, S = X = { v, pick:null, team:"A", sort:"m", kind:"all", rings:true, reel:null, spots:[], open:null, edit:false, naming:false, look:0 };
    const F = S.film = film(v, () => S.f?.paint());
    const known = p => !!fix.nos[p] || p.startsWith("GK"), no = p => fix.nos[p] || (p.startsWith("GK") ? "GK" : "?"), ids = t => Object.keys(D.players).filter(p => team(p) === t).sort((a, b) => b.startsWith("GK") - a.startsWith("GK") || known(b) - known(a) || (parseInt(no(a)) || 0) - (parseInt(no(b)) || 0));
    const nick = p => R.fan ? "" : fix.names[p] || (mine(p) && T.squad?.find(s => String(s.no) === no(p))?.n) || "", name = p => nick(p) || (no(p) === "GK" ? "Goalkeeper" : known(p) ? "Number " + no(p) : "Not named yet"), keep = () => HK.save();
    const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`, chip = p => `<i class="c ${mine(p) ? "" : "b"} ${known(p) ? "" : "q"}">${E(no(p))}</i>`, arrow = `<svg viewBox="0 0 24 24"><path d="${symbols.arrow}"/></svg>`;

    // ---- video controls
    const face = () => { $("pp").innerHTML = v.paused ? '<svg viewBox="0 0 24 24"><path d="M7 4v16l13-8z"/></svg>' : '<svg viewBox="0 0 24 24"><path d="M6 4h4v16H6zM14 4h4v16h-4z"/></svg>'; $("pp").setAttribute("aria-label", v.paused ? "Play" : "Pause"); };
    v.onplay = v.onpause = face; face(); $("pp").onclick = () => v.paused ? v.play().catch(() => {}) : v.pause();
    let rate = 1; $("slow").onclick = () => { rate = { 1:2, 2:.5, .5:1 }[rate]; v.defaultPlaybackRate = v.playbackRate = rate; $("slow").textContent = { 1:"1×", 2:"2×", .5:"½×" }[rate]; };
    $("full").onclick = () => document.fullscreenElement ? document.exitFullscreen() : $("stage").requestFullscreen ? $("stage").requestFullscreen() : v.webkitEnterFullscreen?.();
    $("mEdit").onclick = () => editScore(m.id); $("mShare").onclick = () => share(location.href); $("mDown").onclick = () => { $("mDown").href = F.file; toast("Demo: this saves the two minutes you are watching."); };
    const trk = $("trk"), seek = e => { const r = trk.getBoundingClientRect(); stopReel(); F.go(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * F.len); S.f.paint(); };
    trk.onpointerdown = e => { if (e.target.closest("button")) return; trk.setPointerCapture(e.pointerId); $("fill").style.width = (e.clientX - trk.getBoundingClientRect().left) / trk.clientWidth * 100 + "%"; }; trk.onpointerup = e => { if (!e.target.closest("button")) seek(e); };
    S.keys = e => { if (/INPUT|SELECT|TEXTAREA|BUTTON/.test(e.target.tagName) || document.querySelector(".modal:not([hidden])")) return; if (e.key === " ") { e.preventDefault(); $("pp").click(); } else if (e.key === "ArrowLeft") F.go(F.now() - 5); else if (e.key === "ArrowRight") F.go(F.now() + 5); };
    addEventListener("keydown", S.keys);
    const show = () => { if ($("stage").getBoundingClientRect().top < -60 || innerWidth < 900) $("stage").scrollIntoView({ behavior:"smooth", block:"start" }); };

    // ---- what happened, with the coach's corrections: every number on this page is counted from this list
    const raw = D.events.map(([f, k, p, q, d, x, y, x2, y2], i) => ({ i, k, p, q, d, t:f / D.fps, a:k === "pass" ? [x, y] : null, at:k === "pass" ? [x2, y2] : [x, y], n:{ pass:"Pass", won:"Ball won", shot:"Shot" }[k] }));
    const events = () => raw.filter(e => !fix.gone.includes(e.i)).map(e => fix.who[e.i] ? { ...e, p:fix.who[e.i] } : e);
    const list = (k, t, P) => events().filter(e => k === "lost" ? e.k === "won" && team(e.q) === t && (!P || e.q === P) : e.k === k && team(e.p) === t && (!P || e.p === P || (k === "pass" && e.q === P)));
    const chips = e => e.k === "shot" ? `<span class="hop"><s></s><s></s>${chip(e.p)}</span>` : `<span class="hop">${chip(e.k === "pass" ? e.p : e.q)}${arrow}${chip(e.k === "pass" ? e.q : e.p)}</span>`;   // whoever has the ball afterwards is always in the last column
    function play(l, title) { if (!l.length) return; S.reel = { list:l, title, n:0 }; clip(); show(); }
    function clip() { const r = S.reel, e = r.list[r.n]; F.go(e.t - 3, true); $("reel").hidden = false; $("reel").textContent = `${r.title}, ${r.n + 1} of ${r.list.length}. Stop`; }
    function stopReel() { S.reel = null; $("reel").hidden = true; } $("reel").onclick = () => { stopReel(); v.pause(); };
    const jump = i => { stopReel(); F.go(raw[i].t - 3, true); show(); };

    // ---- the number bar: everybody on the pitch. A question mark is a player whose shirt was not read yet: tap it, see the player, type who it is
    const bar = (el, l) => { el.innerHTML = l.map(t => `<div class="nums">` + ids(t).map(p => `<button data-p="${p}" class="${p === S.pick ? "on" : ""}" aria-pressed="${p === S.pick}" aria-label="${E(known(p) ? name(p) : "Player without a number. Tap to say who it is")}">${chip(p)}</button>`).join("") + "</div>").join(""); };
    const pickOn = e => { const b = e.target.closest("[data-p]"); if (b) choose(b.dataset.p, true); }; $("nums").onclick = $("nums2").onclick = pickOn;
    function see(n) { const l = D.views[S.pick] || []; if (!l.length) return; S.look = (n + l.length) % l.length; stopReel(); v.pause(); F.go(l[S.look] / D.fps); }
    function choose(p, fromBar) { S.pick = S.pick === p ? null : p; S.look = 0; S.naming = !!S.pick && !known(p) && !R.fan; if (S.pick) { S.team = team(p); if (S.naming && fromBar) { see(0); show(); } } all(); }

    // ---- under the small pitch: the moments, or the chosen player
    const KINDS = { all:"All moments", shot:"Shots", won:"Balls won", lost:"Balls lost", pass:"Passes" }, kind = e => e.k === "won" && !mine(e.p) ? "lost" : e.k, what = e => kind(e) === "lost" ? "Ball lost" : e.n;   // seen from the coach's team
    const moment = e => { const o = S.edit && S.open === e.i; return `<div class="mo" data-i="${e.i}"><button class="see" aria-label="${clock(e.t)} ${what(e)}"><time>${clock(e.t)}</time><b>${what(e)}</b>${chips(e)}</button>${o ? `<div class="corr"><select aria-label="Who was it?">${ids(team(e.p)).map((p, i) => `<option value="${p}" ${p === e.p ? "selected" : ""}>${E(known(p) ? name(p) : "Not named, " + (i + 1))}</option>`).join("")}</select><button class="btn" data-del>Did not happen</button></div>` : ""}</div>`; };
    function side() {
      const el = $("side"), P = S.pick; el.className = P ? S.naming ? "one naming" : "one" : S.edit ? "edit" : "";
      if (!P) {
        const l = events().filter(e => S.kind === "all" || kind(e) === S.kind);
        el.innerHTML = `<div class="hd"><select id="kind" aria-label="Which moments">${Object.entries(KINDS).map(([k, n]) => `<option value="${k}" ${k === S.kind ? "selected" : ""}>${n}</option>`).join("")}</select>${R.fan ? "" : `<button class="btn sm" id="editB" aria-pressed="${S.edit}">${S.edit ? "Done" : "Edit"}</button>`}</div><div class="list">${l.map(moment).join("")}</div>`;
        $("kind").onchange = e => { S.kind = e.target.value; side(); }; if ($("editB")) $("editB").onclick = () => { S.edit = !S.edit; S.open = null; side(); }; return;
      }
      const Q = D.players[P], got = events().filter(e => e.k === "pass" && e.q === P), done = events().filter(e => e.k === "pass" && e.p === P), num = (n, t, u = "") => `<div><b>${n}${u && `<small>${u}</small>`}</b><span>${t}</span></div>`, own = events().filter(e => e.p === P || e.q === P);
      el.innerHTML = `<div class="who">${chip(P)}<div><b>${E(S.naming && !known(P) ? "Who is this?" : name(P))}</b><small>${S.naming && !known(P) ? "Shown in the video now" : E(mine(P) ? club().name : m.opp)}</small></div>${R.fan ? "" : `<button class="btn sm" id="nameB">${S.naming ? "Done" : "Edit"}</button>`}<button class="round x" id="px" aria-label="Close player"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
        ${S.naming ? `<div class="rename"><label>Number<input id="pnr" maxlength="2" inputmode="numeric" value="${known(P) && no(P) !== "GK" ? no(P) : ""}" placeholder="?"></label><label>Name<input id="pn" maxlength="24" value="${E(nick(P))}" placeholder="Type a name" list="sq"></label><datalist id="sq">${mine(P) ? (T.squad || []).map(q => `<option value="${E(q.n)}">${q.no}</option>`).join("") : ""}</datalist></div><button class="btn wide" id="view">Show another moment</button>`
        : `<div class="six">${num((Q.m / 1000).toFixed(1), "Distance", "km")}${num(Math.round(Q.ball), "On the ball", "s")}${num(done.length, "Passes")}${num(got.length, "Received")}${num(list("won", team(P), P).length, "Balls won")}${num(list("lost", team(P), P).length, "Balls lost")}</div><div class="duoB">${own.length ? `<button class="btn main wide" id="ownB">Watch all ${own.length} moments</button>` : ""}<button class="btn wide" id="cardB">Share player card</button></div>`}`;
      $("px").onclick = () => choose(P); if ($("nameB")) $("nameB").onclick = () => { S.naming = !S.naming; S.naming ? see(0) : 0; side(); }; if ($("ownB")) $("ownB").onclick = () => play(own, name(P)); if ($("cardB")) $("cardB").onclick = () => card(P, [[(Q.m / 1000).toFixed(1), "km", "Distance"], [Math.round(Q.ball), "s", "On the ball"], [done.length, "", "Passes"], [list("won", team(P), P).length, "", "Balls won"]]); if ($("view")) $("view").onclick = () => see(S.look + 1); if (!S.naming) return;
      $("pn").onkeydown = $("pnr").onkeydown = e => { if (e.key === "Enter") e.target.blur(); };
      $("pn").onchange = e => { const t = e.target.value.trim(), s = mine(P) && T.squad?.find(q => q.n === t); if (t) fix.names[P] = t; else delete fix.names[P]; if (s && !ids("A").some(p => p !== P && no(p) === String(s.no))) fix.nos[P] = String(s.no); keep(); S.naming = !t; all(); toast(t ? "Name saved" : "Name removed"); };
      $("pnr").onchange = e => { const t = e.target.value.replace(/\D/g, "").replace(/^0+/, ""), twin = ids(team(P)).find(p => p !== P && no(p) === t); if (twin) { toast(`Number ${t} is already used in this team`); e.target.value = ""; return; } if (t) fix.nos[P] = t; else delete fix.nos[P]; keep(); all(); toast(t ? "Number saved" : "Number removed"); };
    }
    $("side").onclick = e => { const r = e.target.closest(".mo"); if (!r) return; const i = +r.dataset.i; if (e.target.closest(".see")) { if (S.edit) { S.open = S.open === i ? null : i; const l = $("side").querySelector(".list"), y = l.scrollTop; side(); $("side").querySelector(".list").scrollTop = y; } else jump(i); } else if (e.target.closest("[data-del]")) { fix.gone.push(i); S.open = null; keep(); all(); toast("Removed. All numbers are updated."); } };
    $("side").onchange = e => { const r = e.target.closest(".mo"); if (!r) return; fix.who[+r.dataset.i] = e.target.value; S.open = null; keep(); all(); toast("Corrected. All numbers are updated."); };

    // ---- drawing: one black pitch with rounded corners, used by every picture on this page
    const fit = c => { const r = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r)) c.width = Math.round(w * r); if (c.height !== Math.round(h * r)) c.height = Math.round(h * r); const x = c.getContext("2d"); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, h); return [x, w, h]; };
    function pitch(c, under) {
      c.style.aspectRatio = `${L}/${W}`; const [x, w, h] = fit(c), k = Math.min((w - 1.5) / L, (h - 1.5) / W), A = a => w / 2 + a * k, B = b => h / 2 + b * k, rim = () => { x.beginPath(); x.roundRect(A(-L / 2), B(-W / 2), L * k, W * k, Math.min(18, w * .02 + 4)); };
      c.hits = []; x.save(); rim(); x.fillStyle = "#000"; x.fill(); x.clip(); under?.(x, A, B, k); x.restore(); x.strokeStyle = x.fillStyle = "#ffffff47"; x.lineWidth = 1.3; rim(); x.stroke(); x.beginPath(); x.moveTo(A(0), B(-W / 2)); x.lineTo(A(0), B(W / 2)); x.stroke(); x.beginPath(); x.arc(A(0), B(0), 9.15 * k, 0, 7); x.stroke();
      for (const s of [-1, 1]) { const g = s * L / 2; for (const [d, e] of [[16.5, 20.16], [5.5, 9.16]]) { x.beginPath(); x.moveTo(A(g), B(-e)); x.lineTo(A(g - s * d), B(-e)); x.lineTo(A(g - s * d), B(e)); x.lineTo(A(g), B(e)); x.stroke(); } const q = .926, a = s > 0 ? Math.PI : 0; x.beginPath(); x.arc(A(g - s * 11), B(0), 9.15 * k, a - q, a + q); x.stroke(); }
      x.lineCap = x.lineJoin = "round"; return { x, A, B, k, w };
    }
    const puck = (g, id, a, b, r, act) => { const { x } = g, X = g.A(a), Y = g.B(b), C = mine(id) ? "#fff" : OPP, dim = S.pick && S.pick !== id, on = known(id); if (id === S.pick) r *= 1.3; x.globalAlpha = dim ? .45 : 1; x.beginPath(); x.arc(X, Y, r + 1.5, 0, 7); x.fillStyle = "#000"; x.fill(); x.beginPath(); x.arc(X, Y, r - (on ? 0 : .8), 0, 7); if (on) { x.fillStyle = C; x.fill(); } else { x.strokeStyle = C; x.lineWidth = 1.5; x.stroke(); } x.fillStyle = on ? mine(id) ? "#111" : "#fff" : C; x.font = `700 ${r * 1.02}px ${font}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(no(id), X, Y + .5); x.globalAlpha = 1; };
    function live(s) { if (lp.clientWidth < 40) return; const g = pitch(lp); if (!s) return; const r = Math.max(7.5, Math.min(11, g.w / 42)); for (const p of [...s.pos].sort((a, b) => (a[0] === S.pick) - (b[0] === S.pick))) { puck(g, p[0], p[1], p[2], r); lp.hits.push([g.A(p[1]), g.B(p[2]), r + 6, () => choose(p[0])]); } if (s.ball) { g.x.beginPath(); g.x.arc(g.A(s.ball[0]), g.B(s.ball[1]), r * .5, 0, 7); g.x.fillStyle = "#ffd23f"; g.x.strokeStyle = "#111"; g.x.lineWidth = 1.5; g.x.fill(); g.x.stroke(); } }
    const hit = c => c.onclick = e => { const r = c.getBoundingClientRect(), a = e.clientX - r.left, b = e.clientY - r.top, q = (c.hits || []).map(q => [Math.hypot(q[0] - a, q[1] - b), q]).filter(([d, q]) => d < q[2]).sort((c, d) => c[0] - d[0])[0]; if (q) q[1][3](); };
    hit(lp); for (const [k] of CARDS) hit($("c_" + k));

    // ---- the analysis
    const [GX, GY] = D.grid, cells = p => { const s = D.heat[p], o = new Float32Array(GX * GY); for (let i = 0; i < o.length; i++) o[i] = parseInt(s.substr(i * 2, 2), 36); return o; }, heats = {}, heatOf = l => { const o = new Float32Array(GX * GY); for (const p of l) (heats[p] ||= cells(p)).forEach((n, i) => o[i] += n); return o; };
    const facts = (k, l) => { $("f_" + k).innerHTML = l.map(([n, t]) => `<div><b>${n}</b><span>${t}</span></div>`).join(""); }, pc = (a, b) => b ? Math.round(a / b * 100) + "%" : "0%", ahead = (x, t) => t === "A" ? x : -x;
    function heatOn(canvas, t, o) {
      const top = [...o].sort((a, b) => b - a)[Math.round(o.length * .012)] || 1, C = t === "A" ? [255, 255, 255] : OPPc;
      const c = document.createElement("canvas"); c.width = GX; c.height = GY; const q = c.getContext("2d"), I = q.createImageData(GX, GY); o.forEach((n, i) => { I.data.set([...C, 225 * Math.min(1, n / top) ** 1.15], (t === "A" ? i : o.length - 1 - i) * 4); }); q.putImageData(I, 0, 0);
      return pitch(canvas, (x, A, B, k) => { x.imageSmoothingEnabled = true; x.imageSmoothingQuality = "high"; x.filter = `blur(${k * 1.1}px)`; x.drawImage(c, A(-L / 2), B(-W / 2), L * k, W * k); x.filter = "none"; });
    }
    // the player as a picture for a group chat: 1080 x 1350, everything between the same two edges
    async function card(P, stats) {
      const t = team(P), c = document.createElement("canvas"), x = c.getContext("2d"), a = 72, b = 1008, put = (s, X, Y, f, col, al = "left") => { x.font = f + " Archivo, sans-serif"; x.fillStyle = col; x.textAlign = al; x.fillText(s, X, Y); return x.measureText(s).width; }, small = (s, w, size, f) => { do { x.font = `${f} ${size}px Archivo, sans-serif`; } while (x.measureText(s).width > w && (size -= 2) > 30); return size; };
      c.width = 1080; c.height = 1350; await document.fonts.ready; x.fillStyle = "#0b0b0c"; x.fillRect(0, 0, 1080, 1350); x.textBaseline = "alphabetic";
      const n = no(P), big = small(n, 420, 330, 800), wide = put(n, b + big * .035, 400, `800 ${big}px`, mine(P) ? "#f4f4f4" : OPP, "right"), w = b - a - wide - 40, words = (nick(P) || (mine(P) ? club().name : m.opp)).split(" "), lines = words.length > 1 ? [words[0], words.slice(1).join(" ")] : words, z = Math.min(...lines.map(l => small(l, w, 104, 800)));
      lines.forEach((l, i) => put(l, a - 3, 400 - (lines.length - 1 - i) * z * 1.02, `800 ${z}px`, "#fff"));
      put(`${club().name} v ${m.opp}`, a, 104, "600 32px", "#fff"); put([HK.fmtDate(m.at), m.comp].filter(Boolean).join(", "), a, 146, "500 28px", "#a5a5ab");
      const wide4 = stats.map(([v, u, l]) => { x.font = "500 28px Archivo, sans-serif"; const q = x.measureText(l).width; x.font = "800 64px Archivo, sans-serif"; const r = x.measureText(v).width; x.font = "600 32px Archivo, sans-serif"; return Math.max(q, r + (u ? 7 + x.measureText(u).width : 0)); }), gap = (b - a - wide4.reduce((s, q) => s + q, 0)) / (stats.length - 1);
      stats.forEach(([v, u, l], i) => { const X = a + wide4.slice(0, i).reduce((s, q) => s + q + gap, 0), q = put(String(v), X, 540, "800 64px", "#fff"); if (u) put(u, X + q + 7, 540, "600 32px", "#a5a5ab"); put(l, X, 582, "500 28px", "#a5a5ab"); });
      const h = document.createElement("canvas"); h.style.cssText = `position:fixed;left:-3000px;top:0;width:${b - a}px`; document.body.append(h); heatOn(h, t, heatOf([P])); const H = (b - a) * h.height / h.width; x.drawImage(h, a, 1278 - H, b - a, H); h.remove();
      const L = new Image(); L.src = "hauk-wordmark.svg"; await L.decode().catch(() => {}); if (L.naturalWidth) { const q = 40 * L.naturalWidth / L.naturalHeight; x.drawImage(L, b - q, 80, q, 40); }
      sendPicture(c, "hauk-player-" + (known(P) ? n : "card").toLowerCase());
    }
    function heat(t, P) {
      const o = heatOf(P ? [P] : ids(t).filter(p => !p.startsWith("GK"))); heatOn($("c_heat"), t, o);
      const th = [0, 0, 0]; let s = 0; o.forEach((n, i) => { const a = Math.floor((i % GX) / GX * 3); th[t === "A" ? a : 2 - a] += n; s += n; }); facts("heat", [[pc(th[0], s), "Own third"], [pc(th[1], s), "Middle"], [pc(th[2], s), "Attacking third"]]);
    }
    function passes(t, P) {
      const l = list("pass", t, P), g = pitch($("c_pass")), { x } = g, C = t === "A" ? "#fff" : OPP, s = t === "A" ? 1 : -1;
      for (const e of l) { const a = [g.A(e.a[0] * s), g.B(e.a[1] * s)], b = [g.A(e.at[0] * s), g.B(e.at[1] * s)], n = Math.atan2(b[1] - a[1], b[0] - a[0]), fwd = ahead(e.at[0] - e.a[0], t) > 0; x.globalAlpha = fwd ? .95 : .42; x.strokeStyle = x.fillStyle = C; x.lineWidth = 1.7; x.beginPath(); x.moveTo(...a); x.lineTo(b[0] - Math.cos(n) * 5, b[1] - Math.sin(n) * 5); x.stroke(); x.beginPath(); x.moveTo(...b); x.lineTo(b[0] - Math.cos(n - .42) * 9, b[1] - Math.sin(n - .42) * 9); x.lineTo(b[0] - Math.cos(n + .42) * 9, b[1] - Math.sin(n + .42) * 9); x.fill(); $("c_pass").hits.push([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 14, () => jump(e.i)], [...b, 12, () => jump(e.i)]); }
      x.globalAlpha = 1; facts("pass", [[l.length, "Passes"], [l.length ? Math.round(l.reduce((s, e) => s + e.d, 0) / l.length) + " m" : "0 m", "Average length"], [pc(l.filter(e => ahead(e.at[0] - e.a[0], t) > 0).length, l.length), "Forward"]]);
    }
    function shape(k, t) {
      const q = D.shape[t + (k === "with" ? 1 : 0)], g = pitch($("c_" + k)), { x } = g, C = t === "A" ? "#fff" : OPP, s = t === "A" ? 1 : -1, l = q.pos.map(p => [p[0] * s, p[1] * s]), rows = []; let i = 0; for (const n of q.lines) { rows.push(l.slice(i, i + n).sort((a, b) => a[1] - b[1])); i += n; }
      x.strokeStyle = C; for (const r of rows) { x.lineWidth = 2; x.beginPath(); r.forEach((p, n) => n ? x.lineTo(g.A(p[0]), g.B(p[1])) : x.moveTo(g.A(p[0]), g.B(p[1]))); x.stroke(); } for (const p of l) { const r = Math.max(6, g.w / 62); x.beginPath(); x.arc(g.A(p[0]), g.B(p[1]), r + 3, 0, 7); x.fillStyle = "#000"; x.fill(); x.beginPath(); x.arc(g.A(p[0]), g.B(p[1]), r, 0, 7); x.fillStyle = C; x.fill(); }
      $("p_" + k).textContent = q.lines.join("-"); facts(k, [[q.wid + " m", "Wide"], [q.len + " m", "Long"], [q.back + " m", "Back line to own goal"]]);
    }
    function balls(k, t, P) {
      const l = list(k, t, P), g = pitch($("c_" + k)), { x } = g, C = t === "A" ? "#fff" : OPP, s = t === "A" ? 1 : -1, r = Math.max(5, g.w / 85);
      for (const e of l) { const a = g.A(e.at[0] * s), b = g.B(e.at[1] * s); x.beginPath(); x.arc(a, b, r, 0, 7); x.lineWidth = 2; x.strokeStyle = C; if (k === "won") { x.fillStyle = C; x.fill(); } else { x.fillStyle = "#000"; x.fill(); x.stroke(); } $("c_" + k).hits.push([a, b, r + 9, () => jump(e.i)]); }
      const f = l.map(e => ahead(e.at[0] , t)), own = f.filter(a => a < -L / 6).length, up = f.filter(a => a > L / 6).length; facts(k, [[own, "Own third"], [l.length - own - up, "Middle"], [up, "Attacking third"]]);
    }
    function flow() {
      const c = $("fl"), [x, w, h] = fit(c), N = D.strip.length, per = 30, n = Math.ceil(N / per), HT = D.halves[1][0] / D.halves[1][1] * n, bw = w / n, mid = h / 2; c.hits = [];
      for (let i = 0; i < n; i++) { const s = D.strip.slice(i * per, i * per + per), a = s.split("A").length - 1, b = s.split("B").length - 1, u = a / (a + b || 1), g = Math.min(8, bw * .22); for (const [q, C, up] of [[u, INK, 1], [1 - u, OPP, 0]]) { const y = Math.max(2, q * (mid - 3)); x.fillStyle = C; x.beginPath(); x.roundRect(i * (w + g) / n, up ? mid - 1.5 - y : mid + 1.5, (w + g) / n - g, y, Math.min(5, y / 2)); x.fill(); } }
      c.onclick = e => { stopReel(); F.go(Math.floor((e.clientX - c.getBoundingClientRect().left) / bw) / n * F.len, true); show(); };
      const b = $("band"), [z, bw2, bh] = fit(b); z.save(); z.beginPath(); z.roundRect(0, bh / 2 - 3, bw2, 6, 3); z.clip(); z.fillStyle = "#3a3a3f"; z.fillRect(0, 0, bw2, bh); let last = "-"; for (let i = 0; i < N; i++) { if (D.strip[i] !== "-") last = D.strip[i]; z.fillStyle = last === "A" ? "#d9d9dc" : last === "B" ? OPP : "#3a3a3f"; z.fillRect(i / N * bw2, 0, bw2 / N + .6, bh); } z.restore();
    }
    function tiles() {
      const sh = D.share.A / (D.share.A + D.share.B), km = t => (ids(t).reduce((s, p) => s + D.players[p].m, 0) / 1000).toFixed(0), n = (k, t) => list(k, t).length, th = D.third.map(q => Math.round(q * 100)), sa = n("shot", "A"), sb = n("shot", "B"), few = m.score && (sa < m.score[0] || sb < m.score[1]);   // fewer shots than goals: the tracking missed some, so do not show it
      $("tiles").innerHTML = [["Ball possession", Math.round(sh * 100), Math.round(100 - sh * 100), "%"], ["Passes", n("pass", "A"), n("pass", "B")], ["Balls won", n("won", "A"), n("won", "B")], few ? ["Back line to own goal", D.shape.A1.back, D.shape.B1.back, "m"] : ["Shots", sa, sb], ["Ball in attacking third", th[2], th[0], "%"], ["Distance", km("A"), km("B"), "km"], ["Width with the ball", D.shape.A1.wid, D.shape.B1.wid, "m"], ["Length with the ball", D.shape.A1.len, D.shape.B1.len, "m"]].map(([t, a, b, u = ""]) => { const q = z => `${z}${u && `<small>${u}</small>`}`; return `<div><b>${q(a)}</b><span>${t}</span><b class="b">${q(b)}</b><em><i style="flex:${+a || .01}"></i><i class="b" style="flex:${+b || .01}"></i></em></div>`; }).join("");
    }
    function ana() { if ($("c_heat").clientWidth < 40) return; const t = S.team, P = S.pick, who = P ? (known(P) ? name(P) : "This player") : "Whole team"; heat(t, P); passes(t, P); shape("with", t); shape("without", t); balls("won", t, P); balls("lost", t, P); for (const k of ["heat", "pass", "won", "lost"]) $("p_" + k).textContent = who; }

    // ---- players: one number at a time, best first, as bars
    const COLS = [["m", "Distance", "km"], ["ball", "On the ball", "s"], ["pass", "Passes", ""], ["got", "Received", ""], ["won", "Balls won", ""], ["lost", "Balls lost", ""]];
    function table() {
      const k = S.sort, u = COLS.find(c => c[0] === k)[2], ev = events(), val = p => k === "m" ? D.players[p].m / 1000 : k === "ball" ? Math.round(D.players[p].ball) : k === "got" ? ev.filter(e => e.k === "pass" && e.q === p).length : k === "pass" ? ev.filter(e => e.k === "pass" && e.p === p).length : list(k, S.team, p).length, rows = ids(S.team).map(p => [p, val(p)]).sort((a, b) => b[1] - a[1]), top = Math.max(.001, rows[0][1]);
      $("stats").innerHTML = COLS.map(([q, n]) => `<button data-s="${q}" aria-pressed="${q === k}">${n}</button>`).join(""); $("statS").innerHTML = COLS.map(([q, n]) => `<option value="${q}" ${q === k ? "selected" : ""}>${n}</option>`).join(""); $("tab").className = S.team === "B" ? "b" : "";
      $("tab").innerHTML = rows.map(([p, n]) => `<button data-p="${p}" class="${(S.pick ? p === S.pick : n === top) ? "on" : ""}" style="--h:${n / top}" aria-label="${E(name(p))}, ${n} ${u}"><em><b>${k === "m" ? n.toFixed(1) : n}${u && `<small>${u}</small>`}</b><i></i></em>${chip(p)}<span>${E(known(p) ? name(p) : R.fan ? "Unknown" : "Add name")}</span></button>`).join("");
    }
    $("statS").onchange = e => { S.sort = e.target.value; table(); }; $("stats").onclick = e => { const b = e.target.closest("[data-s]"); if (b) { S.sort = b.dataset.s; table(); $("stats").querySelector("[aria-pressed=true]").focus({ preventScroll:true }); } };
    $("tab").onclick = e => { const p = e.target.closest("[data-p]"); if (p) choose(p.dataset.p, !known(p.dataset.p)); };

    // ---- rings on the video
    function marks(s) {
      if (cv.clientWidth < 40) return; const [x, w, h] = fit(cv), Z = Math.max(.5, Math.min(1.15, w / 1100)); S.spots = !s ? [] : s.box.map(([id, a, t, c, d]) => ({ id, x:(a + c) / 2 * w, y:d * h, top:t * h, half:(c - a) / 2 * w, r:Math.max(5, (d - t) * h * .36) })).filter(q => q.x > -20 && q.x < w + 20 && q.y > 0); if (!S.rings) return;
      for (const q of [...S.spots].sort((a, b) => (a.id === S.pick) - (b.id === S.pick) || a.y - b.y)) Rings.draw(x, q, { me:q.id === S.pick, dim:S.pick && q.id !== S.pick, col:mine(q.id) ? null : OPPc, no:no(q.id), known:known(q.id), speed:q.id === S.pick ? s.speed(q.id) : null, still:v.paused, id:q.id, S:Z, font, all:S.spots, box:[0, w, h] });
    }
    cv.onclick = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = S.spots.filter(s => Math.abs(s.x - x) < Math.max(16, s.r * 1.1) && y > s.top - 10 && y < s.y + 16).sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0]; s ? choose(s.id) : $("pp").click(); };
    $("mSide").onclick = e => { const b = e.target.closest("button"); if (!b || S.team === b.dataset.v) return; S.team = b.dataset.v; if (S.pick && team(S.pick) !== S.team) S.pick = null; all(); };
    $("ringB").onclick = () => { S.rings = !S.rings; $("ringB").setAttribute("aria-pressed", S.rings); S.f.paint(); };
    $("mks").innerHTML = raw.filter(e => e.k === "shot").map(e => `<button class="${mine(e.p) ? "" : "b"}" style="left:${e.t / F.len * 100}%" data-i="${e.i}" title="Shot, ${clock(e.t)}" aria-label="Shot, ${clock(e.t)}"></button>`).join(""); $("mks").onclick = e => { const b = e.target.closest("button"); if (b) jump(+b.dataset.i); };
    function all() { side(); bar($("nums"), ["A", "B"]); bar($("nums2"), [S.team]); tiles(); ana(); table(); for (const b of $("mSide").children) b.setAttribute("aria-pressed", b.dataset.v === S.team); S.f?.paint(); S.d3?.poke(); if (S.d3) tell(); }
    function frame(at) {
      const t = F.base() + at, s = F.snap(t); $("fill").style.width = t / F.len * 100 + "%"; $("tm").textContent = clock(t); marks(s); live(s);
      const r = S.reel; if (r && !v.seeking && t > r.list[r.n].t + 2.5 && t < r.list[r.n].t + 9) { if (++r.n < r.list.length) clip(); else { stopReel(); v.pause(); } }
    }
    // ---- the same moment in 3D. The video goes on in the corner and is the clock
    const seg = $("mode3").children, cams = $("cams"), mark3 = m => { for (const b of cams.querySelectorAll("[data-c]")) b.setAttribute("aria-pressed", b.dataset.c === m); }, tell = () => S.d3?.shape($("shapeB").getAttribute("aria-pressed") === "true", S.team);
    async function to3d(on) {
      seg[0].setAttribute("aria-pressed", !on); seg[1].setAttribute("aria-pressed", on); $("stage").classList.toggle("on3", on); cams.hidden = !on; S.pen.wipe(); if (!on) { S.d3?.close(); S.d3 = null; S.f.paint(); return; } if (S.d3) return; $("wait3").hidden = false; let m = null; try { m = await import("./replay3d.js?v=102"); } catch {} if (turn !== turns || !$("wait3")) return; $("wait3").hidden = true; if (!$("stage").classList.contains("on3")) return;
      S.d3 = m?.open(cv.parentNode, { size:D.size, slots:D.slots, near:1, ink:OPPc, font, at:(p, t) => { const q = F.where(p, t); return q && { ...q, y:-q.y, vy:-q.vy }; }, ball:t => { const b = F.ballAt(t); return b && [b[0], -b[1]]; }, time:F.now, playing:() => !v.paused, no:p => p === "REF" ? "" : no(p), pick:() => S.pick, choose:p => choose(p), view:mark3,
        tag:(x, q, p, r) => Rings.tag(x, q, { me:true, col:mine(p) ? null : OPPc, no:no(p), known:known(p), speed:F.snap(F.now())?.speed(p), still:v.paused, S:Math.max(.8, r.width / 1100), font, id:p, all:[], box:[0, r.width, r.height] }) }) || null;
      if (!S.d3) { to3d(false); toast("This device cannot show 3D."); return; } mark3("tv"); tell();
    }
    seg[0].onclick = () => to3d(false); seg[1].onclick = () => to3d(true); v.onclick = () => S.d3 && to3d(false);
    cams.onclick = e => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.c) S.d3?.go(b.dataset.c); else { b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); tell(); } };
    S.pen = Pen(cv.parentNode, { v, engine:() => S.d3, canvases:() => S.d3 ? S.d3.picture().map(c => [c, c.width, c.height]) : [[v, v.videoWidth, v.videoHeight], [cv, cv.width, cv.height]], label:() => `${club().name} v ${m.opp}, ${clock(F.now())}`, name:"hauk-" + Math.round(F.now()) });
    v.addEventListener("play", () => S.pen.wipe()); v.addEventListener("seeking", () => S.pen.wipe()); new ResizeObserver(() => S.pen.paint()).observe(cv.parentNode);
    F.go(R.at ? +R.at / D.fps - 3 : 0); S.f = Rings.follow(v, frame); S.size = () => { flow(); ana(); S.f.paint(); }; addEventListener("resize", S.size); all(); flow(); if (R.at) v.play().catch(() => {});
  }
  function close() { turns++; if (!X) return; X.f?.stop(); X.d3?.close(); X.d3 = null; const v = X.v; v.onplay = v.onpause = v.onloadedmetadata = v.onended = null; v.pause(); removeEventListener("keydown", X.keys); removeEventListener("resize", X.size); X = null; }
  return { page, open, close };
})();
