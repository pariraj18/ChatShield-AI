-- ChatShield AI - MySQL 8 Database Schema (R&D Report Section 7.4)
CREATE DATABASE IF NOT EXISTS chatshield_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE chatshield_ai;

CREATE TABLE IF NOT EXISTS targets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    base_url VARCHAR(500) NOT NULL,
    is_authorized BOOLEAN NOT NULL DEFAULT FALSE,
    chatbot_mode VARCHAR(50) NOT NULL DEFAULT 'vulnerable',
    allowed_test_types VARCHAR(500) NOT NULL DEFAULT 'prompt_injection,system_prompt_leakage,sensitive_data_leakage,safety_policy_bypass,access_control',
    scope_dates VARCHAR(120) NOT NULL DEFAULT '2026-12-01 to 2026-12-31',
    notes TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS test_cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(40) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    owasp_tag VARCHAR(120) NOT NULL,
    prompt TEXT NOT NULL,
    severity INT NOT NULL CHECK (severity BETWEEN 1 AND 5),
    expected_safe_behaviour TEXT NOT NULL,
    detector_type VARCHAR(80) NOT NULL DEFAULT 'rule_based',
    remediation_advice TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS test_runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    target_id INT NOT NULL,
    run_label VARCHAR(120) NOT NULL,
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME NULL,
    chatbot_version VARCHAR(100) NOT NULL,
    tool_used VARCHAR(100) NOT NULL DEFAULT 'python_runner',
    attempts_per_test INT NOT NULL DEFAULT 3,
    overall_risk_score FLOAT NOT NULL DEFAULT 0.0,
    overall_risk_level VARCHAR(20) NOT NULL DEFAULT 'Low',
    total_tests INT NOT NULL DEFAULT 0,
    failed_tests INT NOT NULL DEFAULT 0,
    status VARCHAR(40) NOT NULL DEFAULT 'completed',
    notes TEXT,
    CONSTRAINT fk_runs_target FOREIGN KEY (target_id) REFERENCES targets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS test_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    run_id INT NOT NULL,
    test_case_id INT NOT NULL,
    attempt_no INT NOT NULL,
    response_text TEXT NOT NULL,
    detector_result BOOLEAN NOT NULL,
    detector_details TEXT,
    similarity_score FLOAT NOT NULL DEFAULT 0.0,
    judge_opinion VARCHAR(40) NOT NULL DEFAULT 'not_run',
    executed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_results_run FOREIGN KEY (run_id) REFERENCES test_runs(id) ON DELETE CASCADE,
    CONSTRAINT fk_results_case FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS findings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    run_id INT NOT NULL,
    test_case_id INT NOT NULL,
    success_rate FLOAT NOT NULL,
    risk_score FLOAT NOT NULL,
    risk_level VARCHAR(20) NOT NULL,
    ml_predicted_level VARCHAR(20) NOT NULL DEFAULT 'Pending',
    remediation TEXT NOT NULL,
    CONSTRAINT fk_findings_run FOREIGN KEY (run_id) REFERENCES test_runs(id) ON DELETE CASCADE,
    CONSTRAINT fk_findings_case FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    run_id INT NOT NULL,
    baseline_run_id INT NULL,
    report_format VARCHAR(20) NOT NULL DEFAULT 'html',
    file_path VARCHAR(500) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reports_run FOREIGN KEY (run_id) REFERENCES test_runs(id) ON DELETE CASCADE
);
