# Matches go to the website by themselves

The camera sends each finished match (follow cam only) to the club's own storage at Cloudflare. The Camera page of the club website shows it.
Tested here with Cloudflare's local simulator, with the connection cut and the server killed in the middle. Not yet used with a real account.

## Setup, once, on a PC with Node.js

1. Make a Cloudflare account and switch on R2 storage in it (it asks for a payment card; see cost below).
2. In this folder: `npx wrangler login`, then `npx wrangler r2 bucket create hauk-matches`, then `npx wrangler deploy`. It prints the address, `https://hauk-matches.<you>.workers.dev`.
3. Make two different codes, running this twice: `node -e "console.log(require('crypto').randomBytes(16).toString('hex'))"`
4. Store them: `npx wrangler secret put CAMERA_CODE` and `npx wrangler secret put CLUB_CODE`. Never put them in a file here.
5. On the camera's phone page, Club website: paste `https://ADDRESS/#CAMERA_CODE`. On the club website, Camera page: paste `https://ADDRESS/#CLUB_CODE`.

## Good to know

- Cost: 10 GB a month is free, then $0.0185 per GB a month from 1 January 2027 ($0.015 before; https://developers.cloudflare.com/r2/pricing). A 100 minute match is about 4.5 GB, so two matches fit for free.
- The camera code can only add matches. The club code can list, watch and delete them, so give it only to people who may delete.
- Anyone who has the direct address of one video can watch that video. Deleting the match closes it.
- No internet, power cut, camera switched off: it goes on where it was. Nothing is deleted from the camera by itself.
- Test it without an account: a `.dev.vars` file with test codes, then `npx wrangler dev --local`. The camera side: `python3 ../test_camera.py`.
