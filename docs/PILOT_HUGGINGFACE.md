# Free pilot on Hugging Face Spaces + Supabase

A free deployment for the pilot, until RMB's server is ready (docs/DEPLOYMENT.md). Same code, same knowledge
base, same answers. Moving to the RMB server later needs no change: export the knowledge base and deploy as usual.

```
 visitor / rmb.gov.rw widget ─► https://USER-baza-rmb-pilot.hf.space   (one container, port 7860)
                                   nginx ─► AI service (chat, widget)       /api/v1/chat, /widget/, /demo/
                                         ─► staff portal (PHP)              /  (sign-in: password + authenticator)
                                         ─► case service (inside only)
                                   │
                                   └──► Supabase Postgres + pgvector (free)   knowledge base, chats, cases, staff
                                   └──► Groq API (answers)
```

## Limits of the free pilot

| Limit | Effect |
|---|---|
| The Space sleeps after 48 hours without visitors | the first visitor waits about 1 minute |
| 2 CPUs, no guarantee; Hugging Face may restart the Space | fine for a pilot, not for heavy traffic |
| Files written in the container are lost on restart | documents uploaded in the portal stay searchable (they are in the database) but their PDF file is lost: upload them again on the RMB server |
| Supabase free pauses a project after 1 week without activity | not a problem while people use the pilot; un-pause it in the Supabase dashboard |
| Groq free tier | some answers wait for the per-minute limit; a paid Groq plan fixes this |
| The staff portal is on the internet | protected by password + authenticator app (mandatory), lockout, rate limits; no office-only restriction as on the RMB server |
| Data is stored outside Rwanda (Supabase region, Groq) | RMB must accept this for the pilot |

## 1. Accounts (done by you, not by Claude)

1. **Supabase**: sign up at supabase.com, then **New project**
   - Name `baza-rmb-pilot`, a strong **database password** (keep it in your password manager), region closest to
     Rwanda that is offered (for example Frankfurt or London).
   - When the project is ready: **Connect** (top of the dashboard) → **Session pooler** → copy the URI
     (`postgresql://postgres.<ref>:[YOUR-PASSWORD]@aws-0-<region>.pooler.supabase.com:5432/postgres`)
     and replace `[YOUR-PASSWORD]` with the database password. Use the *session pooler*, not the direct
     connection (IPv6 only) or the transaction pooler (port 6543).
   - Recommended: **Project Settings → Data API**: switch the Data API off. Baza-RMB does not use it.
2. **Hugging Face**: sign up at huggingface.co, then **New Space**
   - Name `baza-rmb-pilot`, SDK **Docker**, template **Blank**, hardware **CPU basic (free)**, visibility
     **Public** (a private Space cannot be used by the website widget).
3. **Groq**: the existing key works; a paid plan is recommended before the pilot is announced.

## 2. Local file with the pilot settings (never committed)

Copy `.env.pilot.example` to `.env.pilot` and fill in `PILOT_DATABASE_URL` (the Supabase session pooler URI).
`APP_SECRET` is generated for you by `scripts/pilot/new-secret.sh` if it is empty.

## 3. Load the knowledge base into Supabase

From the `baza-rmb` folder, with Docker Desktop running and the local database up:

```bash
scripts/pilot/load-knowledge.sh
```

It creates the tables, copies the 78 documents (chunks, embeddings, FAQ) and prints the counts.
Conversations, cases and staff accounts are not copied.

## 4. Space secrets

In the Space: **Settings → Variables and secrets → New secret**, one per line:

| Secret | Value |
|---|---|
| `DATABASE_URL` | the Supabase session pooler URI (same as `PILOT_DATABASE_URL`) |
| `GROQ_API_KEY` | the Groq key |
| `APP_SECRET` | the value in `.env.pilot` (random, 64 characters) |
| `PORTAL_ADMIN_EMAIL` | the first staff account, e.g. the RMB administrator's email |
| `PORTAL_ADMIN_PASSWORD` | a temporary password (12+ characters); it must be changed at first sign-in |

All other settings have pilot values in `deploy/hf-space/Dockerfile` (models, CORS for rmb.gov.rw and
rmbnew.prod.risa.rw, 2FA required, ...). To change one, add a **variable** with the same name.

## 5. Push the code to the Space

Sign in once in your own terminal (`pip install -U huggingface_hub`, then `hf auth login` with a *write* token),
then:

```bash
scripts/pilot/build-space.sh --push USER/baza-rmb-pilot
```

Hugging Face builds the image (about 15 minutes, it includes the 2.2 GB search model). The Space logs show
`database up to date`, `configuration OK for production` and the services starting.

## 6. Check everything

```bash
ai-service/.venv/Scripts/python.exe scripts/pilot/check_pilot.py https://USER-baza-rmb-pilot.hf.space
```

It checks the health endpoint, the widget, the demo page, that the staff API and API docs are not public,
the sign-in page and its cookies, security headers, CORS for the RMB websites, answers in English, French and
Kinyarwanda with sources, follow-up questions, streaming and input validation.

Then sign in at `https://USER-baza-rmb-pilot.hf.space/` with `PORTAL_ADMIN_EMAIL`, change the password, set up
the authenticator app, and **delete the `PORTAL_ADMIN_PASSWORD` secret** (it is only used while no account exists).

## Addresses

| What | Address |
|---|---|
| Demo page (share this) | `https://USER-baza-rmb-pilot.hf.space/demo/` |
| Staff dashboard | `https://USER-baza-rmb-pilot.hf.space/` |
| Widget for the RMB website (TYPO3) | see below |

```html
<script src="https://USER-baza-rmb-pilot.hf.space/widget/baza-widget.js"
        data-api-base="https://USER-baza-rmb-pilot.hf.space/api/v1" data-lang="en" defer></script>
```

## Updating the pilot

- Code change: commit as usual, then `scripts/pilot/build-space.sh --push USER/baza-rmb-pilot`.
- New or changed documents: index them locally (`python -m app.cli ingest --all`), then
  `scripts/pilot/load-knowledge.sh` (replaces the knowledge base, keeps chats, cases and staff accounts).
- Database changes (new `db/init/*.sql`) are applied automatically when the Space starts.

## Backups

The Supabase free plan has no downloadable backups. Weekly, from the `baza-rmb` folder:

```bash
docker run --rm -e PILOT_DATABASE_URL="$(grep ^PILOT_DATABASE_URL= .env.pilot | cut -d= -f2-)" pgvector/pgvector:pg17 \
  sh -c 'pg_dump "$PILOT_DATABASE_URL" --no-owner -n kb -n chat -n cases -n app -n portal' > backups/pilot-$(date +%Y%m%d).sql
```

## Moving to the RMB server

Deploy on the server (docs/DEPLOYMENT.md), restore the pilot's conversations, cases and staff accounts from a
backup if RMB wants to keep them, change the widget line in TYPO3 to the server address, then delete the
Space and the Supabase project.
