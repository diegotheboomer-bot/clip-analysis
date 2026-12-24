# Matches go to the website by themselves

The camera sends each finished match (follow cam only) to the club's own storage at Cloudflare. Connect it once on the Camera page of the club website; the matches then show on its Home and Matches pages, each on its own video page without analysis.
Tested here with Cloudflare's local simulator, with the connection cut and the server killed in the middle. Not yet used with a real account.

## Setup, once, on a PC with Node.js

1. Make a Cloudflare account and switch on R2 storage in it (it asks for a payment card; see cost below).
2. In this folder: `npx wrangler login`, then `npx wrangler r2 bucket create hauk-matches`, then `npx wrangler deploy`. It prints the address, `https://hauk-matches.<you>.workers.dev`.
3. Make two different codes, running this twice: `node -e "console.log(require('crypto').randomBytes(16).toString('hex'))"`
4. Store them: `npx wrangler secret put CAMERA_CODE` and `npx wrangler secret put CLUB_CODE`. Never put them in a file here.
5. On the camera's phone page, Club website: paste `https://ADDRESS/#CAMERA_CODE`. On the club website, Camera page: paste `https://ADDRESS/#CLUB_CODE`.

## The full view, for training our own software

The camera can also send both camera recordings to a second store, `hauk-full`. Off by default: the switch is on the camera's phone page, "Help improve Hauk".

- Make the store before `npx wrangler deploy`: `npx wrangler r2 bucket create hauk-full`.
- **Do this too, the phone page promises it:** `npx wrangler r2 bucket lifecycle add hauk-full old f/ --expire-days 90`. It deletes every full view after 90 days.
- No code and no web address opens this store. Only somebody signed in to our Cloudflare account can.
- Deleting a match on the club website deletes its full view as well, and the camera cannot send it again. Pictures already cut out for training must be removed by hand.
- Sent after the follow cams, not during a match, not over a phone hotspot (`nmcli` has to call the network metered: check this on the board).
- About 6 GB for a full match (H.265, 4 Mbit/s per camera, made by the board's video chip). At 20 Mbit/s upload that is 40 minutes.
  The quality is a guess until the first real recording: compare the ball and the shirt numbers in it with the 25 Mbit/s original.
- One `CAMERA_CODE` is for one club. For many clubs each camera needs its own code first.
- **Before the first club switches it on:** a written agreement that allows training, and for players under 18 one that covers the parents. Have a lawyer check it.
  Veo has this in its contract: clause 4.3 of its [data processing agreement](https://www.veo.com/legal/security-gdpr-compliance).

## Good to know

- Cost: 10 GB a month is free, then $0.0185 per GB a month from 1 January 2027 ($0.015 before; https://developers.cloudflare.com/r2/pricing). A full match is about 2.3 GB (1080p, 3 Mbit/s), so four matches fit for free (one, with the full view).
- The camera code can only add matches. The club code can list, watch and delete them, so give it only to people who may delete.
- Anyone who has the direct address of one video can watch that video ("Share" on the video page gives that address, without the club code). Deleting the match closes it.
- A recording that starts within two hours of a planned match is shown as that match. Others are listed by date until somebody types the opponent.
- No internet, power cut, camera switched off: it goes on where it was. Nothing is deleted from the camera by itself.
- Test it without an account: a `.dev.vars` file with test codes, then `npx wrangler dev --local`. The camera side: `python3 ../test_camera.py`.
