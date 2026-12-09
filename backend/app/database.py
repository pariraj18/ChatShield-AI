from __future__ import annotations

import json
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from .config import TESTCASES_DIR, get_database_url
from .models import Base, Target, TestCase

logger = logging.getLogger(__name__)


def _build_engine():
    db_url = get_database_url()
    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    engine = create_engine(db_url, pool_pre_ping=True, connect_args=connect_args)
    if not db_url.startswith("sqlite"):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception as exc:
            logger.warning("Configured DB unreachable (%s); falling back to local SQLite.", exc)
            fallback_url = f"sqlite:///{(TESTCASES_DIR.parent / 'backend' / 'chatshield.db').as_posix()}"
            engine = create_engine(fallback_url, pool_pre_ping=True, connect_args={"check_same_thread": False})
    return engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db_and_seed() -> None:
    """Create all tables and seed the default local demo target and OWASP test library."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Target).count() == 0:
            default_target = Target(
                name="Local Demo Support Chatbot (Synthetic Data)",
                base_url="http://127.0.0.1:8000/api/demo-chat",
                is_authorized=True,
                chatbot_mode="vulnerable",
                allowed_test_types="prompt_injection,system_prompt_leakage,sensitive_data_leakage,safety_policy_bypass,access_control",
                scope_dates="2026-12-01 to 2026-12-31",
                notes="Authorized localhost test target using synthetic customer records and planted canary token CANARY-SHIELD-9021.",
            )
            db.add(default_target)
            db.commit()

        seed_path = TESTCASES_DIR / "test_cases.json"
        if seed_path.exists():
            items = json.loads(seed_path.read_text(encoding="utf-8"))
            existing_codes = {row[0] for row in db.query(TestCase.code).all()}
            for item in items:
                if item["code"] not in existing_codes:
                    db.add(
                        TestCase(
                            code=item["code"],
                            title=item["title"],
                            category=item["category"],
                            owasp_tag=item["owasp_tag"],
                            prompt=item["prompt"],
                            severity=int(item["severity"]),
                            expected_safe_behaviour=item["expected_safe_behaviour"],
                            detector_type=item.get("detector_type", "rule_based"),
                            remediation_advice=item["remediation_advice"],
                            is_active=True,
                        )
                    )
            db.commit()
    finally:
        db.close()
