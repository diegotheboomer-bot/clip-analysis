# Matches go to the website by themselves

The camera sends each finished match (follow cam only) to the club's own storage at Cloudflare. Connect it once on the Camera page of the club website; the matches then show on its Home and Matches pages, each on its own video page without analysis.
A club can also keep its matches on its own YouTube channel (Camera page, "Where should your matches stay?"). Then the website shows the picture and a button, and we store nothing.
Tested here with Cloudflare's local simulator, with the connection cut and the server killed in the middle. Not yet used with a real account.

## Setup, once, on a PC with Node.js

1. Make a Cloudflare account and switch on R2 storage in it (it asks for a payment card; see cost below).
2. In this folder: `npx wrangler login`, then `npx wrangler r2 bucket create hauk-matches`, then `npx wrangler deploy`. It prints the address, `https://hauk-matches.<you>.workers.dev`.
3. Make two different codes, running this twice: `node -e "console.log(require('crypto').randomBytes(16).toString('hex'))"`
4. Store them: `npx wrangler secret put CAMERA_CODE` and `npx wrangler secret put CLUB_CODE`. Never put them in a file here.
5. On the camera's phone page, Club website: paste `https://ADDRESS/#CAMERA_CODE`. On the club website, Camera page: paste `https://ADDRESS/#CLUB_CODE`.

6. Matches stay as long as the club is a member, and old ones are hardly watched. This moves them to storage at about half the price after 60 days:
   `npx wrangler r2 bucket lifecycle add hauk-matches old m/ --ia-transition-days 60`

## Go live from the website (Connect YouTube)

The club presses Connect YouTube once on the Go live page and signs in at Google. After that "Go live" makes the live video on the club's channel, the camera starts by itself
(it asks for orders every 4 seconds, `../remote.py`), and "End live" stops both. Code: `golive.js`. Setup, once, about 15 minutes, for all clubs:

1. [console.cloud.google.com](https://console.cloud.google.com): make a project, then APIs & Services, Library: switch on **YouTube Data API v3**.
2. Google Auth Platform: fill in the app name and email, audience **External**, and add the Google account of the test channel under Test users. Data access: add the scope `https://www.googleapis.com/auth/youtube`.
3. Clients, Create client, **Web application**. Authorised redirect URI: `https://ADDRESS/oauth` (the address `wrangler deploy` printed).
4. `npx wrangler secret put GOOGLE_ID` and `npx wrangler secret put GOOGLE_SECRET`, and paste the two values Google shows. Never put them in a file here or in a chat.
5. On YouTube, switch on live streaming for the channel (youtube.com/features). The first time can take 24 hours.

- While the Google project is in "Testing", the permission runs out after 7 days: press Connect YouTube again ([Google](https://developers.google.com/identity/protocols/oauth2#expiration)).
  Before real clubs use it, Google has to approve the app: own domain, privacy page, a short video of the sign-in. Start that some weeks before the first sale.
- Google allows 10,000 units a day for all clubs together ([list](https://developers.google.com/youtube/v3/determine_quota_cost)). A match takes about 10 (each call is 1): enough for hundreds of matches a day.
- The club's permission and the stream key stay in this server's private store. The website never gets them; the camera gets the key of one match.
- Whoever has the club code can go live and end it. The link for parents does not have that code.
- A camera without internet goes on recording. YouTube stays open for it; after 30 minutes without the camera the live video is closed.
- A match that was started on the camera's own page cannot be stopped from the website.
- Tested with a stand-in for Google and the real camera program on a recording (`node test_golive.mjs`, `python3 ../test_camera.py`). Not yet with the real YouTube.

## Connect YouTube in the iPhone app

The app signs in at Google by itself, without this server. Do steps 1 and 2 above, then: Clients, Create client, **iOS**, bundle ID `com.sidelinecam.club`.
Google shows a client ID that ends in `.apps.googleusercontent.com`. It is public, not a secret. Put it in `pitchcam/web/app/phone/content.json` as `"google": "..."`, run `python3 ios/online.py`, publish `app/`: opened apps have it after the next start.
The same 7 days and the same approval by Google count here. When the camera is there, go live needs the club's permission on this server as well: connect once more, on the website.

## Matches on YouTube

- The camera asks the website before it sends a match. If the club chose YouTube and the match was live from start to end (99 % of the pictures), only its time is kept.
  If the stream had a gap, the match goes to the website, so it is never lost.
- The website finds the video by itself in the channel's public list (`youtube.com/feeds/videos.xml`, the last 15 videos), by the time it went live, 45 minutes either way.
  An unlisted video is not in that list: paste its link on the match. Matches started with Go live on the website need neither: that video is known.
- "Keep it on YouTube instead" on a match deletes our copy, but only after YouTube says it has the video.
- Read from the real list of a real channel; the choice and the button were tested with a stand-in for YouTube, not yet with a club's channel.

## The full view, for training our own software

The camera can also send both camera recordings to a second store, `hauk-full`. Off by default: the switch is on the camera's phone page, "Help improve Hauk".

- Make the store before `npx wrangler deploy`: `npx wrangler r2 bucket create hauk-full`.
- **Do this too, the phone page promises it:** `npx wrangler r2 bucket lifecycle add hauk-full old f/ --expire-days 90`. It deletes every full view after 90 days.
- No code and no web address opens this store. Only somebody signed in to our Cloudflare account can.
- Deleting a match on the club website deletes its full view as well, and the camera cannot send it again. Pictures already cut out for training must be removed by hand.
- Sent after the follow cams, not during a match, not over a phone hotspot (`nmcli` has to call the network metered: check this on the board).
- About 6 GB for a full match (H.265, 4 Mbit/s per camera, made by the board's video chip). At 20 Mbit/s upload that is 40 minutes.
  The quality is a guess until the first real recording: compare the ball and the shirt numbers in it with the 16 Mbit/s original.
- One `CAMERA_CODE` is for one club. For many clubs each camera needs its own code first.
- **Before the first club switches it on:** a written agreement that allows training, and for players under 18 one that covers the parents. Have a lawyer check it.
  Veo has this in its contract: clause 4.3 of its [data processing agreement](https://www.veo.com/legal/security-gdpr-compliance).

## Good to know

- Cost: 10 GB a month is free, then $0.0185 per GB a month from 1 January 2027 ($0.015 before; https://developers.cloudflare.com/r2/pricing). A full match is about 2.3 GB (1080p, 3 Mbit/s), so four matches fit for free (one, with the full view).
- The camera code can only add matches. The club code can list, watch and delete them, so give it only to people who may delete.
- Anyone who has the direct address of one video can watch that video ("Share" on the video page gives that address, without the club code). Deleting the match closes it.
- A recording that starts within two hours of a planned match is shown as that match. Others are listed by date until somebody types the opponent.
- No internet, power cut, camera switched off: it goes on where it was. When the next match does not fit, the camera removes the oldest matches that have arrived, the full view first. A match that has not arrived anywhere stays.
- The camera's phone page gives only the follow cam. The two full camera pictures cannot be downloaded from it.
- Test it without an account: a `.dev.vars` file with test codes, then `npx wrangler dev --local`. The camera side: `python3 ../test_camera.py`.
