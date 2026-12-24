# What a match costs us, and what to charge

Prices looked up 24 Dec 2026, turned into euros at 1.0678 dollars (ECB, 23 Dec). All before VAT. A full match = 97 minutes of film.
The analysis time is measured on the 11 December match (50.5 minutes of play) and scaled up; it has never been run on a full match in one go.

## Per match

| What | Cost | From |
|---|---|---|
| Analysis: find players and ball | about EUR 3.00 | 3.7 h on a rented RTX 4090 at $0.89/h. Measured: 1.9 h for 50.5 min (two runs) |
| Analysis: tracking, passes, page data | about EUR 1.00 | 1.2 h on the same machine. Measured: 37 min for 50.5 min on 4 processor cores |
| Keep the follow cam on the website | EUR 0.08 a month, EUR 0.91 a year | 4.4 GB (6 Mbit/s) at $0.0185 per GB a month, Cloudflare R2, the price from 1 Jan 2027 |
| Private wide copy for the analysis, deleted after a month | EUR 0.08, once | about 4.5 GB (the shirt numbers need this quality). Not built yet |
| People watching it | EUR 0 | R2 does not charge for traffic |
| Live on YouTube | EUR 0 | an own live player would cost $1 per 1,000 minutes watched (Cloudflare Stream) |
| Card payment | 2.2% + EUR 0.25 | Stripe Portugal: 1.5% + 0.25, and 0.7% for subscriptions |

So: **about EUR 4 to analyse, about EUR 1 a year to keep.** No AI assistant is part of it.

Fixed: Cloudflare Workers $5 a month, a database with logins about $25 a month (Supabase Pro), a domain. Not in here: support, returns, tax advice,
and the **detector licence**: our models are trained with Ultralytics YOLO, so a closed product needs their Enterprise licence (price only on request) or our own
training on a free detector (see AGENTS.md, Licensing).

Cheaper later: `balldetect.py` sends the ball model one tile at a time, 14 per picture. In groups, or only near the play, it should be several times
faster. Not measured yet.

## Plans that work with these costs (proposal, not decided)

Costs are for a customer who uses everything, with the film kept for the months shown.

| Plan | Price a month | Analysed matches a month | Kept | Teams | Costs us | Left |
|---|---|---|---|---|---|---|
| Normal | EUR 19 | 0 (4 filmed) | 6 months | 1 | EUR 2.50 | EUR 16.50 |
| Pro | EUR 49 | 4 | 12 months | 1 | EUR 21 | EUR 28 |
| Team | EUR 79 | 8 | 12 months | 1 | EUR 42 | EUR 37 |
| Club | EUR 199 | 20, shared | 12 months | 5 | EUR 104 | EUR 95 |

- Extra match EUR 20: about EUR 14.50 left.
- **EUR 750 once for unlimited analysis loses money:** at 30 matches a year it is used up after about 4 years, at 60 a year after about 2.5.
- The limit to sell is analysed matches. Storage is cheap; months kept is a second, softer limit.
- Veo, to compare: EUR 45 to 165 a month in Europe, analytics extra (tacticam.app, 9 Oct 2026). US yearly prices: Starter $999 with 10 hours a month and
  footage kept 6 months, live $240 and analytics $799 on top (academyparent.com, 27 Oct 2026).

Sources: runpod.io/pricing, developers.cloudflare.com/r2/pricing, developers.cloudflare.com/stream/pricing, developers.cloudflare.com/workers/platform/pricing,
stripe.com/en-pt/pricing, supabase.com/pricing, academyparent.com/us/cameras/veo-cost, tacticam.app/en/blog/camera-veo-prix-alternative
