-- Library Management System v5 - SQLite Schema
-- Enforces primary/foreign keys, uniqueness, and NOT NULL constraints.

PRAGMA foreign_keys = ON;

-- New in v5: user accounts for JWT authentication and role-based access
-- control. password_hash stores a bcrypt hash only -- plaintext
-- passwords are never written to the database.
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT NOT NULL UNIQUE,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('admin', 'member')),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS books (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn            TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    author          TEXT NOT NULL,
    total_copies    INTEGER NOT NULL CHECK (total_copies >= 0),
    available_copies INTEGER NOT NULL CHECK (available_copies >= 0),
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS members (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    member_code     TEXT NOT NULL UNIQUE,
    name            TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS loans (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id         INTEGER NOT NULL,
    member_id       INTEGER NOT NULL,
    borrow_date     TEXT NOT NULL DEFAULT (datetime('now')),
    due_date        TEXT NOT NULL,
    return_date     TEXT,
    status          TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'RETURNED')),
    FOREIGN KEY (book_id) REFERENCES books (id) ON DELETE RESTRICT,
    FOREIGN KEY (member_id) REFERENCES members (id) ON DELETE RESTRICT
);

-- FIFO waiting list: sequence column (id, autoincrement) plus timestamp
-- guarantees first-come-first-served ordering even if multiple requests
-- land in the same second.
CREATE TABLE IF NOT EXISTS waiting_list (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id         INTEGER NOT NULL,
    member_id       INTEGER NOT NULL,
    requested_at    TEXT NOT NULL DEFAULT (datetime('now')),
    fulfilled       INTEGER NOT NULL DEFAULT 0 CHECK (fulfilled IN (0, 1)),
    FOREIGN KEY (book_id) REFERENCES books (id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_loans_book_id ON loans (book_id);
CREATE INDEX IF NOT EXISTS idx_loans_member_id ON loans (member_id);
CREATE INDEX IF NOT EXISTS idx_loans_status ON loans (status);
CREATE INDEX IF NOT EXISTS idx_waiting_list_book_id ON waiting_list (book_id, fulfilled);
