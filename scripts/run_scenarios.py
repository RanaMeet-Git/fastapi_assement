#!/usr/bin/env python3
import requests
import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


class ScenarioRunner:
    def __init__(self, base_url, user_id, class_id):
        self.base_url = base_url
        self.user_id = user_id
        self.class_id = class_id

    def ensure_user(self):
        print(f"Ensuring member exists for {self.user_id}...")
        response = requests.get(f"{self.base_url}/users/{self.user_id}")
        if response.status_code == 404:
            print(f"Creating member {self.user_id}...")
            requests.post(
                f"{self.base_url}/users",
                json={
                    "user_id": self.user_id,
                    "email": f"{self.user_id.lower()}@example.com",
                    "full_name": f"Test Member {self.user_id}",
                    "phone": "+91-9876543210"
                }
            )

    def ensure_class(self, capacity_total=100):
        print(f"Ensuring class exists for {self.class_id}...")
        response = requests.get(f"{self.base_url}/classes/{self.class_id}")
        if response.status_code == 404:
            print("Creating class...")
            requests.post(
                f"{self.base_url}/classes",
                json={
                    "class_id": self.class_id,
                    "name": "Concurrency Test Class",
                    "instructor": "Test Instructor",
                    "scheduled_at": "2026-12-01T18:00:00",
                    "capacity_total": capacity_total
                }
            )

    def enrollment_retry(self):
        """Scenario: enrollment with timeout and client retry, same idempotency key."""
        print("\n=== Running enrollment_retry scenario ===")
        self.ensure_user()
        self.ensure_class(capacity_total=100)

        idempotency_key = f"retry-test-{int(time.time())}"
        payload = {"user_id": self.user_id, "class_id": self.class_id, "seats_requested": 1, "idempotency_key": idempotency_key}

        print(f"Attempt 1: Enrolling with idempotency_key={idempotency_key}")
        try:
            response1 = requests.post(f"{self.base_url}/enrollments", json=payload, timeout=1.0)
            print(f"Attempt 1 response: {response1.status_code} - {response1.json()}")
        except requests.exceptions.Timeout:
            print("Attempt 1: Request timed out")

        print("\nAttempt 2: Retrying same enrollment...")
        try:
            response2 = requests.post(f"{self.base_url}/enrollments", json=payload, timeout=10.0)
            print(f"Attempt 2 response: {response2.status_code} - {response2.json()}")
        except requests.exceptions.Timeout:
            print("Attempt 2: Request timed out")

        time.sleep(1)
        print(f"\nFetching all enrollments for {self.user_id}...")
        response = requests.get(f"{self.base_url}/enrollments?user_id={self.user_id}")
        enrollments = response.json()
        matching = [e for e in enrollments if e.get('idempotency_key') == idempotency_key]
        print(f"Enrollments with idempotency_key={idempotency_key}: {len(matching)}")
        for e in matching:
            print(f"  - Enrollment ID: {e['id']}, Class: {e['class_id']}")

    def concurrent_enrollment(self):
        """Scenario: many members try to enroll in the same small class at once."""
        print("\n=== Running concurrent_enrollment scenario ===")
        limited_class_id = f"{self.class_id}-LIMITED"
        capacity = 5
        print(f"Creating a class with only {capacity} spots: {limited_class_id}")
        requests.post(
            f"{self.base_url}/classes",
            json={"class_id": limited_class_id, "name": "Scarce Spots Class", "instructor": "Test Instructor",
                  "scheduled_at": "2026-12-01T18:00:00", "capacity_total": capacity}
        )

        num_requests = 25
        print(f"\nFiring {num_requests} concurrent 1-seat enrollment requests for {capacity} available spots...")

        def enroll(i):
            member_id = f"LOADTEST-{i}"
            requests.post(
                f"{self.base_url}/users",
                json={"user_id": member_id, "email": f"{member_id.lower()}@example.com", "full_name": f"Load Test {i}"}
            )
            try:
                response = requests.post(
                    f"{self.base_url}/enrollments",
                    json={"user_id": member_id, "class_id": limited_class_id, "seats_requested": 1}
                )
                return response.status_code == 201
            except Exception:
                return False

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(enroll, i) for i in range(num_requests)]
            results = [f.result() for f in as_completed(futures)]

        successful = sum(results)
        print(f"Successful enrollments: {successful}/{num_requests} (only {capacity} should have succeeded)")

        time.sleep(0.5)
        gym_class = requests.get(f"{self.base_url}/classes/{limited_class_id}").json()
        print(f"\nFinal capacity_available: {gym_class['capacity_available']} (should never be negative)")
        print(f"capacity_total: {gym_class['capacity_total']}")
        if successful > capacity:
            print(f"OVERBOOKED: {successful} enrollments succeeded for only {capacity} spots")

    def false_success(self):
        """Scenario: API returns success on a constraint violation."""
        print("\n=== Running false_success scenario ===")
        self.ensure_user()
        invalid_payload = {"user_id": self.user_id, "class_id": "DOES-NOT-EXIST", "seats_requested": 1}
        print("Enrolling into a class that does not exist...")
        response = requests.post(f"{self.base_url}/enrollments", json=invalid_payload)
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")

    def main_flow(self):
        """Scenario: a normal enroll -> cancel cycle."""
        print("\n=== Running main_flow scenario ===")
        self.ensure_user()
        self.ensure_class(capacity_total=10)

        print("\nEnrolling...")
        response = requests.post(
            f"{self.base_url}/enrollments",
            json={"user_id": self.user_id, "class_id": self.class_id, "seats_requested": 1},
            timeout=10.0
        )
        print(f"Enrollment response: {response.status_code} - {response.json()}")

        if response.status_code == 201:
            enrollment_id = response.json()["enrollment_id"]
            time.sleep(0.3)
            print(f"\nCancelling enrollment {enrollment_id}...")
            cancel_response = requests.post(f"{self.base_url}/enrollments/{enrollment_id}/cancel")
            print(f"Cancel response: {cancel_response.status_code} - {cancel_response.json()}")


def main():
    parser = argparse.ArgumentParser(description="Run API test scenarios")
    parser.add_argument("--scenario", default="all",
                         choices=["enrollment_retry", "concurrent_enrollment", "false_success", "main_flow", "all"],
                         help="Scenario to run")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Base URL of the API")
    parser.add_argument("--user-id", default="MEMBER-001", help="Member ID to use")
    parser.add_argument("--class-id", default="CLASS-001", help="Class ID to use")
    parser.add_argument("--repeat", type=int, default=1, help="Number of times to repeat the scenario")

    args = parser.parse_args()
    runner = ScenarioRunner(args.base_url, args.user_id, args.class_id)

    scenarios = {
        "enrollment_retry": runner.enrollment_retry,
        "concurrent_enrollment": runner.concurrent_enrollment,
        "false_success": runner.false_success,
        "main_flow": runner.main_flow,
        "all": runner.main_flow,
    }

    for i in range(args.repeat):
        if args.repeat > 1:
            print(f"\n{'=' * 60}")
            print(f"Iteration {i + 1}/{args.repeat}")
            print(f"{'=' * 60}")
        scenarios[args.scenario]()
        if i < args.repeat - 1:
            time.sleep(1)


if __name__ == "__main__":
    main()
