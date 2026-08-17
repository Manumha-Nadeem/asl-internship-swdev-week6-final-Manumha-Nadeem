# API Walkthrough — curl examples

All examples assume the server is running locally (`python run.py`)
with `JWT_SECRET_KEY` set (see `.env.example`). Output below is real,
captured from a full run of this project's code, end-to-end.

Every route below except `/health`, `/api/auth/register`, and
`/api/auth/login` requires an `Authorization: Bearer <token>` header.
Routes marked **admin-only** additionally require the token's role to
be `admin`.

## 1. Register an admin

```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"admin1","email":"admin1@example.com","password":"correct-horse-battery-staple","role":"admin"}'
```

```json
{
  "created_at": "2026-08-10 06:05:11",
  "email": "admin1@example.com",
  "id": 1,
  "role": "admin",
  "username": "admin1"
}
```

Note the response never includes `password` or `password_hash`.

## 2. Register a member

```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"ayesha","email":"ayesha.khan@example.com","password":"correct-horse-battery-staple","role":"member"}'
```

```json
{
  "created_at": "2026-08-10 06:05:12",
  "email": "ayesha.khan@example.com",
  "id": 2,
  "role": "member",
  "username": "ayesha"
}
```

## 3. Log in and get a JWT

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin1","password":"correct-horse-battery-staple"}'
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwidXNlcm5hbWUiOiJhZG1pbjEiLCJyb2xlIjoiYWRtaW4iLCJpYXQiOjE3ODYzNDE5MTIsImV4cCI6MTc4NjM0NTUxMn0.NwWIgUosDxvIOa7GYVvyzQeZWuV2Mp2TiswMc-YBV9I",
  "token_type": "bearer",
  "user": {
    "created_at": "2026-08-10 06:05:11",
    "email": "admin1@example.com",
    "id": 1,
    "role": "admin",
    "username": "admin1"
  }
}
```

Save the token to a shell variable for the rest of this walkthrough:

```bash
ADMIN_TOKEN="<paste access_token here>"
MEMBER_TOKEN="<same steps, logged in as ayesha>"
```

## 4. Create a book (admin-only)

```bash
curl -X POST http://localhost:5000/api/books \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"isbn":"9780132350884","title":"Clean Code","author":"Robert C. Martin","total_copies":2}'
```

```json
{
  "author": "Robert C. Martin",
  "available_copies": 2,
  "created_at": "2026-08-10 06:05:12",
  "id": 1,
  "isbn": "9780132350884",
  "title": "Clean Code",
  "total_copies": 2
}
```

## 5. A member trying the same request is rejected (403)

```bash
curl -X POST http://localhost:5000/api/books \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"isbn":"111-1","title":"X","author":"Y","total_copies":1}'
```

```json
{
  "error": "Forbidden",
  "message": "This action requires one of these roles: admin."
}
```
Status: `403`

## 6. Create a member (admin-only)

```bash
curl -X POST http://localhost:5000/api/members \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_code":"MBR001","name":"Ayesha Khan","email":"ayesha.khan+patron@example.com"}'
```

```json
{
  "created_at": "2026-08-10 06:05:12",
  "email": "ayesha.khan+patron@example.com",
  "id": 1,
  "member_code": "MBR001",
  "name": "Ayesha Khan"
}
```

## 7. Borrow a book (any authenticated role — here, the member)

```bash
curl -X POST http://localhost:5000/api/loans/borrow \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"book_id":1,"member_id":1}'
```

```json
{
  "book_id": 1,
  "book_title": "Clean Code",
  "borrow_date": "2026-08-10 06:05:12",
  "due_date": "2026-08-24 06:05:12",
  "id": 1,
  "member_id": 1,
  "member_name": "Ayesha Khan",
  "return_date": null,
  "status": "ACTIVE"
}
```

## 8. Return the loan

```bash
curl -X POST http://localhost:5000/api/loans/1/return \
  -H "Authorization: Bearer $MEMBER_TOKEN"
```

```json
{
  "book_id": 1,
  "book_title": "Clean Code",
  "borrow_date": "2026-08-10 06:05:12",
  "due_date": "2026-08-24 06:05:12",
  "id": 1,
  "member_id": 1,
  "member_name": "Ayesha Khan",
  "return_date": "2026-08-10 06:05:12",
  "status": "RETURNED"
}
```

## 9. No token at all → 401

```bash
curl http://localhost:5000/api/books
```

```json
{
  "error": "Unauthorized",
  "message": "Missing Authorization: Bearer <token> header."
}
```
Status: `401`

## 10. Active loans report (admin-only)

```bash
curl http://localhost:5000/api/loans/reports/active \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

```json
[
  {
    "book_title": "Clean Code",
    "borrow_date": "2026-08-10 06:05:12",
    "due_date": "2026-08-24 06:05:12",
    "isbn": "9780132350884",
    "loan_id": 2,
    "member_code": "MBR001",
    "member_name": "Ayesha Khan"
  }
]
```

## 11. A member hitting an admin-only report → 403

```bash
curl http://localhost:5000/api/loans/reports/active \
  -H "Authorization: Bearer $MEMBER_TOKEN"
```

```json
{
  "error": "Forbidden",
  "message": "This action requires one of these roles: admin."
}
```
Status: `403`
