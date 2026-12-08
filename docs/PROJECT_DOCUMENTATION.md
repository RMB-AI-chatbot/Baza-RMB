# baza-RMB: project documentation

*Version of 8 December 2026.*

**baza-RMB** ("baza" means "ask" in Kinyarwanda) is the AI assistant of the **Rwanda Mines, Petroleum and Gas Board
(RMB)**. It sits on rmb.gov.rw as a small chat button. Investors, licence holders, journalists and the public can ask
it questions in English, French or Kinyarwanda. It answers **only from RMB's approved documents** and cites each source.
When it doesn't know, it says so. It hands people over to RMB staff through cases they can track.

This document gives the full picture of the project. The detailed guides are listed in [section 12](#12-document-index).

---

## Contents

1. [Team](#1-team)
2. [The problem and the goal](#2-the-problem-and-the-goal)
3. [What the assistant does](#3-what-the-assistant-does)
4. [Architecture](#4-architecture)
5. [Components](#5-components)
6. [Knowledge base](#6-knowledge-base)
7. [How a question is answered](#7-how-a-question-is-answered)
8. [Security and privacy](#8-security-and-privacy)
9. [Quality: tests and evaluation](#9-quality-tests-and-evaluation)
10. [Ways to run it](#10-ways-to-run-it)
11. [Project history](#11-project-history)
12. [Document index](#12-document-index)
13. [Open items and next steps](#13-open-items-and-next-steps)

---

## 1. Team

| Name | Role |
|------|------|
| *(to be completed)* | |
| *(to be completed)* | |
| *(to be completed)* | |

---

## 2. The problem and the goal

RMB receives many repeated questions by phone, email and at its offices. Examples:

- How do I apply for a mining or quarry licence?
- What royalties and taxes apply?
- Which minerals and areas are open for investment?
- How do I report illegal mining?

The answers exist, but they are spread across laws, regulations, ministerial orders, guides, prospectuses and web
pages. Some of these are in three languages, and some are scanned PDFs.

**The goal:** give everyone a correct answer straight away, at any hour, in their own language, with the exact
article or page it comes from. Questions that need a person (complaints, reports, meeting or data requests) go
straight to the right RMB unit, and staff can see what the public asks and what the documents don't cover yet.

**Ground rules:**
- Never invent fees, deadlines or procedures.
- Give no legal advice.
- Every official answer written by staff is checked by a second person before it goes public (four-eyes rule).

---

## 3. What the assistant does

**For the public (chat widget on rmb.gov.rw)**

- Answers in **English, French and Kinyarwanda**, in the language the person writes in. It understands follow-up
  questions such as "and how long does it take?".
- Each answer is built only from numbered sources, with a link to the document and the article or page.
- For laws, it quotes the **official Gazette wording** in the person's language (for example "Ingingo ya 13").
- **Emergencies** (collapse, people trapped, spills) get the emergency contacts at once, without calling an AI model.
- **Forms** inside the chat:
  - complaint;
  - illegal-mining report (anonymous allowed);
  - meeting request;
  - geological data request;
  - general enquiry.
- Each form gives a **reference number**, and the person can check its status later.
- **Not covered:** when the documents have no answer, it says so and offers the enquiry form. Optionally, for stable
  background facts only, it gives a short answer clearly labelled "General information, not from an official RMB
  document".
- **Feedback:** thumbs up/down on each answer.

**For RMB staff (admin portal)**

- **Sign-in:**
  - password plus an authenticator-app code (2FA);
  - lockout after failed attempts;
  - forced password change on first sign-in;
  - session time limits.
- **Roles:** Super Admin, Licensing Officer, Complaints Officer, Analyst, Support Agent.
- **Dashboard and analytics:** questions per day, languages, topics, satisfaction.
- **Conversations:** read what the public asked. Visitor identifiers are anonymous.
- **Cases inbox:**
  - AI triage marks each case *relevant / unclear / spam* with a priority, *urgent* first;
  - each case is assigned to a unit, with status updates;
  - every change goes in an audit trail.
- **Knowledge gaps:** questions the bot could not answer, so RMB knows which content to add.
- **Official FAQ answers:** staff write an answer and a *different* staff member publishes it. The bot then cites it
  as "RMB Official FAQ #n".
- **Documents:** see each indexed document and its chunks, and re-index.
- **Settings:** emergency contacts, routing, general-knowledge answers on/off, welcome text and suggestions.
- **Audit log** of every staff action.

---

## 4. Architecture

```
                 rmb.gov.rw (TYPO3)                                   RMB staff (office / VPN)
                        │ one <script> tag                                      │
                        ▼                                                       ▼
 ┌──────────────────────────────────────────── nginx (HTTPS, rate limits, portal allow-list) ───────────┐
 │                                                                                                      │
 │  /widget/  /api/v1/*                                                    staff portal host            │
 │        │                                                                      │                      │
 │        ▼                                                                      ▼                      │
 │  AI service (Python, FastAPI) ◄──────── X-Admin-Key (server-side) ─── Admin portal (PHP)             │
 │   safety → router → retrieval → answer                                        │                      │
 │        │            │                                                         │                      │
 │        │            └──► LLM provider (Groq / Gemini / Anthropic)              │                      │
 │        │                 local embeddings (multilingual-e5-large)             │                      │
 │        ▼                                                                      ▼                      │
 │  Case service (PHP) ◄───────── Bearer token ─────────────────────────────────┘                       │
 │        │                                                                                             │
 │        ▼                                                                                             │
 │  PostgreSQL 17 + pgvector   schemas: kb (documents, chunks) · chat · cases · app (settings, portal)  │
 └──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- Everything runs in **Docker**.
- Only nginx is reachable from outside.
- The AI admin API and the case service are on the internal network only.
- The admin key never reaches a browser.
- The **embedding model runs locally**, so document text and questions are not sent to an embedding provider.
- The **LLM provider can be swapped** in one setting.

---

## 5. Components

| Component | Folder | Technology | Responsibility |
|-----------|--------|-----------|----------------|
| AI service | `ai-service/` | Python 3.11, FastAPI, psycopg, sentence-transformers | Chat API, streaming answers, retrieval, ingestion, admin API, evaluation, CLI |
| Chat widget | `web/widget/baza-widget.js` | Plain JavaScript, no dependencies | The button and chat window on rmb.gov.rw (Figma design); renders answers, sources and forms |
| Admin portal | `admin-portal/` | PHP 8.2 | Staff sign-in with 2FA, roles, users, dashboard screens, audit log; forwards allowed calls to the AI admin API |
| Case service | `case-service/` | PHP 8.2 | Create cases, give reference numbers, status lookup, routing to units, audit trail |
| Database | `db/init/` | PostgreSQL 17 + pgvector | Schema migrations `001`–`005` |
| Reverse proxy | `nginx/` | nginx | HTTPS, security headers, rate limits, office/VPN allow-list for the portal |
| Knowledge register | `data/sources.yaml` | YAML | Every document: owner, version, dates, language, category, status |
| Server scripts | `scripts/` | Bash | deploy, migrate, backup, restore, knowledge export/import, certificates, status |
| Free pilot | `deploy/hf-space/`, `scripts/pilot/` | Docker (single container) | Hugging Face Space plus a Supabase database, for a public pilot without RMB's server |

### Inside the AI service (`ai-service/app/`)

| Module | Purpose |
|--------|---------|
| `api/public.py`, `api/admin.py` | Public endpoints (chat, cases, feedback, widget config) and staff endpoints |
| `chat/service.py` | The message pipeline (section 7) |
| `chat/safety.py` | Emergency patterns and input checks |
| `chat/forms.py`, `chat/triage.py` | Form definitions and the AI triage of submitted forms |
| `chat/citations.py` | Normalises citation markers to `[n]` whatever the model writes |
| `chat/texts.py` | Fixed texts in EN/FR/RW (welcome, disclaimers, not covered) |
| `rag/` | Hybrid retrieval: vector search, full-text search and Reciprocal Rank Fusion |
| `ingest/` | PDF extraction, OCR of scanned pages, one chunk per law article, web page ingestion |
| `llm/` | Adapters for Groq, Gemini and Anthropic |
| `prompts/` | Versioned prompts (router, answer, triage) |
| `faq.py` | Official FAQ answers with the four-eyes rule |
| `security.py` | API keys, rate limits, anonymous visitor hashes |
| `cli.py` | `ingest`, `refresh-web`, `stats`, `purge`, `check-config`, `search` |

---

## 6. Knowledge base

**79 active sources** are registered in `data/sources.yaml`:

| Category | Sources |
|----------|--------:|
| General (rmb.gov.rw pages, Mining Week, the RMB FAQ) | 30 |
| Licensing (laws, 2019 regulations, ministerial orders, guides) | 14 |
| Investment (prospectus, pitchbook, investment presentations) | 10 |
| Petroleum and gas (petroleum law, oil and gas presentation, Lake Kivu brief and prescriptions) | 7 |
| Geology (geology and mineral deposits summary, maps) | 6 |
| Health and safety | 5 |
| Environment | 4 |
| Mineral trading | 2 |
| Taxation (minerals tax law) | 1 |

**How documents are prepared**

- **Laws:** the trilingual Official Gazette PDFs (Kinyarwanda | English | French columns) are split into **one chunk
  per article**. All three language versions are linked by the same key (for example `art-16`). Every article was
  found:
  - mining law: 78 of 78;
  - minerals-tax law: 15 of 15;
  - petroleum law: 47 of 47.
- **Scanned or broken PDFs** (for example the 2025 Investment Prospectus) are read once with a vision model (OCR),
  cleaned, and cached in `data/extracted/`, so OCR is not paid for twice.
- **Web pages** are fetched, cleaned of menus and footers, and re-checked daily (`refresh-web`).
- **Embeddings:** `intfloat/multilingual-e5-large`, run locally.
- **Raw files** (`data/raw/`) are not in the public repository. Documents that RMB has not cleared for publication
  (such as the Lake Kivu gas Management Prescriptions) keep their text out of GitHub.

**Rules for content**

- A figure that RMB documents give differently (for example the Lake Kivu methane volume) is left out until RMB
  confirms it. The open questions are listed as `needs_rmb` in `data/faq_drafts.yaml`.
- Answers based on the 2019 regulations carry a note asking the reader to confirm with RMB that they still apply under
  Law n° 072/2024.
- The bot never learns from users' messages by itself. New knowledge comes only from documents added to the register,
  or from FAQ answers approved by two staff members.

---

## 7. How a question is answered

1. **Emergency check:** emergency patterns in EN/FR/RW return the emergency contacts immediately.
2. **Router** (a small, fast model with JSON output) finds:
   - the language;
   - the intent;
   - the category;
   - a standalone version of the question for follow-ups, and its English translation for search.
3. **Intent dispatch:**
   - complaint, report, meeting, data or status request → a form in the chat;
   - legal interpretation → the relevant articles plus a referral to the legal team, no generated advice;
   - greeting, thanks, out of scope → a fixed reply.
4. **Hybrid retrieval:**
   - vector similarity and Postgres full-text search, fused with Reciprocal Rank Fusion;
   - "Article 16" style references are boosted;
   - law articles are swapped for the official text in the person's language.
5. **Answer** (the larger model, streamed word by word):
   - written only from the numbered sources, with every statement cited `[n]`;
   - when the evidence is weak, the reply is "not covered" plus the enquiry form, and the question is logged as a
     knowledge gap;
   - a legal disclaimer is added by code to law-based answers.

---

## 8. Security and privacy

| Area | Measure |
|------|---------|
| Visitors | No account and no cookies (the chat is kept only in the open browser tab). Visitor IPs are **not stored or logged**; rate limits use a salted hash. Conversations are deleted after `CHAT_RETENTION_DAYS` (daily purge). |
| Anonymous reports | Illegal-mining reports can be sent without a name or contact details. |
| Staff portal | Separate host name, office/VPN allow-list, 2FA, lockout, CSRF protection, Content-Security-Policy, session limits, audit log. |
| Secrets | `.env` is generated by `scripts/generate-secrets.sh` and never committed. The admin API key and the case-service token stay on the server. |
| Network | Only nginx is exposed. The admin API, case service and database are internal. |
| Abuse | Per-visitor rate limits on chat and forms, message length limits, AI spam triage (spam is kept and listed, never deleted). |
| Content | Answers only from approved sources. Staff answers need two people. Legal answers carry a disclaimer. |
| Configuration check | `python -m app.cli check-config` refuses unsafe production settings. |

---

## 9. Quality: tests and evaluation

- **Unit tests:** `python -m pytest` in `ai-service/` (46 tests).
- **Retrieval evaluation:** `python -m eval.run_eval --retrieval`. On 98 answerable questions, the right source is in
  the top 6 results for **91%** of them.
- **End-to-end evaluation:** `python -m eval.run_eval --full` runs the real pipeline. Re-run it after changing the
  model or provider.
- **Pilot check:** `scripts/pilot/check_pilot.py` runs 46 checks against a deployed instance: chat, languages, forms,
  cases, rate limits, portal sign-in and headers.
- **Manual review before presentations:** questions an investor, a licence holder and a journalist would ask, in all
  three languages.

---

## 10. Ways to run it

| Setting | Where | Guide |
|---------|-------|-------|
| **Development** (Windows) | `.\dev.ps1`: database in Docker, AI service and PHP on the laptop | [README](../README.md) |
| **Production on RMB's server** | Docker Compose behind HTTPS, two host names (public API, staff portal), cron jobs, backups | [DEPLOYMENT.md](DEPLOYMENT.md), [GO_LIVE_CHECKLIST.md](GO_LIVE_CHECKLIST.md) |
| **Free public pilot** | One container on Hugging Face Spaces (nginx, AI service, portal, case service under supervisord) plus a free Supabase database | [PILOT_HUGGINGFACE.md](PILOT_HUGGINGFACE.md) |
| **Offline presentation demo** | Separate folder `rmb-demo` (not in this repository). It serves a local copy of the rmb.gov.rw pages with the assistant on every page, on `http://localhost:8090`. Started with `start-demo.ps1`. The live website is never changed: pages not copied are fetched read-only (GET only) and cached. | `rmb-demo/README.md` |

**Embedding on rmb.gov.rw (TYPO3)** takes one line, plus the site's origin in `CORS_ORIGINS`:

```html
<script src="https://<ai-host>/widget/baza-widget.js" data-api-base="https://<ai-host>/api/v1" data-lang="en" defer></script>
```

**LLM providers:**
- Groq (current, `openai/gpt-oss-120b` for answers and `gpt-oss-20b` for routing). The free tier is fine for
  development and demos, **not for public launch**.
- Gemini and Anthropic adapters are ready. The provider is changed with `LLM_PROVIDER`.

---

## 11. Project history

| Date (2026) | Milestone |
|-------------|-----------|
| 14 Nov | First version: chat API, hybrid retrieval, laws indexed per article, case service, widget |
| 16–17 Nov | Expected public questions, 12 rmb.gov.rw pages, Figma chat launcher with the RMB logo |
| 28 Nov | "For more info" contacts, switchable FAQ document, new FAQ answers |
| 30 Nov | Pre-presentation review: forms fixed, missing answers added, plainer portal wording, Rwanda Mining Week pages |
| 1 Dec | RMB publications (PDF), minerals FAQs, labelled general-knowledge fallback, go-live checklist |
| 2 Dec | Geology summary, oil and gas presentations, Lake Kivu gas prescriptions |
| 5 Dec | Free pilot deployment (Hugging Face Spaces + Supabase), tested end to end locally |
| 7 Dec | Lake Kivu petroleum brief; updated oil and gas and investment presentations |
| 8 Dec | Offline presentation demo (`rmb-demo`) with the assistant on all copied rmb.gov.rw pages; this documentation |

---

## 12. Document index

| Document | For | Contents |
|----------|-----|----------|
| [README.md](../README.md) | Developers | Folders, quick start, commands, API summary |
| [DEPLOYMENT.md](DEPLOYMENT.md) | RMB IT team | Server installation, HTTPS, cron, TYPO3 integration, security, `.env` reference, operations, troubleshooting |
| [GO_LIVE_CHECKLIST.md](GO_LIVE_CHECKLIST.md) | Management, IT | What works today, what RMB must decide before launch |
| [STAFF_GUIDE.md](STAFF_GUIDE.md) | RMB staff | Using the admin portal: cases, gaps, FAQ answers, documents, settings |
| [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md) | Front-end developers | Widget and dashboard API with real examples, mapped to the Figma design |
| [PILOT_HUGGINGFACE.md](PILOT_HUGGINGFACE.md) | IT, project team | The free pilot on Hugging Face Spaces + Supabase |
| `data/sources.yaml` | Content owners | Every source with its owner, version and review date |

---

## 13. Open items and next steps

**Decisions for RMB** (details in [GO_LIVE_CHECKLIST.md](GO_LIVE_CHECKLIST.md)):

1. Confirm the emergency numbers, case routing to units and the promised response times.
2. Answer the 12 open content questions (`needs_rmb`), most importantly **whether the 2019 licence fees still apply
   under Law n° 072/2024**, and the Lake Kivu methane volume.
3. Choose who writes and who approves official FAQ answers.
4. Have RMB's translators review the French and Kinyarwanda fixed texts.
5. Confirm that the documents given by staff in December 2026 may be quoted publicly.
6. Provide the official RMB logo file for the portal and the full 2025 Pitchbook, if wanted.

**Technical next steps:**

1. **Pilot hosting:** Hugging Face Docker Spaces now need a PRO plan; the alternative is a free Oracle Cloud server.
   After that choice: set the database password, load the knowledge base, publish and run `check_pilot.py`.
2. **Production:** RMB's server, two host names with certificates, the portal allow-list, and a paid LLM plan.
3. **Website:** add the one-line widget script to the TYPO3 site once production is live. This needs RMB's web team.
4. **After launch:** review knowledge gaps and feedback each week, add documents and approved FAQ answers, and re-run
   the evaluation after each change.
