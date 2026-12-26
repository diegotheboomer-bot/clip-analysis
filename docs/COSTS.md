# What a match costs us, and what to charge

Prices looked up 24 Dec 2026, turned into euros at 1.0678 dollars (ECB, 23 Dec). All before VAT. A full match = 97 minutes of film.
The analysis time is measured on the 11 December match (50.5 minutes of play) and scaled up; it has never been run on a full match in one go.

## Per match

| What | Cost | From |
|---|---|---|
| Analysis: find players and ball | about EUR 3.00 | 3.7 h on a rented RTX 4090 at $0.89/h. Measured: 1.9 h for 50.5 min (two runs) |
| Analysis: tracking, passes, page data | about EUR 1.00 | 1.2 h on the same machine. Measured: 37 min for 50.5 min on 4 processor cores |
| Keep the follow cam on the website | EUR 0.04 a month, EUR 0.47 a year | 2.3 GB (1080p at 3 Mbit/s, see below) at $0.0185 per GB a month, Cloudflare R2, the price from 1 Jan 2027 |
| Private wide copy for the analysis, deleted after a month | EUR 0.08, once | about 4.5 GB (the shirt numbers need this quality). The camera now sends both views unstitched (`upload.py`); stitching them on our side is not built |
| People watching it | EUR 0 | R2 does not charge for traffic |
| Live on YouTube | EUR 0 | an own live player would cost $1 per 1,000 minutes watched (Cloudflare Stream) |
| Card payment | 2.2% + EUR 0.25 | Stripe Portugal: 1.5% + 0.25, and 0.7% for subscriptions |

So: **about EUR 4 to analyse, about EUR 0.50 a year to keep.** No AI assistant is part of it.

Fixed: Cloudflare Workers $5 a month, a database with logins about $25 a month (Supabase Pro), a domain. Not in here: support, returns, tax advice,
and the **detector licence**: our models are trained with Ultralytics YOLO, so a closed product needs their Enterprise licence (price only on request) or our own
training on a free detector (see AGENTS.md, Licensing).

Cheaper later: `balldetect.py` sends the ball model one tile at a time, 14 per picture. In groups, or only near the play, it should be several times
faster. Not measured yet.

## The start: live and follow cam, no analysis yet (owner, 24 Dec 2026)

Streams go to the club's YouTube. The recording is on the club website, without analysis and at half the size. The full view comes only to us, to train on. The analysis is released later.

| Per full match | Cost |
|---|---|
| Live on YouTube | EUR 0 |
| Keep the follow cam | EUR 0.04 a month |
| Keep the full view for 90 days | EUR 0.30, once (about 5.8 GB) |

A club with 4 matches a month, kept for 6 months, costs about EUR 2.15 a month in storage once it is full (EUR 0.95 without the full view). So the EUR 19 plan below already works on its own.

**Matches kept for as long as the club pays** (owner, 24 Dec 2026; 4 matches a month, 2.3 GB each, prices from 1 January 2027):

| After | Matches | Stored | A month, normal storage | A month, moved to the cheaper kind after 60 days |
|---|---|---|---|---|
| 1 year | 48 | 110 GB | EUR 1.91 | EUR 1.03 |
| 3 years | 144 | 331 GB | EUR 5.74 | EUR 3.10 |
| 5 years | 240 | 552 GB | EUR 9.56 | EUR 5.17 |

The cheaper kind also charges about EUR 0.01 per GB when a match is watched. One command switches it on (`pitchcam/cloud/README.md`).
A club that keeps its matches on YouTube costs us nothing for them: the website shows the picture and a button.

**How small the website copy can be** (measured 24 Dec 2026). Four clips of 8 s: two from the 11 December match, two cut from a sharper panorama, private testing only.
First made at 6 Mbit/s like the camera does, then again smaller, and compared with the clean clip (VMAF, 100 = the same):

| | 11 Dec match | Sharper footage |
|---|---|---|
| 6 Mbit/s, what the camera records | 96, 96 | 98, 99 |
| 1080p, 4 Mbit/s | 93, 93 | 94, 94 |
| **1080p, 3 Mbit/s (chosen)** | 92, 92 | 92, 92 |
| 1080p, 2 Mbit/s | 89, 91 | 86, 88 |
| 720p, 2 Mbit/s | 92, 93 | 82, 86 |

