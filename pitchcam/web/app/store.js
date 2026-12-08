// Shared demo data for the Hauk app pages (phone app, club dashboard, join page).
// Everything lives in this browser's localStorage: no server, no accounts. Clubs, people and fixtures are made up.
const HK = (() => {
  const KEY = "hauk.demo.v2";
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
          { id: "n1", opp: "Lakeside FC", oppKit: "#1f5fbf", at: d(-3, 14, 0), home: 0, comp: "League", state: "processing", score: [1, 0], len: "93 min" },
          { id: "n2", opp: "Northgate", oppKit: "#d7263d", at: d(-10, 14, 0), home: 1, comp: "League", state: "done", score: [2, 2], analysed: 1, len: "92 min" },
          { id: "n3", opp: "Oakfield", oppKit: "#111214", at: d(4, 14, 0), home: 1, comp: "League", state: "next" },
        ] },
      { id: "u19", name: "U19", kit: "#f4f4f2", halves: 45, members: [{ n: "Alex Moreno", r: "Head coach", me: 1 }], requests: [],
        matches: [{ id: "o1", opp: "Kingsbridge", oppKit: "#2e9e5b", at: d(6, 15, 0), home: 0, comp: "Friendly", state: "next" }] },
      { id: "wft", name: "Women's First Team", kit: "#f4f4f2", halves: 45, members: [{ n: "Alex Moreno", r: "Club admin", me: 1 }, { n: "Dana Kowalski", r: "Head coach" }], requests: [],
        matches: [{ id: "p1", opp: "Riverside Rovers", oppKit: "#d7263d", at: d(-6, 13, 0), home: 1, comp: "League", state: "done", score: [3, 1], analysed: 1, len: "94 min" }] },
    ],
  });
  let S;
  try { S = JSON.parse(localStorage.getItem(KEY) || "null"); } catch { S = null; }
  if (!S || !S.teams) S = seed();
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch {} };
  const reset = () => { S = seed(); save(); return S; };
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
  const crest = (name, kit, size = 40) => {
    const h = hash(name), shape = Object.keys(SHAPES)[h % 5], pat = PATTERNS[(h >> 3) % 5];
    let acc = ACCENTS[(h >> 6) % ACCENTS.length]; if (acc === kit) acc = ACCENTS[((h >> 6) + 1) % ACCENTS.length];
    const id = "c" + h.toString(36) + size, P = SHAPES[shape];
    const fill = { solid: "", half: `<rect x="50" y="0" width="50" height="100" fill="${acc}"/>`, band: `<rect x="0" y="58" width="100" height="16" fill="${acc}"/>`,
      chevron: `<path d="M0 54 L50 74 L100 54 V70 L50 90 L0 70 Z" fill="${acc}"/>`, hoop: `<rect x="0" y="0" width="100" height="22" fill="${acc}"/>` }[pat];
    const ink = lum(kit) > .6 ? "#0f1115" : "#fff";
    const txt = ini(name), fs = txt.length > 1 ? 34 : 42;
    return `<svg class="crest" width="${size}" height="${size}" viewBox="0 0 100 100" role="img" aria-label="${esc(name)} crest"><defs><clipPath id="${id}"><path d="${P}"/></clipPath></defs>
      <g clip-path="url(#${id})"><rect width="100" height="100" fill="${kit}"/>${fill}</g><path d="${P}" fill="none" stroke="rgba(255,255,255,.22)" stroke-width="2.5"/>
      <text x="50" y="${shape === "shield" || shape === "badge" ? 50 : 52}" text-anchor="middle" dominant-baseline="central" font-family="Inter, system-ui, sans-serif" font-weight="700" font-size="${fs}" letter-spacing="-1.5" fill="${ink}" ${pat !== "solid" ? `stroke="${lum(kit) > .6 ? "#fff" : "#0f1115"}" stroke-width="3" paint-order="stroke"` : ""}>${esc(txt)}</text></svg>`;
  };
  // Plain team mark: one shape (shield or circle, picked from the name) in the kit colour, outlined in a shade of the same colour.
  const shade = (h, f) => { const v = parseInt(h.slice(1), 16), c = [v >> 16, v >> 8 & 255, v & 255].map(x => Math.round(f < 0 ? x * (1 + f) : x + (255 - x) * f)); return "#" + c.map(x => x.toString(16).padStart(2, "0")).join(""); };
  const badge = (name, kit, size = 20) => { const P = hash(name) % 2 ? SHAPES.shield : SHAPES.circle, edge = lum(kit) > .55 ? shade(kit, -.28) : lum(kit) < .12 ? shade(kit, .35) : shade(kit, -.35);
    return `<svg class="tbadge" width="${size}" height="${size}" viewBox="0 0 100 100" aria-hidden="true"><path d="${P}" fill="${kit}" stroke="${edge}" stroke-width="7" stroke-linejoin="round"/></svg>`; };
  const fmtDate = iso => new Date(iso).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
  const fmtTime = iso => new Date(iso).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
  const slug = s => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const inviteUrl = t => new URL(`join.html?club=${encodeURIComponent(slug(S.club.name))}&team=${encodeURIComponent(t.id)}`, location.href).href;
  const result = m => m.score ? (m.score[0] > m.score[1] ? "W" : m.score[0] < m.score[1] ? "L" : "D") : "";
  const thumb = m => `thumbs/g${hash(m.id) % 6 + 1}.jpg`;
  return { badge, thumb, get S() { return S; }, KITS, save, reset, team, esc, ini, lum, crest, fmtDate, fmtTime, slug, inviteUrl, result };
})();
