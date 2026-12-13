"""
Foodie's isolated automated test configuration.

This file is loaded by pytest before the test modules.
Never use production credentials for automated tests.
"""

import os


# Use a temporary in-memory database.
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"


# Prevent accidental connections to the live Supabase project.
os.environ["SUPABASE_URL"] = "http://127.0.0.1:1"
os.environ["SUPABASE_KEY"] = "test-only-placeholder-key"


# Test configuration.
os.environ["SECRET_KEY"] = "foodies-automated-test-only"
os.environ["DEBUG"] = "False"