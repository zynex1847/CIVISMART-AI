# CIVISMART AI

**One Voice. One Platform. Accountable Governance.**  
NIRAL Hackathon 2026 | N-SG-12 | Smart Public Complaint Management

An independent, synthetic-data civic complaint management prototype. CIVISMART AI is a product name; department routing is explainable Tamil/English keyword logic, not a trained AI model. No IoT or concentration monitoring.

## Features

- Citizens register, sign in, report with optional photo and device location, follow their own complaints, and confirm or reopen a resolution.
- Individual officer accounts are provisioned by an administrator and restricted to their assigned department. Officers accept ownership, transfer with reasons, and submit resolution notes and optional evidence.
- An administrator creates officers, reviews complaints, audit trails and department-level counts, and exports aggregate CSV. Departments are predefined; editing departments, deleting officers and automated escalation are not implemented.
- Unknown or mixed automatic routing matches go to Central Help Desk. A citizen can manually choose a category. Tamil/English labels are partial; browser speech depends on browser support and permissions.

## Architecture

HTML/CSS/JavaScript + optional browser speech and geolocation → Python HTTP JSON API → SQLite complaints, audit events, users and sessions. API authorization checks citizen ownership, department membership and assigned officer. Passwords use PBKDF2-HMAC-SHA256 with random salts and 600,000 iterations; sessions use hashed random bearer tokens with eight-hour expiry. In-memory tokens require signing in again after page reload. Login/report rate limits are basic, per-process. All demo complaints should be fictional.

## Run

Python 3.11+; no backend dependencies. Set `ADMIN_PASSWORD` to a unique long password (minimum 12 characters) in your shell environment, then run `python server.py`. The server binds to `PORT` (default 8000). Visit http://localhost:8000. Sign in as `admin` with the environment password; create an officer for Roads & Highways and optionally Water Supply and Central Help Desk. Register a separate citizen account from Account. Never place actual credentials in code or chat. The bootstrap password creates the admin only when absent; changing the environment variable does not reset an existing account. Existing legacy complaints are retained but have no citizen owner; there is no claim/migration mechanism for those records. Use a fresh demo database.

## Render free deployment

Select this repository on Render as a new Python Web Service, branch `main`, Free plan. Build: `python -m py_compile server.py`. Start: `python server.py`. Health: `/health`. Configure secret `ADMIN_PASSWORD` in the Render dashboard. `render.yaml` is included. SQLite defaults to `complaints.db`; Render Free filesystem is ephemeral and may be lost on restart/redeploy. Do not store actual citizen data. For production, migrate to a persistent database and complete independent security/privacy review. No public deployment has been verified.

## Demo

Register a fictional citizen; submit a road complaint; sign in as a road officer, accept it, transfer if needed, and submit resolution evidence. Sign in as the citizen, reopen with a reason, then have the officer repair and request verification again. Confirm closure. Sign in as admin to show real aggregate counts and audit history. A 48-hour overdue target is illustrative, not an official government SLA.

## Tests

`python -m py_compile server.py test_workflow.py test_browser.py` and `python test_workflow.py`. For browser testing install Playwright (`python -m pip install playwright`, `python -m playwright install chromium`) then run `python test_browser.py`. Optionally set `CHROMIUM_PATH`. API suite exercises authentication, isolation, routing, input/photo checks, transfer, assignment, reopening, closure, audit, local persistence and logout. Browser navigation was attempted but blocked by administrator policy in the execution environment; microphone, GPS and responsive layout are not end-to-end verified.

## Limitations and disclosure

AI-assisted development was used to extend the supplied independently written prototype; confirm event-specific permission with organizers before submission. This is not an official government service. No measured impact results. Prototype only: limited session/account lifecycle, image signature/size validation rather than full decoding, no email verification, notifications, custom department management, password reset, production security audit, or guaranteed persistent cloud storage. The API list caps at 200 recent items; admin aggregate counts are database-wide.
