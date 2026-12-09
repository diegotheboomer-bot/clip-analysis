# Site design audit (9 Dec 2026)

Live site checked: https://diegotheboomer-bot.github.io/clip-analysis/ (`#match`, `#analysis`, `#players`, `#events`,
`app/dashboard.html`), headless Chromium at 1440x900 and 390x844 (phone). Brief for the redesign of the match and
analysis pages. Fix the bugs first, then the design rules.

## 1. Bugs (seen on the live site, not opinions)

1. **Team shape pitches are empty** (`#analysis`, "With the ball" / "Without the ball"). They stay empty after scrolling
   and waiting, with no console errors. The numbers under them (width, length, back line) do show.
2. **Player comparison bars are empty** (`#players`). The first load shows bars only for A3 and B2. After scrolling,
   no bars show at all, though the player names do.
3. **Phone: the floating team filter covers content.** On `#analysis` it sits over the possession clock ("0:00.0").
   Give it reserved space, or hide it while it covers a video or card.
4. **Match stats bars read wrongly.** "Passes completed 6 v 0" and "Pass accuracy 86% v 0%" both show an almost full
   orange bar across the row. Interceptions 1 v 1 shows two grey bars. A bar should show each side's share, so a tie
   reads as two equal halves.
5. **Charts draw only when scrolled into view.** Full-page screenshots, printing and share previews show empty pitches
   (pass network). Draw them once on load and animate only on top of that.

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
