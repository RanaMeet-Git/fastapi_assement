-- Gym Class Booking API schema
CREATE TABLE IF NOT EXISTS users (
    user_id         VARCHAR(100) PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    phone           VARCHAR(20),
    created_at      TIMESTAMP DEFAULT NOW(),
    is_active       BOOLEAN DEFAULT TRUE,
    is_admin        BOOLEAN NOT NULL DEFAULT FALSE,
    hashed_password VARCHAR(255)
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);

CREATE TABLE IF NOT EXISTS gym_classes (
    class_id             VARCHAR(100) PRIMARY KEY,
    name                 VARCHAR(255) NOT NULL,
    instructor           VARCHAR(255) NOT NULL,
    scheduled_at         TIMESTAMP NOT NULL,
    capacity_total       INTEGER NOT NULL DEFAULT 0,
    capacity_available   INTEGER NOT NULL DEFAULT 0,
    created_at           TIMESTAMP DEFAULT NOW(),
    CONSTRAINT check_capacity_available_non_negative CHECK (capacity_available >= 0),
    CONSTRAINT check_capacity_total_non_negative CHECK (capacity_total >= 0)
);

CREATE INDEX IF NOT EXISTS idx_classes_scheduled_at ON gym_classes(scheduled_at);

CREATE TABLE IF NOT EXISTS enrollments (
    id               VARCHAR(36) PRIMARY KEY,
    user_id          VARCHAR(100) NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    class_id         VARCHAR(100) NOT NULL REFERENCES gym_classes(class_id) ON DELETE CASCADE,
    seats_requested  INTEGER NOT NULL DEFAULT 1,
    idempotency_key  TEXT,
    status           VARCHAR(50) NOT NULL DEFAULT 'enrolled',
    created_at       TIMESTAMP DEFAULT NOW(),
    CONSTRAINT check_seats_requested_positive CHECK (seats_requested > 0)
);

CREATE INDEX IF NOT EXISTS idx_enrollments_user_id ON enrollments(user_id);
CREATE INDEX IF NOT EXISTS idx_enrollments_class_id ON enrollments(class_id);
CREATE INDEX IF NOT EXISTS idx_enrollments_status ON enrollments(status);
CREATE INDEX IF NOT EXISTS idx_enrollments_idempotency_key ON enrollments(idempotency_key);
CREATE UNIQUE INDEX IF NOT EXISTS uq_enrollments_user_idempotency_key
    ON enrollments(user_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL;
