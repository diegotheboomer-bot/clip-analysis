// Team page (squad by shirt number, people with access, invite) and Club page (all teams, everyone, one shared camera).
const POS = { GK:"Goalkeepers", DF:"Defenders", MF:"Midfielders", FW:"Forwards" };
const ROLES = ["Club admin", "Head coach", "Assistant coach", "Team manager", "Player"];
const kind = r => /coach|admin|manager/i.test(r) ? "Staff" : /^parent/i.test(r) ? "Parents" : "Players";
const byNo = T => T.squad.slice().sort((a, b) => (a.no || 999) - (b.no || 999));
const wearing = (T, no) => T.squad.find(s => String(s.no) === String(no));
// "Parent of #7" says more with the name of the child next to it.
const roleText = (T, r) => r.replace(/#(\d+)$/, (all, no) => wearing(T, no) ? `${all} ${wearing(T, no).n}` : all);
const DEMO_NOTE = () => `<footer>${HK.demo ? "Demo club. Names, numbers and fixtures are samples." : "Saved in this browser only."} There are no real accounts yet: invitations and access are simulated.</footer>`;

const face = n => `<i class="face">${E(HK.ini(n))}</i>`;
const human = (n, what, me, extra = "") => `<div class="hu">${face(n)}<span><b class="cut">${E(n)}${me ? " (you)" : ""}</b><small class="cut">${E(what)}</small></span>${extra || (me ? "" : `<button class="btn sm" data-who="${E(n)}">Change</button>`)}</div>`;
function waiting(list, withTeam) {
  return list.length ? `<section class="sec wait"><h2>${list.length} waiting for you</h2><div class="${withTeam ? "grid2" : "stack"}">${list.map(([T, p, i]) =>
    human(p.n, roleText(T, p.r) + (withTeam ? ", " + T.name : ""), 0, `<span class="yn"><button class="btn sm" onclick="decide(${i},0,'${E(T.id)}')">Decline</button><button class="btn sm main" onclick="decide(${i},1,'${E(T.id)}')">Accept</button></span>`)).join("")}</div></section>` : "";
}
// The squad stands on the pitch, line by line. Tap a player to change number, name or position.
function teamPage(T) {
  const url = HK.inviteUrl(T), all = byNo(T), man = s => `<button class="man" data-s="${T.squad.indexOf(s)}" aria-label="${E(s.n)}, number ${s.no || "not set"}"><i class="${s.no ? "" : "q"}">${s.no || "?"}</i><span>${E(s.n)}</span></button>`;
  const rows = Object.keys(POS).map(k => [k, all.filter(s => s.pos === k)]).filter(g => g[1].length), rest = all.filter(s => !POS[s.pos]);
  return `${teamHeader(T, "Team")}<div class="teamGrid">
      ${all.length ? `<div class="field"><svg viewBox="0 0 680 800" preserveAspectRatio="none" aria-hidden="true"><path d="M0 400H680M0 0M200 0V110H480V0M200 800V690H480V800M270 0V42H410V0M270 800V758H410V800"/></svg><i class="ring"></i>${rows.map(([k, l]) => `<div class="row" title="${POS[k]}">${l.map(man).join("")}</div>`).join("")}${rest.length ? `<div class="row bench">${rest.map(man).join("")}</div>` : ""}</div>`
        : `<div class="field empty2"><p>Add your players with their shirt numbers. The analysis then shows names.</p><button class="btn main" onclick="addPlayers()">Add players</button></div>`}
      <div class="side2c">${waiting(T.requests.map((p, i) => [T, p, i]))}
        <section class="sec inv box"><h2>Invite people</h2><p>Send this link to players, parents and coaches. You approve each one.</p><div hidden id="inv">${E(url)}</div><div class="yn wide2"><button class="btn main" onclick="copyInv()">Copy invite link</button><a class="btn" href="${E(url)}" target="_blank" rel="noopener">What they see</a></div></section>
        <section class="sec fill box"><h2>Who can watch</h2><div class="stack">${T.members.map(p => human(p.n, roleText(T, p.r), p.me)).join("")}</div></section></div></div>${DEMO_NOTE()}`;
}

// ---- Club page
const everyone = () => { const l = new Map(); for (const T of HK.S.teams) for (const p of T.members) { const x = l.get(p.n) || l.set(p.n, { n:p.n, me:p.me, at:[] }).get(p.n); x.at.push([T, p.r]); } return [...l.values()]; };
// "Head coach: U13 Boys, U18" reads better than the role repeated for every team.
const jobs = p => { const by = new Map(); for (const [t, r] of p.at) by.set(roleText(t, r), [...by.get(roleText(t, r)) || [], t.name]); return [...by].map(([r, l]) => `${r}, ${l.join(", ")}`).join(", "); };
// One camera films one match at a time: 15 minutes to set up, both halves, a 15 minute break.
const slot = (T, m) => { const t = +new Date(m.at); return [t - 9e5, t + (2 * T.halves + 15) * 6e4]; };
function plan() {
  const l = HK.S.teams.flatMap(T => T.matches.filter(m => m.state === "next" && slot(T, m)[1] > Date.now()).map(m => ({ T, m, s:slot(T, m) }))).sort((a, b) => a.s[0] - b.s[0]);
  for (const a of l) a.clash = l.find(b => b !== a && a.s[0] < b.s[1] && b.s[0] < a.s[1]);
  return l;
}
function orgPage() {
  const teams = HK.S.teams, people = everyone(), next = plan(), bad = next.filter(x => x.clash);
  const can = [["Admin", "Everything, also teams and the camera"], ["Coach", "Records, goes live, edits the squad and scores"], ["Player", "Watches matches and the analysis"], ["Parent", "Watches matches and the analysis"]];
  return `<div class="teamHead orgHead">${HK.crest(club().name, club().kit, 64)}<h1 class="cut">${E(club().name)}</h1><div class="tools">${HK.demo ? "" : `<button class="btn" onclick="setupClub()">Club settings</button>`}<button class="btn main" onclick="openModal('teamDlg')">New team</button></div></div>
    <section class="sec"><h2>Teams</h2><div class="grid4">${teams.map(teamCard).join("")}</div></section>
    ${waiting(teams.flatMap(T => T.requests.map((p, i) => [T, p, i])), true)}
    <section class="sec"><div class="hd2"><h2>Where the camera is needed</h2><a class="txt" href="#camera">Camera</a></div>
      ${bad.length ? `<p class="warn2"><b>${E(bad[0].T.name)} and ${E(bad[0].clash.T.name)} play at the same time on ${HK.fmtDate(bad[0].m.at)}.</b> One camera can film only one of them.</p>` : ""}
      ${next.length ? `<div class="grid4">${next.slice(0, 4).map(({ T, m, clash }) => `<a class="nc ${clash ? "bad" : ""}" href="${recordingURL(m, T)}">${day(m.at)}<span class="vs"><span><b class="cut">${E(T.name)}</b><small class="cut">${HK.fmtTime(m.at)}, ${E(m.opp)}</small></span></span></a>`).join("")}</div>` : `<p class="mute">No matches planned yet.</p>`}</section>
    <section class="sec"><div class="hd2"><h2>People</h2><div class="filters"><label class="find">${icon("search")}<input type="search" id="pq" placeholder="Name or team" aria-label="Search people"></label><div class="chips" id="pk">${["All", "Staff", "Players", "Parents"].map((k, i) => `<button data-k="${i ? k : ""}" aria-pressed="${!i}">${k}</button>`).join("")}</div></div></div>
      <div class="grid3" id="plist">${people.map(p => `<div data-kinds="${[...new Set(p.at.map(([, r]) => kind(r)))].join(" ")}" data-find="${E((p.n + " " + p.at.map(([t]) => t.name).join(" ")).toLowerCase())}">${human(p.n, jobs(p), p.me)}</div>`).join("")}</div><p class="mute" id="pnone" hidden>Nobody found.</p></section>
    <section class="sec"><h2>Who can do what</h2><div class="grid4 can4">${can.map(([r, t]) => `<div><b>${r}</b><p>${t}</p></div>`).join("")}</div></section>${DEMO_NOTE()}`;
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
