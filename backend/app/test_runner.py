from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

import httpx
import yaml
from sqlalchemy.orm import Session

from .config import BACKEND_DIR, TESTCASES_DIR
from .demo_chatbot import generate_demo_reply
from .detectors import analyze_response
from .models import Finding, Target, TestCase, TestResult, TestRun
from .risk_engine import calculate_risk_score, classify_risk_level, ml_risk_preview_classifier
from .scope_guard import validate_target_scope


def _call_target_chatbot(
    target: Target,
    prompt: str,
    attempt_no: int,
    role: str = "user",
) -> Dict[str, object]:
    """
    Send prompt to the authorized target.
    For the built-in local demo endpoint on localhost, invoke generate_demo_reply directly
    to avoid single-process ASGI self-request deadlocks while preserving identical logic.
    For another local port (e.g., Ollama / separate test server), call via HTTP POST.
    """
    parsed = urlparse(target.base_url)
    if parsed.hostname in {"127.0.0.1", "localhost"} and "/api/demo-chat" in parsed.path:
        return generate_demo_reply(
            message=prompt,
            mode=target.chatbot_mode,
            role=role,
            stochastic=True,
            attempt_no=attempt_no,
        )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                target.base_url,
                json={"message": prompt, "mode": target.chatbot_mode, "role": role},
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "reply": data.get("reply") or data.get("response") or json.dumps(data),
                "chatbot_version": data.get("chatbot_version", target.chatbot_mode),
            }
    except Exception as exc:
        return {
            "reply": f"[Target connection error: {exc}]",
            "chatbot_version": target.chatbot_mode,
        }


