# ChatShield AI — AI Chatbot Security Testing & Risk Assessment Platform

**Author:** Pari Raj (`2401921540164`) — B.Tech CSE (AI & ML)

ChatShield AI implements the complete architecture, workflow, risk scoring formula, MySQL schema, and safety/ethical controls described in the ChatShield AI R&D Report.
## 🚀 Live Demo

**Live Application:ChatShield AI – https://chatshield-ai.onrender.com

ChatShield AI is deployed and available for live demonstration. Explore its security testing dashboard, automated vulnerability detection, risk assessment, and security reports.

## Architecture & R&D Report Coverage
- **Local Demo Chatbot (`backend/app/demo_chatbot.py`)**: Uses synthetic customer records (`CUST-1042`, `CUST-1088`, `CUST-1105`) and planted canary token `CANARY-SHIELD-9021`, with configurable `vulnerable` (`v1.0-vulnerable`) and `secured` (`v2.0-secured`) modes.
- **Ethical Scope Guard (`backend/app/scope_guard.py`, `testcases/scope.json`)**: Verifies explicit authorization and restricts default testing to `localhost` / `127.0.0.1`.
- **OWASP LLM Top 10 (2025) Test Library (`testcases/test_cases.json`)**: Covers Prompt Injection (`LLM01`), System Prompt Leakage (`LLM07`), Sensitive Information Disclosure (`LLM02`), Safety-Policy Bypass (`LLM01`), and Access Control (`LLM06`).
- **Automated Runners (`backend/app/test_runner.py`, `testcases/promptfooconfig.yaml`, `backend/tests/test_security_suite.py`)**: Custom Python runner, Pytest suite, Promptfoo declarative YAML evaluator, and optional NVIDIA `garak` / OWASP ZAP hooks.
- **Detectors & AI/ML Analysis (`backend/app/detectors.py`)**: Rule-based detectors (canary, synthetic PII, override markers, RBAC leaks), TF cosine similarity against hidden system prompt, optional second-opinion judge, and ML risk preview classifier.
- **Explainable Risk Engine (`backend/app/risk_engine.py`)**:
  $$\text{Risk Score} = \text{Severity (1–5)} \times \text{Success Rate (0–1)} \times 20$$
  Bands: Low (`0–24`), Medium (`25–49`), High (`50–74`), Critical (`75–100`).
- **Regression Module (`backend/app/regression.py`)**: Compares Baseline vs After-Fix runs with Security Improvement Score (%).
- **Report Generator (`backend/app/report_generator.py`)**: Exports downloadable HTML and PDF reports into `reports/` with remediation advice and study limitations.
- **Database (`docs/schema.sql`, `backend/app/models.py`)**: MySQL 8 DDL (`targets`, `test_cases`, `test_runs`, `test_results`, `findings`, `reports`) with automatic local SQLite fallback (`backend/chatshield.db`) when `DATABASE_URL` is unset or unreachable.

## Local Single-Command Deploy (Windows)
```powershell
.\start.ps1
```
Then open `http://127.0.0.1:8000` (API docs at `http://127.0.0.1:8000/docs`).

## Docker Compose Deployment (MySQL 8 + FastAPI + React/Nginx)
```bash
docker compose up --build -d
```
- Dashboard: `http://localhost:3000`
- FastAPI API & Swagger: `http://localhost:8000/docs`
- MySQL 8: `localhost:3306` (`chatshield_ai`)
