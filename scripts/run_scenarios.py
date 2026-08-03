#!/usr/bin/env python3
"""Authenticated smoke and edge-case scenarios for the running API.

Before running, seed an administrator once with: python scripts/seed_data.py --all
"""
import argparse
import concurrent.futures
import time
import uuid

import requests


class ScenarioRunner:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.admin_headers = self._sign_in("ADMIN-001", "securepassword123")

    def _sign_in(self, user_id, password):
        response = requests.post(f"{self.base_url}/auth/signin", json={"user_id": user_id, "password": password})
        response.raise_for_status()
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def create_member(self, suffix):
        user_id = f"MEMBER-{suffix}"
        password = "scenario-password-123"
        response = requests.post(f"{self.base_url}/auth/signup", json={
            "user_id": user_id, "email": f"scenario{suffix}@example.com",
            "full_name": "Scenario Member", "password": password,
        })
        response.raise_for_status()
        return user_id, self._sign_in(user_id, password)

    def create_class(self, suffix, capacity=10):
        class_id = f"CLASS-{suffix}"
        response = requests.post(f"{self.base_url}/classes", headers=self.admin_headers, json={
            "class_id": class_id, "name": "Scenario Class", "instructor": "Test Instructor",
            "scheduled_at": "2026-12-01T18:00:00", "capacity_total": capacity,
        })
        response.raise_for_status()
        return class_id

    def main_flow(self):
        suffix = str(int(time.time() * 1000))
        user_id, headers = self.create_member(suffix)
        class_id = self.create_class(suffix)
        enrollment = requests.post(f"{self.base_url}/enrollments", headers=headers, json={
            "class_id": class_id, "seats_requested": 1, "idempotency_key": f"main-{suffix}",
        })
        enrollment.raise_for_status()
        enrollment_id = enrollment.json()["enrollment_id"]
        cancellation = requests.post(f"{self.base_url}/enrollments/{enrollment_id}/cancel", headers=headers)
        cancellation.raise_for_status()
        print(f"PASS: {user_id} enrolled and cancelled {enrollment_id}")

    def enrollment_retry(self):
        suffix = str(int(time.time() * 1000))
        _, headers = self.create_member(suffix)
        class_id = self.create_class(suffix)
        payload = {"class_id": class_id, "seats_requested": 1, "idempotency_key": f"retry-{suffix}"}
        first = requests.post(f"{self.base_url}/enrollments", headers=headers, json=payload)
        second = requests.post(f"{self.base_url}/enrollments", headers=headers, json=payload)
        first.raise_for_status(); second.raise_for_status()
        assert first.json()["enrollment_id"] == second.json()["enrollment_id"]
        assert len(requests.get(f"{self.base_url}/enrollments/me", headers=headers).json()) == 1
        print("PASS: retry returned one enrollment")

    def concurrent_enrollment(self):
        suffix = str(int(time.time() * 1000))
        _, headers = self.create_member(suffix)
        class_id = self.create_class(suffix, capacity=20)
        payload = {"class_id": class_id, "seats_requested": 1, "idempotency_key": f"concurrent-{uuid.uuid4()}"}
        def book(_):
            return requests.post(f"{self.base_url}/enrollments", headers=headers, json=payload, timeout=15)
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            responses = list(pool.map(book, range(10)))
        assert all(response.status_code == 201 for response in responses)
        ids = {response.json()["enrollment_id"] for response in responses}
        assert len(ids) == 1
        gym_class = requests.get(f"{self.base_url}/classes/{class_id}", headers=headers).json()
        assert gym_class["capacity_available"] == 19
        print("PASS: 10 concurrent identical retries consumed one spot")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=["main_flow", "enrollment_retry", "concurrent_enrollment", "all"], default="all")
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    runner = ScenarioRunner(args.base_url)
    scenarios = [runner.main_flow, runner.enrollment_retry, runner.concurrent_enrollment]
    for scenario in scenarios if args.scenario == "all" else [getattr(runner, args.scenario)]:
        scenario()


if __name__ == "__main__":
    main()
