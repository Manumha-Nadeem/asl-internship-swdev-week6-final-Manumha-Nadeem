# Library Management System v6 — Deployed Final Release

Week 6 (final) project for the Advance Soft Logics Remote Internship
Program (Software Development Track). This closes out the six-week
Library Management System build: same layered architecture
(routes → services → repositories), same `LibraryError` hierarchy,
same SQLite schema, now taken from "runs on my machine" to a live,
publicly reachable deployment with a final QA pass across every
feature built in Weeks 1–5.

**Live API:** `<https://asl-internship-swdev-week6-final-manumha-nadeem-production.up.railway.app>`
**Health check:** `<LIVE URL>/health`

> Replace the two lines above after deploying — see "Deployment"
> below. Everything else in this README is accurate as-is.

## What changed since Week 5

- **Production entry point** — `run.py` now reads `PORT` and
  `FLASK_ENV` from the environment instead of hard-coding port 5000
  and `debug=True`. Debug mode is only ever on when `FLASK_ENV`
  is unset/`development` (i.e. local runs); it is explicitly disabled
  in every deployed environment.
- **Production WSGI server** — the Dockerfile now runs the app under
  `gunicorn` (2 workers) instead of the Flask development server,
  which the Flask docs themselves warn is not safe for production
  traffic. `gunicorn` is a new line in `requirements.txt`.
- **Deployment config** — added `render.yaml`, a Render Blueprint that
  builds the existing `Dockerfile` and provisions a small persistent
  disk (see "Hosted storage" below). Equivalent Railway/Fly.io steps
  are documented below if you deploy there instead.
- **Persistent storage in production** — no code change was needed:
  `database/connection.py` already resolves `library.db` relative to
  the project root, so mounting a persistent disk at `/app/data` on
  the hosting platform is enough to survive restarts/redeploys.
- **Final QA pass** — re-ran the full `pytest` suite (34/34 passing)
  and the Postman/curl collection against a fresh local build before
  deployment; see the retrospective (`REPORT.md`) for what that pass
  turned up.
- **Tagged final release** — this snapshot is tagged `v6.0.0`.

**Reused unchanged from Week 5:** all auth/books/members/loans routes,
services, and repositories; the JWT + role-based access control
scheme; the 34-test automated suite; the Docker packaging and
`docker-compose.yml` for local multi-container use.

## Auth flow

1. `POST /api/auth/register` with `username`, `email`, `password`
   (min. 8 characters), and optional `role` (`"admin"` or `"member"`,
   defaults to `"member"`). Passwords are hashed with **bcrypt**
   before touching the database.
2. `POST /api/auth/login` with `username` + `password` returns a
   signed **JWT** (`access_token`) plus the user's public profile.
   Expires after `JWT_EXP_MINUTES` (default 60).
3. Every protected route requires `Authorization: Bearer <token>`.
   Missing/malformed/expired token → `401`. Valid token, wrong role →
   `403`.
4. `GET /api/auth/me` returns the decoded claims of the token sent —
   useful for confirming what a client is authenticated as, including
   against the live deployment.

## Roles & permissions

| Resource  | Action                                                | Required role              |
| --------- | ------------------------------------------------------ | --------------------------- |
| Books     | List / Get                                              | any authenticated user      |
| Books     | Create / Update / Delete                                | `admin`                     |
| Members   | List / Get / Create / Update / Delete / Loan history    | `admin`                     |
| Loans     | Borrow / Return / Get / List                            | any authenticated user      |
| Loans     | Active / Overdue reports                                | `admin`                     |
| `/health` | —                                                       | public, no token required   |

## Architecture

```
library-api-v6/
├── run.py                     # Entry point: python run.py (dev) / gunicorn run:app (prod)
├── requirements.txt
├── Dockerfile                  # Builds the image; runs under gunicorn
├── render.yaml                 # Render Blueprint: web service + persistent disk
├── docker-compose.yml          # Local one-command run with a data volume
├── .env.example                 # JWT_SECRET_KEY, JWT_EXP_MINUTES, FLASK_ENV, PORT
├── api/
│   ├── app.py                  # App factory: wires errors, blueprints
│   ├── auth.py                 # JWT issue/verify + @token_required / @roles_required
│   ├── errors.py                # LibraryError -> HTTP status mapping
│   ├── serializers.py           # sqlite3.Row -> dict helpers
│   ├── routes/                  # Blueprints: auth, books, members, loans
│   └── services/                 # JSON <-> repository translation + auth_service.py
├── database/                   # schema.sql (incl. `users`); connection.py unchanged
├── repositories/               # Books/members/loans/users repositories
├── utils/                      # exceptions.py, validators.py, logger.py
├── tests/                      # 34 tests: unit (service layer) + integration (API)
├── docs/                       # curl walkthrough + Postman collection
└── REPORT.md                   # Final project retrospective (also exported as PDF/DOCX)
```

