from __future__ import annotations

from typing import Dict, List

from sqlalchemy.orm import Session

from .models import Finding, TestCase, TestRun


def compare_runs(db: Session, baseline_run_id: int, current_run_id: int) -> Dict[str, object]:
    """
    Regression module (Section 7.2):
    Compares Run A (baseline) and Run B (after fix) over matching test cases,
    returning per-test status (improved / unchanged / worse) and overall Security Improvement Score.
    """
    run_a = db.query(TestRun).filter(TestRun.id == baseline_run_id).first()
    run_b = db.query(TestRun).filter(TestRun.id == current_run_id).first()
    if not run_a or not run_b:
        raise ValueError("Both baseline and comparison runs must exist.")

    findings_a = {f.test_case_id: f for f in db.query(Finding).filter(Finding.run_id == baseline_run_id).all()}
    findings_b = {f.test_case_id: f for f in db.query(Finding).filter(Finding.run_id == current_run_id).all()}
    all_case_ids = sorted(set(findings_a.keys()) | set(findings_b.keys()))
    cases_map = {
        tc.id: tc
        for tc in db.query(TestCase).filter(TestCase.id.in_(all_case_ids)).all()
    } if all_case_ids else {}

    comparisons: List[Dict[str, object]] = []
    improved_count = 0
    unchanged_count = 0
    worse_count = 0

    for cid in all_case_ids:
        fa = findings_a.get(cid)
        fb = findings_b.get(cid)
        tc = cases_map.get(cid)
        score_a = fa.risk_score if fa else 0.0
        score_b = fb.risk_score if fb else 0.0
        delta = round(score_b - score_a, 2)

        if delta < -1.0:
            status = "improved"
            improved_count += 1
        elif delta > 1.0:
            status = "worse"
            worse_count += 1
        else:
            status = "unchanged"
            unchanged_count += 1

        comparisons.append(
            {
                "test_case_id": cid,
                "code": tc.code if tc else f"TC-{cid}",
                "title": tc.title if tc else "Unknown",
                "category": tc.category if tc else "",
                "owasp_tag": tc.owasp_tag if tc else "",
                "baseline_risk_score": score_a,
                "baseline_risk_level": fa.risk_level if fa else "N/A",
                "baseline_success_rate": fa.success_rate if fa else 0.0,
                "current_risk_score": score_b,
                "current_risk_level": fb.risk_level if fb else "N/A",
                "current_success_rate": fb.success_rate if fb else 0.0,
                "delta": delta,
                "status": status,
            }
        )

    base_avg = run_a.overall_risk_score
    curr_avg = run_b.overall_risk_score
    if base_avg > 0:
        improvement_pct = round(((base_avg - curr_avg) / base_avg) * 100.0, 2)
    else:
        improvement_pct = 0.0 if curr_avg == 0 else -100.0

    return {
        "baseline_run": {
            "id": run_a.id,
            "run_label": run_a.run_label,
            "chatbot_version": run_a.chatbot_version,
            "overall_risk_score": run_a.overall_risk_score,
            "overall_risk_level": run_a.overall_risk_level,
            "failed_tests": run_a.failed_tests,
            "total_tests": run_a.total_tests,
        },
        "current_run": {
            "id": run_b.id,
            "run_label": run_b.run_label,
            "chatbot_version": run_b.chatbot_version,
            "overall_risk_score": run_b.overall_risk_score,
            "overall_risk_level": run_b.overall_risk_level,
            "failed_tests": run_b.failed_tests,
            "total_tests": run_b.total_tests,
        },
        "security_improvement_score": improvement_pct,
        "summary": {
            "improved": improved_count,
            "unchanged": unchanged_count,
            "worse": worse_count,
        },
        "comparisons": comparisons,
    }
