"""
backend/tests/conftest.py
─────────────────────────
Pytest configuration — sets DEV_AUTH_BYPASS=true before any test imports
so that the dummy-dev-token authentication bypass works in the test suite
without requiring real Firebase accounts.

This runs before test collection, so the env var is set before auth.py
is imported. load_dotenv() in auth.py does not override existing env vars
(override=False is the default), so this value persists.
"""
import os

os.environ["DEV_AUTH_BYPASS"] = "true"
