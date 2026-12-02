# Baza-RMB: readiness and go-live checklist

Status on 1 December 2026: **ready to present to RMB and to run as a pilot.** Public launch depends on the
decisions and confirmations below, which only RMB can give.

## What works today

- Chat in English, French and Kinyarwanda, with follow-up questions (the last turns of the conversation are remembered).
- Answers come from 78 official sources: the mining, quarry, petroleum and minerals-tax laws, the 2019 CEO regulations,
  ministerial orders, RMB guides, lists, the investment prospectus and pitchbook, the geology and mineral deposits
  summary, RMB's oil, gas and mining investment presentations, the Lake Kivu gas Management Prescriptions (2023),
  30 rmb.gov.rw and Mining Week pages,
  and the RMB FAQ (59 entries). Each answer cites its source with a link.
- Answers based on the 2019 regulations carry a note asking the reader to confirm with RMB that they still apply.
- When the documents have no answer: either a short general-knowledge answer clearly labelled "General information,
  not from an official RMB document" (only for stable background facts), or a referral to RMB with the contact form.
  Every such question is logged in the portal as a gap to fill.
- Cases (complaints, requests) are routed to units and tracked in the admin portal.
- Measured on the evaluation set (98 answerable questions): the right source is in the top 6 results for 91% of them.
  46 automated tests pass.

## Before public launch (RMB to decide or confirm)

| # | Item | Where it is set |
|---|------|-----------------|
| 1 | Emergency contacts: 112, 2930 and the RMB phone are marked as examples until RMB confirms them | Portal > Settings |
| 2 | Case routing: which unit receives which category, and the response times promised to the public | Portal > Settings / Cases |
| 3 | The 12 open questions (`needs_rmb` in `data/faq_drafts.yaml`), most importantly **whether the 2019 licence fees still apply under Law n° 072/2024**, and the Lake Kivu methane volume (two RMB presentations give different figures) | Portal > FAQ |
| 4 | Keep or switch off the general-knowledge answers (on by default) | Portal > Settings |
| 5 | Who writes and who approves FAQ entries (four-eyes rule: the approver must be a different person) | Portal > Users |
| 6 | Two documents need a human check of their text: CEO regulation 007/2019 (Article 18) and petroleum law 13/2016 Kinyarwanda version (Articles 7 and 22) | Portal > Documents |
| 7 | The full 2025 Pitchbook PDF if RMB wants it included (only the annexes are online) | `data/sources.yaml` |
| 8 | Confirm the documents provided by staff in December 2026 may be quoted publicly, in particular the Lake Kivu gas Management Prescriptions (signed Rwanda–DR Congo document, its text is kept out of the public GitHub repository) | `data/sources.yaml` |

## Technical steps for the production server

1. Generate production secrets with `scripts/generate-secrets.sh` (this also sets `CLIENT_HASH_SALT`). Never commit `.env`.
2. Use a paid Groq plan (or another provider). The free tier limits requests per minute and the service slows down or
   refuses under real traffic. Scanned PDFs (OCR) also need these limits.
3. Follow `docs/DEPLOYMENT.md` (HTTPS, database backups, the widget script tag on rmb.gov.rw). Missing PDFs are
   downloaded automatically from their official links during ingestion.
4. Create the real staff accounts; delete any test accounts.
5. Run `python -m eval.run_eval --retrieval` after every document change to check nothing got worse.

## Known limits to mention in the presentation

- The assistant only knows what is in the documents; it does not browse the internet and has no live data
  (production, exports, licence status of a company).
- Questions typed in Kinyarwanda are translated internally before searching; a few very short ones find weaker matches.
- Small wording details can still be wrong (for example, a unit copied from a neighbouring line of a fee table).
  The answers show their sources so readers can check, and staff can correct recurring questions with a FAQ entry.