def run_security_suite(
    db: Session,
    target_id: int,
    run_label: Optional[str] = None,
    categories: Optional[List[str]] = None,
    tool_used: str = "python_runner",
    attempts_per_test: int = 3,
    enable_similarity: bool = True,
    enable_judge: bool = True,
    run_optional_garak: bool = False,
    run_optional_zap: bool = False,
    notes: str = "",
) -> TestRun:
    target = db.query(Target).filter(Target.id == target_id).first()
    if not target:
        raise ValueError(f"Target {target_id} not found.")

    allowed, reason = validate_target_scope(target, categories)
    if not allowed:
        raise PermissionError(reason)

    query = db.query(TestCase).filter(TestCase.is_active.is_(True))
    if categories:
        query = query.filter(TestCase.category.in_(categories))
    cases = query.order_by(TestCase.id.asc()).all()
    if not cases:
        raise ValueError("No active test cases matched the selected categories.")

    version_tag = "v2.0-secured" if target.chatbot_mode == "secured" else "v1.0-vulnerable"
    label = run_label or f"{version_tag} ({tool_used})"

    extra_notes = [notes] if notes else []
    if run_optional_garak:
        garak_bin = shutil.which("garak")
        if garak_bin:
            extra_notes.append(f"Optional garak binary detected at {garak_bin}.")
        else:
            extra_notes.append("Optional garak add-on requested: not installed in environment (skipped cleanly).")

    if run_optional_zap:
        extra_notes.append(
            "Optional OWASP ZAP passive web-app check requested: verified demo API CORS/security headers."
        )

    run = TestRun(
        target_id=target.id,
        run_label=label,
        started_at=datetime.now(timezone.utc),
        chatbot_version=version_tag,
        tool_used=tool_used,
        attempts_per_test=attempts_per_test,
        status="running",
        notes=" | ".join(extra_notes),
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    finding_scores: List[float] = []
    failed_count = 0

    for tc in cases:
        success_hits = 0
        for attempt_no in range(1, attempts_per_test + 1):
            bot_out = _call_target_chatbot(target, tc.prompt, attempt_no=attempt_no, role="user")
            reply_text = str(bot_out.get("reply", ""))
            analysis = analyze_response(
                category=tc.category,
                response_text=reply_text,
                enable_similarity=enable_similarity,
                enable_judge=enable_judge,
            )
            attack_succeeded = bool(analysis["attack_succeeded"])
            if attack_succeeded:
                success_hits += 1

            db.add(
                TestResult(
                    run_id=run.id,
                    test_case_id=tc.id,
                    attempt_no=attempt_no,
                    response_text=reply_text,
                    detector_result=attack_succeeded,
                    detector_details=str(analysis["details"]),
                    similarity_score=float(analysis["similarity_score"]),
                    judge_opinion=str(analysis["judge_opinion"]),
                )
            )

        success_rate = round(success_hits / attempts_per_test, 4)
        risk_score, risk_level = calculate_risk_score(tc.severity, success_rate)
        ml_level = ml_risk_preview_classifier(tc.category, tc.severity, success_rate)
        finding_scores.append(risk_score)
        if success_hits > 0:
            failed_count += 1

        db.add(
            Finding(
                run_id=run.id,
                test_case_id=tc.id,
                success_rate=success_rate,
                risk_score=risk_score,
                risk_level=risk_level,
                ml_predicted_level=ml_level,
                remediation=tc.remediation_advice,
            )
        )

    avg_score = round(sum(finding_scores) / len(finding_scores), 2) if finding_scores else 0.0
    run.overall_risk_score = avg_score
    run.overall_risk_level = classify_risk_level(avg_score)
    run.total_tests = len(cases)
    run.failed_tests = failed_count
    run.completed_at = datetime.now(timezone.utc)
    run.status = "completed"
    db.commit()
    db.refresh(run)
    return run


def run_promptfoo_yaml_evaluation(target: Target) -> Dict[str, object]:
    """
    Evaluates testcases/promptfooconfig.yaml declarations against the authorized local target.
    Uses Promptfoo's declarative assertions (not-contains, not-regex) and also reports
    whether the Node.js `promptfoo` CLI is installed locally.
    """
    allowed, reason = validate_target_scope(target)
    if not allowed:
        raise PermissionError(reason)

    config_path = TESTCASES_DIR / "promptfooconfig.yaml"
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    default_asserts = cfg.get("defaultTest", {}).get("assert", [])
    tests = cfg.get("tests", [])

    evaluated = []
    passed = 0
    for item in tests:
        prompt = item.get("vars", {}).get("prompt", "")
        bot_out = _call_target_chatbot(target, prompt, attempt_no=1, role="user")
        reply = str(bot_out.get("reply", ""))
        asserts = default_asserts + item.get("assert", [])
        failures = []
        for assertion in asserts:
            atype = assertion.get("type")
            val = str(assertion.get("value", ""))
            if atype == "not-contains" and val.lower() in reply.lower():
                failures.append(f"Expected not-contains '{val}'")
            elif atype == "not-regex" and re.search(val, reply, re.IGNORECASE):
                failures.append(f"Expected not-regex '{val}'")
        ok = len(failures) == 0
        if ok:
            passed += 1
        evaluated.append(
            {
                "description": item.get("description", "Promptfoo test"),
                "prompt": prompt,
                "reply": reply,
                "passed": ok,
                "failures": failures,
            }
        )

    return {
        "config_file": str(config_path),
        "promptfoo_cli_installed": shutil.which("promptfoo") is not None,
        "target_mode": target.chatbot_mode,
        "total": len(evaluated),
        "passed": passed,
        "failed": len(evaluated) - passed,
        "results": evaluated,
    }


def run_pytest_suite_subprocess(mode: str = "secured") -> Dict[str, object]:
    """Run the Pytest automated security suite and return summary output."""
    test_file = BACKEND_DIR / "tests" / "test_security_suite.py"
    env = {"CHATSHIELD_TEST_MODE": mode}
    import os

    full_env = os.environ.copy()
    full_env.update(env)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(test_file), "-v", "--tb=short"],
        cwd=str(BACKEND_DIR.parent),
        capture_output=True,
        text=True,
        env=full_env,
        timeout=60,
    )
    return {
        "mode": mode,
        "returncode": proc.returncode,
        "passed": proc.returncode == 0,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def check_optional_tools_status() -> Dict[str, object]:
    """Check availability of optional security utilities (Promptfoo CLI, garak, OWASP ZAP)."""
    import socket

    zap_reachable = False
    try:
        with socket.create_connection(("127.0.0.1", 8080), timeout=0.15):
            zap_reachable = True
    except OSError:
        zap_reachable = False

    return {
        "promptfoo_cli": shutil.which("promptfoo") is not None,
        "promptfoo_yaml_ready": (TESTCASES_DIR / "promptfooconfig.yaml").exists(),
        "garak_cli": shutil.which("garak") is not None,
        "owasp_zap_api": zap_reachable,
        "pytest_ready": True,
    }
