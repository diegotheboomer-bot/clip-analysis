// The real matches a camera has sent to the club's own storage (pitchcam/cloud): the follow cam, no analysis. Nothing here is demo data.
// They show on the Home and Matches pages, each on its own video page. A recording that starts within two hours of a planned match belongs to it.
// The website link holds the address of that storage and the club's code. It is kept in this browser only.
const CLOUD = "hauk.cloud.v1", NEAR = 2 * 36e5;
const cloudLink = () => { try { return JSON.parse(localStorage.getItem(CLOUD)); } catch { return null; } };
const cloudAsk = (c, path, method = "GET") => fetch(c.at + path, { method, headers:{ Authorization:"Bearer " + c.code } });
const cloudBox = () => `<section class="cloud" id="cloud" aria-label="Matches from your camera"></section>`;
const filmTime = f => { const [d, t] = f.name.split("_"); return new Date(`${d}T${t.replaceAll("-", ":")}`); };
const filmDay = f => filmTime(f).toLocaleDateString("en-GB", { weekday:"long", day:"numeric", month:"long" });
const filmLong = f => +f.seconds < 60 ? `${+f.seconds || 0} seconds` : `${Math.round(f.seconds / 60)} minutes`;
const filmURL = (f, kind = ".mp4") => `${cloudLink().at}/v/${f.id}${kind}`;

let FILMS = null, filmsErr = "", pairs = new Map(), asked = false;    // FILMS null: not connected or not here yet
function pairFilms() {   // which recording belongs to which planned match; each match gets one, the longest
  pairs = new Map();
  if (HK.demo || !FILMS) return;
  const all = HK.S.teams.flatMap(t => t.matches);
  for (const f of [...FILMS].sort((a, b) => b.seconds - a.seconds)) {
    const at = filmTime(f), off = m => Math.abs(new Date(m.at) - at);
    const m = all.find(m => m.film === f.id) || all.filter(m => !m.film && !pairs.has(m.id) && off(m) <= NEAR).sort((a, b) => off(a) - off(b))[0];
    if (m && !pairs.has(m.id)) pairs.set(m.id, f);
  }
}
const filmOf = m => pairs.get(m.id);
const matchOf = f => HK.S.teams.flatMap(t => t.matches.map(m => [t, m])).find(([, m]) => filmOf(m) === f);
const loose = () => { const used = new Set(pairs.values()); return (FILMS || []).filter(f => !used.has(f)); };

async function drawCloud() {
  if (R.page === "camera") cloudCard();
  if (asked || !cloudLink()) return;
  asked = true;
  try {
    const r = await cloudAsk(cloudLink(), "/matches");
    if (r.status === 401) { localStorage.removeItem(CLOUD); filmsErr = "That code is not right. Paste the website link again."; }
    else if (!r.ok) throw 0;
    else { FILMS = (await r.json()).filter(f => /^[0-9a-f]{32}$/.test(f.id) && /^20\d\d-\d\d-\d\d_\d\d-\d\d-\d\d$/.test(f.name)); filmsErr = ""; }
  } catch { filmsErr = "No connection to your matches right now. They are safe."; }
  pairFilms();
  if (["overview", "matches", "film"].includes(R.page) && !R.fan && !document.querySelector(".modal:not([hidden])") && !$("settings").open) { const y = scrollY; render(true); scrollTo(0, y); }
  else if (R.page === "camera") cloudCard();
}
function cloudReset() { FILMS = null; asked = false; pairFilms(); }

// Camera page: connect once, then it only says that it works.
function cloudCard() {
  if (!$("cloud")) return;
  const c = cloudLink(), n = FILMS?.length;
  $("cloud").innerHTML = `<div class="box"><h2>Matches from your camera</h2><p>${E(!c ? filmsErr || "Once your camera is connected, every finished match shows up by itself under Matches." :
      filmsErr || (n === undefined ? "Loading" : n ? `Connected. ${n} ${n > 1 ? "matches are" : "match is"} on your website.` : "Connected. The first match shows up under Matches after it is played."))}</p>
    ${c ? `<div class="rowBtns">${filmsErr ? `<button class="btn" id="cloudTry">Try again</button>` : `<a class="btn" href="#t/${HK.S.cur}/matches">See the matches</a>`}<button class="btn" id="cloudOff">Disconnect</button></div>`
      : `<form class="ytRow"><input id="cloudIn" type="password" autocomplete="off" placeholder="Website link" aria-label="Website link"><button class="btn">Connect</button></form>`}</div>`;
  if ($("cloudTry")) $("cloudTry").onclick = () => { filmsErr = ""; cloudReset(); drawCloud(); };
  if ($("cloudOff")) $("cloudOff").onclick = () => { localStorage.removeItem(CLOUD); filmsErr = ""; cloudReset(); cloudCard(); };
  const form = $("cloud").querySelector("form");
  if (form) form.onsubmit = e => { e.preventDefault();
    const [at, code] = $("cloudIn").value.trim().split("#"), ok = /^https:\/\/[\w.-]+\/?$/.test(at) || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/?$/.test(at);
    if (!ok || !/^[\w-]{20,100}$/.test(code || "")) return toast("That is not a website link. Copy the whole line.");
    try { localStorage.setItem(CLOUD, JSON.stringify({ at:at.replace(/\/$/, ""), code })); } catch { return toast("This browser does not allow saving"); }
    filmsErr = ""; cloudReset(); drawCloud(); };
}

