# Site design audit (9 Dec 2026)

Done in the same change (9 Dec): animations shortened to 0.3-0.5 s, endless background loops removed, text sizes
merged onto one scale (12 px minimum, 11 px only for uppercase labels), plus the premium layer in section 5.

Live site checked: https://diegotheboomer-bot.github.io/clip-analysis/ (`#match`, `#analysis`, `#players`, `#events`,
`app/dashboard.html`), headless Chromium at 1440x900 and 390x844 (phone). Brief for the redesign of the match and
analysis pages. Fix the bugs first, then the design rules.

## 1. Bugs (re-checked 9 Dec; corrected)

Re-checked locally after the first pass. Three of the five "bugs" were mistakes in my test, not in the site:
- Team shape and player comparison are **not** empty. They draw when scrolled into view. A full-page screenshot resizes
  the window, the charts redraw, and they wait to be scrolled into view again. A real visitor sees them.
- The match stats bars are **correct**: 6 v 0 passes is a 100% share, and the 1 v 1 tie already shows two equal halves.

Real and fixed in the same change:
- On phones the floating team filter covered content. It is now part of the dock, which slides away while you scroll
  down and comes back when you scroll up.
- Charts are also revealed for printing (`beforeprint`), and the reveal threshold went from 25% to 8% visible.

## 2. Rules to apply (with sources)

- **Motion length:** most UI animation should take 100–400 ms. 400 ms is already "very slow", only for big moves.
  Toggles and checkboxes should take about 100 ms, dialogs 200–300 ms ([NN/g, animation duration](https://www.nngroup.com/articles/animation-duration/)).
  The site now uses 0.55–1.1 s in many places: `grow 1.1s`, `width .9s`, `width .8s`, `flex-grow .8s`,
  `transform .8s`, `opacity .9s`, `transform .6s`, `pop .55s`. Bring them to 150–350 ms and use one shared easing.
- **No endless motion behind content:** `drift1` 26 s, `drift2` 32 s, `hue` 9 s and `glow` 1.8 s loop forever. Keep at
  most one subtle loop, and only on the "live"/record dot. The page already has a `prefers-reduced-motion` rule that
  turns animation off; keep it.
- **Type scale:** the overview page uses about 16 different text sizes (10, 10.5, 11, 11.5, 12, 12.5, 13, 13.3, 13.5,
  14, 14.5, 15, 16, 17, 18, 22, 24, 26, 28, 64 px). The most common size is 11 px (154 elements). Use one modular
  scale of 5–6 steps, for example 12 / 14 / 16 / 20 / 28 / 40 (ratio about 1.25), and nothing under 12 px.
  The golden ratio (1.618) is one possible scale ratio. It has no proven aesthetic advantage
  ([Fast Company](https://www.fastcompany.com/3044877/the-golden-ratio-designs-biggest-myth)), and NN/g treats it as a
  helpful reference, not a rule ([NN/g, golden ratio](https://www.nngroup.com/articles/golden-ratio-ui-design/)).
  What matters is using **one** scale consistently, not which ratio it is.
- **Spacing:** use one spacing scale (4 / 8 / 12 / 16 / 24 / 32 / 48) for padding and gaps, with no one-off values.
- **Tap targets:** at least 24x24 CSS px (WCAG 2.2, 2.5.8, level AA), and 44x44 to be comfortable on the phone (AAA)
  ([W3C](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum)). The pass network's "min passes" chips
  (auto / 1 / 2 / 3 / 5) and the map zoom buttons look smaller than that: measure them and fix.
- **Simplicity:** each card gets one title, one line of explanation at most, and the chart. Move the long grey
  explanations (Possession flow, Pass network, Passing, Team shape, Intensity, the footers) behind an "i" tooltip.
  Today, almost every card starts with 3–4 lines of 11–12 px grey text.

## 3. Layout issues per page

- **Analysis:**
  - The Passing card puts two narrow team columns in a full-width card, so the right ~40% is empty. Give each team
    half the width, or put the passing stats beside the pitch.
  - The possession chart is mostly a flat grey area: use a thinner band, or show only the line.
  - On the phone, the period chips wrap onto two lines: make them a scrollable row.
- **Players:** the comparison takes a big card for one bar per player. Once the bars work, size the card to fit.
- **Overview:** the eight stat rows have the same weight. Make Possession, Passes and Distance stand out, and put the
  rest in a smaller grid.
- **App dashboard (`app/dashboard.html`):** the cleanest page. Use it as the reference style for the others: cards,
  spacing, small number of type sizes.

## 4. Keep

- The colour rule in `match/index.html`: neutral glass for controls, measured kit colours for teams, orange only for
  play / selection / highlights, red only for a lost ball.
- The honesty notes (demo names, tracking IDs not shirt numbers), but shorten them to one line.

## 5. Premium layer (done 9 Dec, reference: the owner's Content Rewards screenshot)

- **Dock**: one floating glass bar at the bottom of every match page holds the team filter, the period filter (a
  filter icon; hovering or tapping slides the period chips out) and search. It slides away while reading down.
- **Search** (`/` focuses it): a compact pill that grows when clicked. Results rise above it: players (photo, team ring,
  distance), moments (plays the clip) and sections (jumps to the card). Arrow keys plus Enter work.
- **Moments carousel** on Overview: one card per event with a frame grabbed from the follow cam in the browser. Cards
  grow a little under the pointer and the picture zooms, with a play button. See all leads to Events, and the arrows scroll the row.
- **Hover**: squad cards, highlight clips and stat tiles lift and scale a little (spring curve, 0.3 s), and press back on click.
