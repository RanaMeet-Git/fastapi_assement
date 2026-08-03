import os
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret")

from app.models import Enrollment
from app.services import IdempotencyConflictError, _assert_matching_idempotency_request


class IdempotencyRequestTests(unittest.TestCase):
    def setUp(self):
        self.existing = Enrollment(
            user_id="MEMBER-001",
            class_id="CLASS-001",
            seats_requested=1,
            idempotency_key="request-1",
        )

    def test_same_key_with_same_request_is_allowed(self):
        _assert_matching_idempotency_request(self.existing, "CLASS-001", 1)

    def test_same_key_with_different_class_is_rejected(self):
        with self.assertRaises(IdempotencyConflictError):
            _assert_matching_idempotency_request(self.existing, "CLASS-002", 1)

    def test_same_key_with_different_seat_count_is_rejected(self):
        with self.assertRaises(IdempotencyConflictError):
            _assert_matching_idempotency_request(self.existing, "CLASS-001", 2)


if __name__ == "__main__":
    unittest.main()
