# Distribution — one place to publish, running on this MacBook

Uploading by hand means four sets of copy-paste and four places to get a number
wrong. This is the self-hosted alternative: **Postiz** in Docker, on this
machine, with the videos and the copy still coming out of the frozen runs.

Two reasons it is self-hosted rather than rented:

1. The file never goes through someone else's storage on the way to YouTube.
2. It is free, and every network is included — Postiz Cloud's only real
   advantage is that its OAuth apps are already registered.

That advantage is also the catch: **running it yourself makes you the app
developer.** Two apps, registered once — one Google project, one Meta app —
cover all four networks this channel needs.

```
lab/                    video/                        this stack
frozen run  ────────►   render.py ──► out/*.mp4  ──►  Postiz  ──►  YouTube
                        upload sheet ──► copy            │        Facebook
                                                        └──────► Threads
```

The numbers on the cards still come from `lab/bots/<Bot>/repro/<run>/`. The
stack publishes; it never computes.

---

## What runs

The stack lives outside the repo, at `~/postiz`, cloned from
[`gitroomhq/postiz-docker-compose`](https://github.com/gitroomhq/postiz-docker-compose).
Edits to it, all in `~/postiz` and outside the repo:

- `docker-compose.yaml`: `JWT_SECRET`, `DISABLE_REGISTRATION: 'true'`, the
  YouTube client ID/secret, `DISABLE_SSRF_PROTECTION: 'true'`, and a read-only
  mount of `./nginx.conf`.
- `nginx.conf`: stock config plus a second `listen 4007;` in the server block.
  `FRONTEND_URL` is `http://localhost:4007` (host port, safe on macOS where
  AirPlay uses 5000), so without this the upload worker can't fetch its own
  `/uploads/...`: it gets `ECONNREFUSED 127.0.0.1:4007` from inside the
  container. The SSRF guard also rejects loopback, hence
  `DISABLE_SSRF_PROTECTION`. With both in place, media paths stay in their
  normal `http://localhost:4007/uploads/...` form and uploads need no DB
  patching. The stack is single-user and bound to `127.0.0.1` only.

| Container | Port | What it is |
|---|---|---|
| `postiz` | **4007** → 5000 | the app: calendar, composer, uploads |
| `postiz-postgres` | — | its database |
| `postiz-redis` | — | queue and cache |
| `temporal` | 7233 (loopback) | runs scheduled posts — this is the thing that wakes up and publishes |
| `temporal-postgresql` | — | Temporal's own database |
| `temporal-elasticsearch` | — | Temporal's visibility store, 256 MB heap |
| `temporal-admin-tools` | — | `tctl` shell, for debugging |
| `temporal-ui` | 8080 (loopback) | what Temporal is doing, when a post does not fire |

Eight containers, about 3 GB of RAM, for one user. On this machine (M5, 24 GB,
Docker given 10 CPUs / 8 GB) that is comfortable.

### Day to day

```bash
cd ~/postiz
docker compose up -d          # start
docker compose ps             # what is healthy
docker compose logs -f postiz # when the UI lies
docker compose stop           # frees the RAM, keeps every post and account
```

Containers are `restart: always`, so they come back by themselves when Docker
Desktop starts. Docker Desktop's `AutoStart` is on (set 2026-12-18), so the
daemon itself comes up at login — no window to click. The Mac still has to be
awake for Temporal to fire anything. `docker compose stop` is how you get the
memory back when you are not publishing.

---

## First run

Done once, on 2026-12-18:

1. `docker compose up -d`, wait for `postiz` to report healthy (~2 min on a
   cold image pull).
2. The one account is `owner@botautopsy.local` (role `SUPERADMIN`, org
   *Bot Autopsy*), created against `POST /api/auth/register`. Its password is
   in `~/postiz/.account` (chmod 600, outside the repo).
3. `DISABLE_REGISTRATION: 'true'` is set in `docker-compose.yaml`, so
   `/api/auth/can-register` now returns `{"register":false}`. Without this,
   anyone who reaches port 4007 can create an account on your instance.

Secrets — client IDs, client secrets, `JWT_SECRET` — live in
`~/postiz/docker-compose.yaml` and nowhere else. They are not in this repo, and
they must not be.

---

## The Google app (YouTube)

One Cloud project, one OAuth client. ~20 minutes the first time.

1. <https://console.cloud.google.com> → **Create project** → `bot-autopsy`.
2. **APIs & Services → Library** → enable **YouTube Data API v3**, **YouTube
   Analytics API**, **YouTube Reporting API**.
3. **OAuth consent screen** → User type **External** → fill in the app name and
   support email → add your own Google account under **Test users**.
4. **Credentials → Create credentials → OAuth client ID → Web application**.
   Authorised redirect URI, exactly:

   ```
   http://localhost:4007/integrations/social/youtube
   ```

5. Copy the client ID and secret into `~/postiz/docker-compose.yaml`:

   ```yaml
   YOUTUBE_CLIENT_ID: '....apps.googleusercontent.com'
   YOUTUBE_CLIENT_SECRET: '...'
   ```

6. `docker compose up -d`, then **Add Channel → YouTube** in Postiz.

### Publish the app to "In production" before you rely on it

While the consent screen says **Testing**, Google issues a refresh token that
expires in **7 days** — the channel turns red in Postiz every week and has to be
reconnected by hand. On the consent screen page, hit **Publish app** and move
the status to **In production**. Google then shows an "unverified app" warning
once; **Advanced → Go to bot-autopsy** clears it. Single-user apps do not need
verification.

### No compliance audit needed (changed November 2026)

Until recently, videos uploaded through an unverified Google Cloud project were
locked to **private** until the project passed a compliance audit. Google lifted
that on 2 November 2026: uploads from unverified projects can be `public` or
`unlisted` within the default quota. So self-hosting YouTube is now a real
option — 100 `videos.insert` calls a day, which is 99 more than this channel
needs.

Source: [YouTube Data API revision history](https://developers.google.com/youtube/data/revision_history)
and [quota and compliance audits](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits).

### Verified first upload (2026-12-18)

Episode 01 (`out/trendrider_2024_9x16_cut_sound.mp4`) went through Postiz to
YouTube as **Private**: video id `gRo_2uUZzCU`, channel
`UCBGU1RQJdu8-1iLM9ci2nMA` (@bot_autopsy). Read back from the YouTube API:
private, 57 s, HD, `processingStatus: succeeded`, title, 15-line description
and all 10 tags intact. The upload itself was two API calls: multipart
`POST /api/media/upload-simple`, then `POST /api/posts` with
`type: 'now'` and `settings.type: 'private'`. Everything stays Private
until a posting time is chosen.

---

## The Meta app (Facebook Page, Instagram, Threads)

One app covers all three. ~20 minutes.

1. <https://developers.facebook.com/apps> → **Create app** → type **Business**.
2. Add products: **Facebook Login**, **Instagram**, **Threads API**.
3. **Facebook Login → Settings** → Valid OAuth redirect URIs:

   ```
   http://localhost:4007/integrations/social/facebook
   http://localhost:4007/integrations/social/instagram
   http://localhost:4007/integrations/social/threads
   ```

4. **App settings → Basic** → copy the App ID and App Secret into
   `~/postiz/docker-compose.yaml`:

   ```yaml
   FACEBOOK_APP_ID: '...'
   FACEBOOK_APP_SECRET: '...'
   THREADS_APP_ID: '...'
   THREADS_APP_SECRET: '...'
   ```

5. Keep the app in **Development** mode and add your own account under **Roles**.
   App Review is only needed when someone other than you authorises it.

Instagram additionally needs a **Business or Creator** account linked to the
Facebook Page. A personal Instagram profile cannot be posted to by any tool.

---

## The laptop is the server

Temporal fires scheduled posts from inside Docker. **If the Mac is asleep at
that minute, the post does not go.** There is no queue that survives it — the
post sits until the machine wakes, which may be days.

So the honest workflow for one episode:

- **Post now** from Postiz while the lid is open, or
- schedule it and run `caffeinate -i` for the window, or
- schedule it on YouTube itself (Studio has a scheduler that runs on Google's
  servers) and use this stack only for the short-form networks.

What this stack is not: a server. It does not run when the machine is off, and
it has no uptime to speak of.

---

## What it still cannot do

| | Reality |
|---|---|
| YouTube **pinned comment** | YouTube accepts no thread or comment parts through the API. Pinning stays a manual click in Studio. |
| "This is a Short" | no toggle anywhere — YouTube classifies by shape. 9:16, ≤3 min, and it is a Short. |
| Channel watermark | Studio-only setting. Already done. |
| Comments on Facebook/Threads | Postiz can post a first comment on some networks; YouTube cannot. |

---

## What this is not: a clipper pipeline

"Campaign" means three different things in this repo, and confusing them sends a
session building the wrong machine:

| Term | Where | What it is |
|---|---|---|
| research campaign | `lab/campaigns/*.json` | a pre-registered strategy experiment |
| content campaign | not modelled yet | a launch plan for one episode across platforms |
| clipper campaign | **not this repo** | a batch of someone else's videos cut into clips |

The distinction is not pedantry, it is a different workload:

| | Bot Autopsy | a clipper |
|---|---|---|
| input | a frozen backtest run | a long video |
| output | one film that renders the same every time | 3–10 unpredictable clips |
| volume | one per episode | dozens a week |
| copy | must reconcile with `summary.json` | tuned per clip |
| correct tooling | a script, and a queue for the human check | a workflow engine, many accounts |

Every number here is a claim that can be checked against a frozen run, and the
renderer enforces it. A clipping pipeline has no such anchor — which is why
n8n-class workflow tools are the right answer there and the wrong one here. This
page stays on the trading channel.

## Why not the alternatives

| | Verdict |
|---|---|
| **Mixpost Lite** (MIT, free) | Posts to Facebook Pages, X and Mastodon only. YouTube, Instagram, Threads are behind the $299 Pro licence. No. |
| **Mixpost Pro** | $299 once, renews for updates, one domain. Covers the networks, but paid software to do what Postiz does free. |
| **n8n** | Free-ish, self-hosted, but it is a workflow tool: you build the YouTube/Facebook/Threads calls yourself, and you still register the same two dev apps. More code, no calendar. |
| **Postiz Cloud** | $29/mo for 5 channels, zero setup, someone else holds your media. The right answer if the two apps below sound worse than $29. |
| **A script in this repo** | ~250 lines against the three APIs, no Docker, no sleeping-laptop problem. Loses the calendar and the draft preview. Worth it if the stack becomes a chore. |

The deciding question is not "which is cheaper" (all of them are, against $29)
but **whether registering two OAuth apps once is worse than paying forever.**
It is not. That is why this page exists.

---

## Related

- [`upload-sheet-2024.md`](upload-sheet-2024.md) — the manual path, still valid, still the source of the copy
- [`publish-kit-2024.md`](publish-kit-2024.md) — the long-form blocks per platform
- [`channel.md`](channel.md) — the channel itself, and its art
