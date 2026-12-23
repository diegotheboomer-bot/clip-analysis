// The match page: video with player rings, numbers that open their clips, moments that can be corrected, pitch map and players.
// Data: shop/demo.json, made from the real tracking of the 29-second test clip. The coach's team is always white here, the other team red-orange.
const Match = (() => {
  const RED = "#ea6a47", mix = (a, b, u) => a + (b - a) * u, mine = p => p.slice(-1) === "A" || p[0] === "A", no = p => p.startsWith("GK") ? "GK" : p.slice(1), byId = l => Object.fromEntries(l.map(r => [r[0], r]));
  const KINDS = { all:["All", () => true], pass:["Passes", e => e.k === "pass"], won:["Balls won", e => e.k !== "pass"] };
  let D = null, X = null, turns = 0;
  const load = () => D ? Promise.resolve(D) : fetch("shop/demo.json").then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => D = j);

  function page(T, m) {
    const [L, Q] = teams(m, T), [a, b] = scoreLR(m), side = (t, c) => `<div class="${c}">${HK.crest(t.n, t.k, 54)}<b>${E(t.n)}</b></div>`;
    return `<div class="mTop"><a class="txt" href="${R.fan ? "#club/" + T.id : `#t/${T.id}/matches`}">${R.fan ? "Club page" : "All matches"}</a><div><button class="btn" id="mShare">Share</button><a class="btn" href="../follow_clean.mp4" download="${E(HK.slug(L.n + " " + Q.n))}.mp4">Download video</a></div></div>
      <header class="mScore">${side(L, "l")}<button id="mEdit" aria-label="Edit score"><strong>${a}</strong><i></i><strong>${b}</strong></button>${side(Q, "r")}<p>${[HK.fmtDate(m.at), m.comp, m.len].filter(Boolean).map(E).join(" · ")}</p></header>
      <div class="mGrid">
        <section class="gl stage" id="stage"><div class="pic"><video id="gv" src="../follow_clean.mp4" playsinline preload="auto"></video><canvas id="gm" aria-label="Players. Click one to see only that player."></canvas><button id="reel" hidden></button></div>
          <div class="mBar"><button class="round" id="pp" aria-label="Play"></button><span id="tm">0:00</span><div class="line" id="trk"><i></i><i id="fill"></i><div id="mks"></div></div>
            <button class="tool" id="slow" aria-label="Playback speed">1×</button><button class="tool" id="ringB" aria-pressed="true">Rings</button><button class="tool" id="full" aria-label="Full screen"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg></button></div></section>
        <aside class="gl side" id="side" aria-live="polite"></aside>
        <section class="gl" id="mapBox"><div class="hd"><h2>On the pitch</h2><div class="seg" id="mTab">${[["live", "Live"], ["net", "Passing"], ["heat", "Heat"]].map(([k, n]) => `<button data-v="${k}" aria-pressed="${k === "live"}">${n}</button>`).join("")}</div></div><canvas id="gp"></canvas></section>
        <section class="gl" id="momBox"><div class="hd"><h2>Moments</h2><div class="seg" id="mKind">${Object.entries(KINDS).map(([k, [n]]) => `<button data-v="${k}" aria-pressed="${k === "all"}">${n}</button>`).join("")}</div></div><div id="moms"></div></section>
        <section class="gl wide"><div class="hd"><h2>Players</h2><div class="seg" id="mTeam"><button data-v="A" aria-pressed="true">${E(club().name)}</button><button data-v="B" aria-pressed="false">${E(m.opp)}</button></div></div><div class="tbl"><table id="tab"></table></div></section>
      </div>
      <footer>Demo. The video is our 29-second test clip and the numbers come from its real tracking, a test version that still makes mistakes. The score and team names are samples.</footer>`;
  }

  async function open(T, m) {
    close(); const turn = turns; let bad = false; try { await load(); } catch { bad = true; } if (turn !== turns) return;   // the coach may have left while the numbers were loading
    if (bad) $("side").innerHTML = '<p class="mute">The numbers could not be loaded. The video still plays.</p>';
    const v = $("gv"), cv = $("gm"), mp = $("gp"); if (!v || !cv) return;
    const font = getComputedStyle(document.body).fontFamily, LEN = D ? D.frames.length * D.step / D.fps : 28.7, fix = m.fix = m.fix || { gone:[], who:{}, names:{} }, S = X = { pick:null, tab:"live", kind:"all", team:"A", sort:"m", rings:true, reel:null, spots:[], open:null };
    const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`, name = p => fix.names[p] || (no(p) === "GK" ? "Goalkeeper" : "Player " + no(p)), short = p => fix.names[p] || (no(p) === "GK" ? "keeper" : "no. " + no(p)), keep = () => HK.save();
    const go = t => { v.currentTime = Math.max(0, Math.min((v.duration || LEN) - .1, t)); };
    // ---- video controls: these work even without the numbers
    const face = () => { $("pp").innerHTML = v.paused ? '<svg viewBox="0 0 24 24"><path d="M7 4v16l13-8z"/></svg>' : '<svg viewBox="0 0 24 24"><path d="M6 4h4v16H6zM14 4h4v16h-4z"/></svg>'; $("pp").setAttribute("aria-label", v.paused ? "Play" : "Pause"); };
    v.onplay = v.onpause = face; face(); $("pp").onclick = () => v.paused ? v.play().catch(() => {}) : v.pause();
    $("slow").onclick = () => { v.playbackRate = v.playbackRate === 1 ? .5 : v.playbackRate === .5 ? .25 : 1; $("slow").textContent = { 1:"1×", .5:"½×", .25:"¼×" }[v.playbackRate]; };
    $("full").onclick = () => document.fullscreenElement ? document.exitFullscreen() : $("stage").requestFullscreen ? $("stage").requestFullscreen() : v.webkitEnterFullscreen?.();
    $("mEdit").onclick = () => editScore(m.id); $("mShare").onclick = () => share(location.href);
    const trk = $("trk"), seek = e => { const r = trk.getBoundingClientRect(); stopReel(); go(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * (v.duration || LEN)); };
    trk.onpointerdown = e => { if (e.target.closest("button")) return; trk.setPointerCapture(e.pointerId); seek(e); trk.onpointermove = seek; }; trk.onpointerup = trk.onpointercancel = () => { trk.onpointermove = null; };
    S.keys = e => { if (/INPUT|SELECT|TEXTAREA|BUTTON/.test(e.target.tagName) || document.querySelector(".modal:not([hidden])")) return; if (e.key === " ") { e.preventDefault(); $("pp").click(); } else if (e.key === "ArrowLeft") go(v.currentTime - 3); else if (e.key === "ArrowRight") go(v.currentTime + 3); };
    addEventListener("keydown", S.keys); S.v = v;
    const bar = t => { $("fill").style.width = t / (v.duration || LEN) * 100 + "%"; $("tm").textContent = clock(t); };
    if (!D) { S.f = Rings.follow(v, bar); return; }

    // ---- what happened, with the coach's corrections: every number on this page is counted from this list
    const raw = D.events.map(([f, n, p, q, d], i) => ({ i, f, n, p, q, d, k:n === "Pass" ? "pass" : n === "Interception" ? "cut" : "tackle" }));
    const events = () => raw.filter(e => !fix.gone.includes(e.i)).map(e => fix.who[e.i] ? { ...e, p:fix.who[e.i] } : e);
    const peak = {}; D.frames.forEach((F, i) => { for (const p of F.p) if (!(peak[p[0]]?.[0] >= p[3])) peak[p[0]] = [p[3], i]; });
    const at = i => (D.first + i * D.step) / D.fps, ids = t => Object.keys(D.players).filter(p => mine(p) === (t === "A")).sort((a, b) => (parseInt(no(a)) || 0) - (parseInt(no(b)) || 0));
    const nums = p => { const l = events(), P = D.players[p]; return { done:l.filter(e => e.k === "pass" && e.p === p), got:l.filter(e => e.k === "pass" && e.q === p), won:l.filter(e => e.k !== "pass" && e.p === p), ball:P.ball, m:P.m, t:P.t }; };
    const text = e => e.k === "pass" ? `${short(e.p)} to ${short(e.q)}` : e.k === "cut" ? `${short(e.p)} from ${short(e.q)}` : short(e.p);

    const chip = p => p ? `<i class="c ${mine(p) ? "" : "b"}">${no(p)}</i>${fix.names[p] ? `<u>${E(fix.names[p])}</u>` : ""}` : "", chips = e => e.k === "pass" ? `${chip(e.p)}<svg viewBox="0 0 24 24"><path d="${symbols.arrow}"/></svg>${chip(e.q)}` : e.k === "cut" ? `${chip(e.p)}<small>from</small>${chip(e.q)}` : chip(e.p);
    // ---- play the clips behind a number, one after another
    function play(list, title) { if (!list.length) return; S.reel = { list, title, n:0 }; clip(); v.play().catch(() => {}); if ($("stage").getBoundingClientRect().top < 0 || innerWidth < 900) $("stage").scrollIntoView({ behavior:"smooth", block:"start" }); }
    function clip() { const r = S.reel, e = r.list[r.n]; go(e.f / D.fps - 1.8); $("reel").hidden = false; $("reel").textContent = `${r.title}, clip ${r.n + 1} of ${r.list.length}. Stop`; }
    function stopReel() { S.reel = null; $("reel").hidden = true; } $("reel").onclick = () => { stopReel(); v.pause(); };

    // ---- right side: both teams, or the chosen player
    const cell = (l, t) => l.length ? `<button class="n" data-clips="${l.map(e => e.i)}" data-t="${E(t)}">${l.length}</button>` : `<b class="n">0</b>`, best = t => ids(t).sort((a, b) => D.players[b].t - D.players[a].t)[0], sum = t => ids(t).reduce((s, p) => s + D.players[p].m, 0);
    function side() {
      const l = events(), P = S.pick, el = $("side");
      if (P) {
        const s = nums(P), row = (t, x, u = "") => `<div><dt>${t}</dt><dd>${x}${u && `<small>${u}</small>`}</dd></div>`;
        el.innerHTML = `<div class="who ${mine(P) ? "" : "b"}"><strong>${no(P)}</strong><label><input id="pn" maxlength="24" value="${E(fix.names[P] || "")}" placeholder="Add name" aria-label="Name of player ${no(P)}" list="sq"><small>${E(mine(P) ? club().name : m.opp)}</small></label><button class="round x" id="px" aria-label="Close player"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
          <datalist id="sq">${T.members.filter(q => q.r === "Player").map(q => `<option value="${E(q.n)}">`).join("")}</datalist><div class="spd"><span>Speed</span><span id="spn"></span></div><canvas id="gs"></canvas>
          <dl>${row("Top speed", `<button class="n" data-peak="${P}">${s.t.toFixed(1)}</button>`, "km/h")}${row("Distance", s.m, "m")}${row("Passes completed", cell(s.done, "Passes"))}${row("Passes received", cell(s.got, "Received"))}${row("Balls won", cell(s.won, "Balls won"))}${row("On the ball", s.ball.toFixed(1), "s")}</dl>`;
        $("px").onclick = () => choose(P); $("pn").onchange = e => { const t = e.target.value.trim(); if (t) fix.names[P] = t; else delete fix.names[P]; keep(); moments(); table(); toast(t ? "Name saved" : "Name removed"); }; $("pn").onkeydown = e => { if (e.key === "Enter") e.target.blur(); }; speed();
      } else {
        const a = D.frames[D.frames.length - 1].a, f = (t, k) => l.filter(e => mine(e.p) === (t === "A") && KINDS[k][1](e)), duo = (n, x, y) => `<div>${x}<span>${n}</span>${y}</div>`, u = (x, s) => `<b class="n">${x}<small>${s}</small></b>`, top = t => `<button class="n" data-peak="${best(t)}">${D.players[best(t)].t.toFixed(1)}</button>`;
        el.innerHTML = `<h2>Possession</h2><div class="poss"><strong>${a}<small>%</small></strong><strong>${100 - a}<small>%</small></strong></div><div class="pbar"><i style="width:${a}%"></i></div>
          <div class="names"><span>${E(club().name)}</span><span>${E(m.opp)}</span></div><div class="duo">${duo("Passes completed", cell(f("A", "pass"), "Passes"), cell(f("B", "pass"), "Passes"))}${duo("Balls won", cell(f("A", "won"), "Balls won"), cell(f("B", "won"), "Balls won"))}${duo("Distance", u(sum("A"), " m"), u(sum("B"), " m"))}${duo("Top speed, km/h", top("A"), top("B"))}</div>
          <p>Click a number to watch the clips it was counted from. Click a player in the video to see only that player.</p>`;
      }
    }
    $("side").onclick = e => { const b = e.target.closest("[data-clips]"), p = e.target.closest("[data-peak]"); if (b) { const l = events(); play(b.dataset.clips.split(",").map(i => l.find(q => q.i === +i)), (S.pick ? name(S.pick) + ": " : "") + b.dataset.t); } if (p) { stopReel(); if (S.pick !== p.dataset.peak) choose(p.dataset.peak); go(at(peak[p.dataset.peak][1]) - .8); v.play().catch(() => {}); } };
    const fit = c => { const r = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r)) c.width = Math.round(w * r); if (c.height !== Math.round(h * r)) c.height = Math.round(h * r); const x = c.getContext("2d"); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, h); return [x, w, h]; };
    function speed(t = S.f ? S.f.at : 0) {
      const c = $("gs"); if (!c || c.clientWidth < 30) return; const [x, w, h] = fit(c), now = t * D.fps, pts = D.frames.map((F, i) => [i, (F.p.find(p => p[0] === S.pick) || [])[3]]).filter(p => p[1] != null), top = Math.max(20, ...pts.map(p => p[1])), X = i => i / D.frames.length * w, Y = s => h - 3 - s / top * (h - 10), C = mine(S.pick) ? "#fff" : RED;
      const path = l => { x.beginPath(); l.forEach((p, i) => i && p[0] - l[i - 1][0] < 6 ? x.lineTo(X(p[0]), Y(p[1])) : x.moveTo(X(p[0]), Y(p[1]))); }; x.lineJoin = "round"; x.lineWidth = 2; x.strokeStyle = "#ffffff38"; path(pts); x.stroke(); const i = (now - D.first) / D.step, done = pts.filter(p => p[0] <= i); x.strokeStyle = C; path(done); x.stroke();
      const last = done[done.length - 1]; $("spn").textContent = last && i - last[0] < 6 ? Math.round(last[1]) + " km/h now" : "out of view"; if (last) { x.fillStyle = C; x.beginPath(); x.arc(X(last[0]), Y(last[1]), 4, 0, 7); x.fill(); }
    }

    // ---- moments, with corrections
    function moments() {
      const l = events().filter(KINDS[S.kind][1]).filter(e => !S.pick || e.p === S.pick || e.q === S.pick), dur = v.duration || LEN;
      $("moms").innerHTML = `<div class="lead"><span>${S.pick ? E(name(S.pick)) + ", " : ""}${l.length} ${l.length === 1 ? "moment" : "moments"}</span>${l.length > 1 ? '<button class="txt" id="allB">Play all</button>' : ""}</div>` + l.map(e => `<div class="mo ${mine(e.p) ? "" : "b"}" data-i="${e.i}"><button class="see"><time>${clock(e.f / D.fps)}</time><b>${e.n}${e.d ? `<small>${e.d} m</small>` : ""}</b><span aria-label="${E(text(e))}">${chips(e)}</span></button><button class="fix" aria-expanded="${S.open === e.i}" aria-label="Correct this moment"><svg viewBox="0 0 24 24"><path d="${symbols.edit}"/></svg></button>
          ${S.open === e.i ? `<div class="corr"><label>Who was it?<select>${ids(mine(e.p) ? "A" : "B").map(p => `<option value="${p}" ${p === e.p ? "selected" : ""}>${E(name(p))}</option>`).join("")}</select></label><button class="btn sm" data-del>This did not happen</button></div>` : ""}</div>`).join("") + (fix.gone.length ? `<div class="lead"><span>${fix.gone.length} removed</span><button class="txt" id="undo">Put back</button></div>` : "");
      if ($("allB")) $("allB").onclick = () => play(l, KINDS[S.kind][0] === "All" ? "Moments" : KINDS[S.kind][0]); if ($("undo")) $("undo").onclick = () => { fix.gone.pop(); keep(); all(); };
      $("mks").innerHTML = events().map(e => `<button class="${mine(e.p) ? "" : "b"}" style="left:${e.f / D.fps / dur * 100}%" data-i="${e.i}" title="${clock(e.f / D.fps)} ${e.n}, ${E(text(e))}" aria-label="${e.n}, ${E(text(e))}"></button>`).join("");
    }
    const jump = i => { const e = events().find(q => q.i === i); if (e) { stopReel(); go(e.f / D.fps - 1.2); v.play().catch(() => {}); } };
    $("mks").onclick = e => { const b = e.target.closest("button"); if (b) jump(+b.dataset.i); };
    $("moms").onclick = e => { const r = e.target.closest(".mo"); if (!r) return; const i = +r.dataset.i; if (e.target.closest(".see")) jump(i); else if (e.target.closest(".fix")) { S.open = S.open === i ? null : i; moments(); } else if (e.target.closest("[data-del]")) { fix.gone.push(i); S.open = null; keep(); all(); toast("Removed. All numbers are updated."); } };
    $("moms").onchange = e => { const r = e.target.closest(".mo"); fix.who[+r.dataset.i] = e.target.value; S.open = null; keep(); all(); toast("Corrected. All numbers are updated."); };

    // ---- players
    const COLS = [["done", "Passes"], ["got", "Received"], ["won", "Balls won"], ["ball", "On the ball", " s"], ["m", "Distance", " m"], ["t", "Top speed", " km/h"]];
    function table() {
      const val = (s, k) => Array.isArray(s[k]) ? s[k].length : s[k], rows = ids(S.team).map(p => [p, nums(p)]).sort((a, b) => S.sort === "no" ? 0 : val(b[1], S.sort) - val(a[1], S.sort)), top = Object.fromEntries(COLS.map(([k]) => [k, Math.max(.001, ...rows.map(r => val(r[1], k)))]));
      $("tab").className = S.team === "B" ? "b" : ""; $("tab").innerHTML = `<thead><tr><th aria-sort="${S.sort === "no" ? "ascending" : "none"}"><button data-s="no">Player</button></th>${COLS.map(([k, n]) => `<th aria-sort="${S.sort === k ? "descending" : "none"}"><button data-s="${k}">${n}</button></th>`).join("")}</tr></thead><tbody>${rows.map(([p, s]) => `<tr data-p="${p}" class="${S.pick === p ? "on" : ""}"><td><button><i>${no(p)}</i>${E(name(p))}</button></td>${COLS.map(([k, , u = ""]) => { const n = val(s, k); return `<td>${n || k === "m" ? (k === "ball" || k === "t" ? n.toFixed(1) : n) + `<small>${u}</small>` : "<small>0</small>"}<em><i style="width:${n / top[k] * 100}%"></i></em></td>`; }).join("")}</tr>`).join("")}</tbody>`;
    }
    $("tab").onclick = e => { const s = e.target.closest("[data-s]"), p = e.target.closest("[data-p]"); if (s) { S.sort = s.dataset.s; table(); } else if (p) { choose(p.dataset.p); if (S.pick && $("stage").getBoundingClientRect().top < -80) $("stage").scrollIntoView({ behavior:"smooth", block:"start" }); } };

    // ---- the pitch
    const [L, W] = D.size, avg = {}; for (const F of D.frames) for (const p of F.p) { const a = avg[p[0]] = avg[p[0]] || [0, 0, 0]; a[0] += p[1]; a[1] += p[2]; a[2]++; }
    const heat = document.createElement("canvas"); heat.width = 198; heat.height = 118; let heatKey = "", mapKey = "";
    function warm() {
      const key = S.pick || "A"; if (key === heatKey) return; heatKey = key; const a = new Float32Array(198 * 118), R = S.pick ? 12 : 9;
      for (const F of D.frames) for (const p of F.p) { if (S.pick ? p[0] !== S.pick : !mine(p[0])) continue; const cx = (p[1] / L + .5) * 198, cy = (p[2] / W + .5) * 118; for (let y = Math.max(0, Math.ceil(cy - R)); y < Math.min(118, cy + R); y++) for (let q = Math.max(0, Math.ceil(cx - R)); q < Math.min(198, cx + R); q++) { const d = ((q - cx) ** 2 + (y - cy) ** 2) / R / R; if (d < 1) a[y * 198 + q] += (1 - d) ** 2; } }
      const top = [...a].sort((m, n) => n - m)[Math.round(198 * 118 * .004)] || 1, x = heat.getContext("2d"), I = x.createImageData(198, 118), stop = [[90, 20, 8, 0], [200, 55, 22, 190], [255, 150, 60, 230], [255, 238, 190, 255]];
      a.forEach((n, i) => { const t = Math.min(.999, Math.sqrt(n / top)) * 3, k = t | 0; for (let c = 0; c < 4; c++) I.data[i * 4 + c] = mix(stop[k][c], stop[k + 1][c], t - k); }); x.putImageData(I, 0, 0);
    }
    function map(F, N, u, f) {
      if (mp.clientWidth < 40) return; const key = S.tab === "live" ? "" : [S.tab, S.pick, mp.clientWidth, fix.gone.length, JSON.stringify(fix.who)].join(); if (key && key === mapKey) return; mapKey = key;
      const [x, w, h] = fit(mp), k = Math.min((w - 4) / L, (h - 4) / W), X = a => w / 2 + a * k, Y = b => h / 2 + b * k, box = (a, b, c, d) => x.strokeRect(X(a), Y(b), (c - a) * k, (d - b) * k), R = Math.max(7.5, Math.min(13, w / 46)), P = S.pick, line = (a, b, c, lw) => { x.strokeStyle = c; x.lineWidth = lw; x.beginPath(); x.moveTo(X(a[0]), Y(a[1])); x.lineTo(X(b[0]), Y(b[1])); x.stroke(); };
      if (S.tab === "heat") { warm(); x.drawImage(heat, X(-L / 2), Y(-W / 2), L * k, W * k); }
      x.strokeStyle = "#ffffff42"; x.lineWidth = 1.3; box(-L / 2, -W / 2, L / 2, W / 2); x.beginPath(); x.moveTo(X(0), Y(-W / 2)); x.lineTo(X(0), Y(W / 2)); x.stroke(); x.beginPath(); x.arc(X(0), Y(0), 9.15 * k, 0, 7); x.stroke(); for (const s of [-1, 1]) for (const [d, e] of [[16.5, 20.16], [5.5, 9.16]]) { const a = s * L / 2; box(Math.min(a, a - s * d), -e, Math.max(a, a - s * d), e); }
      const puck = (id, a, b, r) => { const me = id === P; x.globalAlpha = P && !me ? .55 : 1; x.fillStyle = mine(id) ? "#fff" : RED; x.beginPath(); x.arc(X(a), Y(b), r, 0, 7); x.fill(); if (me) { x.strokeStyle = "#fff"; x.lineWidth = 2; x.beginPath(); x.arc(X(a), Y(b), r + 4, 0, 7); x.stroke(); } x.fillStyle = "#111"; x.font = `650 ${r * (no(id).length > 1 ? .92 : 1.08)}px ${font}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(no(id), X(a), Y(b) + .5); x.globalAlpha = 1; };
      x.lineCap = "round"; const mid = p => [avg[p][0] / avg[p][2], avg[p][1] / avg[p][2]];
      if (S.tab === "net") {
        const t = P ? mine(P) : true, links = {}; for (const e of events()) if (e.k === "pass" && mine(e.p) === t) { const q = [e.p, e.q].sort().join("|"); links[q] = (links[q] || 0) + 1; }
        for (const q in links) { const [a, b] = q.split("|"); if (avg[a] && avg[b]) line(mid(a), mid(b), !P || P === a || P === b ? RED : "#ffffff22", 2 + links[q] * 2.5); } for (const p in avg) if (mine(p) === t) puck(p, ...mid(p), R * 1.12);
      } else if (S.tab === "heat") { if (P) puck(P, ...mid(P), R); }
      else { const nx = byId((N || F).p); for (const p of [...F.p].sort((a, b) => (a[0] === P) - (b[0] === P))) { const q = nx[p[0]] || p; puck(p[0], mix(p[1], q[1], u), mix(p[2], q[2], u), R * .92); }
        if (F.ball) { const q = N && N.ball || F.ball; x.fillStyle = "#ffd23f"; x.strokeStyle = "#111"; x.lineWidth = 1.5; x.beginPath(); x.arc(X(mix(F.ball[0], q[0], u)), Y(mix(F.ball[1], q[1], u)), R * .46, 0, 7); x.fill(); x.stroke(); } }
    }

    // ---- rings on the video
    function marks(F, N, u, f) {
      if (cv.clientWidth < 40) return; const [x, w, h] = fit(cv), Z = Math.max(.5, Math.min(1.15, w / 1100)), nx = byId((N || F).b), sp = byId(F.p), own = D.touch.filter(t => t[0] <= f).pop(), on = S.pick || (own && f - own[1] < 6 ? own[2] : null);
      S.spots = F.b.map(b => { const q = nx[b[0]] || b, [a, t, c, d] = [1, 2, 3, 4].map(i => mix(b[i], q[i], u) / 9999 * (i % 2 ? w : h)); return { id:b[0], x:(a + c) / 2, y:d, top:t, half:(c - a) / 2, r:Math.max(5, (d - t) * .36) }; }); if (!S.rings) return;
      for (const s of [...S.spots].sort((a, b) => (a.id === on) - (b.id === on) || a.y - b.y)) Rings.draw(x, s, { me:s.id === on, dim:S.pick && s.id !== on, dark:!mine(s.id), no:no(s.id), speed:sp[s.id] ? sp[s.id][3] : null, still:v.paused, id:s.id, S:Z, font });
    }
    cv.onclick = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = S.spots.filter(s => Math.abs(s.x - x) < Math.max(16, s.r * 1.1) && y > s.top - 10 && y < s.y + 16).sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0]; s ? choose(s.id) : $("pp").click(); };
    function choose(p) { S.pick = S.pick === p ? null : p; if (S.pick) S.team = mine(p) ? "A" : "B"; S.open = null; all(); }
    const press = (id, fn) => { $(id).onclick = e => { const b = e.target.closest("button"); if (!b) return; for (const q of $(id).children) q.setAttribute("aria-pressed", q === b); fn(b.dataset.v); }; };
    press("mTab", t => { S.tab = t; mapKey = ""; S.f.paint(); }); press("mKind", k => { S.kind = k; moments(); }); press("mTeam", t => { S.team = t; table(); });
    $("ringB").onclick = () => { S.rings = !S.rings; $("ringB").setAttribute("aria-pressed", S.rings); S.f.paint(); };
    function all() { side(); moments(); table(); for (const b of $("mTeam").children) b.setAttribute("aria-pressed", b.dataset.v === S.team); mapKey = ""; S.f?.paint(); }
    function frame(t) {
      const f = t * D.fps, g = Math.max(0, (f - D.first) / D.step), i = Math.min(D.frames.length - 1, Math.floor(g)), F = D.frames[i], N = D.frames[i + 1], u = N ? g - i : 0; bar(t); marks(F, N, u, f); map(F, N, u, f); if (S.pick) speed(t);
      document.querySelectorAll(".mo").forEach(r => { const e = raw[+r.dataset.i]; r.classList.toggle("on", f >= e.f - 12 && f < e.f + 24); });
      const r = S.reel; if (r && !v.seeking && f > r.list[r.n].f + 42) { if (++r.n < r.list.length) clip(); else { stopReel(); v.pause(); } }
    }
    S.f = Rings.follow(v, frame); S.size = () => { mapKey = ""; S.f.paint(); }; addEventListener("resize", S.size); v.onloadedmetadata = moments;
    all(); S.f.paint(); if (R.at) { go(+R.at / D.fps - 1.2); v.play().catch(() => {}); }
  }
  function close() { turns++; if (!X) return; X.f?.stop(); if (X.v) { X.v.onplay = X.v.onpause = X.v.onloadedmetadata = null; X.v.pause(); } removeEventListener("keydown", X.keys); removeEventListener("resize", X.size); X = null; }
  return { page, open, close };
})();
