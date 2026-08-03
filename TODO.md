# Implementation Progress

## Phase 1: Fix Concurrency Bugs
- [x] Add `with_for_update()` locking to `create_enrollment` in services.py
- [x] Add `with_for_update()` locking to `cancel_enrollment` in services.py

## Phase 2: Clean Up Misleading Comments
- [x] Remove AI-gaslighting comments from services.py
- [x] Remove studio_sync_window blocking polling loop

## Phase 3: Fix Data Model
- [x] Change `is_active` from String(10) to Boolean in models.py
- [x] Update schema.sql is_active to BOOLEAN
- [x] Update schemas.py is_active to bool

## Phase 4: Implement Authentication
- [x] Update requirements.txt with new dependencies
- [x] Create app/auth.py with JWT token creation/verification + password hashing
- [x] Create app/routes_auth.py with signup/signin endpoints
- [x] Update main.py to include auth router
- [x] Add JWT dependency injection for protected routes

## Phase 5: Update Seed Scripts
- [x] Update seed_data.py with a development administrator account
- [x] Update run_scenarios.py to authenticate every protected request and assert outcomes

## Phase 6: Create CHANGES.md
- [x] Document all changes and reasoning
