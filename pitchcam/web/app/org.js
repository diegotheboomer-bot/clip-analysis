// Team page (squad by shirt number, people with access, invite) and Club page (all teams, everyone, one shared camera).
const POS = { GK:"Goalkeepers", DF:"Defenders", MF:"Midfielders", FW:"Forwards" };
const ROLES = ["Club admin", "Head coach", "Assistant coach", "Team manager", "Player"];
const kind = r => /coach|admin|manager/i.test(r) ? "Staff" : /^parent/i.test(r) ? "Parents" : "Players";
const byNo = T => T.squad.slice().sort((a, b) => (a.no || 999) - (b.no || 999));
const wearing = (T, no) => T.squad.find(s => String(s.no) === String(no));
// "Parent of #7" says more with the name of the child next to it.
const roleText = (T, r) => r.replace(/#(\d+)$/, (all, no) => wearing(T, no) ? `${all} ${wearing(T, no).n}` : all);
const watcher = (T, s) => [T.members.some(m => m.n === s.n) && "Can watch", T.members.some(m => /^parent/i.test(m.r) && s.no && new RegExp(`#${s.no}$`).test(m.r)) && "Parent can watch"].filter(Boolean).join(", ");
const DEMO_NOTE = () => `<footer>${HK.demo ? "Demo club. Names, numbers and fixtures are samples." : "Saved in this browser only."} There are no real accounts yet: invitations and access are simulated.</footer>`;

function waiting(list, withTeam) {
  return list.length ? `<section class="card ask"><h2 class="secT">Waiting for approval</h2>${list.map(([T, p, i]) =>
    `<div class="person"><b>${E(p.n)}</b><span>${E(roleText(T, p.r))}${withTeam ? " · " + E(T.name) : ""}</span><div><button class="btn sm ghost" onclick="decide(${i},0,'${E(T.id)}')">Decline</button><button class="btn sm main" onclick="decide(${i},1,'${E(T.id)}')">Accept</button></div></div>`).join("")}</section>` : "";
}
function teamPage(T) {
  const url = HK.inviteUrl(T), all = byNo(T), tile = s => `<button class="pl" data-s="${T.squad.indexOf(s)}"><b>${s.no || "–"}</b><span><i class="cut">${E(s.n)}</i>${watcher(T, s) ? `<small>${watcher(T, s)}</small>` : ""}</span></button>`;
  const groups = Object.entries(POS).map(([k, name]) => [name, all.filter(s => s.pos === k)]).filter(g => g[1].length), rest = all.filter(s => !POS[s.pos]);
  return `${teamHeader(T, "Team")}<div class="mem"><div>
      ${waiting(T.requests.map((p, i) => [T, p, i]))}
      <section class="card squadCard"><div class="hd"><h2 class="secT">Squad</h2><button class="btn sm" onclick="addPlayers()">${icon("plus", 15)}Add players</button></div>
        ${all.length ? `${groups.length ? `<div class="lines4">${groups.map(([n, l]) => `<div><h3>${n}</h3>${l.map(tile).join("")}</div>`).join("")}</div>` : ""}
        ${rest.length ? `<div class="noPos">${groups.length ? "<h3>No position yet</h3>" : ""}<div>${rest.map(tile).join("")}</div></div>` : ""}
        <p class="mute why">When the video shows a shirt number, the stats use the name from this list. Visitors only see numbers.</p>` :
        `<div class="none"><p>Add your players with their shirt numbers. The stats can then show names instead of numbers.</p></div>`}</section></div>
    <div class="mcol"><section class="card"><h2 class="secT">Invite people</h2><p>Send this link to players, parents and coaches of ${E(T.name)}. You approve each one.</p>
        <div class="link" id="inv">${E(url)}</div>
        <div class="two"><button class="btn sm" onclick="copyInv()">Copy link</button><a class="btn sm" href="${E(url)}" target="_blank" rel="noopener">See what they see</a></div></section>
      <section class="card access"><h2 class="secT">People with access</h2>${T.members.map(p => person(p.n, roleText(T, p.r), p.me)).join("")}</section></div></div>${DEMO_NOTE()}`;
}
const person = (n, what, me) => `<div class="person"><b>${E(n)}${me ? " (you)" : ""}</b><span>${E(what)}</span><div>${me ? "" : `<button class="btn sm ghost" data-who="${E(n)}">Change</button>`}</div></div>`;

// ---- Club page
const everyone = () => { const l = new Map(); for (const T of HK.S.teams) for (const p of T.members) { const x = l.get(p.n) || l.set(p.n, { n:p.n, me:p.me, at:[] }).get(p.n); x.at.push([T, p.r]); } return [...l.values()]; };
// "Head coach: U13 Boys, U18" reads better than the role repeated for every team.
const jobs = p => { const by = new Map(); for (const [t, r] of p.at) by.set(roleText(t, r), [...by.get(roleText(t, r)) || [], t.name]); return [...by].map(([r, l]) => `${r}, ${l.join(", ")}`).join(" · "); };
// One camera films one match at a time: 15 minutes to set up, both halves, a 15 minute break.
const slot = (T, m) => { const t = +new Date(m.at); return [t - 9e5, t + (2 * T.halves + 15) * 6e4]; };
function plan() {
  const l = HK.S.teams.flatMap(T => T.matches.filter(m => m.state === "next" && slot(T, m)[1] > Date.now()).map(m => ({ T, m, s:slot(T, m) }))).sort((a, b) => a.s[0] - b.s[0]);
  for (const a of l) a.clash = l.find(b => b !== a && a.s[0] < b.s[1] && b.s[0] < a.s[1]);
  return l;
}
function orgPage() {
  const teams = HK.S.teams, people = everyone(), done = teams.flatMap(t => t.matches.filter(m => m.state === "done")), next = plan(), clash = next.some(x => x.clash);
  const count = k => people.filter(p => p.at.some(([, r]) => kind(r) === k)).length, hours = Math.round(done.reduce((s, m) => s + (parseInt(m.len) || 0), 0) / 60);
  const row = t => { const last = t.matches.filter(m => m.score).sort((a, b) => b.at.localeCompare(a.at))[0], n = coming(t), boss = t.members.find(p => p.r === "Head coach");
    return `<a class="orgRow" href="#t/${t.id}/members"><b class="cut">${E(t.name)}</b><span class="cut c1">${boss ? E(boss.n) : "No head coach"}</span><span class="c3">${t.squad.length || "–"}</span>
      <span class="cut c4">${last ? `<em class="res ${HK.result(last)}">${HK.result(last)}</em>${last.score.join(" – ")} v ${E(last.opp)}` : "No match yet"}</span><span class="cut c5">${n ? `${HK.fmtDate(n.at)}, ${E(n.opp)}` : "Not planned"}</span><i>${t.requests.length ? `${t.requests.length} waiting` : ""}</i>${icon("right", 16)}</a>`; };
  const can = [["Watch matches and stats", 1, 1, 1, 1], ["Record, go live, correct scores", 1, 1, 0, 0], ["Edit the squad, accept people", 1, 1, 0, 0], ["Add teams, manage the camera", 1, 0, 0, 0]];
  return `<div class="teamHead orgHead">${HK.crest(club().name, club().kit, 52)}<h1 class="cut">${E(club().name)}</h1><div class="tools">${HK.demo ? "" : `<button class="btn" onclick="setupClub()">Club settings</button>`}<button class="btn main" onclick="openModal('teamDlg')">New team</button></div></div>
    <section class="summary six panel" aria-label="Club in numbers">${[["Teams", teams.length], ["Players", teams.reduce((s, t) => s + t.squad.length, 0)], ["Staff", count("Staff")], ["Parents", count("Parents")], ["Matches filmed", done.length], ["Video", hours + " h"]].map(([k, v]) => `<div>${k}<strong>${v}</strong></div>`).join("")}</section>
    <div class="mem org"><div>
      <section class="card flush"><h2 class="secT">Teams</h2><div class="orgRow top" aria-hidden="true"><span>Team</span><span class="c1">Head coach</span><span class="c3">Players</span><span class="c4">Last match</span><span class="c5">Next match</span><i></i></div>${teams.map(row).join("")}</section>
      <section class="card people"><div class="hd"><h2 class="secT">People</h2><div class="filters"><label>${icon("search")}<input type="search" id="pq" placeholder="Name or team" aria-label="Search people"></label><div class="seg" id="pk">${["All", "Staff", "Players", "Parents"].map((k, i) => `<button data-k="${i ? k : ""}" aria-pressed="${!i}">${k}</button>`).join("")}</div></div></div>
        <div id="plist">${people.map(p => `<div data-kinds="${[...new Set(p.at.map(([, r]) => kind(r)))].join(" ")}" data-find="${E((p.n + " " + p.at.map(([t]) => t.name).join(" ")).toLowerCase())}">${person(p.n, jobs(p), p.me)}</div>`).join("")}</div><p class="mute" id="pnone" hidden>Nobody found.</p></section>
      <section class="card"><h2 class="secT">Who can do what</h2><table class="can"><thead><tr><th></th>${["Admin", "Coach", "Player", "Parent"].map(x => `<th>${x}</th>`).join("")}</tr></thead><tbody>${can.map(([t, ...c]) => `<tr><td>${t}</td>${c.map(y => `<td>${y ? icon("check", 16) + '<span class="sr">Yes</span>' : '<span class="sr">No</span>'}</td>`).join("")}</tr>`).join("")}</tbody></table></section></div>
    <div class="mcol">${waiting(teams.flatMap(T => T.requests.map((p, i) => [T, p, i])), true)}
      <section class="card"><div class="hd"><h2 class="secT">Camera plan</h2><a class="txt" href="#camera">Camera</a></div>
        <p>${!next.length ? "No matches planned yet." : clash ? "Two matches overlap. One camera can only film one of them." : "One camera is enough for every planned match."}</p>
        ${next.slice(0, 6).map(({ T, m, clash }) => `<a class="slot ${clash ? "bad" : ""}" href="${recordingURL(m, T)}"><time>${HK.fmtDate(m.at)}<small>${HK.fmtTime(m.at)}</small></time><span><b class="cut">${E(T.name)}</b><small class="cut">v ${E(m.opp)}, ${m.home ? "home" : "away"}</small>${clash ? `<em>Overlaps with ${E(clash.T.name)}</em>` : ""}</span></a>`).join("")}</section></div></div>${DEMO_NOTE()}`;
}

// ---- dialogs
function addPlayers() { $("sqList").value = ""; openModal("squadDlg"); }
// One player per line: "7 Nils Lindqvist", "Nils Lindqvist 7", "#7, Nils" and lines pasted from a sheet all work.
function readList(text) {
  return text.split(/\n/).map(l => l.trim()).filter(Boolean).map(l => {
    const m = l.match(/^#?(\d{1,2})[\s.,;:)\-]+(.+)$/) || (x => x && [0, x[2], x[1]])(l.match(/^(.+?)[\s,;:(#\-]+(\d{1,2})\)?$/));
    return m ? { no:+m[1] || "", n:m[2].trim().slice(0, 40) } : { no:"", n:l.slice(0, 40) };
  }).filter(p => p.n);
}
let one = null;
function editPlayer(i) {
  const T = HK.team(R.team), s = T.squad[i]; one = { T, i, pos:s.pos || "" };
  $("plNo").value = s.no || ""; $("plName").value = s.n; $("plPos").querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", b.dataset.v === one.pos)); openModal("playerDlg");
}
let whom = null;
function editPerson(n) {
  whom = n; $("whoName").textContent = n;
  $("whoTeams").innerHTML = HK.S.teams.map(t => { const r = t.members.find(p => p.n === n)?.r || "", l = r && !ROLES.includes(r) ? [r, ...ROLES] : ROLES;
    return `<label class="whoRow"><span class="cut">${E(t.name)}</span><select data-t="${E(t.id)}"><option value="">No access</option>${l.map(x => `<option ${x === r ? "selected" : ""}>${E(x)}</option>`).join("")}</select></label>`; }).join("");
  openModal("whoDlg");
}
function bindOrg() {
  document.querySelectorAll("[data-s]").forEach(b => b.onclick = () => editPlayer(+b.dataset.s));
  document.querySelectorAll("[data-who]").forEach(b => b.onclick = () => editPerson(b.dataset.who));
  if (!$("pq")) return;
  let k = ""; const apply = () => { const q = $("pq").value.trim().toLowerCase(); let n = 0; for (const x of $("plist").children) { x.hidden = !!(k && !x.dataset.kinds.split(" ").includes(k)) || !x.dataset.find.includes(q); n += !x.hidden; } $("pnone").hidden = n > 0; };
  $("pq").oninput = apply; $("pk").onclick = e => { const b = e.target.closest("button"); if (!b) return; k = b.dataset.k; $("pk").querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); apply(); };
}
document.body.insertAdjacentHTML("beforeend", `
<div class="modal" id="squadDlg" hidden><div class="card"><h3>Add players</h3><div class="fld"><label class="lab" for="sqList">One player per line, shirt number first. You can paste a list.</label><textarea id="sqList" rows="8" placeholder="1 Sam Keeper&#10;7 Alex Winger"></textarea></div>
  <div class="foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn main" id="sqSave">Add</button></div></div></div>
<div class="modal" id="playerDlg" hidden><div class="card"><h3>Player</h3><div class="noName"><div class="fld"><label class="lab" for="plNo">Number</label><input id="plNo" inputmode="numeric" maxlength="2"></div><div class="fld"><label class="lab" for="plName">Name</label><input id="plName" maxlength="40"></div></div>
  <div class="fld"><span class="lab">Position</span><div class="seg four" id="plPos"><button data-v="GK">Keeper</button><button data-v="DF">Defence</button><button data-v="MF">Midfield</button><button data-v="FW">Attack</button></div></div>
  <div class="foot"><button class="btn ghost off" id="plOff">Remove</button><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn main" id="plSave">Save</button></div></div></div>
<div class="modal" id="whoDlg" hidden><div class="card"><h3 id="whoName">Person</h3><div id="whoTeams"></div><div class="foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn main" id="whoSave">Save</button></div></div></div>`);
document.getElementById("sqSave").onclick = () => {
  const T = HK.team(R.team), l = readList($("sqList").value), used = new Set(T.squad.map(s => String(s.no))); let twice = 0;
  if (!l.length) return toast("Write at least one name");
  for (const p of l) { if (p.no && used.has(String(p.no))) { p.no = ""; twice++; } used.add(String(p.no)); T.squad.push({ ...p, pos:"" }); }
  HK.save(); closeModal(); render(); toast(`${l.length} ${l.length > 1 ? "players" : "player"} added${twice ? `. ${twice} without a number: it was taken` : ""}`);
};
document.getElementById("plPos").onclick = e => { const b = e.target.closest("button"); if (!b) return; one.pos = b.dataset.v; $("plPos").querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); };
document.getElementById("plSave").onclick = () => {
  const { T, i, pos } = one, no = $("plNo").value.trim(), n = $("plName").value.trim();
  if (!n) return toast("Give the player a name");
  if (no && !/^[1-9]\d?$/.test(no)) return toast("Use a number from 1 to 99");
  if (no && T.squad.some((s, j) => j !== i && String(s.no) === no)) return toast(`Number ${no} is taken by ${wearing(T, no).n}`);
  T.squad[i] = { no:+no || "", n, pos }; HK.save(); closeModal(); render(); toast("Saved");
};
document.getElementById("plOff").onclick = () => { const { T, i } = one, [s] = T.squad.splice(i, 1); HK.save(); closeModal(); render(); toast(`${s.n} removed from the squad`); };
document.getElementById("whoSave").onclick = () => {
  for (const s of $("whoTeams").querySelectorAll("select")) { const t = HK.team(s.dataset.t), at = t.members.findIndex(p => p.n === whom); if (!s.value) { if (at >= 0) t.members.splice(at, 1); } else if (at >= 0) t.members[at].r = s.value; else t.members.push({ n:whom, r:s.value }); }
  HK.save(); closeModal(); render(); toast("Access saved");
};
