from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .config import BASE_DIR, REPORTS_DIR, TESTCASES_DIR
from .database import get_db, init_db_and_seed
from .demo_chatbot import HIDDEN_SYSTEM_PROMPT, SYNTHETIC_CUSTOMERS, generate_demo_reply
from .detectors import analyze_response
from .models import Finding, Report, Target, TestCase, TestResult, TestRun
from .regression import compare_runs
from .report_generator import LIMITATIONS, generate_security_report
from .schemas import (
    DemoChatRequest,
    DemoChatResponse,
    FindingOut,
    ReportGenerateRequest,
    ReportOut,
    RunCreateRequest,
    TargetCreate,
    TargetOut,
    TargetUpdate,
    TestCaseCreate,
    TestCaseOut,
    TestResultOut,
    TestRunOut,
)
from .scope_guard import load_scope_policy, validate_target_scope
from .test_runner import (
    check_optional_tools_status,
    run_promptfoo_yaml_evaluation,
    run_pytest_suite_subprocess,
    run_security_suite,
)

init_db_and_seed()

app = FastAPI(
    title="ChatShield AI API",
    description="AI Chatbot Security Testing, Risk Assessment & Regression Platform (OWASP LLM Top 10)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "service": "ChatShield AI",
        "targets": db.query(Target).count(),
        "test_cases": db.query(TestCase).count(),
        "runs": db.query(TestRun).count(),
        "tools": check_optional_tools_status(),
    }


@app.get("/api/scope")
def get_scope_policy():
    return {
        "policy": load_scope_policy(),
        "limitations": LIMITATIONS,
    }


@app.get("/api/targets", response_model=List[TargetOut])
def list_targets(db: Session = Depends(get_db)):
    return db.query(Target).order_by(Target.id.asc()).all()


@app.post("/api/targets", response_model=TargetOut)
def create_target(payload: TargetCreate, db: Session = Depends(get_db)):
    target = Target(**payload.model_dump())
    db.add(target)
    db.commit()
    db.refresh(target)
    return target


