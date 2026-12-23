// The match page: follow cam with player rings, the moments beside it, both teams' numbers (each opens its picture and clips) and players.
// Data: shop/demo.json, made from the real tracking of the 29-second test clip. The coach's team is always white here, the other team orange.
const Match = (() => {
  const RED = "#e25a1f", mix = (a, b, u) => a + (b - a) * u, mine = p => p.slice(-1) === "A" || p[0] === "A", team = p => mine(p) ? "A" : "B", byId = l => Object.fromEntries(l.map(r => [r[0], r]));
  const TOPICS = { pos:"Possession", pass:"Passes", won:"Balls won", lost:"Balls lost", shape:"Team width", run:"Running" };
  let D = null, X = null, turns = 0;
  const load = () => D ? Promise.resolve(D) : fetch("shop/demo.json?v=83").then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => D = j);

  function page(T, m) {
    const [L, Q] = teams(m, T), [a, b] = scoreLR(m), side = (t, c) => `<div class="${c}">${HK.crest(t.n, t.k, 44)}<b>${E(t.n)}</b></div>`, duo = `<button data-v="A" aria-pressed="true">${E(club().name)}</button><button class="b" data-v="B" aria-pressed="false">${E(m.opp)}</button>`;
    return `<header class="mTop"><a class="txt" href="${R.fan ? "#club/" + T.id : `#t/${T.id}/matches`}">${R.fan ? "Club page" : "All matches"}</a>
        <div class="mScore">${side(L, "l")}<button id="mEdit" aria-label="Edit score"><strong>${a}</strong><i></i><strong>${b}</strong></button>${side(Q, "r")}</div>
        <p>${[HK.fmtDate(m.at), m.comp, m.len].filter(Boolean).map(E).join(", ")}</p><div class="act"><button class="btn" id="mShare">Share</button><a class="btn" href="../follow_clean.mp4" download="${E(HK.slug(L.n + " " + Q.n))}.mp4">Download</a></div></header>
      <section class="watchRow"><div class="stage" id="stage"><div class="pic"><video id="gv" src="../follow_clean.mp4" playsinline preload="auto"></video><canvas id="gm" aria-label="Players. Click one to see only that player."></canvas><button id="reel" hidden></button></div>
          <div class="mBar"><button class="pp" id="pp" aria-label="Play"></button><span id="tm">0:00</span><div class="line" id="trk"><i></i><i id="fill"></i><div id="mks"></div></div>
            <button class="tool" id="slow" aria-label="Playback speed">1×</button><button class="tool" id="ringB" aria-pressed="true">Rings</button><button class="tool" id="full" aria-label="Full screen"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg></button></div></div>
        <aside class="side"><div class="in"><div id="side" aria-live="polite"></div></div><p class="hint" id="tip"></p></aside></section>
      <section class="topic"><div class="duo" id="mSide">${duo}</div><div class="dirRow"><span id="dir"></span><button class="tool" id="liveB" aria-pressed="false">Live positions</button></div><h2 id="say"></h2>
        <div id="tiles"></div><canvas id="gp"></canvas><div id="fact"></div></section>
      <section class="squadT"><div class="hd3"><h2>Players</h2><select id="statS" aria-label="Show"></select><div class="picks" id="stats"></div><div class="duo" id="mTeam">${duo}</div></div><div id="tab"></div><p class="key"><span><i class="c">7</i>Shirt number</span><span><i class="c q">53</i>Temporary, shirt not read yet</span></p></section>
      <footer>Demo. The video is our 29-second test clip and the numbers come from its real tracking, a test version that still makes mistakes. The three shirt numbers were read from the video by hand, the camera does not read them by itself yet. The score and team names are samples.</footer>`;
  }

  async function open(T, m) {
    close(); const turn = turns; let bad = false; try { await load(); } catch { bad = true; } if (turn !== turns) return;   // the coach may have left while the numbers were loading
    if (bad) $("side").innerHTML = '<p class="hint">The numbers could not be loaded. The video still plays.</p>';
    const v = $("gv"), cv = $("gm"), mp = $("gp"); if (!v || !cv) return;
    const font = getComputedStyle(document.body).fontFamily, LEN = D ? D.frames.length * D.step / D.fps : 28.7, fix = m.fix = Object.assign({ gone:[], who:{}, names:{}, nos:{} }, m.fix), S = X = { pick:null, topic:"pass", live:false, team:"A", sort:"m", rings:true, reel:null, spots:[], hits:[], open:null, edit:false, more:false }, { no, known } = D ? Shirts(D, fix.nos) : {};
    const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`, nick = p => R.fan ? "" : fix.names[p] || (mine(p) && known(p) && T.squad?.find(s => String(s.no) === String(no(p)))?.n) || "", name = p => nick(p) || (no(p) === "GK" ? "Goalkeeper" : known(p) ? "Number " + no(p) : "Player " + no(p)), short = p => nick(p) || (no(p) === "GK" ? "keeper" : no(p)), keep = () => HK.save();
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
    const raw = D.events.map(([f, n, p, q, d], i) => ({ i, f, n, p, q, d, k:n === "Pass" ? "pass" : n === "Interception" ? "cut" : "tackle", at:D.frames[Math.min(D.frames.length - 1, Math.round((f - D.first) / D.step))].p.find(o => o[0] === p) }));
    for (const e of raw) if (e.k !== "pass") { const i = D.touch.findLastIndex(t => t[0] <= e.f && t[2] === e.p), was = i > 0 && D.touch[i - 1][2]; e.loss = !!was && mine(was) !== mine(e.p); if (e.loss && !e.q) e.q = was; }   // a duel won by the team that already had the ball is not a lost ball
    const events = () => raw.filter(e => !fix.gone.includes(e.i)).map(e => fix.who[e.i] ? { ...e, p:fix.who[e.i] } : e);
    const kmh = {}; for (const p in D.players) {   // a 0 next to a running speed means "not seen": bridge short holes, leave long ones open, then smooth
      const a = D.frames.map(F => F.p.find(q => q[0] === p)?.[3] ?? null), n = a.length; for (let i = 0; i < n; i++) if (!a[i]) { let j = i; while (j < n && !a[j]) j++; const l = i ? a[i - 1] : 9, h = j < n ? a[j] : 9; if (Math.max(l, h) >= 4) for (let q = i; q < j; q++) a[q] = j - i > 10 ? null : !i ? h : j === n ? l : l + (h - l) * (q - i + 1) / (j - i + 1); i = j; }
      kmh[p] = a.map((v, i) => { if (v == null) return null; let s = 0, m = 0; for (let d = -4; d <= 4; d++) if (a[i + d] != null) { const g = 5 - Math.abs(d); s += a[i + d] * g; m += g; } return s / m; });
    }
    const peak = {}; D.frames.forEach((F, i) => { for (const p of F.p) if (!(peak[p[0]]?.[0] >= p[3])) peak[p[0]] = [p[3], i]; });
    const at = i => (D.first + i * D.step) / D.fps, ids = t => Object.keys(D.players).filter(p => team(p) === t).sort((a, b) => known(b) - known(a) || (parseInt(no(a)) || 0) - (parseInt(no(b)) || 0));
    const nums = p => { const l = events(), P = D.players[p]; return { done:l.filter(e => e.k === "pass" && e.p === p), got:l.filter(e => e.k === "pass" && e.q === p), won:l.filter(e => e.k !== "pass" && e.p === p), ball:P.ball, m:P.m, t:P.t }; };
    const text = e => e.k === "pass" ? `${short(e.p)} to ${short(e.q)}` : e.q ? `${short(e.p)} from ${short(e.q)}` : short(e.p);

    const chip = p => `<i class="c ${mine(p) ? "" : "b"} ${known(p) ? "" : "q"}">${no(p)}</i>`, arrow = `<svg viewBox="0 0 24 24"><path d="${symbols.arrow}"/></svg>`, move = (a, b) => `<span class="hop">${a ? chip(a) + arrow : ""}${chip(b)}</span>`, chips = e => e.k === "pass" ? move(e.p, e.q) : move(e.q, e.p);   // whoever has the ball afterwards is always in the last column
    // ---- play the clips behind a number, one after another
    function play(list, title) { if (!list.length) return; S.reel = { list, title, n:0 }; clip(); v.play().catch(() => {}); if ($("stage").getBoundingClientRect().top < 0 || innerWidth < 900) $("stage").scrollIntoView({ behavior:"smooth", block:"start" }); }
    function clip() { const r = S.reel, e = r.list[r.n]; go(e.f / D.fps - 1.8); $("reel").hidden = false; $("reel").textContent = `${r.title}, clip ${r.n + 1} of ${r.list.length}. Stop`; }
    function stopReel() { S.reel = null; $("reel").hidden = true; } $("reel").onclick = () => { stopReel(); v.pause(); };

    // ---- one moment. "Edit" turns the list into corrections, so the normal list stays clean
    const when = e => clock(e.f / D.fps), jump = i => { const e = events().find(q => q.i === i); if (e) { stopReel(); go(e.f / D.fps - 1.2); v.play().catch(() => {}); if (innerWidth < 900 || $("stage").getBoundingClientRect().top < -80) $("stage").scrollIntoView({ behavior:"smooth", block:"start" }); } };
    const moment = e => { const o = S.edit && S.open === e.i; return `<div class="mo" data-i="${e.i}"><button class="see" ${S.edit ? `aria-expanded="${o}"` : ""} aria-label="${when(e)} ${e.n}, ${E(text(e))}"><time>${when(e)}</time><b>${e.n}</b>${chips(e)}</button>
      ${o ? `<div class="corr"><select aria-label="Who was it?">${ids(team(e.p)).map(p => `<option value="${p}" ${p === e.p ? "selected" : ""}>${E(name(p))}</option>`).join("")}</select><button class="btn" data-del>Did not happen</button></div>` : ""}</div>`; };
    $("side").addEventListener("click", e => { const r = e.target.closest(".mo"); if (!r) return; const i = +r.dataset.i; if (e.target.closest(".see")) { if (S.edit) { S.open = S.open === i ? null : i; side(); } else jump(i); } else if (e.target.closest("[data-del]")) { fix.gone.push(i); S.open = null; keep(); all(); toast("Removed. All numbers are updated."); } });
    $("side").addEventListener("change", e => { const r = e.target.closest(".mo"); if (!r) return; fix.who[+r.dataset.i] = e.target.value; S.open = null; keep(); all(); toast("Corrected. All numbers are updated."); });

    // ---- beside the video: all moments, or the chosen player
    const tri = '<svg viewBox="0 0 24 24"><path d="M7 4v16l13-8z"/></svg>';
    const cell = (l, t) => l.length ? `<button class="n" data-clips="${l.map(e => e.i)}" data-t="${E(t)}">${tri}${l.length}</button>` : `<b class="n">0</b>`;
    function side() {
      const l = events(), P = S.pick, el = $("side"), dur = v.duration || LEN; el.className = (S.more ? "all " : "") + (P ? "one" : S.edit ? "edit" : ""); $("tip").textContent = P ? "Tap the player again to see everyone." : S.edit ? "Tap a moment to correct it." : "Tap a player in the video to see only them.";
      $("mks").innerHTML = l.map(e => `<button class="${mine(e.p) ? "" : "b"}" style="left:${e.f / D.fps / dur * 100}%" data-i="${e.i}" title="${when(e)} ${e.n}, ${E(text(e))}" aria-label="${e.n}, ${E(text(e))}"></button>`).join("");
      if (!P) {
        el.innerHTML = `<div class="hd"><h2>Moments</h2>${R.fan || !raw.length ? "" : `<button class="btn sm" id="editB" aria-pressed="${S.edit}">${S.edit ? "Done" : "Edit"}</button>`}${l.length > 1 && !S.edit ? '<button class="btn sm" id="allB">Play all</button>' : ""}</div>${l.map(moment).join("")}${l.length > 5 && !S.more ? `<button class="btn more" id="moreB">Show all ${l.length}</button>` : ""}${S.edit && fix.gone.length ? `<div class="hd"><span>${fix.gone.length} removed</span><button class="btn sm" id="undo">Put back</button></div>` : ""}`;
        if ($("editB")) $("editB").onclick = () => { S.edit = !S.edit; S.open = null; if (S.edit) S.more = true; side(); };
        if ($("allB")) $("allB").onclick = () => play(l, "Moments"); if ($("undo")) $("undo").onclick = () => { fix.gone.pop(); keep(); all(); }; if ($("moreB")) $("moreB").onclick = () => { S.more = true; side(); }; return;
      }
      const s = nums(P), own = l.filter(e => e.p === P || e.q === P), num = (n, t, u = "") => `<div><b>${n}${u && `<small>${u}</small>`}</b><span>${t}</span></div>`, squad = T.members.filter(q => q.r === "Player");
      el.innerHTML = `<div class="who">${chip(P)}<div><b>${E(name(P))}</b><small>${known(P) ? E(mine(P) ? club().name : m.opp) : "Temporary number"}</small></div>${R.fan ? "" : `<button class="btn sm" id="nameB" aria-pressed="${!!S.naming}">${S.naming ? "Done" : "Edit"}</button>`}<button class="round x" id="px" aria-label="Close player"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
        ${S.naming ? `<div class="rename"><label>Number<input id="pnr" maxlength="2" inputmode="numeric" value="${no(P)}"></label><label>Name<input id="pn" maxlength="24" value="${E(nick(P))}" placeholder="Add name" list="sq"></label><datalist id="sq">${squad.map(q => `<option value="${E(q.n)}">`).join("")}</datalist></div>` : ""}
        <div class="spd"><div><span>Speed</span><span id="spn"></span></div><canvas id="gs" aria-label="Speed during the clip"></canvas></div>
        <div class="six">${num(s.t.toFixed(1), "Top speed", "km/h")}${num(s.m, "Distance", "m")}${num(s.ball.toFixed(1), "On the ball", "s")}${num(s.done.length, "Passes")}${num(s.got.length, "Received")}${num(s.won.length, "Balls won")}</div>
        <div class="own"><div class="hd"><h2>Moments</h2>${own.length ? `<button class="btn sm" id="ownB">Play all</button>` : ""}</div>${own.map(moment).join("") || '<p class="hint">Nothing in this clip.</p>'}</div>`;
      $("gs").onclick = e => { const b = $("gs").getBoundingClientRect(); stopReel(); go(at((e.clientX - b.left) / b.width * (D.frames.length - 1))); }; if ($("ownB")) $("ownB").onclick = () => play(own, name(P)); if ($("nameB")) $("nameB").onclick = () => { S.naming = !S.naming; side(); };
      const enter = e => { if (e.key === "Enter") e.target.blur(); }; $("px").onclick = () => choose(P); speed(); if (!S.naming) return; $("pn").onkeydown = $("pnr").onkeydown = enter;
      $("pn").onchange = e => { const t = e.target.value.trim(); if (t) fix.names[P] = t; else delete fix.names[P]; keep(); team_(); table(); toast(t ? "Name saved" : "Name removed"); };
      $("pnr").onchange = e => { const t = e.target.value.replace(/\D/g, "").replace(/^0+/, ""), twin = ids(team(P)).find(p => p !== P && known(p) && no(p) === t); if (twin) { toast(`Number ${t} is already used in this team`); e.target.value = no(P); return; } if (t) fix.nos[P] = t; else delete fix.nos[P]; keep(); all(); toast(t ? "Shirt number saved" : "Shirt number removed"); };
    }
    $("mks").onclick = e => { const b = e.target.closest("button"); if (b) jump(+b.dataset.i); };
    const clips = e => { const b = e.target.closest("[data-clips]"), w = e.target.closest("[data-who]"); if (b) { const l = events(); play(b.dataset.clips.split(",").map(i => l.find(q => q.i === +i)), b.dataset.t); } if (w) choose(w.dataset.who); };
    $("side").addEventListener("click", clips); $("fact").onclick = clips;
    const fit = c => { const r = Math.min(2, devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r)) c.width = Math.round(w * r); if (c.height !== Math.round(h * r)) c.height = Math.round(h * r); const x = c.getContext("2d"); x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, h); return [x, w, h]; };
    function speed(t = S.f ? S.f.at : 0) {   // the whole clip as one curve: tap it to go there
      const c = $("gs"); if (!c || c.clientWidth < 30) return; const [x, w, h] = fit(c), a = kmh[S.pick], n = a.length, now = Math.max(0, Math.min(n - 1, (t * D.fps - D.first) / D.step)), hi = Math.max(12, ...a) * 1.34, X = i => i / (n - 1) * w, Y = v => h - 2 - v / hi * (h - 4), C = mine(S.pick) ? "#f2f2f2" : RED;
      const runs = []; a.forEach((v, i) => { if (v != null) (i && a[i - 1] != null ? runs[runs.length - 1] : (runs.push([]), runs[runs.length - 1])).push(i); });
      const trace = (l, area) => { x.beginPath(); l.forEach((i, q) => q ? x.lineTo(X(i), Y(a[i])) : x.moveTo(X(i), Y(a[i]))); if (area) { x.lineTo(X(l[l.length - 1]), h); x.lineTo(X(l[0]), h); x.fill(); } else x.stroke(); };
      x.lineJoin = x.lineCap = "round"; x.lineWidth = 2; for (const l of runs) { x.fillStyle = mine(S.pick) ? "#ffffff12" : "#e25a1f26"; trace(l, true); x.strokeStyle = "#5c5c63"; trace(l); } x.save(); x.beginPath(); x.rect(0, 0, X(now), h); x.clip(); x.strokeStyle = C; for (const l of runs) trace(l); x.restore();
      const top = a.reduce((m, v, i) => v != null && v > (a[m] ?? -1) ? i : m, 0), txt = D.players[S.pick].t.toFixed(1); x.font = `650 14px ${font}`; x.textBaseline = "bottom"; x.textAlign = "center"; const half = x.measureText(txt).width / 2; x.fillStyle = "#f2f2f2"; x.fillText(txt, Math.max(half, Math.min(w - half, X(top))), Y(a[top]) - 6); x.beginPath(); x.arc(X(top), Y(a[top]), 3, 0, 7); x.fill();
      const v = a[Math.round(now)]; $("spn").textContent = v == null ? "not in view" : Math.round(v) + " km/h now"; if (v != null) { x.fillStyle = "#0c0c0d"; x.beginPath(); x.arc(X(now), Y(v), 7, 0, 7); x.fill(); x.fillStyle = C; x.beginPath(); x.arc(X(now), Y(v), 4.5, 0, 7); x.fill(); }
    }

    // ---- team analysis. Everything is counted from the same moments and positions.
    const [L, W] = D.size, dirOf = t => t === "A" ? 1 : -1, mid = l => { const s = [...l].sort((a, b) => a - b); return s.length ? s[s.length >> 1] : 0; }, FA = D.frames[D.frames.length - 1].a;
    const thirds = t => { const n = [0, 0, 0]; for (const F of D.frames) if (F.ball) n[Math.min(2, Math.max(0, Math.floor((F.ball[0] * dirOf(t) / L + .5) * 3)))]++; const s = n[0] + n[1] + n[2] || 1, a = Math.round(n[0] / s * 100), c = Math.round(n[2] / s * 100); return [a, 100 - a - c, c]; };
    const shapes = {}; for (const t of ["A", "B"]) for (const w of [1, 0]) {
      const len = [], wid = [], pos = {}; D.frames.forEach((F, i) => { const f = D.first + i * D.step, o = D.touch.findLast(q => q[0] <= f); if (!o || (team(o[2]) === t) !== !!w) return; const l = F.p.filter(p => team(p[0]) === t && !p[0].startsWith("GK")), xs = l.map(p => p[1]), ys = l.map(p => p[2]); len.push(Math.max(...xs) - Math.min(...xs)); wid.push(Math.max(...ys) - Math.min(...ys)); for (const p of l) { const a = pos[p[0]] = pos[p[0]] || [0, 0, 0]; a[0] += p[1]; a[1] += p[2]; a[2]++; } });
      shapes[t + w] = { len:Math.round(mid(len)), wid:Math.round(mid(wid)), pos:Object.entries(pos).map(([p, a]) => [p, a[0] / a[2], a[1] / a[2]]) };
    }
    const hull = l => { const s = [...l].sort((a, b) => a[1] - b[1] || a[2] - b[2]), half = q => { const o = []; for (const p of q) { while (o.length > 1 && (o[o.length - 1][1] - o[o.length - 2][1]) * (p[2] - o[o.length - 2][2]) - (o[o.length - 1][2] - o[o.length - 2][2]) * (p[1] - o[o.length - 2][1]) <= 0) o.pop(); o.push(p); } o.pop(); return o; }; return half(s).concat(half(s.reverse())); };
    const sum = t => ids(t).reduce((s, p) => s + D.players[p].m, 0), listOf = (k, t) => events().filter(e => k === "pass" ? e.k === "pass" && team(e.p) === t : k === "won" ? e.k !== "pass" && team(e.p) === t : k === "lost" && e.loss && team(e.p) !== t);
    const value = (k, t) => k === "pos" ? [t === "A" ? FA : 100 - FA, "%"] : k === "shape" ? [shapes[t + 1].wid, "m"] : k === "run" ? [sum(t), "m"] : [listOf(k, t).length, ""];
    function team_() {
      const t = S.team, k = S.topic, l = ["pass", "won", "lost"].includes(k) ? listOf(k, t) : [], s = shapes[t + 1], z = shapes[t + 0];
      $("tiles").innerHTML = Object.entries(TOPICS).map(([q, n]) => { const a = value(q, "A"), b = value(q, "B"), num = (v, w) => `<button class="v" data-k="${q}" data-v="${w}" aria-pressed="${q === k && w === t}" aria-label="${n}, ${E(w === "A" ? club().name : m.opp)}, ${v[0]} ${v[1]}">${v[0]}${v[1] && `<small>${v[1]}</small>`}</button>`; return `<div class="${q === k ? "on" : ""}">${num(a, "A")}<button class="nm" data-k="${q}">${n}</button>${num(b, "B")}<em>${a[0] ? `<i style="flex:${a[0]}"></i>` : ""}${b[0] ? `<i class="b" style="flex:${b[0]}"></i>` : ""}</em></div>`; }).join("");
      // every row on the right is the same: what, how much, and a line for the share
      const row = (a, b, share, o = {}) => `<${o.at ? "button" : "div"} class="fRow${o.dim ? " dim" : ""}" ${o.at || ""}><span>${a}</span><b>${b}</b><em><i style="width:${share * 100}%"></i></em></${o.at ? "button" : "div"}>`;
      const count = (key, title) => { const c = {}; for (const e of l) (c[key(e)] = c[key(e)] || []).push(e); const q = Object.entries(c).sort((x, y) => y[1].length - x[1].length).slice(0, 5); return q.map(([p, n]) => row(p.includes("|") ? `<span class="hop">${p.split("|").map(chip).join(arrow)}</span>` : `<span class="hop">${chip(p)}</span>${E(nick(p))}`, `${n.length} ${k === "pass" ? n.length > 1 ? "passes" : "pass" : n.length > 1 ? "times" : "time"}`, n.length / q[0][1].length, { at:`data-clips="${n.map(e => e.i)}" data-t="${title}"` })).join(""); };
      let h = "", say = "";
      if (k === "pos") { say = "Where the ball was"; const q = thirds(t); h = ["Defending third", "Middle", "Attacking third"].map((n, i) => row(n, q[i] + "%", q[i] / 100)).join(""); }
      else if (k === "pass") { say = "Who passes to whom"; h = count(e => e.p + "|" + e.q, "Passes"); if (l.length) { const far = Math.max(...l.map(e => e.d)), g = Math.round(l.reduce((x, e) => x + e.d, 0) / l.length); h += `<div class="two"><span>Longest <b>${far} m</b></span><span>Average <b>${g} m</b></span></div>`; } }
      else if (k === "won") { say = "Who wins the ball"; h = count(e => e.p, "Balls won"); } else if (k === "lost") { say = "Who loses the ball"; h = count(e => e.q, "Balls lost"); }
      else if (k === "shape") { say = "How the team stands"; const q = Math.max(s.len, z.len, s.wid, z.wid); h = row("Length with the ball", s.len + " m", s.len / q) + row("Length without", z.len + " m", z.len / q, { dim:1 }) + row("Width with the ball", s.wid + " m", s.wid / q) + row("Width without", z.wid + " m", z.wid / q, { dim:1 }); }
      else { say = "Who runs the most"; const q = ids(t).map(p => [p, D.players[p].m]).sort((a, b) => b[1] - a[1]).slice(0, 5); h = q.map(([p, n]) => row(`<span class="hop">${chip(p)}</span>${E(nick(p))}`, n + " m", n / q[0][1], { at:`data-who="${p}"` })).join(""); }
      $("say").textContent = say; $("fact").className = (t === "A" ? "" : "b") + (h.split("<em>").length < 6 ? " few" : ""); $("fact").innerHTML = h + (["pass", "won", "lost"].includes(k) ? l.length ? `<button class="btn main watch" data-clips="${l.map(e => e.i)}" data-t="${TOPICS[k]}">${l.length > 1 ? `Watch all ${l.length} clips` : "Watch the clip"}</button>` : '<p class="hint">Nothing in this match.</p>' : "");
      $("dir").innerHTML = t === "A" ? `${E(club().name)} attacks${arrow}` : `<svg class="l" viewBox="0 0 24 24"><path d="${symbols.arrow}"/></svg>${E(m.opp)} attacks`; mapKey = ""; S.f?.paint();
    }
    $("tiles").onclick = e => { const b = e.target.closest("[data-k]"); if (!b) return; const w = b.dataset.v || S.team, other = w !== S.team; S.topic = b.dataset.k; S.team = w; S.live = false; $("liveB").setAttribute("aria-pressed", false); if (other && S.pick && team(S.pick) !== w) S.pick = null; other ? all() : team_(); $("tiles").querySelector(b.dataset.v ? `[data-k=${S.topic}][data-v=${w}]` : `.nm[data-k=${S.topic}]`).focus({ preventScroll:true }); };

    // ---- players: one number at a time, best first, as bars
    const COLS = [["m", "Distance", "m"], ["t", "Top speed", "km/h"], ["done", "Passes", ""], ["got", "Received", ""], ["won", "Balls won", ""], ["ball", "On the ball", "s"]];
    function table() {
      const k = S.sort, u = COLS.find(c => c[0] === k)[2], val = s => Array.isArray(s[k]) ? s[k].length : s[k], rows = ids(S.team).map(p => [p, val(nums(p))]).sort((a, b) => b[1] - a[1]), top = Math.max(.001, rows[0][1]);
      $("stats").innerHTML = COLS.map(([q, n]) => `<button data-s="${q}" aria-pressed="${q === k}">${n}</button>`).join("");
      $("statS").innerHTML = COLS.map(([q, n]) => `<option value="${q}" ${q === k ? "selected" : ""}>${n}</option>`).join(""); $("tab").className = S.team === "B" ? "b" : ""; $("tab").innerHTML = rows.map(([p, n]) => `<button data-p="${p}" class="${(S.pick ? p === S.pick : n === top) ? "on" : ""}" style="--h:${n / top}" aria-label="${E(name(p))}, ${n} ${u}"><em><b>${n && (k === "ball" || k === "t") ? n.toFixed(1) : n}${u && `<small>${u}</small>`}</b><i></i></em>${chip(p)}<span class="${nick(p) || no(p) === "GK" ? "" : "un"}">${E(name(p))}</span></button>`).join("");
    }
    $("statS").onchange = e => { S.sort = e.target.value; table(); };
    $("stats").onclick = e => { const b = e.target.closest("[data-s]"); if (b) { S.sort = b.dataset.s; table(); $("stats").querySelector("[aria-pressed=true]").focus({ preventScroll:true }); } };
    $("tab").onclick = e => { const p = e.target.closest("[data-p]"); if (p) { choose(p.dataset.p); if (S.pick && $("stage").getBoundingClientRect().top < -80) $("stage").scrollIntoView({ behavior:"smooth", block:"start" }); } };

    // ---- the pitch: black, one rounded outline that is also the edge of the picture
    mp.style.aspectRatio = `${L}/${W}`;
    const avg = {}; for (const F of D.frames) for (const p of F.p) { const a = avg[p[0]] = avg[p[0]] || [0, 0, 0]; a[0] += p[1]; a[1] += p[2]; a[2]++; }
    const heat = document.createElement("canvas"); heat.width = 198; heat.height = 118; let heatKey = "", mapKey = "";
    function warm(P) {
      const key = P || S.team, C = (P ? mine(P) : S.team === "A") ? [255, 255, 255] : [226, 90, 31]; if (key === heatKey) return; heatKey = key; const a = new Float32Array(198 * 118), R = P ? 12 : 9;
      for (const F of D.frames) for (const p of F.p) { if (P ? p[0] !== P : team(p[0]) !== S.team) continue; const cx = (p[1] / L + .5) * 198, cy = (p[2] / W + .5) * 118; for (let y = Math.max(0, Math.ceil(cy - R)); y < Math.min(118, cy + R); y++) for (let q = Math.max(0, Math.ceil(cx - R)); q < Math.min(198, cx + R); q++) { const d = ((q - cx) ** 2 + (y - cy) ** 2) / R / R; if (d < 1) a[y * 198 + q] += (1 - d) ** 2; } }
      const top = [...a].sort((m, n) => n - m)[Math.round(198 * 118 * .004)] || 1, x = heat.getContext("2d"), I = x.createImageData(198, 118);
      a.forEach((n, i) => { const t = Math.min(1, (n / top) ** .75); for (let c = 0; c < 3; c++) I.data[i * 4 + c] = C[c]; I.data[i * 4 + 3] = t * 215; }); x.putImageData(I, 0, 0);
    }
    function map(F, N, u) {
      if (mp.clientWidth < 40) return; const t = S.team, TC = t === "A" ? "#f2f2f2" : RED, T_ = S.live ? "live" : S.topic, P = S.pick, key = S.live ? "" : [T_, t, P, mp.clientWidth, fix.gone.length, JSON.stringify([fix.who, fix.nos])].join(); if (key && key === mapKey) return; mapKey = key; S.hits = [];
      const [x, w, h] = fit(mp), k = Math.min((w - 1.5) / L, (h - 1.5) / W), X = a => w / 2 + a * k, Y = b => h / 2 + b * k, box = (a, b, c, d) => x.strokeRect(X(a), Y(b), (c - a) * k, (d - b) * k), R = Math.max(10, Math.min(14, w / 48)), line = (a, b, c, lw) => { x.strokeStyle = c; x.lineWidth = lw; x.beginPath(); x.moveTo(X(a[0]), Y(a[1])); x.lineTo(X(b[0]), Y(b[1])); x.stroke(); };
      const pals = new Set([P]); if (P && T_ === "pass") for (const e of listOf("pass", t)) if (e.p === P || e.q === P) { pals.add(e.p); pals.add(e.q); }
      // a player: a solid circle on its own small black patch, so no line ever runs through a number. With one player chosen the others step back, their pass partners stay bright
      const puck = (id, a, b, r, act) => { const dim = P && !pals.has(id), c = dim ? "#66666d" : mine(id) ? "#ffffff" : RED, on = known(id); if (id === P) r *= 1.25; x.beginPath(); x.arc(X(a), Y(b), r + 3, 0, 7); x.fillStyle = "#000"; x.fill(); x.beginPath(); x.arc(X(a), Y(b), r - (on ? 0 : .8), 0, 7); if (on) { x.fillStyle = dim ? "#3a3a40" : c; x.fill(); } else { x.strokeStyle = c; x.lineWidth = id === P ? 2.4 : 1.6; x.stroke(); } x.fillStyle = on && !dim ? "#111" : dim && on ? "#a5a5ab" : c; x.font = `650 ${r * .96}px ${font}`; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(no(id), X(a), Y(b) + .5); S.hits.push([X(a), Y(b), r + 6, act || (() => choose(id))]); };
      const round = Math.min(18, w * .02 + 4), rim = () => { x.beginPath(); x.roundRect(X(-L / 2), Y(-W / 2), L * k, W * k, round); };
      x.save(); rim(); x.fillStyle = "#000"; x.fill(); x.clip();
      if (T_ === "run") { warm(P); x.drawImage(heat, X(-L / 2), Y(-W / 2), L * k, W * k); }
      if (T_ === "pos") thirds(t).forEach((n, i) => { const a = (i / 3 - .5) * L * dirOf(t), b = ((i + 1) / 3 - .5) * L * dirOf(t); x.fillStyle = `rgba(255,255,255,${n / 330})`; x.fillRect(X(Math.min(a, b)), Y(-W / 2), L / 3 * k, W * k); });
      x.restore(); x.strokeStyle = x.fillStyle = "#ffffff47"; x.lineWidth = 1.4; rim(); x.stroke(); x.beginPath(); x.moveTo(X(0), Y(-W / 2)); x.lineTo(X(0), Y(T_ === "pos" ? W * .34 : W / 2)); x.stroke(); x.beginPath(); x.arc(X(0), Y(0), 9.15 * k, 0, 7); x.stroke();
      for (const s of [-1, 1]) { const g = s * L / 2; for (const [d, e] of [[16.5, 20.16], [5.5, 9.16]]) { x.beginPath(); x.moveTo(X(g), Y(-e)); x.lineTo(X(g - s * d), Y(-e)); x.lineTo(X(g - s * d), Y(e)); x.lineTo(X(g), Y(e)); x.stroke(); } const q = .926, a = s > 0 ? Math.PI : 0; x.beginPath(); x.arc(X(g - s * 11), Y(0), 9.15 * k, a - q, a + q); x.stroke(); x.beginPath(); x.arc(X(g - s * 11), Y(0), 1.6, 0, 7); x.fill(); }
      const apart = l => { const q = l.map(p => [...p]), gap = (2 * R + 18) / k, lim = (R + 5) / k; for (let n = 0; n < 40; n++) for (let i = 0; i < q.length; i++) for (let j = 0; j < i; j++) { const a = q[i], b = q[j], dx = a[1] - b[1] || .01, dy = a[2] - b[2], d = Math.hypot(dx, dy); if (d < gap) { const m = (gap - d) / d / 2; a[1] += dx * m; a[2] += dy * m; b[1] -= dx * m; b[2] -= dy * m; } } for (const p of q) { p[1] = Math.max(lim - L / 2, Math.min(L / 2 - lim, p[1])); p[2] = Math.max(lim - W / 2, Math.min(W / 2 - lim, p[2])); } return q; };   // circles never cover each other
      x.lineCap = "round"; const spots = byId(apart(Object.keys(avg).filter(p => team(p) === t).map(p => [p, avg[p][0] / avg[p][2], avg[p][1] / avg[p][2]]))), place = p => spots[p].slice(1);
      if (T_ === "pos") thirds(t).forEach((n, i) => { x.fillStyle = TC; x.textAlign = "center"; x.textBaseline = "middle"; x.font = `700 ${Math.max(24, w / 15)}px ${font}`; x.fillText(n + "%", X(((i + .5) / 3 - .5) * L * dirOf(t)), Y(W * .42)); });
      else if (T_ === "pass") { const links = {}; for (const e of listOf("pass", t)) { const q = [e.p, e.q].sort().join("|"); links[q] = (links[q] || 0) + 1; } for (const q in links) { const [a, b] = q.split("|"); if (spots[a] && spots[b] && (!P || P === a || P === b)) line(place(a), place(b), TC, 1 + links[q] * 1.5); } for (const p in avg) if (team(p) === t) puck(p, ...place(p), R); }
      else if (T_ === "won" || T_ === "lost") for (const e of listOf(T_, t)) { if (!e.at) continue; const q = (R * 1.7 + 6) / k, ax = Math.max(q - L / 2, Math.min(L / 2 - q, e.at[1])), ay = Math.max(q - W / 2, Math.min(W / 2 - q, e.at[2])); x.strokeStyle = TC; x.lineWidth = 2; x.beginPath(); x.arc(X(ax), Y(ay), R * 1.7, 0, 7); x.stroke(); puck(T_ === "won" ? e.p : e.q, ax, ay, R * 1.1, () => jump(e.i)); }
      else if (T_ === "shape") { const pos = apart(shapes[t + 1].pos); for (const q of [0, 1]) { const s = hull(q ? pos : shapes[t + 0].pos); x.beginPath(); s.forEach((p, i) => i ? x.lineTo(X(p[1]), Y(p[2])) : x.moveTo(X(p[1]), Y(p[2]))); x.closePath(); x.lineJoin = "round"; if (q) { x.fillStyle = "#ffffff14"; x.fill(); } x.setLineDash(q ? [] : [6, 6]); x.strokeStyle = q ? TC : "#ffffff8c"; x.lineWidth = q ? 2 : 1.6; x.stroke(); x.setLineDash([]); } for (const [p, a, b] of pos) puck(p, a, b, R); }
      else if (T_ === "run") { if (P) puck(P, ...place(P), R); }
      else { const nx = byId((N || F).p); for (const p of [...F.p].sort((a, b) => (a[0] === P) - (b[0] === P))) { const q = nx[p[0]] || p; puck(p[0], mix(p[1], q[1], u), mix(p[2], q[2], u), R * .92); }
        if (F.ball) { const q = N && N.ball || F.ball; x.fillStyle = "#ffd23f"; x.strokeStyle = "#111"; x.lineWidth = 1.5; x.beginPath(); x.arc(X(mix(F.ball[0], q[0], u)), Y(mix(F.ball[1], q[1], u)), R * .46, 0, 7); x.fill(); x.stroke(); } }
    }
    mp.onclick = e => { const r = mp.getBoundingClientRect(), a = e.clientX - r.left, b = e.clientY - r.top, q = S.hits.filter(q => Math.hypot(q[0] - a, q[1] - b) < q[2]).sort((c, d) => Math.hypot(c[0] - a, c[1] - b) - Math.hypot(d[0] - a, d[1] - b))[0]; if (q) q[3](); };
    $("liveB").onclick = () => { S.live = !S.live; $("liveB").setAttribute("aria-pressed", S.live); mapKey = ""; S.f.paint(); };

    // ---- rings on the video
    function marks(F, N, u, f) {
      if (cv.clientWidth < 40) return; const [x, w, h] = fit(cv), Z = Math.max(.5, Math.min(1.15, w / 1100)), nx = byId((N || F).b), sp = byId(F.p), own = D.touch.filter(t => t[0] <= f).pop(), on = S.pick || (own && f - own[1] < 6 ? own[2] : null);
      S.spots = F.b.map(b => { const q = nx[b[0]] || b, [a, t, c, d] = [1, 2, 3, 4].map(i => mix(b[i], q[i], u) / 9999 * (i % 2 ? w : h)); return { id:b[0], x:(a + c) / 2, y:d, top:t, half:(c - a) / 2, r:Math.max(5, (d - t) * .36) }; }); if (!S.rings) return;
      for (const s of [...S.spots].sort((a, b) => (a.id === on) - (b.id === on) || a.y - b.y)) Rings.draw(x, s, { me:s.id === on, dim:S.pick && s.id !== on, dark:!mine(s.id), no:no(s.id), known:known(s.id), speed:kmh[s.id]?.[Math.round((f - D.first) / D.step)] ?? null, still:v.paused, id:s.id, S:Z, font, all:S.spots, box:[0, w, h] });
    }
    cv.onclick = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = S.spots.filter(s => Math.abs(s.x - x) < Math.max(16, s.r * 1.1) && y > s.top - 10 && y < s.y + 16).sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0]; s ? choose(s.id) : $("pp").click(); };
    function choose(p) { S.pick = S.pick === p ? null : p; if (S.pick) S.team = team(p); all(); }
    for (const id of ["mSide", "mTeam"]) $(id).onclick = e => { const b = e.target.closest("button"); if (!b || S.team === b.dataset.v) return; S.team = b.dataset.v; if (S.pick && team(S.pick) !== S.team) S.pick = null; all(); };
    $("ringB").onclick = () => { S.rings = !S.rings; $("ringB").setAttribute("aria-pressed", S.rings); S.f.paint(); };
    function all() { side(); team_(); table(); for (const id of ["mSide", "mTeam"]) for (const b of $(id).children) b.setAttribute("aria-pressed", b.dataset.v === S.team); }
    function frame(t) {
      const f = t * D.fps, g = Math.max(0, (f - D.first) / D.step), i = Math.min(D.frames.length - 1, Math.floor(g)), F = D.frames[i], N = D.frames[i + 1], u = N ? g - i : 0; bar(t); marks(F, N, u, f); map(F, N, u); if (S.pick) speed(t);
      document.querySelectorAll(".mo").forEach(r => { const e = raw[+r.dataset.i]; r.classList.toggle("on", f >= e.f - 12 && f < e.f + 24); });
      const r = S.reel; if (r && !v.seeking && f > r.list[r.n].f + 42) { if (++r.n < r.list.length) clip(); else { stopReel(); v.pause(); } }
    }
    S.f = Rings.follow(v, frame); S.size = () => { mapKey = ""; S.f.paint(); }; addEventListener("resize", S.size); v.onloadedmetadata = side;
    all(); S.f.paint(); if (R.at) { go(+R.at / D.fps - 1.2); v.play().catch(() => {}); }
  }
  function close() { turns++; if (!X) return; X.f?.stop(); if (X.v) { X.v.onplay = X.v.onpause = X.v.onloadedmetadata = null; X.v.pause(); } removeEventListener("keydown", X.keys); removeEventListener("resize", X.size); X = null; }
  return { page, open, close };
})();
