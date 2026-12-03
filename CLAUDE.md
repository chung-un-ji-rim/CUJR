# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Backend (Flask, http://localhost:5000) — run from inside backend/, imports are flat (`from database import ...`)
.\.venv\Scripts\Activate.ps1   # the project venv lives at the repo root (.venv/), not in backend/
cd backend
pip install -r requirements.txt
python app.py                # debug mode, auto-reloads on change
python onetime.py            # one-off: seeds the admin email into the address_list allowlist

# Frontend (Vue 3 + Vite, http://localhost:5173)
cd frontend
npm install
npm run dev
npm run build
npm run format               # prettier on src/ (no semicolons, single quotes, width 100)
```

There is no test suite and no linter beyond Prettier.

`backend/.env` (gitignored) is required — `app.py` raises at import time without `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `FLASK_SECRET_KEY`. Optional: `FRONTEND_URL` (default `http://localhost:5173`, used for CORS and post-login redirects) and `COOKIE_SECURE` (`true` in production). The Google OAuth redirect URI is `http://localhost:5000/auth/google/callback`; it is built with `url_for(..., _external=True)`, so it follows the request host — hitting the backend via `127.0.0.1` instead of `localhost` produces a `redirect_uri_mismatch` from Google.

**Database reset:** `backend/sessions.db` is local and gitignored. Deleting it and restarting recreates an empty schema, but an empty `address_list` means nobody can log in — re-run `python onetime.py` (and re-add any other allowlisted emails via `database.add_address(email, hcu_generation, jirim_generation)` or the `/wanjang` admin page).

## Architecture

Flask + SQLite JSON API in `backend/`, Vue 3 SPA in `frontend/`. They are separate origins in development: there is **no Vite proxy** — every view declares its own `const API_URL = 'http://localhost:5000'` and calls `fetch(..., { credentials: 'include' })` directly. Changing the backend address means editing each view. Pinia is installed but no stores exist; each view fetches `/api/me` itself.

### Backend

- `app.py` — config, CORS (credentials, single allowed origin = `FRONTEND_URL`), Authlib Google OAuth client (stored at `app.extensions["google"]`), registers the one blueprint, calls `init_db()`.
- `auth.py` — despite the name, **every** route lives here in the single `auth` blueprint (auth, account, posts, comments, ratings, recommendations, reports, appendages, admin, curator). Errors are always `{"error": "<Korean message>"}` with an HTTP status; successes are JSON objects.
- `database.py` — all SQL, as plain functions using the `get_db()` context manager (commits on success, rolls back on exception, foreign keys on). The DB file is `backend/sessions.db` (it holds all data, not just sessions).
  - **Schema migrations** are done inline in `init_db()`: `CREATE TABLE IF NOT EXISTS` plus `PRAGMA table_info` checks followed by `ALTER TABLE ... ADD COLUMN`. When adding a column, add it to the `CREATE TABLE` *and* add a guarded `ALTER TABLE` so existing databases upgrade.
  - `POST_TOPICS` is the fixed list of 14 topics; the frontend reads it from the `GET /api/posts` response (`topics`), so it is the single source of truth.

### Identity and permissions

- Login is Google OAuth only, and only emails present in the admin-managed `address_list` table (with HCU / Jirim generation numbers) may log in.
- Sessions are custom, not Flask's: a random token in the `cj_session` HttpOnly cookie; only its SHA-256 is stored in the `sessions` table. `get_current_email()` resolves it.
- Users are keyed by `user_hash = sha256(lower(email) + "chungunjirim")` (`generate_user_hash`). Posts, comments, ratings, appendages etc. store `author_hash`/`user_hash`, never the email. Ownership checks compare `row["author_hash"] == generate_user_hash(email)` server-side.
- Roles: `require_login()`, `require_admin()` (admin = the hardcoded `ADMIN_EMAIL` in `auth.py`), `require_curator()` (`users.is_curator`, toggled by the admin). Each returns `(email, error_response)`; routes do `if error: return error`.

### Domain rules encoded in the backend

- Comments are two levels only: a reply's parent must be a top-level comment on the same post.
- Ratings are 0–5 in 0.5 steps, stored doubled (0–10) as integers; `rating_average` is divided back by 2 in SQL.
- Reports: one per user per post; at 5 reports the post gets `report_blocked = 1` and appears in the curator queue (`/api/curator/reports`), where a curator can clear the reports or force-delete the post.
- "Appendages" (첨언) are supplementary notes any logged-in member can attach to a post; only their own author can edit/delete them.

### Frontend

- Routes (`src/router/index.js`): `/` login, `/home` feed, `/post/:id`, `/post/write` and `/post/:id/edit` (same `PostWriteView`), `/account`, `/curator`, `/wanjang` (admin page: address list + curator assignment).
- Views are large self-contained SFCs (`<script setup>`, Composition API, `lucide-vue-next` icons) with their own fetch logic, state and scoped styles — there is no shared API module or component library.
- Keep template event handlers to a single expression or a function name. Multi-line statement bodies inside `@click="..."` (which Prettier tends to produce) fail Vue's template parser with `Unexpected token, expected ","`; move them into a `<script setup>` function, as `openAccount`/`openWanjang`/`openCurator` in `HomeView.vue` do.
- Profile images are stored as base64 data URLs in `users.profile_image` (backend accepts jpeg/png/webp/gif up to ~7MB; `MAX_CONTENT_LENGTH` is 8MB).

## Project context

The product spec is `지식공동체 시스템 전체 기능명세서 v1.0.txt` in the repo root. Requirements carry IDs (e.g. `KNW-007`, `REC-004`, `CUR-004`) — cite them in commits/PRs when implementing one. Most of the spec (Activity Engine, PASS, adaptation, curator draw, governance, Weekly/Monthly) is **not** implemented yet. A local, gitignored `PROJECT_STATUS.md` (if present) tracks implemented vs. pending features and known spec deviations — read it before assuming something exists. Notable current deviations: curators are appointed by the admin rather than randomly drawn, self-recommendation is allowed, deletes are hard deletes, and reports use a single "5 reports → blocked" rule instead of separate Rule Report / Quality Flag flows.

## Repo notes

- Never commit directly to `main`: branch, push, and open a PR with `gh pr create`.
- UI strings, error messages, comments and commit messages are in Korean; keep new ones consistent.