On enlarged stills no difference on the players at 3 Mbit/s. H.264, because old club computers may not play H.265. Encoded on a PC: the board's video chip may need a bit more,
and night matches have more noise. Check both on the first real recording (`WEB_MBIT` in `upload.py`). The camera keeps the 6 Mbit/s original until it needs the room for the next match.

**YouTube and children:** YouTube may remove a live stream with players under 16 when no adult is visibly with them, or switch its chat off, and a channel can lose live
streaming ([YouTube Help](https://support.google.com/youtube/answer/2853834?hl=en), read 24 Dec 2026). It does not say how it treats football matches. So a youth match must
never depend on YouTube alone: for youth teams choose "On this website".

## Plans (28 Dec 2026, as shown on the shop preview)

The owner wants a fixed price for a number of games, like Veo, that always makes a profit. Without VAT, one camera, live included, yearly = 10 months. Games stay as long as the club pays.
"Left" is a month for a club that uses every game and pays yearly: after storage (moved to the cheaper kind after 60 days), our full view for 90 days and card fees.

| Plan | A month | A year | Games a month | Teams | Left, year 1 | Left, year 5 | Left, year 5, every game 2.5 hours |
|---|---|---|---|---|---|---|---|
| Starter | EUR 29 | EUR 290 | 5 | 1 | EUR 20.60 | EUR 15.50 | EUR 11.60 |
| Team | EUR 49 | EUR 490 | 10 | 2 | EUR 34.00 | EUR 23.60 | EUR 15.80 |
| Club | EUR 99 | EUR 990 | 30 | all | EUR 62.80 | EUR 31.80 | EUR 8.40 |

- Analysis, later: + EUR 39 a month (390 a year) for 5 games on Starter, + EUR 79 (790 a year) for 10 games on Team and Club. Left when paid yearly: EUR 11.80 and 24.40 a month, and still EUR 0.80 and 2.40 if every game lasts 2.5 hours.
- A game may last up to 2.5 hours (3.4 GB). After that number of games: going live still works, the recording waits on the camera until next month or a bigger plan. Nothing is charged by surprise. **Not built yet:** counting, sign-up, payment.
- After year 5 a full Club plan needs cheaper storage: Hetzner is about EUR 6.50 per TB a month, Cloudflare EUR 9.40 for old games and 17.30 for new ones (27 Dec 2026).
- Veo's own shop in Europe (owner's screenshots, 28 Dec 2026, a year): Starter EUR 579 (1 team, 10 hours a month, 15 users), Team EUR 929 (1 team, 20 hours, 30 users), Club EUR 1,159 (10 teams, 200 hours, 300 users),
  Enterprise EUR 1,979 (20 teams, 600 hours, 600 users); + EUR 359 live, + EUR 799 analytics. The screenshots do not say whether VAT is in it.

- Fixed costs of about EUR 30 a month are paid by two clubs. Not counted: support, returns, tax, our own time and the detector licence.
- **The detector licence matters before the first sale, also without analysis:** the camera itself finds players and ball to follow the play. Train on a free detector (see AGENTS.md) or ask for a quote.
- **The camera hardly earns anything:** EUR 999 with 23% VAT is EUR 812 for us, and the prototype parts cost about EUR 670 (with VAT, bought one by one). The plans earn the money.
- **EUR 750 once for unlimited analysis loses money:** at 30 matches a year it is used up after about 4 years, at 60 a year after about 2.5.
- Veo, to compare. Europe: camera EUR 999 without VAT, plans EUR 45 to 165 a month without VAT (tacticam.app, 9 Oct 2026, a competitor quoting Veo's shop). US, paid yearly:
  Starter $999 (10 hours a month, kept 6 months), Team $1,399 (20 hours, 12 months), Club $1,699 (200 hours, 12 months); live $240 and analytics $799 on top of Starter
  (academyparent.com, 27 Oct 2026). Veo's own price page showed no numbers on 26 Dec 2026.

Sources: runpod.io/pricing, developers.cloudflare.com/r2/pricing, developers.cloudflare.com/stream/pricing, developers.cloudflare.com/workers/platform/pricing,
stripe.com/en-pt/pricing, supabase.com/pricing, academyparent.com/us/cameras/veo-cost, tacticam.app/en/blog/camera-veo-prix-alternative
