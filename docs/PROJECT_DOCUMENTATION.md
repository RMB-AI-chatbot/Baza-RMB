# Baza-RMB: project documentation

*AI assistant for rmb.gov.rw. Prepared for the Rwanda Mines, Petroleum and Gas Board (RMB), 8 December 2026.*
*Status: complete and tested; ready for deployment. A print version is in
[Baza-RMB_Project_Documentation.pdf](Baza-RMB_Project_Documentation.pdf).*

## Contents

1. [Executive summary](#1-executive-summary)
2. [Project team](#2-project-team)
3. [The need and the goal](#3-the-need-and-the-goal)
4. [What Baza-RMB does](#4-what-baza-rmb-does)
5. [How it works](#5-how-it-works)
6. [Knowledge base](#6-knowledge-base)
7. [Trust, security and privacy](#7-trust-security-and-privacy)
8. [Quality and testing](#8-quality-and-testing)
9. [Project progress](#9-project-progress)
10. [Next step: deployment on RMB's server](#10-next-step-deployment-on-rmbs-server)
- [Appendix A: Technical components](#appendix-a-technical-components)
- [Appendix B: Supporting documents](#appendix-b-supporting-documents)

---

## 1. Executive summary

**Baza-RMB** ("baza" means "ask" in Kinyarwanda) is an AI assistant built for the Rwanda Mines, Petroleum and Gas
Board. It appears as a small chat button on rmb.gov.rw. Investors, licence holders, journalists and the public can ask
it questions in **English, French or Kinyarwanda** at any hour.

It answers **only from RMB's approved documents** and shows the exact source of each answer. When the documents don't
cover a question, it says so instead of guessing and offers to pass the question to RMB. Complaints, illegal-mining
reports and requests become **cases with a reference number**, followed up by RMB staff in a secure portal.

| 3 | 79 | 91% | 46 |
|:-:|:-:|:-:|:-:|
| languages: English, French, Kinyarwanda | official RMB sources in the knowledge base | of test questions find the right source | automated tests, all passing |

> **Where the project stands.** The assistant, the staff portal and the case system are built, tested and working
> together. They have been demonstrated on copies of the rmb.gov.rw pages. **The remaining step is deployment on
> RMB's server**, so that everyone visiting rmb.gov.rw can use it.

## 2. Project team

Baza-RMB was built by a team of six. Each member owned one part of the system.

| # | Team member | Role | Responsibilities |
|---|-------------|------|------------------|
| 1 | Umurerwa Aubierge | Content Analyst | Scope, demonstration script, content, review of the assistant's answers |
| 2 | Isezerano Forever Hyacinthe | AI / RAG Engineer | Turning RMB documents into the knowledge base: document processing, search, answer instructions and citations |
| 3 | Shimirwa Teta Sonia | FastAPI Backend Engineer | Chat service, understanding what people ask, hand-over to staff, connection to the AI model |
| 4 | Isingizwe Kwizera Blaise | PHP Case Management Developer | Case system, routing of cases to RMB units, staff portal |
| 5 | Mizero Nancy Stella | Frontend Developer | Chat window on the website and the demonstration pages |
| 6 | Mutimutuje Hope | DevOps, Security and QA | Server environment, security, access and logging, test set, demonstration readiness |

## 3. The need and the goal

RMB receives many repeated questions by phone, email and at its offices, for example:

- How do I apply for a mining or quarry licence?
- What royalties and taxes apply?
- Which minerals and areas are open for investment?
- How do I report illegal mining?

The answers exist, but they are spread across laws, regulations, ministerial orders, guides, prospectuses and web
pages. Some are in three languages, and some are scanned documents.

**The goal** is to give everyone a correct answer straight away, in their own language, with the article or page it
comes from. Questions that need a person go straight to the right RMB unit, and RMB can see what the public asks and
which topics its documents don't cover yet.

**Ground rules followed throughout the project:**
- Never invent fees, deadlines or procedures.
- Give no legal advice.
- Every official answer written by staff is checked by a second person before it goes public (four-eyes rule).

## 4. What Baza-RMB does

**For the public: the chat on rmb.gov.rw**

- Answers in **English, French and Kinyarwanda**, in the language the person writes in, and understands follow-up
  questions such as "and how long does it take?".
- Every answer is built only from RMB sources and shows them, with a link to the document and the article or page.
- For laws, it quotes the **official Gazette wording** in the person's language (for example "Ingingo ya 13").
- **Emergencies** (collapse, people trapped, spills) get the emergency contacts immediately.
- **Forms inside the chat:** complaint, illegal-mining report (anonymous allowed), meeting request, geological data
  request and general enquiry. Each gives a **reference number** to check its status later.
- **Honest about its limits:** when the documents have no answer, it says so and offers to send the question to RMB.
- **Feedback:** visitors can rate each answer.

**For RMB staff: the secure portal**

- **Secure sign-in** with password and authenticator-app code, and five roles: Super Admin, Licensing Officer,
  Complaints Officer, Analyst, Support Agent.
- **Dashboard:** questions per day, languages, topics, satisfaction.
- **Cases inbox:** each request is sorted automatically (relevant, unclear or spam) and prioritised, urgent first,
  then assigned to a unit and followed up.
- **Knowledge gaps:** the questions the assistant could not answer, showing RMB which content to add.
- **Official FAQ answers:** one staff member writes an answer, a different one approves it, and the assistant then
  cites it as an official RMB answer.
- **Documents and settings:** the sources the assistant uses, emergency contacts, welcome text.
- **Audit log** of every staff action.

## 5. How it works

**How a question is answered**

1. **Emergency check.** Words signalling danger, in any of the three languages, bring the emergency contacts at once.
2. **Understanding the question.** The assistant identifies the language, the topic and what the person wants, and
   turns a follow-up into a complete question.
3. **Choosing the right response.** A complaint, report or request opens the matching form. A request for legal
   interpretation gets the relevant articles and a referral to RMB's legal team, never advice.
4. **Searching RMB's documents.** The most relevant passages are found by meaning and by keywords together. For laws,
   the official text in the person's language is used.
5. **Writing the answer.** The answer is written only from those passages, with each statement linked to its source.
   If the evidence is too weak, the assistant says the documents don't cover it, and the question is recorded for RMB
   as a knowledge gap.

**Overall architecture** (everything below runs on RMB's server)

```
 Visitors on rmb.gov.rw                                RMB staff (RMB's network only)
          │                                                     │
          ▼                                                     ▼
 Secure gateway: encrypted connections · abuse limits · staff access control
          │                                                     │
          ▼                                                     ▼
 AI service ◄──────────────────────────────────────────── Staff portal
 (understands, searches, writes cited answers)             (sign-in, roles, audit log)
     │            │                                             │
     ▼            └──── forms ─────────► Case system ◄──────────┘
 AI language model                      (reference numbers, routing)
 (provider can be changed)                     │
     Database: documents · conversations · cases · settings
```

## 6. Knowledge base

The assistant knows only what is in its knowledge base: **79 official RMB sources**, each registered with its owner,
version and date.

| Category | Examples | Sources |
|----------|----------|--------:|
| General | rmb.gov.rw pages, Rwanda Mining Week, the RMB FAQ | 30 |
| Licensing | Laws, regulations, ministerial orders, guides | 14 |
| Investment | Investment prospectus, pitchbook, investment presentations | 10 |
| Petroleum and gas | Petroleum law, oil and gas presentation, Lake Kivu documents | 7 |
| Geology | Geology and mineral deposits summary, maps | 6 |
| Health and safety | Safety rules and guidance | 5 |
| Environment | Environmental rules and guidance | 4 |
| Mineral trading | Trading and traceability | 2 |
| Taxation | Minerals tax law | 1 |

**How the documents were prepared**
- **Laws** come from the trilingual Official Gazette. Each article is stored separately and linked to its
  Kinyarwanda, English and French versions. Every article was captured: mining law 78 of 78, minerals tax law 15 of
  15, petroleum law 47 of 47.
- **Scanned documents** were converted to text once, checked and cleaned.
- **Web pages** from rmb.gov.rw are cleaned of menus and checked daily for changes.

**Rules for content**
- When two RMB documents give different figures, the figure is left out until RMB confirms the right one.
- Answers based on older regulations remind the reader to confirm with RMB that they still apply.
- The assistant never learns from visitors' messages. New knowledge comes only from documents RMB adds, or from
  official answers approved by two staff members.

## 7. Trust, security and privacy

| Area | Measure |
|------|---------|
| Visitors' privacy | No account and no cookies. Visitors' IP addresses are not stored. Conversations are deleted automatically after a set period. |
| Anonymous reports | Illegal mining can be reported without giving a name or contact details. |
| Staff portal | Reachable only from RMB's network, two-step sign-in, lockout after failed attempts, session limits, audit log. |
| Data protection | Passwords and keys stay on the server; documents are searched on the server itself. |
| Abuse | Limits on how many messages and forms one visitor can send; spam is detected and kept apart. |
| Accuracy | Answers only from approved sources, always cited. Official staff answers need two people. Law-based answers carry a disclaimer. |

## 8. Quality and testing

| Check | Result |
|-------|--------|
| Automated tests | 46 tests, all passing. |
| Answer accuracy | On 98 test questions with a known answer, the right source is among the first results for **91%** of them. |
| End-to-end tests | Chat, the three languages, forms, cases and the staff portal tested together. |
| Answer review | Questions an investor, a licence holder and a journalist would ask, reviewed in all three languages. |
| Demonstration | Full rehearsal on copies of the rmb.gov.rw pages, with the assistant on every page. |

## 9. Project progress

**What is in place**

| Part | What it delivers | Status |
|------|------------------|--------|
| Chat assistant | Cited answers in three languages, follow-up questions, emergencies | ✅ Complete |
| Knowledge base | 79 official sources, laws article by article in three languages | ✅ Complete |
| Chat window for rmb.gov.rw | RMB design, added to the website with one line | ✅ Complete |
| Forms and cases | Complaints, reports and requests with reference numbers and routing | ✅ Complete |
| Staff portal | Secure sign-in, dashboard, cases, knowledge gaps, official answers, audit log | ✅ Complete |
| Security and privacy | Protections described in section 7 | ✅ Complete |
| Testing | Automated tests, accuracy measurement, answer review | ✅ Complete |
| Guides | Installation guide for IT, staff guide, website integration guide | ✅ Complete |
| Presentation demo | Copies of the rmb.gov.rw pages with the assistant on every page | ✅ Complete |
| Deployment on RMB's server | Makes the assistant available to everyone on rmb.gov.rw | ⏭ Next step |

**Timeline**

| Date (2026) | Milestone |
|-------------|-----------|
| 19 Oct | Project start: roles assigned to the six team members |
| 14 Nov | First complete version: chat, document search, laws indexed article by article, case system, chat window |
| 16–17 Nov | Answers to the questions the public asks most, rmb.gov.rw pages added, chat window in RMB's design |
| 28 Nov | RMB contacts in answers, official FAQ answers |
| 30 Nov | Full review before presentation; Rwanda Mining Week pages added |
| 1 Dec | RMB publications and minerals FAQs added; readiness checklist |
| 2–7 Dec | Geology summary, oil, gas and Lake Kivu documents, updated investment presentations |
| 8 Dec | Presentation demo with the assistant on every rmb.gov.rw page; this documentation |

## 10. Next step: deployment on RMB's server

Everything needed to run Baza-RMB is built and tested. **What remains is to deploy it on RMB's server**, so that
everyone visiting rmb.gov.rw can use it.

- ✓ The installation guide for RMB's IT team is ready.
- ✓ Adding the chat button to rmb.gov.rw takes one line on the website.
- ✓ The team is ready to support RMB's IT team during deployment and the first weeks of use.

After launch, RMB staff use the portal to follow up cases, see which questions are not yet covered, and add official
answers, so the assistant keeps improving.

---

## Appendix A: Technical components

*For RMB's IT team. Full details are in the [deployment guide](DEPLOYMENT.md).*

| Component | Technology | Responsibility |
|-----------|------------|----------------|
| AI service | Python 3.11, FastAPI | Chat, answers with citations, document search, document processing, staff API |
| Chat window | JavaScript web component | The chat button and window on rmb.gov.rw; shows answers, sources and forms |
| Staff portal | PHP 8.2 | Sign-in with two-step verification, roles, users, dashboard, audit log |
| Case system | PHP 8.2 | Cases, reference numbers, status lookup, routing to units, audit trail |
| Database | PostgreSQL 17 with pgvector | Documents and search index, conversations, cases, settings |
| Gateway | nginx | Encrypted connections (HTTPS), security headers, rate limits, staff access control |
| Packaging | Docker | All parts run as containers; scripts for installation, updates and backups |
| Document search | multilingual-e5-large | Search model running on the server itself, so documents are not sent elsewhere for search |
| AI language model | Changeable provider | Writes the answer from the passages found; the provider can be changed in the settings |

## Appendix B: Supporting documents

| Document | For | Contents |
|----------|-----|----------|
| [Deployment guide](DEPLOYMENT.md) | RMB IT team | Installing on the server, encrypted connections, scheduled tasks, website integration, security, operations |
| [Readiness checklist](GO_LIVE_CHECKLIST.md) | Management, IT | What works today and the steps to launch |
| [Staff guide](STAFF_GUIDE.md) | RMB staff | Using the portal: cases, knowledge gaps, official answers, documents, settings |
| [Frontend integration guide](FRONTEND_INTEGRATION.md) | Web developers | How the chat window and the portal connect to the AI service |
| [README](../README.md) | Developers | Code structure, commands and quick start |
