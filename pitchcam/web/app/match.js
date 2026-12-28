// The match page. Top: follow cam with player rings, the number bar, the pitch from above and the moments.
// Below: the full analysis of one team, everything visible at once, and one player at a time when a number is chosen.
// Data: shop/match11.json (whole match, made by ../match/build_app_match.py) plus the two-minute video and position files in ../watch.
// The coach's team is always white here and attacks to the right in the analysis; the other team has its own shirt colour.
// Orange is ours (buttons, the chosen thing): never a team, never something that went wrong.
const Match = (() => {
  let OPP = "#98989d", OPPc = [152, 152, 157];
  const INK = "#f2f2f2", WATCH = "../watch/", mix = (a, b, u) => a + (b - a) * u, team = p => p.startsWith("GK") ? p[2] : p[0], mine = p => team(p) === "A";
  let D = null, X = null, turns = 0;
  const load = () => D ? Promise.resolve(D) : fetch("shop/match11.json?v=107").then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => D = j);
  const CARDS = [["heat", "Heat map"], ["pass", "Passes"], ["with", "Shape with the ball"], ["without", "Shape without the ball"], ["won", "Balls won"], ["lost", "Balls lost"]];
  // Who is who: a player id is the team and the shirt number, "A40". "A?3" is somebody of team A whose number is not known at this moment.

  function page(T, m) {
    const [L, Q] = teams(m, T), [a, b] = scoreLR(m), side = (t, c) => `<div class="${c}">${HK.crest(t.n, t.k, 44)}<b>${E(t.n)}</b></div>`;
    const duo = `<button data-v="A" aria-pressed="true">${E(club().name)}</button><button class="b" data-v="B" aria-pressed="false">${E(m.opp)}</button>`;
    return `<header class="mTop"><a class="txt" href="${R.fan ? "#club/" + T.id : `#t/${T.id}/matches`}">${R.fan ? "Club page" : "All matches"}</a>
        <div class="mScore">${side(L, "l")}<button id="mEdit" aria-label="Edit score"><strong>${a}</strong><i></i><strong>${b}</strong></button>${side(Q, "r")}</div>
        <p>${[HK.fmtDate(m.at), m.comp].filter(Boolean).map(E).join(", ")}</p><div class="act"><button class="btn" id="mShare">Share</button><a class="btn" id="mDown" download>Download</a></div></header>
      <section class="watchRow"><div class="stage" id="stage"><div class="pic"><video id="gv" playsinline preload="auto"></video><canvas id="gm" aria-label="Players. Click one to see only that player."></canvas><img class="wm" src="hauk-wordmark.svg" alt=""><button id="reel" hidden></button><div class="v3" id="mode3"><button aria-pressed="true">Video</button><button aria-pressed="false">3D</button></div>
            <div class="cams" id="cams" hidden>${[["tv", "Sideline"], ["above", "Above"], ["goal", "Goal"], ["eyes", "Player's view"]].map(([k, n]) => `<button data-c="${k}" aria-pressed="${k === "tv"}">${n}</button>`).join("")}<button id="shapeB" aria-pressed="false">Team shape</button></div><p class="wait3" id="wait3" hidden>Loading 3D</p></div>
          <div class="mBar"><button class="pp" id="pp" aria-label="Play"></button><span id="tm">0:00</span><div class="line" id="trk"><canvas id="band"></canvas><i id="fill"></i><div id="mks"></div></div>
            <button class="tool" id="slow" aria-label="Playback speed">1×</button><button class="tool" id="ringB" aria-pressed="true">Rings</button><button class="tool" id="full" aria-label="Full screen"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg></button></div>
          <div class="mTabs" id="mTabs" role="group" aria-label="Parts of this match">${[["watch", "Watch"], ["team", "Team"], ["players", "Players"]].map(([k, n]) => `<button data-t="${k}" aria-pressed="${k === "watch"}">${n}</button>`).join("")}</div>
          <div class="both" id="nums"></div></div>
        <aside class="side"><canvas id="lp" aria-label="The pitch from above, at this moment"></canvas><div class="in"><div id="side" aria-live="polite"></div></div></aside></section>
      <section class="ana" id="ana"><div class="anaBar"><div class="duo" id="mSide">${duo}</div><div id="nums2"></div></div>
        <div class="prof" id="prof" hidden></div>
        <div id="tm2">
        <section class="poss"><header><h3>Possession</h3><p>One shape is one spell on the ball. Longer spell, bigger shape. Tap to watch</p></header>
          <div class="split" id="split"></div><canvas id="fl" aria-label="Every spell on the ball, first half and second half"></canvas>
          <div class="cards"><figure><header><h3>Possession by third</h3><p id="p_zone"></p></header><canvas id="c_zone"></canvas><div class="facts" id="f_zone"></div></figure>
            <figure><header><h3>Longest spells</h3><p>Tap one to watch it</p></header><div class="spells" id="spells"></div><div class="facts" id="f_spell"></div></figure></div></section>
        <div id="tiles"></div>
        <div class="cards maps">${CARDS.map(([k, n]) => `<figure><header><h3>${n}</h3><p id="p_${k}"></p></header><canvas id="c_${k}"></canvas><div class="facts" id="f_${k}"></div></figure>`).join("")}</div></div></section>
      <section class="squadT"><div class="hd3"><h2>Players</h2><select id="statS" aria-label="Show"></select><div class="picks" id="stats"></div></div><div id="tab"></div></section>
      <footer>Demo. The video is a real match we filmed on 11 December with our first prototype. The numbers come from its automatic tracking, a test version: it misses many passes and puts a question mark on a player when it is not sure of the shirt number. In 3D the places and speeds are measured; how arms and legs move and how high the ball is are drawn, not measured. Shirt numbers are read from the video. Score, team names and player names are samples.</footer>`;
  }

  // The match is stored in two-minute files. This makes them behave like one video, and holds the player positions that belong to each file.
  function film(v, ready, named) {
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
    const whoIs = (s, f) => { const w = D.who[s] || [], id = D.slots[s]; if (id.startsWith("GK")) return id; for (let j = 0; j < w.length; j += 3) if (w[j] <= f && f <= w[j + 1]) return w[j + 2]; return named?.(s, f) || id[0] + "?" + id.slice(1); };
    const slotOf = (id, f) => { if (id.includes("?")) return D.slots.indexOf(id.replace("?", "")); for (let s = 0; s < D.slots.length; s++) if (D.slots[s] !== "REF" && whoIs(s, f) === id) return s; return -1; };
    function snap(t) {      // everything about one moment: boxes in the picture (0..1), positions in metres, ball, speeds
      const n = find(t), c = got.get(n); if (!c) { fetchData(n); return null; } const f = Math.max(0, Math.min(c.n - 1, (t - parts[n].a) * D.fps)); if (c.n - f < 900) fetchData(n + 1);
      const [x0, y0, w] = c.path.slice(Math.round(f) * 3, Math.round(f) * 3 + 3), h = w * 9 / 16, box = [], pos = [];
      const g = Math.round(t * D.fps); for (const [s, l] of c.T) { if (!D.slots[s] || D.slots[s] === "REF") continue; const id = whoIs(s, g); const q = at(l, f, 6); if (q && q[4] < .5) box.push([id, (q[0] - x0) / w, (q[1] - y0) / h, (q[2] - x0) / w, (q[3] - y0) / h]); }
      for (const [s, l] of c.P) { if (!D.slots[s] || D.slots[s] === "REF") continue; const id = whoIs(s, g); const q = at(l, f, 9); if (q) pos.push([id, q[0], q[1]]); }
      const speed = p => { const l = c.P.get(slotOf(p, g)), a = l && at(l, Math.max(0, f - 15), 6), b = l && at(l, Math.min(c.n - 1, f + 15), 6), k = a && b && !a[2] && !b[2] ? Math.hypot(a[0] - b[0], a[1] - b[1]) * 3.6 : null; return k != null && k < 32 ? k : null; };
      return { box, pos, ball:at(c.B, f, 9), speed, turn:D.turn[parts[n].h] };
    }
    // one player at time t, evened out over 0.8 s so the 3D figures run smoothly: position in metres and speed in m/s
    const WIN = [-12, -8, -4, 0, 4, 8, 12].map(d => [d, Math.exp(-d * d / 98)]);
    function where(s, t) {   // s: tracking slot
      const n = find(t), c = got.get(n); if (!c) { fetchData(n); return null; } const l = c.P.get(s); if (!l) return null; const f = (t - parts[n].a) * D.fps, q = []; let w = 0, x = 0, y = 0, dm = 0; if (c.n - f < 900) fetchData(n + 1);
      for (const [d, k] of WIN) { const p = at(l, Math.max(0, Math.min(c.n - 1, f + d)), 9); if (p) { q.push([d, k, p]); w += k; x += k * p[0]; y += k * p[1]; dm += k * d; } } if (!w) return null; x /= w; y /= w; dm /= w;
      let vx = 0, vy = 0, z = 0; for (const [d, k, p] of q) { vx += k * (d - dm) * (p[0] - x); vy += k * (d - dm) * (p[1] - y); z += k * (d - dm) ** 2; } if (z) { vx *= D.fps / z; vy *= D.fps / z; } return { x, y, vx, vy };
    }
    function ballAt(t) { const n = find(t), c = got.get(n); if (!c) return null; const f = (t - parts[n].a) * D.fps, q = [-4, 0, 4].map(d => at(c.B, f + d, 9)).filter(Boolean); return q.length ? [q.reduce((s, p) => s + p[0], 0) / q.length, q.reduce((s, p) => s + p[1], 0) / q.length] : null; }
    return { len, parts, snap, whoIs, slotOf, where, ballAt, now:() => (parts[i]?.a || 0) + (want ?? v.currentTime), base:() => parts[i]?.a || 0, get file() { return parts[i]?.src; }, go(t, play) { t = Math.max(0, Math.min(len - .2, t)); const n = find(t); part(n, t - parts[n].a, play || !v.paused); } };
  }

  async function open(T, m) {
    close(); const turn = turns; let bad = false; try { await load(); } catch { bad = true; } if (turn !== turns) return;   // the coach may have left while the numbers were loading
    const v = $("gv"), cv = $("gm"), lp = $("lp"), phone = matchMedia("(max-width:760px)"); if (!v || !cv) return; $("main").dataset.tab = "watch";
    if (bad) { $("side").innerHTML = '<p class="hint">This match could not be loaded. Check the internet and open the page again.</p>'; return; }
    OPPc = Rings.ink(D.kit?.B); OPP = `rgb(${OPPc})`; $("main").style.setProperty("--opp", OPP);
    const font = getComputedStyle(document.body).fontFamily, [L, W] = D.size, CV = "#c_";
    if (m.fix?.v !== 3) m.fix = { v:3, gone:[], who:{}, names:{}, seg:[] };   // seg: stretches where a person said who the question mark is
    const fix = m.fix, S = X = { v, pick:null, team:"A", sort:"m", kind:"all", rings:true, reel:null, many:12, spots:[], open:null, edit:false, naming:false };
    const F = S.film = film(v, () => S.f?.paint(), (s, f) => fix.seg.find(q => q[0] === s && q[1] <= f && f <= q[2])?.[3]);
    const known = p => !p.includes("?"), no = p => p.startsWith("GK") ? "GK" : known(p) ? p.slice(1) : "?", ids = t => Object.keys(D.players).filter(p => team(p) === t).sort((a, b) => b.startsWith("GK") - a.startsWith("GK") || no(a) - no(b));
    const nick = p => R.fan || !known(p) ? "" : fix.names[p] || (mine(p) && T.squad?.find(s => String(s.no) === no(p))?.n) || "", name = p => nick(p) || (no(p) === "GK" ? "Goalkeeper" : known(p) ? "Number " + no(p) : "Number not read"), keep = () => HK.save();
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
    const show = () => { const p = cv.parentNode; if (phone.matches) { if (p.getBoundingClientRect().top < 0) p.scrollIntoView({ behavior:"smooth", block:"start" }); } else if (p.getBoundingClientRect().top < -60 || innerWidth < 900) p.scrollIntoView({ behavior:"smooth", block:"start" }); };
    // on a phone the page is three short pages under the video: Watch, Team and Players
    const toTab = k => { $("main").dataset.tab = k; for (const b of $("mTabs").children) b.setAttribute("aria-pressed", b.dataset.t === k); S.size(); bar($("nums"), ["A", "B"]); bar($("nums2"), [S.team]); };
    const toAna = () => { if (!phone.matches) return $("ana").scrollIntoView({ behavior:"smooth", block:"start" }); toTab("team"); scrollBy(0, $("ana").getBoundingClientRect().top - 68); };
    $("mTabs").onclick = e => { const k = e.target.dataset.t; if (!k) return; const stuck = $("mTabs").getBoundingClientRect().top < 10; toTab(k); if (stuck) scrollBy(0, k === "watch" ? document.querySelector(".mTop").getBoundingClientRect().bottom : document.querySelector(k === "team" ? ".ana" : ".squadT").getBoundingClientRect().top - 68); };

    // ---- what happened, with the coach's corrections: every number on this page is counted from this list
    const raw = D.events.map(([f, k, p, q, d, x, y, x2, y2], i) => ({ i, k, p, q, d, t:f / D.fps, a:k === "pass" ? [x, y] : null, at:k === "pass" ? [x2, y2] : [x, y], n:{ pass:"Pass", won:"Ball won", shot:"Shot" }[k] }));
    const whoNow = (p, t) => p && !known(p) ? F.whoIs(F.slotOf(p, 0), Math.round(t * D.fps)) : p, events = () => raw.filter(e => !fix.gone.includes(e.i)).map(e => ({ ...e, p:fix.who[e.i] || whoNow(e.p, e.t), q:whoNow(e.q, e.t) }));
    const list = (k, t, P) => events().filter(e => k === "lost" ? e.k === "won" && team(e.q) === t && (!P || e.q === P) : e.k === k && team(e.p) === t && (!P || e.p === P || (k === "pass" && e.q === P)));
    const chips = e => e.k === "shot" ? `<span class="hop"><s></s><s></s>${chip(e.p)}</span>` : `<span class="hop">${chip(e.k === "pass" ? e.p : e.q)}${arrow}${chip(e.k === "pass" ? e.q : e.p)}</span>`;   // whoever has the ball afterwards is always in the last column
    function play(l, title) { if (!l.length) return; S.reel = { list:l, title, n:0 }; clip(); show(); }
    function clip() { const r = S.reel, e = r.list[r.n]; F.go(e.t - 3, true); $("reel").hidden = false; $("reel").textContent = `${r.title}, ${r.n + 1} of ${r.list.length}. Stop`; }
    function stopReel() { S.reel = null; $("reel").hidden = true; } $("reel").onclick = () => { stopReel(); v.pause(); };
    const jump = i => { stopReel(); F.go(raw[i].t - 3, true); show(); };

    // ---- the number bar: every shirt that was read in this match, substitutes too
    const bar = (el, l) => { const was = [...el.children].map(n => n.scrollLeft); el.innerHTML = l.map(t => `<div class="nums" style="--n:${ids(t).length}">` + ids(t).map(p => `<button data-p="${p}" class="${p === S.pick ? "on" : ""}" aria-pressed="${p === S.pick}" aria-label="${E(name(p))}">${chip(p)}</button>`).join("") + "</div>").join(""); [...el.children].forEach((n, i) => { n.scrollLeft = was[i] || 0; const b = n.querySelector(".on"); if (b && (b.offsetLeft < n.scrollLeft + 16 || b.offsetLeft + 44 > n.scrollLeft + n.clientWidth - 16)) n.scrollLeft = b.offsetLeft - n.clientWidth / 2 + 22; }); };   // on a phone the row can be swiped: it stays where it was, and the chosen player is in sight
    const pickOn = e => { const b = e.target.closest("[data-p]"); if (b) choose(b.dataset.p); }; $("nums").onclick = $("nums2").onclick = pickOn;
    function choose(p) { S.pick = S.pick === p ? null : p; S.naming = false; if (S.pick) { S.team = team(p); if (!known(p)) v.pause(); } all(); }

    // ---- under the small pitch: the moments, or the chosen player
    const KINDS = { all:"All moments", shot:"Shots", won:"Balls won", lost:"Balls lost", pass:"Passes" }, kind = e => e.k === "won" && !mine(e.p) ? "lost" : e.k, what = e => kind(e) === "lost" ? "Ball lost" : e.n;   // seen from the coach's team
    const moment = e => { const o = S.edit && S.open === e.i; const l = ids(team(e.p)); if (!l.includes(e.p)) l.unshift(e.p); return `<div class="mo" data-i="${e.i}"><button class="see" aria-label="${clock(e.t)} ${what(e)}"><time>${clock(e.t)}</time><b>${what(e)}</b>${chips(e)}</button>${o ? `<div class="corr"><select aria-label="Who was it?">${l.map(p => `<option value="${p}" ${p === e.p ? "selected" : ""}>${E(name(p))}</option>`).join("")}</select><button class="btn" data-del>Did not happen</button></div>` : ""}</div>`; };
    function side() {
      const el = $("side"), P = S.pick; $("main").classList.toggle("picked", !!P); el.className = P ? known(P) ? "one" : "one naming" : S.edit ? "edit" : "";
      if (!P) {
        const l = events().filter(e => S.kind === "all" || kind(e) === S.kind);
        el.innerHTML = `<div class="hd"><select id="kind" aria-label="Which moments">${Object.entries(KINDS).map(([k, n]) => `<option value="${k}" ${k === S.kind ? "selected" : ""}>${n}</option>`).join("")}</select>${R.fan ? "" : `<button class="btn sm" id="editB" aria-pressed="${S.edit}">${S.edit ? "Done" : "Edit"}</button>`}</div><div class="list">${(phone.matches ? l.slice(0, S.many) : l).map(moment).join("")}</div>${phone.matches && l.length > S.many ? `<button class="btn wide" id="moreB">Show more</button>` : ""}`;
        if ($("moreB")) $("moreB").onclick = () => { S.many += 20; side(); };
        $("kind").onchange = e => { S.kind = e.target.value; S.many = 12; side(); }; if ($("editB")) $("editB").onclick = () => { S.edit = !S.edit; S.open = null; side(); }; return;
      }
      const X = '<button class="round x" id="px" aria-label="Close player"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button>';
      if (!known(P)) {     // the camera did not read this shirt here: a person can say who it is, for this moment and 15 seconds around it: later the box may be on somebody else
        const f = Math.round(F.now() * D.fps), s = F.slotOf(P, f), on = D.slots.map((_, i) => F.whoIs(i, f)), free = ids(team(P)).filter(p => p !== "GK" + team(P) && !on.includes(p));
        el.innerHTML = `<div class="who">${chip(P)}<div><b>Who is this?</b><small>${E(mine(P) ? club().name : m.opp)}</small></div>${X}</div><p class="hint">The camera did not read this shirt here.${R.fan ? "" : " Tap the number if you know it."}</p>${R.fan ? "" : `<div class="pickNo">${free.map(p => `<button data-who="${p}">${chip(p)}<span>${E(nick(p))}</span></button>`).join("")}</div>`}`;
        $("px").onclick = () => choose(P); el.querySelectorAll("[data-who]").forEach(b => b.onclick = () => { const w = D.who[s], end = D.halves.find(h => f < h[1]); let a = Math.max(end[0], f - 15 * D.fps), z = Math.min(end[1], f + 15 * D.fps); for (let j = 0; j < w.length; j += 3) { if (w[j + 1] < f) a = Math.max(a, w[j + 1] + 1); if (w[j] > f) z = Math.min(z, w[j] - 1); } fix.seg.push([s, a, z, b.dataset.who]); keep(); S.pick = b.dataset.who; all(); toast("Saved for this moment"); }); return;
      }
      const q = facts1(P), own = q.own, num = ([n, t, u = ""]) => `<div><b>${n}${u && `<small>${u}</small>`}</b><span>${t}</span></div>`;
      el.innerHTML = `<div class="who">${chip(P)}<div><b>${E(name(P))}</b><small>${E(mine(P) ? club().name : m.opp)}</small></div>${X}</div><div class="six">${[q.km, q.fast, q.ball, q.pass, q.won, q.lost].map(num).join("")}</div>
        <div class="list">${own.map(moment).join("") || '<p class="hint">No moments with the ball were found for this player.</p>'}</div><div class="duoB"><button class="btn main wide" id="toProf">Full profile</button>${own.length ? `<button class="btn wide" id="ownB">Watch ${own.length === 1 ? "the moment" : `all ${own.length}`}</button>` : ""}</div>`;
      $("px").onclick = () => choose(P); $("toProf").onclick = toAna; if ($("ownB")) $("ownB").onclick = () => play(own, name(P));
    }
    // the numbers of one player, each as [value, label, unit]. Counted over the time the shirt number was known
    function facts1(P) {
      const Q = D.players[P], ev = events(), own = ev.filter(e => e.p === P || e.q === P), n = f => own.filter(f).length;
      return { own, sec:Q.sec, km:[(Q.m / 1000).toFixed(1), "Distance", "km"], rate:[Q.sec ? Math.round(Q.m / Q.sec * 60) : 0, "Distance per minute", "m"], fast:[Q.runs.length, "Fast runs"], ball:[Math.round(Q.ball), "On the ball", "s"], pass:[n(e => e.k === "pass" && e.p === P), "Passes"], got:[n(e => e.k === "pass" && e.q === P), "Received"], won:[n(e => e.k === "won" && e.p === P), "Balls won"], lost:[n(e => e.k === "won" && e.q === P), "Balls lost"] };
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
      // one dot per 3 x 3 m: the bigger, the longer somebody was there
      return pitch(canvas, (x, A, B, k) => { const cw = L / GX, ch = W / GY, r = Math.min(cw, ch) * k * .47; x.fillStyle = `rgb(${C})`; o.forEach((n, i) => { const q = t === "A" ? i : o.length - 1 - i, u = Math.min(1, n / top); if (u < .02) return; x.globalAlpha = .35 + .65 * u; x.beginPath(); x.arc(A(-L / 2 + (q % GX + .5) * cw), B(-W / 2 + (Math.floor(q / GX) + .5) * ch), Math.max(.8, r * Math.sqrt(u)), 0, 7); x.fill(); }); x.globalAlpha = 1; });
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
    function thirds(t, o) { const th = [0, 0, 0]; let s = 0; o.forEach((n, i) => { const a = Math.floor((i % GX) / GX * 3); th[t === "A" ? a : 2 - a] += n; s += n; }); return th.map(q => pc(q, s)); }
    function heat(t) { const o = heatOf([t + "?", ...ids(t).filter(p => !p.startsWith("GK"))]), h = thirds(t, o); heatOn($("c_heat"), t, o); facts("heat", [[h[0], "Own third"], [h[1], "Middle"], [h[2], "Attacking third"]]); }
    // arrows on a pitch, each one opens its moment. l: [from, to, strong, what happens on a tap]
    function arrows(c, t, l) {
      const g = pitch(c), { x } = g, C = t === "A" ? "#fff" : OPP, s = t === "A" ? 1 : -1;
      for (const [f, to, strong, act] of [...l].sort((a, b) => a[2] - b[2])) { const a = [g.A(f[0] * s), g.B(f[1] * s)], b = [g.A(to[0] * s), g.B(to[1] * s)], n = Math.atan2(b[1] - a[1], b[0] - a[0]); x.globalAlpha = strong ? .95 : .42; x.strokeStyle = x.fillStyle = C; x.lineWidth = 1.7; x.beginPath(); x.moveTo(...a); x.lineTo(b[0] - Math.cos(n) * 5, b[1] - Math.sin(n) * 5); x.stroke(); x.beginPath(); x.moveTo(...b); x.lineTo(b[0] - Math.cos(n - .42) * 9, b[1] - Math.sin(n - .42) * 9); x.lineTo(b[0] - Math.cos(n + .42) * 9, b[1] - Math.sin(n + .42) * 9); x.fill(); c.hits.push([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 14, act], [...b, 12, act]); }
      x.globalAlpha = 1;
    }
    const mean = l => l.length ? Math.round(l.reduce((s, e) => s + e.d, 0) / l.length) : 0, forward = (l, t) => pc(l.filter(e => ahead(e.at[0] - e.a[0], t) > 0).length, l.length);
    function passes(t) { const l = list("pass", t); arrows($("c_pass"), t, l.map(e => [e.a, e.at, ahead(e.at[0] - e.a[0], t) > 0, () => jump(e.i)])); facts("pass", [[l.length, "Passes"], [mean(l) + " m", "Average length"], [forward(l, t), "Forward"]]); }
    function shape(k, t) {
      const q = D.shape[t + (k === "with" ? 1 : 0)], g = pitch($("c_" + k)), { x } = g, C = t === "A" ? "#fff" : OPP, s = t === "A" ? 1 : -1, l = q.pos.map(p => [p[0] * s, p[1] * s]), rows = []; let i = 0; for (const n of q.lines) { rows.push(l.slice(i, i + n).sort((a, b) => a[1] - b[1])); i += n; }
      x.strokeStyle = C; for (const r of rows) { x.lineWidth = 2; x.beginPath(); r.forEach((p, n) => n ? x.lineTo(g.A(p[0]), g.B(p[1])) : x.moveTo(g.A(p[0]), g.B(p[1]))); x.stroke(); } for (const p of l) { const r = Math.max(6, g.w / 62); x.beginPath(); x.arc(g.A(p[0]), g.B(p[1]), r + 3, 0, 7); x.fillStyle = "#000"; x.fill(); x.beginPath(); x.arc(g.A(p[0]), g.B(p[1]), r, 0, 7); x.fillStyle = C; x.fill(); }
      $("p_" + k).textContent = q.lines.join("-"); facts(k, [[q.wid + " m", "Wide"], [q.len + " m", "Long"], [q.back + " m", "Back line to own goal"]]);
    }
    function dots(c, t, l) {     // [place, full or open, what happens on a tap]
      const g = pitch(c), { x } = g, C = t === "A" ? "#fff" : OPP, s = t === "A" ? 1 : -1, r = Math.max(5, g.w / 85);
      for (const [p, full, act] of l) { const a = g.A(p[0] * s), b = g.B(p[1] * s); x.beginPath(); x.arc(a, b, r, 0, 7); x.lineWidth = 2; x.strokeStyle = C; x.fillStyle = full ? C : "#000"; x.fill(); if (!full) x.stroke(); c.hits.push([a, b, r + 9, act]); }
    }
    function balls(k, t) { const l = list(k, t); dots($("c_" + k), t, l.map(e => [e.at, k === "won", () => jump(e.i)])); const f = l.map(e => ahead(e.at[0], t)), own = f.filter(a => a < -L / 6).length, up = f.filter(a => a > L / 6).length; facts(k, [[own, "Own third"], [l.length - own - up, "Middle"], [up, "Attacking third"]]); }
    // possession. A spell: one team keeps the ball, as the build script cut it
    const spells = []; for (let i = 0; i < D.spells.length; i += 3) spells.push({ a:D.spells[i] / D.fps, s:(D.spells[i + 1] - D.spells[i]) / D.fps, t:D.spells[i + 2] });
    const watchAt = t => { stopReel(); F.go(Math.max(0, t - 1), true); show(); }, inkOf = t => t === "A" ? INK : OPP, share = t => Math.round((t === "A" ? 1 : -1) * D.share.A / (D.share.A + D.share.B) * 100 + (t === "A" ? 0 : 100));
    function flow() {
      wave(); if ($("fl").clientWidth < 40) return;   // not on the screen now
      const c = $("fl"), rows = c.clientWidth < 620 ? 4 : 2; c.style.height = rows * 92 + "px"; const [x, w] = fit(c), H = 92, mid = 32, top = Math.max(12, [...spells].sort((a, b) => b.s - a.s)[3]?.s || 12); c.hits = [];
      const cut = D.halves.flatMap(([a, b]) => { const n = rows / 2, d = (b - a) / D.fps / n; return Array.from({ length:n }, (_, i) => [a / D.fps + i * d, d]); }); x.font = `500 13px ${font}`; x.textBaseline = "alphabetic";
      cut.forEach(([a, d], n) => {
        const y = n * H + mid, k = w / d; x.fillStyle = "#2c2c30"; x.beginPath(); x.roundRect(0, y - 1, d * k, 2, 1); x.fill();
        for (const q of spells) { if (q.a < a || q.a >= a + d) continue; const X = (q.a - a) * k, W2 = Math.max(3, q.s * k - 1), h = 7 + 55 * Math.min(1, q.s / top); x.fillStyle = "#0c0c0d"; x.fillRect(X - 1, y - 1, W2 + 2, 2); x.fillStyle = inkOf(q.t); x.beginPath(); x.roundRect(X, y - h / 2, W2, h, Math.min(W2 / 2, 9)); x.fill(); c.hits.push([X, X + W2, n, q.a]); }
        x.fillStyle = "#98989d"; const half = D.halves[1][0] / D.fps, from = a >= half - .5 ? half : 0, every = 5 * 60; for (let m2 = Math.ceil((a - from - .5) / every) * every; m2 <= a - from + d; m2 += every) { const X = (m2 - (a - from)) * k; if (X > d * k - 26) break; x.textAlign = "left"; x.fillText(m2 ? m2 / 60 + "'" : from ? "Second half" : "First half", X, n * H + 82); }
      });
      c.onclick = e => { const r = c.getBoundingClientRect(), X = e.clientX - r.left, n = Math.min(rows - 1, Math.floor((e.clientY - r.top) / H)), q = c.hits.filter(q => q[2] === n).map(q => [Math.max(q[0] - X, X - q[1], 0), q[3]]).sort((a, b) => a[0] - b[0])[0]; if (q && q[0] < 24) watchAt(q[1]); };
    }
    function wave() {   // the play bar: who had more of the ball in each small piece, and how much
      const b = $("band"), [z, bw, bh] = fit(b), N = Math.max(20, Math.floor(bw / 5)), per = F.len / N, sum = Array.from({ length:N }, () => ({ A:0, B:0 })); for (const q of spells) for (let i = Math.floor(q.a / per); i <= Math.min(N - 1, Math.floor((q.a + q.s) / per)); i++) sum[i][q.t] += Math.max(0, Math.min(q.a + q.s, (i + 1) * per) - Math.max(q.a, i * per));
      sum.forEach((q, i) => { const m2 = Math.max(q.A, q.B), h = 3 + 13 * Math.min(1, m2 / per); z.fillStyle = m2 < .4 ? "#3a3a3f" : q.A >= q.B ? "#d9d9dc" : OPP; z.beginPath(); z.roundRect(i * bw / N, (bh - h) / 2, bw / N - 2, h, 1.5); z.fill(); });
    }
    function poss(t) {
      const l = spells.filter(q => q.t === t), best = [...l].sort((a, b) => b.s - a.s).slice(0, 6), long = best[0]?.s || 1, o = t === "A" ? "B" : "A", C = inkOf(t), O = inkOf(o), z = [0, 1, 2].map(i => { const k = t === "A" ? i : 2 - i, a = D.zones[t][k], b = D.zones[o][k]; return a / (a + b || 1); });
      $("split").innerHTML = `<b>${share("A")}<small>%</small></b><i style="flex:${share("A")}"></i><i class="b" style="flex:${share("B")}"></i><b class="b">${share("B")}<small>%</small></b>`;
      const nx = 12, ny = 24; pitch($("c_zone"), (x, A, B, k) => { const cw = L / 3 / nx, ch = W / ny, r = Math.min(cw, ch) * k * .33; z.forEach((u, i) => { for (let a = 0; a < nx; a++) for (let b = 0; b < ny; b++) { const n = b * nx + a; x.fillStyle = n < u * nx * ny ? C : O; x.globalAlpha = n < u * nx * ny ? 1 : .32; x.beginPath(); x.arc(A(-L / 2 + (i * nx + a + .5) * cw), B(W / 2 - (b + .5) * ch), r, 0, 7); x.fill(); } }); x.globalAlpha = 1; });
      $("p_zone").textContent = "Share of the ball"; facts("zone", z.map((u, i) => [Math.round(u * 100) + "%", ["Own third", "Middle", "Attacking third"][i]]));
      $("spells").className = "spells" + (t === "B" ? " b" : ""); $("spells").innerHTML = best.map(q => `<button data-t="${q.a}" aria-label="Watch ${Math.round(q.s)} seconds from ${clock(q.a)}"><time>${clock(q.a)}</time><em><i style="width:${q.s / long * 100}%"></i></em><b>${Math.round(q.s)}<small>s</small></b></button>`).join(""); $("spells").onclick = e => { const b = e.target.closest("button"); if (b) watchAt(+b.dataset.t); };
      facts("spell", [[l.length, "Spells"], [Math.round(l.reduce((s, q) => s + q.s, 0) / (l.length || 1)) + " s", "Average"], [l.filter(q => q.s >= 10).length, "10 s or longer"]]);
    }
    function tiles() {
      const km = t => (ids(t).reduce((s, p) => s + D.players[p].m, D.rest[t].m) / 1000).toFixed(0), n = (k, t) => list(k, t).length, sa = n("shot", "A"), sb = n("shot", "B"), few = m.score && (sa < m.score[0] || sb < m.score[1]);   // fewer shots than goals: the tracking missed some, so do not show it
      $("tiles").innerHTML = [["Passes", n("pass", "A"), n("pass", "B")], ["Balls won", n("won", "A"), n("won", "B")], few ? ["Back line to own goal", D.shape.A1.back, D.shape.B1.back, "m"] : ["Shots", sa, sb], ["Distance", km("A"), km("B"), "km"], ["Width with the ball", D.shape.A1.wid, D.shape.B1.wid, "m"], ["Length with the ball", D.shape.A1.len, D.shape.B1.len, "m"]].map(([t, a, b, u = ""]) => { const q = z => `${z}${u && `<small>${u}</small>`}`; return `<div><b>${q(a)}</b><span>${t}</span><b class="b">${q(b)}</b><em><i style="flex:${+a || .01}"></i><i class="b" style="flex:${+b || .01}"></i></em></div>`; }).join("");
    }
    function ana() {
      const t = S.team, P = S.pick && known(S.pick) ? S.pick : null; $("tm2").hidden = !!P; $("prof").hidden = !P; if (P) return profile(P); if ($("c_heat").clientWidth < 40) return;
      poss(t); heat(t); passes(t); shape("with", t); shape("without", t); balls("won", t); balls("lost", t); for (const k of ["heat", "pass", "won", "lost"]) $("p_" + k).textContent = "Whole team";
    }

    // ---- one player, everything in one place. All of it is counted while the number was known
    function profile(P) {
      const el = $("prof"), t = team(P), Q = D.players[P], q = facts1(P), mates = ids(t), top = k => Math.max(.001, ...mates.map(p => parseFloat(facts1(p)[k][0]))), len = D.halves[1][1] / D.fps, own = q.own, made = own.filter(e => e.k === "pass" && e.p === P), got = own.filter(e => e.k === "pass" && e.q === P), won = own.filter(e => e.k === "won" && e.p === P), lost = own.filter(e => e.k === "won" && e.q === P);
      const KEYS = ["km", "rate", "fast", "ball", "pass", "got", "won", "lost"], tile = k => { const [n, l, u = ""] = q[k]; return `<div><span>${l}</span><b>${n}${u && `<small>${u}</small>`}</b><em><i style="width:${Math.max(1.5, parseFloat(n) / top(k) * 100)}%"></i></em></div>`; }, fact = l => `<div class="facts">${l.map(([n, w]) => `<div><b>${n}</b><span>${w}</span></div>`).join("")}</div>`;
      const fig = (k, h, p, f) => `<figure><header><h3>${h}</h3><p>${p}</p></header><canvas id="q_${k}"></canvas>${fact(f)}</figure>`, H = thirds(t, heatOf([P])), zs = Q.zone.reduce((a, b) => a + b, 0), Z = ["Walking", "Jogging", "Running", "Fast"], KM = ["under 7", "7 to 14", "14 to 20", "over 20"], best = Math.max(0, ...Q.runs.map(r => r[5]));
      const pals = new Map(), add = (p, k) => { if (!p) return; const o = pals.get(p) || { to:0, from:0 }; o[k]++; pals.set(p, o); }; made.forEach(e => add(e.q, "to")); got.forEach(e => add(e.p, "from")); const known2 = [...pals].filter(([p]) => known(p)).sort((a, b) => b[1].to + b[1].from - a[1].to - a[1].from), most = Math.max(1, ...known2.map(([, o]) => Math.max(o.to, o.from)));
      el.className = "prof" + (t === "B" ? " b" : ""); el.innerHTML = `<div class="pHead"><span class="big n${no(P).length}">${E(no(P))}</span><div><h2>${E(name(P))}</h2><p>${E(mine(P) ? club().name : m.opp)}. Followed for ${Math.round(q.sec / 60)} of ${Math.round(len / 60)} minutes</p></div>
          <div class="pAct">${own.length ? `<button class="btn main" id="qWatch">Watch ${own.length === 1 ? "the moment" : `all ${own.length}`}</button>` : ""}<button class="btn" id="qCard">Share card</button>${R.fan ? "" : '<button class="btn" id="qName">Name</button>'}<button class="btn" id="qBack">Whole team</button></div></div>
        ${S.naming ? `<label class="pName">Player name<input id="pn" maxlength="24" value="${E(nick(P))}" placeholder="Type a name" list="sq"></label><datalist id="sq">${mine(P) ? (T.squad || []).map(q => `<option value="${E(q.n)}">${q.no}</option>`).join("") : ""}</datalist>` : ""}
        <div class="pT">${KEYS.map(tile).join("")}</div><p class="hint">Bars compare with the best in the team.</p>
        <div class="cards">${fig("heat", "Heat map", "Where this player was", [[H[0], "Own third"], [H[1], "Middle"], [H[2], "Attacking third"]])}${fig("pass", "Passes", "Bright: made. Dim: received", [[made.length, "Made"], [mean(made) + " m", "Average length"], [forward(made, t), "Forward"]])}
          ${fig("duel", "Balls won and lost", "Full: won. Open: lost", [[won.length, "Won"], [lost.length, "Lost"], [won.length - lost.length > 0 ? "+" + (won.length - lost.length) : won.length - lost.length, "Difference"]])}${fig("runs", "Fast runs", "Over 20 km/h. Tap one to watch it", [[Q.runs.length, "Runs"], [Q.runs.length ? Math.round(Q.runs.reduce((s, r) => s + Math.hypot(r[3] - r[1], r[4] - r[2]), 0) / Q.runs.length) + " m" : "0 m", "Average length"], [best ? Math.round(best) + " km/h" : "0 km/h", "Fastest"]])}
          <figure><header><h3>Through the match</h3><p>Metres per minute</p></header><canvas id="q_time" class="low"></canvas></figure>
          <figure><header><h3>Speed</h3><p>Share of the time, km/h</p></header><div class="bars">${Z.map((z, i) => `<div><span>${z}</span><small>${KM[i]}</small><em><i style="width:${Math.max(.6, Q.zone[i] / (zs || 1) * 100)}%"></i></em><b>${pc(Q.zone[i], zs)}</b></div>`).join("")}</div></figure>
          <figure><header><h3>Plays with</h3><p>Passes to and from</p></header><div class="pals">${known2.slice(0, 6).map(([p, o]) => `<button data-p="${p}">${chip(p)}<span>${E(name(p))}</span><small>to ${o.to}</small><small>from ${o.from}</small></button>`).join("") || '<p class="hint">No passes between known numbers were found yet.</p>'}</div></figure>
          <figure><header><h3>Moments</h3><p>Tap one to watch it</p></header><div class="moms">${own.slice(0, 40).map(e => `<button class="see" data-i="${e.i}"><time>${clock(e.t)}</time><b>${e.k === "won" ? e.p === P ? "Ball won" : "Ball lost" : e.k === "pass" ? e.p === P ? "Pass" : "Received" : "Shot"}</b>${chips(e)}</button>`).join("") || '<p class="hint">No moments with the ball were found.</p>'}</div></figure></div>`;
      if ($("qWatch")) $("qWatch").onclick = () => play(own, name(P)); $("qBack").onclick = () => choose(P); $("qCard").onclick = () => card(P, [q.km, q.fast, q.pass, q.won].map(([n, l, u = ""]) => [n, u, l])); if ($("qName")) $("qName").onclick = () => { S.naming = !S.naming; ana(); if (S.naming) $("pn").focus(); };
      if ($("pn")) { $("pn").onkeydown = e => { if (e.key === "Enter") e.target.blur(); }; $("pn").onchange = e => { const n = e.target.value.trim(); if (n) fix.names[P] = n; else delete fix.names[P]; keep(); S.naming = false; all(); toast(n ? "Name saved" : "Name removed"); }; }
      el.onclick = e => { const p = e.target.closest("[data-p]"), i = e.target.closest("[data-i]"); if (p) choose(p.dataset.p); else if (i) jump(+i.dataset.i); };
      if (el.clientWidth < 40) return; const watch = f => () => { stopReel(); F.go(f / D.fps - 2, true); show(); };
      heatOn($("q_heat"), t, heatOf([P])); arrows($("q_pass"), t, [...made.map(e => [e.a, e.at, true, () => jump(e.i)]), ...got.map(e => [e.a, e.at, false, () => jump(e.i)])]); dots($("q_duel"), t, [...lost.map(e => [e.at, false, () => jump(e.i)]), ...won.map(e => [e.at, true, () => jump(e.i)])]); arrows($("q_runs"), t, Q.runs.map(r => [[r[1], r[2]], [r[3], r[4]], ahead(r[3] - r[1], t) > 0, watch(r[0])])); for (const k of ["pass", "duel", "runs"]) hit($("q_" + k));
      const c = $("q_time"), [x, w, h] = fit(c), [me, sec] = Q.part, n = me.length, v2 = me.map((a, i) => sec[i] > 30 ? a / sec[i] * 60 : 0), hi = Math.max(1, ...v2), g = Math.min(10, w / n * .22), bw = (w + g) / n, base = h - 24; x.font = `600 13px ${font}`; x.textAlign = "center";
      v2.forEach((a, i) => { const y = Math.max(3, a / hi * (base - 26)); x.fillStyle = a ? t === "A" ? INK : OPP : "#333338"; x.beginPath(); x.roundRect(i * bw, base - y, bw - g, y, Math.min(7, y / 2)); x.fill(); if (a && bw > 26) { x.fillStyle = "#d6d6da"; x.fillText(Math.round(a), i * bw + (bw - g) / 2, base - y - 8); } if (i % (bw < 40 ? 2 : 1) === 0) { x.fillStyle = "#98989d"; x.fillText(i * D.part_s / 60 + "'", i * bw + (bw - g) / 2, h - 4); } });
    }

    // ---- players: one number at a time, best first, as bars
    const COLS = [["m", "Distance per minute", "m"], ["ball", "On the ball", "s"], ["pass", "Passes", ""], ["got", "Received", ""], ["won", "Balls won", ""], ["lost", "Balls lost", ""]];
    function table() {
      const k = S.sort, u = COLS.find(c => c[0] === k)[2], ev = events(), val = p => k === "m" ? facts1(p).rate[0] : k === "ball" ? Math.round(D.players[p].ball) : k === "got" ? ev.filter(e => e.k === "pass" && e.q === p).length : k === "pass" ? ev.filter(e => e.k === "pass" && e.p === p).length : list(k, S.team, p).length, rows = ids(S.team).map(p => [p, val(p)]).sort((a, b) => b[1] - a[1]), top = Math.max(.001, rows[0][1]);
      $("stats").innerHTML = COLS.map(([q, n]) => `<button data-s="${q}" aria-pressed="${q === k}">${n}</button>`).join(""); $("statS").innerHTML = COLS.map(([q, n]) => `<option value="${q}" ${q === k ? "selected" : ""}>${n}</option>`).join(""); $("tab").className = S.team === "B" ? "b" : "";
      $("tab").innerHTML = rows.map(([p, n]) => `<button data-p="${p}" class="${(S.pick ? p === S.pick : n === top) ? "on" : ""}" style="--h:${n / top}" aria-label="${E(name(p))}, ${n} ${u}"><em><b>${n}${u && `<small>${u}</small>`}</b><i></i></em>${chip(p)}<span>${E(known(p) ? name(p) : "")}</span></button>`).join("");
    }
    $("statS").onchange = e => { S.sort = e.target.value; table(); }; $("stats").onclick = e => { const b = e.target.closest("[data-s]"); if (b) { S.sort = b.dataset.s; table(); $("stats").querySelector("[aria-pressed=true]").focus({ preventScroll:true }); } };
    $("tab").onclick = e => { const p = e.target.closest("[data-p]"); if (p) { choose(p.dataset.p); if (S.pick) toAna(); } };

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
    const now = () => Math.round(F.now() * D.fps), man = p => p === "REF" ? p : F.whoIs(D.slots.indexOf(p), now());   // the 3D figures are tracking slots
    async function to3d(on) {
      seg[0].setAttribute("aria-pressed", !on); seg[1].setAttribute("aria-pressed", on); $("stage").classList.toggle("on3", on); cams.hidden = !on; S.pen.wipe(); if (!on) { S.d3?.close(); S.d3 = null; S.f.paint(); return; } if (S.d3) return; $("wait3").hidden = false; let m = null; try { m = await import("./replay3d.js?v=107"); } catch {} if (turn !== turns || !$("wait3")) return; $("wait3").hidden = true; if (!$("stage").classList.contains("on3")) return;
      S.d3 = m?.open(cv.parentNode, { size:D.size, slots:D.slots, near:1, ink:OPPc, font, at:(p, t) => { const q = F.where(D.slots.indexOf(p), t); return q && { ...q, y:-q.y, vy:-q.vy }; }, ball:t => { const b = F.ballAt(t); return b && [b[0], -b[1]]; }, time:F.now, playing:() => !v.paused, no:p => p === "REF" ? "" : no(man(p)), pick:() => S.pick && D.slots[F.slotOf(S.pick, now())], choose:p => choose(man(p)), view:mark3,
        tag:(x, q, p, r) => Rings.tag(x, q, { me:true, col:mine(p) ? null : OPPc, no:no(man(p)), known:known(man(p)), speed:F.snap(F.now())?.speed(man(p)), still:v.paused, S:Math.max(.8, r.width / 1100), font, id:p, all:[], box:[0, r.width, r.height] }) }) || null;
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
