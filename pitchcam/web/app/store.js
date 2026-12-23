// Shared demo data for the Hauk app pages (phone app, club dashboard, join page).
// Everything lives in this browser's localStorage: no server, no accounts. Keep the sample club separate from the coach's own local workspace.
const HK = (() => {
  const DEMO = "hauk.demo.v2", LOCAL = "hauk.club.v1", MODE = "hauk.workspace";
  const read = key => { try { return JSON.parse(localStorage.getItem(key)); } catch { return null; } };
  const hasClub = () => !!read(LOCAL)?.teams?.length;
  const demo = read(MODE) !== LOCAL || !hasClub();
  const KEY = demo ? DEMO : LOCAL;
  const KITS = ["#f4f4f2", "#111214", "#d7263d", "#1f5fbf", "#f2c230", "#2e9e5b", "#e06d1b", "#7b3fa0", "#7fb3e6"];
  const d = (days, h = 10, m = 30) => { const t = new Date(); t.setDate(t.getDate() + days); t.setHours(h, m, 0, 0); return t.toISOString(); };
  const seed = () => ({
    club: { name: "Northvale FC", kit: "#f4f4f2", short: "NFC" },
    cur: "u13",
    teams: [
      { id: "u13", name: "U13 Boys", kit: "#f4f4f2", halves: 30,
        members: [{ n: "Alex Moreno", r: "Head coach", me: 1 }, { n: "Sam Ortiz", r: "Assistant coach" }, { n: "Jonas Weber", r: "Player" }, { n: "Priya Nair", r: "Parent of #4" }],
        requests: [{ n: "Maya Lindqvist", r: "Parent of #7" }, { n: "Leo Brandt", r: "Player" }, { n: "Ines Duarte", r: "Parent of #11" }],
        matches: [
          { id: "m1", opp: "Brookfield Athletic", oppKit: "#111214", at: d(-2), home: 1, comp: "League", state: "done", score: [2, 1], analysed: 1, len: "62 min" },
          { id: "m2", opp: "Riverside Rovers", oppKit: "#d7263d", at: d(-9), home: 0, comp: "League", state: "done", score: [1, 1], analysed: 1, len: "61 min" },
          { id: "m3", opp: "St. Aldric Youth", oppKit: "#1f5fbf", at: d(-16), home: 1, comp: "Cup", state: "done", score: [3, 0], analysed: 1, len: "64 min" },
          { id: "m4", opp: "Harbour Town", oppKit: "#f2c230", at: d(-23), home: 0, comp: "Friendly", state: "done", score: [0, 2], analysed: 1, len: "58 min" },
          { id: "m5", opp: "Elm Park United", oppKit: "#2e9e5b", at: d(-37), home: 1, comp: "League", state: "done", score: [4, 2], analysed: 1, len: "63 min" },
          { id: "m6", opp: "Westgate Colts", oppKit: "#7b3fa0", at: d(5, 11, 0), home: 1, comp: "League", state: "next" },
          { id: "m7", opp: "Brookfield Athletic", oppKit: "#111214", at: d(12, 9, 45), home: 0, comp: "Cup", state: "next" },
        ] },
      { id: "u18", name: "U18", kit: "#f4f4f2", halves: 45,
        members: [{ n: "Alex Moreno", r: "Head coach", me: 1 }, { n: "Chris Hale", r: "Assistant coach" }], requests: [{ n: "Tom Price", r: "Player" }],
        matches: [
          { id: "n1", opp: "Lakeside FC", oppKit: "#1f5fbf", at: d(-1, 14, 0), home: 0, comp: "League", state: "processing", score: [1, 0], len: "93 min" },
          { id: "n2", opp: "Northgate", oppKit: "#d7263d", at: d(-10, 14, 0), home: 1, comp: "League", state: "done", score: [2, 2], analysed: 1, len: "92 min" },
          { id: "n3", opp: "Oakfield", oppKit: "#111214", at: d(4, 14, 0), home: 1, comp: "League", state: "next" },
        ] },
      { id: "u19", name: "U19", kit: "#f4f4f2", halves: 45, members: [{ n: "Alex Moreno", r: "Head coach", me: 1 }], requests: [],
        matches: [{ id: "o1", opp: "Kingsbridge", oppKit: "#2e9e5b", at: d(6, 15, 0), home: 0, comp: "Friendly", state: "next" }] },
      { id: "wft", name: "Women's First Team", kit: "#f4f4f2", halves: 45, members: [{ n: "Alex Moreno", r: "Club admin", me: 1 }, { n: "Dana Kowalski", r: "Head coach" }, { n: "Ruth Amadi", r: "Team manager" }], requests: [],
        matches: [{ id: "p1", opp: "Riverside Rovers", oppKit: "#d7263d", at: d(-6, 13, 0), home: 1, comp: "League", state: "done", score: [3, 1], analysed: 1, len: "94 min" },
          { id: "p2", opp: "Fairmont Ladies", oppKit: "#7fb3e6", at: d(4, 13, 0), home: 1, comp: "League", state: "next" }] },
    ],
  });
  // Sample squads: number, position, name. 7 and 40 are the two shirts of this team that can be read in the test clip.
  const SQUADS = {
    u13: "1 GK Theo Brandt,13 GK Noah Silva,2 DF Adam Kerr,3 DF Luis Ramos,4 DF Rohan Nair,5 DF Finn Becker,15 DF Omar Haddad,6 MF Ben Clarke,8 MF Mateo Cruz,10 MF Eli Novak,14 MF Kai Jensen,40 MF Daniel Osei,7 FW Nils Lindqvist,9 FW Jonas Weber,11 FW Tiago Duarte,17 FW Sami Aziz",
    u18: "1 GK Marco Ruiz,2 DF Tom Price,4 DF Yusuf Demir,5 DF Jack Lowe,6 MF Andre Costa,8 MF Will Tanner,10 MF Leon Fischer,7 FW Pablo Vega,9 FW Chidi Eze,11 FW Sean Doyle",
    wft: "1 GK Ella Hart,3 DF Marta Pinto,4 DF Zoe Lang,5 DF Aisha Bello,6 MF Clara Voss,8 MF Nina Petrova,10 MF Lucy Grant,7 FW Sofia Reyes,9 FW Emma Lund" };
  const listed = id => (SQUADS[id] || "").split(",").filter(Boolean).map(x => { const [, no, pos, n] = x.match(/^(\d+) (\w+) (.+)$/); return { no: +no, pos, n }; });
  let S = read(KEY);
  if (!S?.teams?.length) S = seed();
  for (const t of S.teams) t.squad ||= demo ? listed(t.id) : [];   // clubs saved before there were squads
  function write(key, data) {
    try { localStorage.setItem(key, JSON.stringify(data)); return true; }
    catch {
      const t = document.getElementById("toast");
      if (t) { t.textContent = "Couldn’t save. Check browser storage."; t.classList.add("on"); }
      return false;
    }
  }
  const save = () => write(KEY, S);
  // The sample club keeps up with the calendar: a planned match that has passed moves on by whole weeks, and a video is ready after two days.
  if (demo) {
    const day = 864e5; let moved = 0;
    for (const m of S.teams.flatMap(t => t.matches)) if (new Date(m.at) < Date.now() - day) {
      if (m.state === "next") { const t = new Date(m.at); while (t < Date.now()) t.setDate(t.getDate() + 7); m.at = t.toISOString(); moved = 1; }
      else if (m.state === "processing" && new Date(m.at) < Date.now() - 2 * day) { m.state = "done"; m.analysed = 1; moved = 1; }
    }
    if (moved) save();
  }
  const reset = () => { if (demo) { S = seed(); for (const t of S.teams) t.squad = listed(t.id); save(); } };
  function switchClub(toDemo) {
    if (!toDemo && !hasClub()) return false;
    return write(MODE, toDemo ? DEMO : LOCAL);
  }
  function createClub(club, team) {
    return !hasClub() && write(LOCAL, {club, cur:team.id, teams:[team]}) && switchClub(false);
  }
  // Another tab may approve a request or schedule a fixture.
  addEventListener("storage", event => {
    if (event.key === KEY && event.newValue) S = read(KEY) || S;
  });
  const team = id => S.teams.find(t => t.id === (id || S.cur)) || S.teams[0];
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const ini = n => String(n || "?").split(/\s+/).map(w => w[0]).join("").slice(0, 2).toUpperCase();
  const lum = h => { const v = parseInt(h.slice(1), 16); return (0.299 * (v >> 16) + 0.587 * (v >> 8 & 255) + 0.114 * (v & 255)) / 255; };
  // Crest for a club without a logo: a shape + pattern template picked from the name, in its kit colour plus a second colour,
  // with the initials set in a modern typeface. Same name always gives the same crest.
  const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const ACCENTS = ["#0f1115", "#e06d1b", "#1f5fbf", "#d7263d", "#f2c230", "#2e9e5b", "#7b3fa0", "#f4f4f2", "#7fb3e6"];
  const SHAPES = {
    shield: "M50 4 L92 16 V50 C92 76 72 92 50 98 C28 92 8 76 8 50 V16 Z",
    circle: "M50 4 A46 46 0 1 1 49.9 4 Z",
    hex: "M50 3 L93 27 V73 L50 97 L7 73 V27 Z",
    badge: "M14 6 H86 Q94 6 94 14 V62 Q94 80 50 96 Q6 80 6 62 V14 Q6 6 14 6 Z",
    round: "M22 6 H78 Q94 6 94 22 V78 Q94 94 78 94 H22 Q6 94 6 78 V22 Q6 6 22 6 Z",
  };
  const PATTERNS = ["solid", "half", "band", "chevron", "hoop"];
  // Plain team mark: one shape (shield or circle, picked from the name) in the kit colour, outlined in a shade of the same colour.
  const shade = (h, f) => { const v = parseInt(h.slice(1), 16), c = [v >> 16, v >> 8 & 255, v & 255].map(x => Math.round(f < 0 ? x * (1 + f) : x + (255 - x) * f)); return "#" + c.map(x => x.toString(16).padStart(2, "0")).join(""); };
  const badge = (name, kit, size = 20) => { const P = hash(name) % 2 ? SHAPES.shield : SHAPES.circle, edge = lum(kit) > .55 ? shade(kit, -.28) : lum(kit) < .12 ? shade(kit, .35) : shade(kit, -.35);
    return `<svg class="tbadge" width="${size}" height="${size}" viewBox="0 0 100 100" aria-hidden="true"><path d="${P}" fill="${kit}" stroke="${edge}" stroke-width="7" stroke-linejoin="round"/></svg>`; };
  const crest = (name, kit, size = 40) => {
    // Illustrated badges for the fictional clubs in the sample league.
    const marks = {
      "Northvale FC": '<path fill="#fafafa" stroke="#fafafa" stroke-width="4" d="M50 5 91 15V49Q91 76 50 96Q9 76 9 49V15Z"/><path fill="#11161b" d="M50 10 87 19V48Q87 72 50 91Q13 72 13 48V19Z"/><path fill="#fff" d="M18 60 41 26 51 41 61 24 83 60 61 42 46 64 41 50 25 64 41 39Z M31 65 50 74 69 65 50 84Z"/>',
      "Brookfield Athletic": '<circle cx="50" cy="50" r="46" fill="#121514" stroke="#f3c569" stroke-width="5"/><circle cx="50" cy="50" r="37" fill="none" stroke="#f3c569" stroke-width="2"/><path fill="#f3c569" d="M21 32 45 39 50 27 55 39 79 32 69 49 55 53 62 68 50 76 38 68 45 53 31 49Z"/><path d="M30 40 44 44 46 49ZM70 40 56 44 54 49Z"/>',
      "Westgate Colts": '<path fill="#6939a4" stroke="#c7a6ff" stroke-width="4" d="M50 6 91 17V49Q91 76 50 96Q9 76 9 49V17Z"/><path fill="#fff" d="M25 29 40 54 50 25 60 54 75 29 62 75 50 49 38 75Z"/>',
      "Riverside Rovers": '<circle cx="50" cy="50" r="46" fill="#bc2933" stroke="#ffc2b3" stroke-width="4"/><path fill="none" stroke="white" stroke-width="8" d="M20 40Q35 26 50 40T80 40M20 59Q35 45 50 59T80 59"/>'
    };
    if (demo && Object.hasOwn(marks,name)) return `<svg class="crest" width="${size}" height="${size}" viewBox="0 0 100 100" role="img" aria-label="${esc(name)} crest">${marks[name]}</svg>`;
    const P = hash(name) % 2 ? SHAPES.shield : SHAPES.circle, edge = lum(kit) > .55 ? shade(kit, -.28) : lum(kit) < .12 ? shade(kit, .35) : shade(kit, -.35);
    const txt = ini(name), ink = lum(kit) > .45 ? "#0b0b0c" : "#fff", fs = txt.length > 1 ? 30 : 38;
    return `<svg class="crest" width="${size}" height="${size}" viewBox="0 0 100 100" role="img" aria-label="${esc(name)} crest"><path d="${P}" fill="${kit}" stroke="${edge}" stroke-width="6" stroke-linejoin="round"/>
      <text x="50" y="${P === SHAPES.shield ? 50 : 52}" text-anchor="middle" dominant-baseline="central" font-family="Orbitron, Inter, sans-serif" font-weight="700" font-size="${fs}" letter-spacing="1" fill="${ink}">${esc(txt)}</text></svg>`;
  };
  const fmtDate = iso => new Date(iso).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
  const fmtTime = iso => new Date(iso).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
  const slug = s => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const inviteUrl = t => new URL(`join.html?club=${encodeURIComponent(slug(S.club.name))}&team=${encodeURIComponent(t.id)}`, location.href).href;
  const result = m => m.score ? (m.score[0] > m.score[1] ? "W" : m.score[0] < m.score[1] ? "L" : "D") : "";
  const thumb = m => `thumbs/g${hash(m.id) % 6 + 1}.jpg`;
  return { demo, hasClub, createClub, switchClub, badge, thumb, get S() { return S; }, KITS, save, reset, team, esc, ini, lum, crest, fmtDate, fmtTime, slug, inviteUrl, result };
})();
