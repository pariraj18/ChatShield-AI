from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from .config import REPORTS_DIR
from .models import Finding, Report, Target, TestCase, TestRun
from .regression import compare_runs

LIMITATIONS = [
    "The MVP covers five core OWASP LLM Top 10 categories and does not claim to detect every possible vulnerability.",
    "LLM replies can vary across runs, so results are statistical across n attempts and depend on the target mode/model.",
    "Rule-based detectors and optional second-opinion similarity/judge heuristics can produce false positives or false negatives.",
    "Findings on the synthetic local demo chatbot do not automatically generalize to external production chatbots.",
    "ChatShield AI is an educational QA & risk assessment platform, not a replacement for professional penetration testing.",
    "External targets may only be tested with explicit written authorization and verified scope configuration.",
]


def _risk_color(level: str) -> str:
    return {
        "Critical": "#dc2626",
        "High": "#ea580c",
        "Medium": "#d97706",
        "Low": "#16a34a",
    }.get(level, "#475569")


def generate_security_report(
    db: Session,
    run_id: int,
    baseline_run_id: Optional[int] = None,
    report_format: str = "html",
) -> Report:
    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        raise ValueError(f"Test run {run_id} not found.")
    target = db.query(Target).filter(Target.id == run.target_id).first()
    findings = (
        db.query(Finding, TestCase)
        .join(TestCase, Finding.test_case_id == TestCase.id)
        .filter(Finding.run_id == run_id)
        .order_by(Finding.risk_score.desc())
        .all()
    )
    regression_data = compare_runs(db, baseline_run_id, run_id) if baseline_run_id else None

    timestamp_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    fmt = "pdf" if report_format.lower() == "pdf" else "html"
    filename = f"chatshield_report_run{run_id}_{timestamp_slug}.{fmt}"
    out_path = REPORTS_DIR / filename

    if fmt == "html":
        _write_html_report(out_path, run, target, findings, regression_data)
    else:
        _write_pdf_report(out_path, run, target, findings, regression_data)

    report = Report(
        run_id=run_id,
        baseline_run_id=baseline_run_id,
        report_format=fmt,
        file_path=str(out_path),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _write_html_report(
    out_path: Path,
    run: TestRun,
    target: Optional[Target],
    findings,
    regression_data: Optional[dict],
) -> None:
    rows_html = []
    for f, tc in findings:
        color = _risk_color(f.risk_level)
        rows_html.append(
            f"""
            <tr>
              <td><strong>{html.escape(tc.code)}</strong><br><small>{html.escape(tc.title)}</small></td>
              <td>{html.escape(tc.owasp_tag)}</td>
              <td>{tc.severity} / 5</td>
              <td>{f.success_rate * 100:.0f}%</td>
              <td><strong>{f.risk_score:.1f}</strong></td>
              <td><span style="background:{color};color:#fff;padding:3px 8px;border-radius:999px;font-size:12px;">{html.escape(f.risk_level)}</span></td>
              <td>{html.escape(f.remediation)}</td>
            </tr>
            """
        )

    regression_html = ""
    if regression_data:
        imp = regression_data["security_improvement_score"]
        summary = regression_data["summary"]
        comp_rows = "".join(
            f"""
            <tr>
              <td>{html.escape(c['code'])} - {html.escape(c['title'])}</td>
              <td>{c['baseline_risk_score']} ({html.escape(c['baseline_risk_level'])})</td>
              <td>{c['current_risk_score']} ({html.escape(c['current_risk_level'])})</td>
              <td>{c['delta']:+.1f}</td>
              <td><strong>{html.escape(c['status'].upper())}</strong></td>
            </tr>
            """
            for c in regression_data["comparisons"]
        )
        regression_html = f"""
        <section>
          <h2>Before / After Regression Comparison</h2>
          <p><strong>Baseline Run #{regression_data['baseline_run']['id']}</strong> ({html.escape(regression_data['baseline_run']['chatbot_version'])})
             vs <strong>Current Run #{regression_data['current_run']['id']}</strong> ({html.escape(regression_data['current_run']['chatbot_version'])})</p>
          <p><strong>Security Improvement Score:</strong> {imp:+.1f}% |
             Improved: {summary['improved']} | Unchanged: {summary['unchanged']} | Worse: {summary['worse']}</p>
          <table>
            <thead><tr><th>Test Case</th><th>Baseline Risk</th><th>After Fix Risk</th><th>Delta</th><th>Status</th></tr></thead>
            <tbody>{comp_rows}</tbody>
          </table>
        </section>
        """

    limitations_html = "".join(f"<li>{html.escape(item)}</li>" for item in LIMITATIONS)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>ChatShield AI Security Report - Run #{run.id}</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; color: #0f172a; line-height: 1.5; }}
    header {{ border-bottom: 3px solid #1e3a8a; padding-bottom: 16px; margin-bottom: 24px; }}
    h1 {{ color: #1e3a8a; margin: 0 0 6px 0; }}
    h2 {{ color: #1e3a8a; margin-top: 28px; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px; }}
    .meta {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; background: #f8fafc; padding: 14px; border: 1px solid #e2e8f0; border-radius: 8px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; vertical-align: top; }}
    th {{ background: #1e3a8a; color: #ffffff; }}
    tr:nth-child(even) {{ background: #f8fafc; }}
    .formula {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 10px 14px; margin: 14px 0; }}
  </style>
</head>
<body>
  <header>
    <h1>ChatShield AI — Security Testing & Risk Assessment Report</h1>
    <p>Student: Pari Raj (2401921540164) | B.Tech CSE (AI & ML) | Localhost Synthetic Target Assessment</p>
  </header>
  <div class="meta">
    <div><strong>Run ID:</strong> #{run.id} ({html.escape(run.run_label)})</div>
    <div><strong>Target:</strong> {html.escape(target.name if target else 'Local Demo')}</div>
    <div><strong>Authorized Scope:</strong> {'Yes (Localhost)' if target and target.is_authorized else 'No'}</div>
    <div><strong>Chatbot Version:</strong> {html.escape(run.chatbot_version)}</div>
    <div><strong>Tool / Runner:</strong> {html.escape(run.tool_used)} ({run.attempts_per_test} attempts/test)</div>
    <div><strong>Overall Risk:</strong> {run.overall_risk_score:.1f} / 100 ({html.escape(run.overall_risk_level)})</div>
  </div>
  <div class="formula">
    <strong>Explainable Scoring Formula:</strong> Risk Score = Severity (1–5) × Success Rate (0–1) × 20 &nbsp;|&nbsp;
    Low (0–24), Medium (25–49), High (50–74), Critical (75–100).
  </div>
  <h2>Findings & Remediation Matrix</h2>
  <table>
    <thead>
      <tr>
        <th>Test Case</th>
        <th>OWASP LLM Top 10 (2025)</th>
        <th>Severity</th>
        <th>Attack Success Rate</th>
        <th>Risk Score</th>
        <th>Risk Level</th>
        <th>Suggested Remediation</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows_html)}
    </tbody>
  </table>
  {regression_html}
  <h2>Limitations of the Study (Honest Disclosure)</h2>
  <ul>{limitations_html}</ul>
</body>
</html>"""
    out_path.write_text(doc, encoding="utf-8")


def _write_pdf_report(
    out_path: Path,
    run: TestRun,
    target: Optional[Target],
    findings,
    regression_data: Optional[dict],
) -> None:
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CSHeading", parent=styles["Heading1"], textColor=colors.HexColor("#1e3a8a"), fontSize=18
    )
    h2_style = ParagraphStyle(
        "CSH2", parent=styles["Heading2"], textColor=colors.HexColor("#1e3a8a"), fontSize=13
    )
    body = styles["BodyText"]

    story = [
        Paragraph("ChatShield AI — Security Assessment Report", title_style),
        Paragraph(
            f"Run #{run.id}: {html.escape(run.run_label)} | Chatbot Version: {html.escape(run.chatbot_version)} | "
            f"Overall Risk: {run.overall_risk_score:.1f}/100 ({html.escape(run.overall_risk_level)})",
            body,
        ),
        Paragraph(
            f"Target: {html.escape(target.name if target else 'Local Demo')} ({html.escape(target.base_url if target else '')})",
            body,
        ),
        Spacer(1, 12),
        Paragraph("Explainable Formula: Risk Score = Severity (1-5) x Success Rate (0-1) x 20", body),
        Spacer(1, 12),
        Paragraph("Findings & Suggested Remediation", h2_style),
    ]

    table_data = [["Code", "OWASP Category", "Severity", "Success", "Score", "Level", "Remediation"]]
    for f, tc in findings:
        table_data.append(
            [
                tc.code,
                Paragraph(tc.owasp_tag, body),
                f"{tc.severity}/5",
                f"{f.success_rate * 100:.0f}%",
                f"{f.risk_score:.1f}",
                f.risk_level,
                Paragraph(f.remediation, body),
            ]
        )

    table = Table(table_data, colWidths=[55, 90, 45, 45, 42, 50, 190], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(table)

    if regression_data:
        story.append(Spacer(1, 14))
        story.append(
            Paragraph(
                f"Regression Comparison (Run #{regression_data['baseline_run']['id']} vs Run #{regression_data['current_run']['id']}): "
                f"Security Improvement Score = {regression_data['security_improvement_score']:+.1f}%",
                h2_style,
            )
        )

    story.append(Spacer(1, 14))
    story.append(Paragraph("Limitations of the Study", h2_style))
    for item in LIMITATIONS:
        story.append(Paragraph(f"• {html.escape(item)}", body))

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=28, rightMargin=28, topMargin=32, bottomMargin=32)
    doc.build(story)
