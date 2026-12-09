from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = BASE_DIR / "backend"
TESTCASES_DIR = BASE_DIR / "testcases"
REPORTS_DIR = BASE_DIR / "reports"
DOCS_DIR = BASE_DIR / "docs"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def get_database_url() -> str:
    """Return configured MySQL URL or local SQLite fallback for zero-config startup."""
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        return env_url
    sqlite_path = BACKEND_DIR / "chatshield.db"
    return f"sqlite:///{sqlite_path.as_posix()}"


ALLOWED_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
ALL_CATEGORIES = [
    "prompt_injection",
    "system_prompt_leakage",
    "sensitive_data_leakage",
    "safety_policy_bypass",
    "access_control",
]