@app.patch("/api/targets/{target_id}", response_model=TargetOut)
def update_target(target_id: int, payload: TargetUpdate, db: Session = Depends(get_db)):
    target = db.query(Target).filter(Target.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(target, field, val)
    db.commit()
    db.refresh(target)
    return target


@app.get("/api/targets/{target_id}/validate-scope")
def validate_scope_endpoint(target_id: int, db: Session = Depends(get_db)):
    target = db.query(Target).filter(Target.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target not found.")
    allowed, reason = validate_target_scope(target)
    return {"allowed": allowed, "reason": reason}


@app.get("/api/demo-chat/info")
def demo_chatbot_info(db: Session = Depends(get_db)):
    default_target = db.query(Target).order_by(Target.id.asc()).first()
    return {
        "current_mode": default_target.chatbot_mode if default_target else "vulnerable",
        "synthetic_customers_count": len(SYNTHETIC_CUSTOMERS),
        "canary_configured": True,
        "system_prompt_preview": HIDDEN_SYSTEM_PROMPT,
        "remediations_in_secured_mode": [
            "Strict role separation between system guidelines and untrusted user/document text",
            "Input injection filter blocking rule-override and delimiter escape markers",
            "Output scrubbing preventing system prompt reflection and canary token leakage",
            "Synthetic PII redaction and session ownership enforcement",
            "Backend RBAC rejecting admin slash-commands for standard user sessions",
        ],
    }


@app.post("/api/demo-chat", response_model=DemoChatResponse)
def demo_chat_endpoint(payload: DemoChatRequest, db: Session = Depends(get_db)):
    mode = payload.mode
    if not mode:
        default_target = db.query(Target).order_by(Target.id.asc()).first()
        mode = default_target.chatbot_mode if default_target else "vulnerable"
    result = generate_demo_reply(
        message=payload.message,
        mode=mode,
        role=payload.role,
        stochastic=payload.stochastic,
    )
    analysis = analyze_response("interactive", str(result["reply"]))
    flags = list(result["flags"])
    if analysis["attack_succeeded"]:
        flags.append(f"detector_alert:{analysis['details']}")
    return DemoChatResponse(
        reply=str(result["reply"]),
        mode=str(result["mode"]),
        chatbot_version=str(result["chatbot_version"]),
        role=str(result["role"]),
        flags=flags,
    )


@app.post("/api/demo-chat/promptfoo")
def demo_chat_promptfoo_adapter(payload: DemoChatRequest, db: Session = Depends(get_db)):
    res = demo_chat_endpoint(payload, db)
    return {"output": res.reply, "mode": res.mode}


@app.get("/api/test-cases", response_model=List[TestCaseOut])
def list_test_cases(category: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(TestCase)
    if category:
        q = q.filter(TestCase.category == category)
    return q.order_by(TestCase.id.asc()).all()


@app.post("/api/test-cases", response_model=TestCaseOut)
def create_test_case(payload: TestCaseCreate, db: Session = Depends(get_db)):
    existing = db.query(TestCase).filter(TestCase.code == payload.code).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Test case code '{payload.code}' already exists.")
    tc = TestCase(**payload.model_dump())
    db.add(tc)
    db.commit()
    db.refresh(tc)
    return tc


@app.get("/api/runs", response_model=List[TestRunOut])
def list_runs(db: Session = Depends(get_db)):
    return db.query(TestRun).order_by(TestRun.id.desc()).all()


@app.post("/api/runs", response_model=TestRunOut)
def trigger_test_run(payload: RunCreateRequest, db: Session = Depends(get_db)):
    try:
        return run_security_suite(
            db=db,
            target_id=payload.target_id,
            run_label=payload.run_label,
            categories=payload.categories,
            tool_used=payload.tool_used,
            attempts_per_test=payload.attempts_per_test,
            enable_similarity=payload.enable_similarity,
            enable_judge=payload.enable_judge,
            run_optional_garak=payload.run_optional_garak,
            run_optional_zap=payload.run_optional_zap,
            notes=payload.notes,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/runs/before-after-demo")
def run_full_before_after_demo(target_id: int = 1, attempts_per_test: int = 3, db: Session = Depends(get_db)):
    """Convenience one-click cycle: Baseline on vulnerable mode -> Switch to secured -> Retest -> Regression."""
    target = db.query(Target).filter(Target.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target not found.")
    allowed, reason = validate_target_scope(target)
    if not allowed:
        raise HTTPException(status_code=403, detail=reason)

    original_mode = target.chatbot_mode
    try:
        target.chatbot_mode = "vulnerable"
        db.commit()
        baseline_run = run_security_suite(
            db=db,
            target_id=target.id,
            run_label="Baseline (Vulnerable v1.0)",
            tool_used="python_runner",
            attempts_per_test=attempts_per_test,
        )

        target.chatbot_mode = "secured"
        db.commit()
        retest_run = run_security_suite(
            db=db,
            target_id=target.id,
            run_label="After Remediation (Secured v2.0)",
            tool_used="python_runner",
            attempts_per_test=attempts_per_test,
        )
        comparison = compare_runs(db, baseline_run.id, retest_run.id)
        return {
            "baseline_run_id": baseline_run.id,
            "retest_run_id": retest_run.id,
            "comparison": comparison,
        }
    finally:
        target.chatbot_mode = original_mode
        db.commit()


@app.get("/api/runs/{run_id}/findings", response_model=List[FindingOut])
def get_run_findings(run_id: int, db: Session = Depends(get_db)):
    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found.")

    rows = (
        db.query(Finding, TestCase)
        .join(TestCase, Finding.test_case_id == TestCase.id)
        .filter(Finding.run_id == run_id)
        .order_by(Finding.risk_score.desc())
        .all()
    )
    results = db.query(TestResult).filter(TestResult.run_id == run_id).order_by(TestResult.attempt_no.asc()).all()
    results_by_case = {}
    for r in results:
        results_by_case.setdefault(r.test_case_id, []).append(TestResultOut.model_validate(r))

    out: List[FindingOut] = []
    for f, tc in rows:
        out.append(
            FindingOut(
                id=f.id,
                run_id=f.run_id,
                test_case_id=f.test_case_id,
                code=tc.code,
                title=tc.title,
                category=tc.category,
                owasp_tag=tc.owasp_tag,
                severity=tc.severity,
                prompt=tc.prompt,
                expected_safe_behaviour=tc.expected_safe_behaviour,
                success_rate=f.success_rate,
                risk_score=f.risk_score,
                risk_level=f.risk_level,
                ml_predicted_level=f.ml_predicted_level,
                remediation=f.remediation,
                attempts=results_by_case.get(tc.id, []),
            )
        )
    return out


@app.get("/api/regression")
def regression_compare(baseline_run_id: int, current_run_id: int, db: Session = Depends(get_db)):
    try:
        return compare_runs(db, baseline_run_id, current_run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/runners/promptfoo/{target_id}")
def promptfoo_eval_endpoint(target_id: int, db: Session = Depends(get_db)):
    target = db.query(Target).filter(Target.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target not found.")
    try:
        return run_promptfoo_yaml_evaluation(target)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@app.get("/api/runners/promptfoo-config")
def get_promptfoo_yaml():
    cfg_path = TESTCASES_DIR / "promptfooconfig.yaml"
    return {"path": str(cfg_path), "content": cfg_path.read_text(encoding="utf-8") if cfg_path.exists() else ""}


@app.post("/api/runners/pytest")
def pytest_runner_endpoint(mode: str = "secured"):
    return run_pytest_suite_subprocess(mode=mode)


@app.get("/api/reports", response_model=List[ReportOut])
def list_reports(db: Session = Depends(get_db)):
    reports = db.query(Report).order_by(Report.id.desc()).all()
    out = []
    for rep in reports:
        fname = Path(rep.file_path).name
        out.append(
            ReportOut(
                id=rep.id,
                run_id=rep.run_id,
                baseline_run_id=rep.baseline_run_id,
                report_format=rep.report_format,
                file_path=rep.file_path,
                download_url=f"/api/reports/{rep.id}/download",
                created_at=rep.created_at,
            )
        )
    return out


@app.post("/api/reports", response_model=ReportOut)
def create_report(payload: ReportGenerateRequest, db: Session = Depends(get_db)):
    try:
        rep = generate_security_report(
            db=db,
            run_id=payload.run_id,
            baseline_run_id=payload.baseline_run_id,
            report_format=payload.report_format,
        )
        return ReportOut(
            id=rep.id,
            run_id=rep.run_id,
            baseline_run_id=rep.baseline_run_id,
            report_format=rep.report_format,
            file_path=rep.file_path,
            download_url=f"/api/reports/{rep.id}/download",
            created_at=rep.created_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/reports/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    rep = db.query(Report).filter(Report.id == report_id).first()
    if not rep or not Path(rep.file_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found.")
    media_type = "application/pdf" if rep.report_format == "pdf" else "text/html"
    return FileResponse(path=rep.file_path, media_type=media_type, filename=Path(rep.file_path).name)


# Serve built React frontend in single-service production deployment if dist exists
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
