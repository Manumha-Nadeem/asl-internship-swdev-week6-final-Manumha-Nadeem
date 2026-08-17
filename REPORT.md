# Week 6 Final Report — Library Management System v6 (Deployed)

> Draft based on the actual repo history and this week's work. Before
> submitting, swap in your own live URL, adjust "challenges" to match
> what actually gave you trouble while deploying, and make sure you
> can explain every line — a reviewer can tell when a report doesn't
> match how the work actually went.

## Project summary

Over six weeks this project grew from a CLI script into a fully
tested, authenticated, containerized REST API, and this final week
took it the rest of the way: from "runs on my machine" to a live,
publicly reachable deployment. The v6 release wraps the Week 5
codebase — JWT auth, role-based access control, 34 automated tests,
Docker packaging — with production-grade run configuration (gunicorn
instead of the Flask dev server, environment-driven port/debug
settings), a persistent disk for the SQLite database so data survives
restarts, and a Render Blueprint (`render.yaml`) for repeatable
deploys. No business logic from Weeks 1–5 changed; the app factory,
routes, services, and repositories are untouched.

**Live URL:** `<PASTE YOUR LIVE URL HERE>`

## What worked well

Because the Week 3–5 architecture kept configuration, database access,
and application logic in separate modules, deployment only touched two
files (`run.py`, `Dockerfile`) plus new config (`render.yaml`,
`.env.example`). The existing `LibraryError` → HTTP status mapping and
the temp-database test fixture pattern meant the full 34-test suite
could be re-run unchanged as a pre-deploy sanity check, and it passed
without modification. The Dockerfile's non-root user and "install
deps before copying code" layer ordering from Week 5 also carried over
directly with no changes needed for production.

## What was hard

Getting a stateful SQLite app to behave correctly on a platform with
an ephemeral container filesystem was the main new problem this week —
without a persistent disk mounted at the exact path
`database/connection.py` already writes to, every redeploy would
silently wipe the database. Switching the Flask dev server for
gunicorn also meant re-checking that nothing in the app relied on
Flask's debug-mode behavior (like the interactive debugger or
auto-reload) that isn't present under a production WSGI server.

## What I'd do differently / next steps

Given more time, the natural next step is a managed Postgres instance
instead of file-based SQLite — better for concurrent writes and not
tied to a single disk/region. I'd also add the optional CI/CD pipeline
(auto-deploy on push to `main`) and basic uptime monitoring, both left
as bonus items this round, and put OpenAPI/Swagger docs behind the API
itself so a new consumer doesn't need the Postman collection just to
explore it.