## Local setup

```
python3 -m venv venv
source venv/bin/activate        # venv\Scripts\activate on Windows
pip install -r requirements.txt

cp .env.example .env            # then edit .env with a real JWT_SECRET_KEY
export $(cat .env | xargs)      # or use python-dotenv / your shell's own method

python run.py
```

Server runs at `http://localhost:5000`. On first run it creates
`data/library.db` from `database/schema.sql` and starts writing to
`logs/library.log`.

## Running the tests

```
pytest tests/ -v
```

34 tests, all passing — unit tests on `api/services/auth_service.py`
plus integration tests through the Flask test client covering
register/login, missing/invalid/expired tokens, role-based 403s, and
the full books/members/loans CRUD and business-rule regression suite.
Every test runs against a throwaway SQLite file, never the real
`data/library.db`.

## Docker (local)

```
docker build -t library-api-v6 .
docker run -p 5000:5000 \
  -e JWT_SECRET_KEY="$(openssl rand -hex 32)" \
  -e JWT_EXP_MINUTES=60 \
  library-api-v6
```

Or with Compose (persists `data/` and `logs/` via named volumes):

```
export JWT_SECRET_KEY="$(openssl rand -hex 32)"
docker compose up --build
```

## Deployment

These steps deploy the existing `Dockerfile` as-is — no separate
buildpack or Procfile needed, since Render/Railway/Fly.io all build
directly from a Dockerfile when one is present.

### Option A — Render (matches `render.yaml`)

1. Push this repo to GitHub (public).
2. On [render.com](https://render.com), **New +** → **Blueprint**,
   connect the repo. Render reads `render.yaml` and provisions a web
   service plus a 1 GB persistent disk mounted at `/app/data`.
3. When prompted, set `JWT_SECRET_KEY` to a long random value (e.g.
   `openssl rand -hex 32`) — this is the one variable `render.yaml`
   deliberately leaves for you to fill in rather than storing.
4. Deploy. Render builds the Docker image and gives you a public URL
   like `https://library-management-system-v6.onrender.com`.
5. Paste that URL into the top of this README and into `REPORT.md`.

### Option B — Railway / Fly.io

Both also build directly from the `Dockerfile`:

- **Railway:** New Project → Deploy from GitHub repo → it detects the
  Dockerfile automatically. Add `JWT_SECRET_KEY` and `JWT_EXP_MINUTES`
  under Variables. Railway's free volumes can be mounted at
  `/app/data` the same way as Render's disk.
- **Fly.io:** `fly launch` in the repo root (detects the Dockerfile),
  then `fly volumes create library_data --size 1` and mount it at
  `/app/data` in the generated `fly.toml`, then `fly deploy`. Set
  secrets with `fly secrets set JWT_SECRET_KEY=...`.

### Hosted storage

The spec asks for a hosted database *or* persistent storage for the
deployed environment. This project uses the second option: a
platform-provisioned persistent disk mounted at `/app/data`, which is
exactly where `database/connection.py` already writes `library.db` —
no application code changed to support this.

### Verifying the live deployment

Once deployed:

```
curl <LIVE URL>/health
```

Then re-run `docs/curl_examples.md` or the Postman collection
(`docs/postman_collection.json`) against `<LIVE URL>` instead of
`localhost:5000` — set the collection's `base_url` variable and run
"Login as Admin" / "Login as Member" first, same as local.

## API reference (quick)

| Method                 | Path                                             | Auth  |
| ----------------------- | ------------------------------------------------- | ----- |
| POST                    | `/api/auth/register`                              | none  |
| POST                    | `/api/auth/login`                                 | none  |
| GET                     | `/api/auth/me`                                    | any   |
| GET                     | `/api/books`, `/api/books/<id>`                   | any   |
| POST/PATCH/DELETE       | `/api/books...`                                    | admin |
| GET/POST/PATCH/DELETE   | `/api/members...`                                  | admin |
| POST                    | `/api/loans/borrow`, `/api/loans/<id>/return`      | any   |
| GET                     | `/api/loans`, `/api/loans/<id>`                    | any   |
| GET                     | `/api/loans/reports/active`, `/reports/overdue`    | admin |
| GET                     | `/health`                                          | none  |

Full request/response examples: `docs/curl_examples.md`. Importable
collection: `docs/postman_collection.json`.

## Bug carried over from Week 4 (still fixed, still tested)

`delete_book`/`delete_member` only check for *active* loans, but the
schema's foreign keys are `ON DELETE RESTRICT` against *any* loan row.
The fix (translating the resulting `sqlite3.IntegrityError` into a
clean `409 BusinessRuleError` at the service layer) is unchanged since
Week 4 and still covered by regression tests in
`tests/test_api_books.py` and `tests/test_api_members.py`.

## Project retrospective

See `REPORT.md` for the full 200–350 word write-up of what worked,
what was hard, and what's next.
