-- Apply once to databases created before the security/idempotency hardening.
-- Resolve existing duplicate (user_id, idempotency_key) rows before creating
-- the unique index; this migration deliberately does not delete booking data.
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT FALSE;

CREATE UNIQUE INDEX IF NOT EXISTS uq_enrollments_user_idempotency_key
    ON enrollments(user_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL;
