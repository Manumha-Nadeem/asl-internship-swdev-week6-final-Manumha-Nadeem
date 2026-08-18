# Library Management System — REST API

A Flask-based REST API for managing library books, members, and loans, with JWT-based authentication and role-based access control. Built as the Week 6 capstone for the Software Development Internship program.

**Live deployment:** https://asl-internship-swdev-week6-final-manumha-nadeem-production.up.railway.app

Try the health check: [`/health`](https://asl-internship-swdev-week6-final-manumha-nadeem-production.up.railway.app/health)

---

## Features

- **JWT authentication** — user registration and login with bcrypt-hashed passwords (replaces Week 4's static API key middleware)
- **Role-based access control** — `admin` and `member` roles, enforced via `@token_required` and `@roles_required` decorators
- **Books management** — full CRUD on the book catalog
- **Members management** — full CRUD on library members
- **Loans management** — borrow/return workflow, active and overdue reports
- **Dockerized** — containerized with a production-ready Dockerfile, deployed via Railway

---

## Tech Stack

- **Framework:** Flask
- **Auth:** PyJWT + bcrypt
- **Server:** Gunicorn (production WSGI server)
- **Deployment:** Docker container on Railway

---

## API Endpoints

All routes are prefixed as shown below. Protected routes require an `Authorization: Bearer <token>` header.

### Auth (`/api/auth`)
| Method | Endpoint | Auth required | Description |
|---|---|---|---|
| POST | `/api/auth/register` | No | Create a new user account |
| POST | `/api/auth/login` | No | Log in, returns a JWT access token |
| GET | `/api/auth/me` | Yes (any role) | Get the current authenticated user's details |

### Books (`/api/books`)
| Method | Endpoint | Auth required |
|---|---|---|
| GET | `/api/books` | Yes |
| POST | `/api/books` | Yes (admin) |
| PATCH | `/api/books/<int:book_id>` | Yes (admin) |
| DELETE | `/api/books/<int:book_id>` | Yes (admin) |

### Members (`/api/members`)
| Method | Endpoint | Auth required |
|---|---|---|
| GET | `/api/members` | Yes |
| POST | `/api/members` | Yes |
| GET | `/api/members/<int:member_id>` | Yes |
| PATCH | `/api/members/<int:member_id>` | Yes |
| DELETE | `/api/members/<int:member_id>` | Yes (admin) |
| GET | `/api/members/<int:member_id>/loans` | Yes |

### Loans (`/api/loans`)
| Method | Endpoint | Auth required |
|---|---|---|
| POST | `/api/loans/borrow` | Yes |
| POST | `/api/loans/<int:loan_id>/return` | Yes |
| GET | `/api/loans/<int:loan_id>` | Yes |
| GET | `/api/loans/reports/active` | Yes |
| GET | `/api/loans/reports/overdue` | Yes |

---

## Local Setup

1. **Clone the repo**
   ```bash
   git clone https://github.com/Manumha-Nadeem/asl-internship-swdev-week6-final-Manumha-Nadeem.git
   cd asl-internship-swdev-week6-final-Manumha-Nadeem
   ```

2. **Copy the environment template**
   ```bash
   cp .env.example .env
   ```
   Fill in a real `JWT_SECRET_KEY` (a long random string) in `.env`. Never commit `.env` — it's git-ignored.

3. **Run with Docker**
   ```bash
   docker build -t library-api .
   docker run -p 5000:5000 --env-file .env library-api
   ```

4. **Or run locally with Python**
   ```bash
   pip install -r requirements.txt
   python run.py
   ```

The API will be available at `http://localhost:5000`.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `JWT_SECRET_KEY` | Yes | Signing key for JWTs. Must be a long, random string in production. |
| `JWT_EXP_MINUTES` | No (default: 60) | How long an access token stays valid, in minutes. |
| `FLASK_ENV` | No | Set to `production` for deployment. |
| `PORT` | No | Hosting platforms (Render/Railway/Fly.io) inject this automatically — only needed for local overrides. |

---

## Testing the Live API

Example flow using `curl`:

```bash
# Register
curl -X POST https://asl-internship-swdev-week6-final-manumha-nadeem-production.up.railway.app/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@example.com","password":"TestPass123","role":"member"}'

# Login
curl -X POST https://asl-internship-swdev-week6-final-manumha-nadeem-production.up.railway.app/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"TestPass123"}'

# Use the returned access_token on protected routes
curl https://asl-internship-swdev-week6-final-manumha-nadeem-production.up.railway.app/api/auth/me \
  -H "Authorization: Bearer <access_token>"
```

---

## Deployment

Deployed as a Docker container on **Railway**, built directly from the `Dockerfile` in this repo via GitHub integration. Environment variables are configured in the Railway dashboard (not committed to source control).

---

## Author

Manumha Nadeem — Software Development Internship, Week 6 Capstone