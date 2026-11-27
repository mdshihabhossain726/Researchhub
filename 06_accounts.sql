-- =====================================================================
-- ResearchHub : 06_accounts.sql
-- Adds password login and email verification.
-- Run AFTER 01 to 04. Safe to run more than once.
-- Existing users (for example the sample users) have no password yet. They can claim their
-- account by signing up with the same email; the user_id and all their data are kept.
-- =====================================================================

ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified   BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS verified_at   TIMESTAMP;

-- A sign-up waits here until its email code is confirmed.
CREATE TABLE IF NOT EXISTS pending_signups (
    email         VARCHAR(150) PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    role          VARCHAR(20)  NOT NULL,
    password_hash TEXT         NOT NULL,
    code_hash     TEXT         NOT NULL,
    attempts      INT          NOT NULL DEFAULT 0,
    expires_at    TIMESTAMP    NOT NULL,
    CONSTRAINT chk_pending_role  CHECK (role IN ('student', 'researcher', 'faculty')),
    CONSTRAINT chk_pending_email CHECK (email LIKE '%_@_%._%')
);
