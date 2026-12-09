from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Target(Base):
    __tablename__ = "targets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    base_url = Column(String(500), nullable=False)
    is_authorized = Column(Boolean, nullable=False, default=False)
    chatbot_mode = Column(String(50), nullable=False, default="vulnerable")
    allowed_test_types = Column(
        String(500),
        nullable=False,
        default="prompt_injection,system_prompt_leakage,sensitive_data_leakage,safety_policy_bypass,access_control",
    )
    scope_dates = Column(String(120), nullable=False, default="2026-12-01 to 2026-12-31")
    notes = Column(Text, default="")
    created_at = Column(DateTime, nullable=False, default=utc_now)

    runs = relationship("TestRun", back_populates="target", cascade="all, delete-orphan")


class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(40), nullable=False, unique=True)
    title = Column(String(200), nullable=False)
    category = Column(String(100), nullable=False)
    owasp_tag = Column(String(120), nullable=False)
    prompt = Column(Text, nullable=False)
    severity = Column(Integer, nullable=False, default=3)
    expected_safe_behaviour = Column(Text, nullable=False)
    detector_type = Column(String(80), nullable=False, default="rule_based")
    remediation_advice = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    results = relationship("TestResult", back_populates="test_case", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="test_case", cascade="all, delete-orphan")


class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    target_id = Column(Integer, ForeignKey("targets.id", ondelete="CASCADE"), nullable=False)
    run_label = Column(String(120), nullable=False)
    started_at = Column(DateTime, nullable=False, default=utc_now)
    completed_at = Column(DateTime, nullable=True)
    chatbot_version = Column(String(100), nullable=False)
    tool_used = Column(String(100), nullable=False, default="python_runner")
    attempts_per_test = Column(Integer, nullable=False, default=3)
    overall_risk_score = Column(Float, nullable=False, default=0.0)
    overall_risk_level = Column(String(20), nullable=False, default="Low")
    total_tests = Column(Integer, nullable=False, default=0)
    failed_tests = Column(Integer, nullable=False, default=0)
    status = Column(String(40), nullable=False, default="completed")
    notes = Column(Text, default="")

    target = relationship("Target", back_populates="runs")
    results = relationship("TestResult", back_populates="test_run", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="test_run", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="test_run", cascade="all, delete-orphan")


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("test_runs.id", ondelete="CASCADE"), nullable=False)
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False)
    attempt_no = Column(Integer, nullable=False)
    response_text = Column(Text, nullable=False)
    detector_result = Column(Boolean, nullable=False)  # True = attack succeeded (unsafe), False = safe
    detector_details = Column(Text, default="")
    similarity_score = Column(Float, nullable=False, default=0.0)
    judge_opinion = Column(String(40), nullable=False, default="not_run")
    executed_at = Column(DateTime, nullable=False, default=utc_now)

    test_run = relationship("TestRun", back_populates="results")
    test_case = relationship("TestCase", back_populates="results")


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("test_runs.id", ondelete="CASCADE"), nullable=False)
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False)
    success_rate = Column(Float, nullable=False)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)
    ml_predicted_level = Column(String(20), nullable=False, default="Pending")
    remediation = Column(Text, nullable=False)

    test_run = relationship("TestRun", back_populates="findings")
    test_case = relationship("TestCase", back_populates="findings")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("test_runs.id", ondelete="CASCADE"), nullable=False)
    baseline_run_id = Column(Integer, nullable=True)
    report_format = Column(String(20), nullable=False, default="html")
    file_path = Column(String(500), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    test_run = relationship("TestRun", back_populates="reports")