// Recordings that belong to no planned match, as the same picture cards as the matches.
const filmCard = f => `<article class="mc film"><a class="go" href="#film/${f.id}" aria-label="Watch the recording of ${filmDay(f)}"><span class="pic"><img alt="" loading="lazy" src="${E(filmURL(f, ".jpg"))}" onerror="this.remove()"></span>
  <span class="fd"><b class="cut">${filmDay(f)}</b><small class="cut">${HK.fmtTime(filmTime(f))}, ${filmLong(f)}</small></span></a></article>`;
const recordings = (most, grid) => { const l = loose(); return R.fan || !l.length ? "" : `<section class="sec"><h2>From your camera</h2><div class="${grid}">${l.slice(0, most).map(filmCard).join("")}</div></section>`; };

// One recording: the video and what you do with it.
function filmPage() {
  const f = FILMS?.find(x => x.id === R.id), back = `<a class="txt" href="#t/${HK.S.cur}/matches">All matches</a>`;
  if (!f) return `${back}<div class="card empty">${E(filmsErr || (asked && FILMS || !cloudLink() ? "This recording is not here." : "Loading"))}</div>`;
  const [T, m] = matchOf(f) || [];
  return `<div class="filmTop">${back}<div class="teamHead"><h1>${E(m ? m.opp : filmDay(f))}</h1><div class="tools"><button class="btn" id="fShare">Share</button><a class="btn" href="${E(filmURL(f))}?save">Download</a><button class="btn" id="fDel">Delete</button></div></div>
      <p>${m ? E([T.name, filmDay(f), filmLong(f)].join(", ")) : `${HK.fmtTime(filmTime(f))}, ${filmLong(f)}`}</p></div>
    <video class="filmV" controls playsinline preload="metadata" poster="${E(filmURL(f, ".jpg"))}" src="${E(filmURL(f))}"></video>
    ${m || HK.demo ? "" : `<form class="ytRow filmName" id="fName"><label for="fOpp">Who did ${E(HK.team().name)} play?</label><input id="fOpp" maxlength="40" autocomplete="off" placeholder="Opponent"><button class="btn">Save</button></form>`}`;
}
function wireFilm() {
  const f = R.page === "film" && FILMS?.find(x => x.id === R.id);
  if (!f) return;
  $("fShare").onclick = () => share(filmURL(f));      // opens this one video, without the code: whoever has it can watch, not delete
  if ($("fName")) $("fName").onsubmit = e => { e.preventDefault();
    const opp = $("fOpp").value.trim(), T = HK.team(); if (!opp) return toast("Add the opponent's name");
    T.matches.push({ id:"x" + Date.now().toString(36), opp, oppKit:HK.KITS.find(k => k !== T.kit), at:filmTime(f).toISOString(), home:1, state:"done", film:f.id });
    if (HK.save()) { pairFilms(); render(); toast("Saved under " + T.name); } };
  $("fDel").onclick = async () => {
    if (!confirm(`Delete the video of ${filmDay(f)} for everyone? It cannot be brought back from here.`)) return;
    const r = await cloudAsk(cloudLink(), "/matches/" + f.id, "DELETE").catch(() => null);
    if (!r || !r.ok) return toast("Could not delete it. Try again.");
    FILMS = FILMS.filter(x => x !== f);
    for (const m of HK.S.teams.flatMap(t => t.matches)) if (m.film === f.id) delete m.film;
    HK.save(); pairFilms(); location.hash = `t/${HK.S.cur}/matches`; toast("Video deleted"); };
}
