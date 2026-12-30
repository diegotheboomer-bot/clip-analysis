# Club accounts

One server for all clubs: signing in, roles, invitations, teams and matches, the plan, and the recordings.
Used by the iPhone app (`ios/App/Server.swift`, `Account.swift`) and the web page `pitchcam/web/app/my.html`.
The older `pitchcam/cloud/worker.js` (one club, for the Hauk Cam box) is separate; joining the two is not built.

**State:** running since 29 December 2026. Email and Stripe are only tested with stand-ins.

| Role | May do |
|---|---|
| Admin | everything in the club, the plan, other admins and coaches |
| Coach | film, plan matches, squad and people of the own team |
| Player, supporter (`parent` in the code) | watch the matches of the own team. They never get player names or numbers |

Watching needs no account, like YouTube: `GET /feed` (live first, own and followed teams before all others), `GET /teams?q=` (search), `GET /teams/<id>/page` (all public games of a team) and `GET /matches/<id>/films`. A match is public when an admin switched on "Everyone can watch our games" for the team (off by default), the match itself is not set to "Only the team", and the club has a plan. Planned games are never shown to strangers. Three reports hide a match from strangers. Without an account the app keeps the followed teams itself and sends them as `?f=`.

**Live at Hauk** (`/matches/<id>/air`, `ios/App/OwnLive.swift`, `Reel.swift`): the phone cuts the match into pieces of about 4 seconds and puts them into the storage under `l/<match>/`, then the list of all pieces (HLS). `GET /matches/<id>/air` gives whoever may watch a link for six hours. Viewers are about 15 to 20 seconds behind. Without internet the pieces wait on the phone; with little internet the quality goes down. A live match and its recording are one game of the plan. Afterwards the pieces are the video, until the sharper recording is uploaded; then the app deletes them. Safari plays it by itself, other browsers with `hls.js` (Apache-2.0).
Costs (prices of 30 Dec 2026): 90 minutes with 100 viewers are about 270,000 requests, about EUR 0.15; needs the Workers plan of $5 a month, the free one stops at 100,000 requests a day.
To switch it on: `wrangler d1 execute hauk-club --remote --file schema.sql` (adds the table `airs`), `wrangler deploy`, publish `app/`, a new version of the iPhone app. **Not switched on yet**; tested with the local simulator, Chromium and the app's sending code on Linux, never with a real iPhone. The Hauk Cam itself cannot send here yet.

Rules: a plan counts recordings per calendar month (Starter 5, Team 10, Club 30). A deleted recording is not given back.
When a plan ends: 3 days later no new recordings go up. Nothing is deleted by itself and what is there can still be watched.

## Switching it on

Done on 29 December 2026: steps 1 to 3, `SIGN`, `SITE` and `wrangler deploy`. Database and bucket were made with `--jurisdiction eu`. Connected through `content.json`. Open: email (`MAIL_KEY`, `MAIL_FROM`, then take out `"email": false`), Stripe.

Needed: a Cloudflare account with R2 switched on, an own web address (for sending email), a Resend account for the emails, a Stripe account.
Keys are typed into `wrangler secret put` on the own computer, never into a chat or a file.

1. `npm install -g wrangler`, then `wrangler login`. All commands run in this folder.
2. `wrangler d1 create hauk-club`, put the printed id into `wrangler.toml`. Then `wrangler d1 execute hauk-club --remote --file schema.sql`.
3. `wrangler r2 bucket create hauk-films`.
4. `wrangler secret put` for each of these:
   - `SIGN`: a long random text (`openssl rand -hex 32`), signs the video links
   - `MAIL_KEY`: the key of Resend. `MAIL_FROM`: for example `Hauk <code@your-address>`; the address has to be confirmed at Resend first
   - `SITE`: the address of `my.html`, people come back there after paying
   - `STRIPE_KEY`, `STRIPE_HOOK`: from step 6. Until then everything works except the plan
5. `wrangler deploy` prints the address of the server. Put it as `"server": "https://..."` into `pitchcam/web/app/phone/content.json`, run `python3 ios/online.py`, publish `app/`. The app and the web page take it from there, without a new version.
6. Stripe, first in test mode: six monthly/yearly prices with the lookup keys `starter_month`, `starter_year`, `team_month`, `team_year`, `club_month`, `club_year`.
   A webhook to `https://<server>/stripe` for `checkout.session.completed` and `customer.subscription.created`, `updated`, `deleted`. Switch on the customer portal.
   With Stripe Tax set up: `wrangler secret put TAX` with `1`. Ask an accountant about VAT before real sales.

Google on the web page: in the Google project make a second client ID, type "Web application", with `https://diegotheboomer-bot.github.io` under "Authorised JavaScript origins". The ID is public. It goes into `GOOGLE_AUD` in `wrangler.toml` (after a comma, then `wrangler deploy`) and as `"googleWeb"` into `content.json`. `"sells": true` in `content.json` shows the plans, only once Stripe works.
A plan belongs to the club and the club to the email of who made it: the same Google account on the web page and in the app shows the same plan, nothing has to be connected.

Before real clubs: a privacy page and terms (these are often children), a data agreement with the clubs, Google's check of the YouTube permission, and Sign in with Apple in the app if Apple asks for it (the server already understands it).

## Checking

`WRANGLER=/path/to/wrangler/bin/wrangler.js node test.mjs` runs the checks. `node test.mjs serve` leaves it running for trying out:
then `http://localhost:<port>/my.html?server=http://127.0.0.1:8791`, and `http://127.0.0.1:8792/code` gives the last code that was "sent".
