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

## Plans (proposal of 26 Dec 2026, not decided)

Without VAT, like Veo shows its prices. One camera. Matches stay as long as the club pays, moved to the cheaper storage after 60 days. "Left" is for a customer who uses everything, after storage, card fee and analysis.

| Plan | A month | A year | Matches a month | Analysed | Left, year 1 | Left, year 3 |
|---|---|---|---|---|---|---|
| Team | EUR 19 | EUR 190 | 6, 1 team | 0 | EUR 16.50 | EUR 13.50 |
| **Club** | EUR 39 | EUR 390 | 20, all teams | 0 | EUR 32 | EUR 21.50 |
| Team + analysis (later) | EUR 59 | EUR 590 | 6 | 4 | EUR 39.50 | EUR 36.50 |
| Club + analysis (later) | EUR 129 | EUR 1,290 | 20 | 12 | EUR 72 | EUR 61.50 |

- Extra analysed match EUR 12: about EUR 7.50 left. Live streaming is in every plan: it goes to YouTube and costs us nothing.
- The number of matches must be limited: 20 matches a month kept for 5 years cost EUR 27 a month to store. Matches kept on YouTube cost nothing and do not count.
- Fixed costs of about EUR 30 a month are paid by two clubs. Not counted: support, returns, tax, our own time and the detector licence.
- **The detector licence matters before the first sale, also without analysis:** the camera itself finds players and ball to follow the play. Train on a free detector (see AGENTS.md) or ask for a quote.
- **The camera hardly earns anything:** EUR 999 with 23% VAT is EUR 812 for us, and the prototype parts cost about EUR 670 (with VAT, bought one by one). The plans earn the money.
- **EUR 750 once for unlimited analysis loses money:** at 30 matches a year it is used up after about 4 years, at 60 a year after about 2.5.
- Veo, to compare. Europe: camera EUR 999 without VAT, plans EUR 45 to 165 a month without VAT (tacticam.app, 9 Oct 2026, a competitor quoting Veo's shop). US, paid yearly:
  Starter $999 (10 hours a month, kept 6 months), Team $1,399 (20 hours, 12 months), Club $1,699 (200 hours, 12 months); live $240 and analytics $799 on top of Starter
  (academyparent.com, 27 Oct 2026). Veo's own price page showed no numbers on 26 Dec 2026.

Sources: runpod.io/pricing, developers.cloudflare.com/r2/pricing, developers.cloudflare.com/stream/pricing, developers.cloudflare.com/workers/platform/pricing,
stripe.com/en-pt/pricing, supabase.com/pricing, academyparent.com/us/cameras/veo-cost, tacticam.app/en/blog/camera-veo-prix-alternative

Storage price change (Cloudflare price page, read 26 Dec 2026): R2 goes from $0.015 to $0.0185 per GB and month. New accounts pay it from 1 January 2027, existing ones from 15 March 2027. The storage rows above are about 23% higher from then on, still well under EUR 1 a match and year.
