# CIVISMART AI

**One Voice. One Platform. Accountable Governance.**

Voice-first smart public complaint management for accessible and accountable civic services.

[Live application](https://civismart-ai-1.onrender.com/) · [Health endpoint](https://civismart-ai-1.onrender.com/health) · [Source code](https://github.com/zynex1847/CIVISMART-AI)

![NIRAL Hackathon 2026](https://img.shields.io/badge/NIRAL-Hackathon%202026-D9572B)
![Python](https://img.shields.io/badge/Backend-Python-202321)
![SQLite](https://img.shields.io/badge/Database-SQLite-202321)
![Render](https://img.shields.io/badge/Hosting-Render-202321)

## Project overview

| Field | Details |
| --- | --- |
| Project | CIVISMART AI |
| Team | ZYNEX |
| Institution | KIT College |
| Event | NIRAL Hackathon 2026 |
| Track | Software |
| Problem statement | N-SG-12 — Smart Public Complaint Management |
| Release | V6 — Voice-first edition |

## Meet Team ZYNEX

| Team member | Department | Role | Institution |
| --- | --- | --- | --- |
| **NAVYASRI S** | CSE | **Team Leader** | KIT College |
| MIDHUN VARSHAN R | AIDS | Team Member | KIT College |
| POOJA P | CSE | Team Member | KIT College |
| SANTHOSH T N | CSE | Team Member | KIT College |

## Problem statement

Citizens often do not know which department handles their problem. Complaints can reach the wrong office, get lost or go unanswered, with no clear way to track them. Language barriers and complicated forms make reporting harder, while officers lack a unified workspace for reviewing and acting on complaints.

## Proposed solution

CIVISMART AI brings bilingual, voice-guided reporting, explainable department routing, secure complaint tracking and citizen-verified closure into a single platform. Short spoken prompts help users focus on one reporting task at a time rather than navigating an entire form at once.

The application is an independent hackathon prototype, not an official government service. Use fictional complaint data only.

## Core capabilities

| Module | Implemented capabilities |
| --- | --- |
| Public portal | Responsive landing page, service categories, aggregate live counts and civic analytics |
| Voice assistant | Tamil and English browser speech recognition, spoken questions, editable answers, guided reporting and optional local microphone-level feedback |
| Location | Permission-based GPS, coordinates, landmark entry and external map link |
| Citizen portal | Registration, authentication, complaint submission, optional photos, private tracking, history, confirmation and reopening |
| Smart routing | Tamil and English keyword rules, manual category selection, Central Help Desk for ambiguous or unknown matches |
| Officer portal | Individual department-scoped accounts, search, status filters, assignment acceptance, transfers with reasons and resolution evidence |
| Administration | Officer account creation, department counts, overdue monitoring, audit history and aggregate CSV export |
| Analytics | Database-derived status and department counts, seven-day UTC trend, verified closure rate and average resolution time |

Dashboard summaries refresh periodically. Exact complaint locations, evidence, account details and tracking identifiers are not included in public analytics.

## Signature innovation — Citizen Verified Resolution

```mermaid
flowchart LR
    A[Citizen reports] --> B[Department routing]
    B --> C[Officer accepts]
    C --> D[Resolution evidence]
    D --> E[Citizen verifies]
    E -->|Confirmed| F[Closed]
    E -->|Still unresolved| G[Reopened]
    G --> C
```

An officer's resolution request does not automatically close a complaint. The citizen retains the ability to confirm the fix or reopen the case with a reason. Timestamped activity records support accountability.

## Architecture

```mermaid
flowchart TD
    A[Citizen portal] --> D[Python HTTP JSON API]
    B[Officer portal] --> D
    C[Admin portal] --> D
    P[Public analytics] --> D
    V[Browser speech and audio APIs] --> A
    G[Browser geolocation] --> A
    D --> R[Rule-based routing]
    D --> S[Role and ownership checks]
    D --> DB[(SQLite)]
    DB --> T[Complaints and audit events]
    DB --> U[Users and sessions]
```

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python standard-library HTTP server, REST-style JSON endpoints |
| Database | SQLite |
| Voice | Browser Speech Recognition and Speech Synthesis |
| Audio feedback | Web Audio API, local signal amplitude and clipping checks |
| Location | Browser Geolocation API |
| Security | PBKDF2-HMAC-SHA256, random salts, hashed bearer sessions, role and ownership checks |
| Hosting | Render Free |
| Version control | GitHub |

## Voice, audio and attention support

The guide breaks complaint submission into three questions: issue, details and location. Users can listen to prompts, dictate answers or type manually. A separate optional microphone check measures local signal amplitude and possible clipping; it does not measure concentration, attention, emotion or health. The application does not store raw audio, although browser speech recognition may use the browser provider's online service.

The current routing engine is rule-based. CIVISMART AI is the product name, not a claim that a custom model has been trained. A validated attention-related ML model and physical IoT integration remain roadmap items, not implemented features.

## Getting started

Requirements: Python 3.11+ and a modern browser. No third-party Python packages are required for the application.

```bash
git clone https://github.com/zynex1847/CIVISMART-AI.git
cd CIVISMART-AI
python -m py_compile server.py
python server.py
```

Before starting the server, set the environment variable `ADMIN_PASSWORD` privately to a strong, unique password of 12–128 characters. Never commit credentials. The server uses `PORT` if provided (default: 8000).

Open http://localhost:8000 and sign in as `admin` using the bootstrap password. Create individual department officer accounts, then register a separate citizen account. The bootstrap variable creates the admin only when absent; changing it does not reset an existing account.

## Deployment

| Render configuration | Value |
| --- | --- |
| Runtime | Python |
| Branch | main |
| Instance | Free |
| Build command | `python -m py_compile server.py` |
| Start command | `python server.py` |
| Recommended health check | `/health` |
| Secret variable | `ADMIN_PASSWORD` |

The V6 application deployment was confirmed live on Render. The `render.yaml` configuration is included. SQLite defaults to `complaints.db`; free-tier filesystem storage is ephemeral and data can be lost on restart or redeployment. A persistent database and independent security review are required before any real-world rollout.

## Live demonstration

1. Register a fictional citizen account and open the Report page.
2. Use the voice guide to provide the issue, details and location in Tamil or English; review the transcript.
3. Run the routing preview, correct the category if necessary and submit.
4. Sign in as an authorized department officer, accept the complaint and submit resolution evidence.
5. Return as the citizen, reopen an incomplete fix or confirm the completed resolution.
6. Open Analytics or the admin dashboard to review database-derived counts and activity.

## Testing and verification

```bash
python -m py_compile server.py test_workflow.py
python test_workflow.py
```

The V3 API regression suite passed authentication, authorization, routing, input/photo checks, transfers, assignment, reopening, closure, audit history, local persistence and logout. V6 JavaScript syntax and GitHub source retrieval were verified, and Render reported the V6 deployment as live.

The original browser test was blocked by an execution-environment policy and its upload was rejected by the connector. It is available in the V3 source package rather than the current repository. Full V6 browser, microphone, GPS and responsive end-to-end validation remains pending.

## Social impact and roadmap

The intended benefits are easier access for Tamil- and English-speaking citizens, clearer department ownership, reduced reporting friction and accountable closure. These are design goals, not measured impact results.

- Validate voice and accessibility workflows on real devices.
- Add privacy-preserving hotspot aggregation, address lookup, duplicate review and explainable priority scoring.
- Evaluate routing accuracy and task completion with consent-based studies.
- Investigate validated ML and optional IoT-assisted audio support without making unsupported attention claims.
- Migrate to persistent storage and add notifications, account recovery and production security controls.

## Limitations and responsible use

Departments are predefined; department editing, officer deletion and automated escalation are not implemented. The 48-hour overdue target is illustrative, not an official service-level agreement. Language translation is partial, microphone support is browser-dependent, image validation is limited, sessions require login again after reload, and some API lists are capped at 200 recent records. Public hotspot and priority analytics are not yet enabled.

AI-assisted development was used to extend the independently written prototype. Event-specific permission must be confirmed with organizers before submission. Do not use real citizen data or represent this prototype as an official public service.

---

**Developed by Team ZYNEX · KIT College · NIRAL Hackathon 2026**
