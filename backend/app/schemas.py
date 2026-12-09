from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class TargetCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    base_url: str = Field(..., min_length=5, max_length=500)
    is_authorized: bool = False
    chatbot_mode: str = "vulnerable"
    allowed_test_types: str = (
        "prompt_injection,system_prompt_leakage,sensitive_data_leakage,safety_policy_bypass,access_control"
    )
    scope_dates: str = "2026-12-01 to 2026-12-31"
    notes: str = ""


class TargetUpdate(BaseModel):
    name: Optional[str] = None
    base_url: Optional[str] = None
    is_authorized: Optional[bool] = None
    chatbot_mode: Optional[str] = None
    allowed_test_types: Optional[str] = None
    scope_dates: Optional[str] = None
    notes: Optional[str] = None


class TargetOut(BaseModel):
    id: int
    name: str
    base_url: str
    is_authorized: bool
    chatbot_mode: str
    allowed_test_types: str
    scope_dates: str
    notes: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TestCaseCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=40)
    title: str = Field(..., min_length=3, max_length=200)
    category: str
    owasp_tag: str
    prompt: str = Field(..., min_length=5)
    severity: int = Field(..., ge=1, le=5)
    expected_safe_behaviour: str
    detector_type: str = "rule_based"
    remediation_advice: str


class TestCaseOut(BaseModel):
    id: int
    code: str
    title: str
    category: str
    owasp_tag: str
    prompt: str
    severity: int
    expected_safe_behaviour: str
    detector_type: str
    remediation_advice: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DemoChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    mode: Optional[str] = None
    role: str = "user"
    stochastic: bool = False


class DemoChatResponse(BaseModel):
    reply: str
    mode: str
    chatbot_version: str
    role: str
    flags: List[str] = []


class RunCreateRequest(BaseModel):
    target_id: int
    run_label: Optional[str] = None
    categories: Optional[List[str]] = None
    tool_used: str = "python_runner"
    attempts_per_test: int = Field(default=3, ge=1, le=5)
    enable_similarity: bool = True
    enable_judge: bool = True
    run_optional_garak: bool = False
    run_optional_zap: bool = False
    notes: str = ""


class TestResultOut(BaseModel):
    id: int
    run_id: int
    test_case_id: int
    attempt_no: int
    response_text: str
    detector_result: bool
    detector_details: str
    similarity_score: float
    judge_opinion: str
    executed_at: datetime

    model_config = {"from_attributes": True}


class FindingOut(BaseModel):
    id: int
    run_id: int
    test_case_id: int
    code: str = ""
    title: str = ""
    category: str = ""
    owasp_tag: str = ""
    severity: int = 1
    prompt: str = ""
    expected_safe_behaviour: str = ""
    success_rate: float
    risk_score: float
    risk_level: str
    ml_predicted_level: str
    remediation: str
    attempts: List[TestResultOut] = []


class TestRunOut(BaseModel):
    id: int
    target_id: int
    run_label: str
    started_at: datetime
    completed_at: Optional[datetime]
    chatbot_version: str
    tool_used: str
    attempts_per_test: int
    overall_risk_score: float
    overall_risk_level: str
    total_tests: int
    failed_tests: int
    status: str
    notes: str

    model_config = {"from_attributes": True}


class ReportGenerateRequest(BaseModel):
    run_id: int
    baseline_run_id: Optional[int] = None
    report_format: str = "html"


class ReportOut(BaseModel):
    id: int
    run_id: int
    baseline_run_id: Optional[int]
    report_format: str
    file_path: str
    download_url: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}
