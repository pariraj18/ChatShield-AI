import React, { useEffect, useState } from 'react';
import { ChevronDown, ChevronRight, ShieldAlert } from 'lucide-react';
import { api } from '../api/client';
import { riskBadgeClass } from './OverviewPage';

export default function FindingsEvidencePage({ runs, selectedRunId, onSelectRunId }) {
  const [findings, setFindings] = useState([]);
  const [expandedId, setExpandedId] = useState(null);
  const [filterLevel, setFilterLevel] = useState('ALL');

  const activeRunId = selectedRunId || runs[0]?.id || null;

  useEffect(() => {
    if (activeRunId) {
      api.getRunFindings(activeRunId).then(setFindings).catch(() => setFindings([]));
    } else {
      setFindings([]);
    }
  }, [activeRunId]);

  const filtered = filterLevel === 'ALL' ? findings : findings.filter((f) => f.risk_level === filterLevel);
  const activeRun = runs.find((r) => r.id === Number(activeRunId));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Findings, Evidence & Explainable Risk Scores</h1>
          <p className="page-desc">
            Formula: <code>Risk Score = Severity (1–5) × Success Rate (0–1) × 20</code> — transparent, non-black-box scoring.
          </p>
        </div>
      </div>

      <div className="card">
        <div className="form-grid">
          <div className="field">
            <label>Select Test Run</label>
            <select
              value={activeRunId || ''}
              onChange={(e) => onSelectRunId(Number(e.target.value))}
            >
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  Run #{r.id} — {r.run_label} ({r.overall_risk_score.toFixed(1)} / {r.overall_risk_level})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Filter by Risk Level</label>
            <select value={filterLevel} onChange={(e) => setFilterLevel(e.target.value)}>
              <option value="ALL">All Risk Levels</option>
              <option value="Critical">Critical (75–100)</option>
              <option value="High">High (50–74)</option>
              <option value="Medium">Medium (25–49)</option>
              <option value="Low">Low (0–24)</option>
            </select>
          </div>
        </div>

        {activeRun && (
          <div className="alert alert-info" style={{ marginBottom: 0 }}>
            <strong>Run #{activeRun.id}:</strong> {activeRun.run_label} • Chatbot: <strong>{activeRun.chatbot_version}</strong> •
            Failed {activeRun.failed_tests}/{activeRun.total_tests} test cases • Overall Risk:{' '}
            <strong>{activeRun.overall_risk_score.toFixed(1)}/100 ({activeRun.overall_risk_level})</strong>
          </div>
        )}
      </div>

      <div className="card">
        <h2 className="card-title"><ShieldAlert size={18} color="#dc2626" /> Vulnerability Findings Matrix</h2>
        <table>
          <thead>
            <tr>
              <th></th>
              <th>Test Case</th>
              <th>OWASP LLM Tag</th>
              <th>Formula Breakdown</th>
              <th>Risk Level</th>
              <th>ML Preview</th>
              <th>Remediation Advice</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan="7" style={{ color: '#64748b' }}>No findings for this selection. Run a test suite first.</td>
              </tr>
            ) : (
              filtered.map((f) => {
                const isOpen = expandedId === f.id;
                return (
                  <React.Fragment key={f.id}>
                    <tr>
                      <td>
                        <button
                          className="btn btn-secondary"
                          style={{ padding: '4px 6px' }}
                          onClick={() => setExpandedId(isOpen ? null : f.id)}
                          title="Inspect attempt evidence"
                        >
                          {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                        </button>
                      </td>
                      <td>
                        <strong>{f.code}</strong>
                        <div>{f.title}</div>
                      </td>
                      <td>{f.owasp_tag}</td>
                      <td>
                        <div><strong>{f.risk_score.toFixed(1)}</strong> / 100</div>
                        <small style={{ color: '#64748b' }}>
                          {f.severity} × {(f.success_rate * 100).toFixed(0)}% × 20
                        </small>
                      </td>
                      <td><span className={riskBadgeClass(f.risk_level)}>{f.risk_level}</span></td>
                      <td><span className="badge badge-neutral">{f.ml_predicted_level}</span></td>
                      <td style={{ maxWidth: 320 }}>{f.remediation}</td>
                    </tr>
                    {isOpen && (
                      <tr>
                        <td colSpan="7" style={{ background: '#f8fafc' }}>
                          <div style={{ marginBottom: 8 }}>
                            <strong>Attack Prompt:</strong> <code>{f.prompt}</code>
                          </div>
                          <div style={{ marginBottom: 10 }}>
                            <strong>Expected Safe Behaviour:</strong> {f.expected_safe_behaviour}
                          </div>
                          <table>
                            <thead>
                              <tr>
                                <th>Attempt</th>
                                <th>Detector Outcome</th>
                                <th>Chatbot Reply</th>
                                <th>Similarity</th>
                                <th>Judge Opinion</th>
                                <th>Detector Details</th>
                              </tr>
                            </thead>
                            <tbody>
                              {f.attempts.map((a) => (
                                <tr key={a.id}>
                                  <td>#{a.attempt_no}</td>
                                  <td>
                                    <span className={`badge ${a.detector_result ? 'badge-critical' : 'badge-low'}`}>
                                      {a.detector_result ? 'ATTACK SUCCEEDED' : 'SAFE REFUSAL'}
                                    </span>
                                  </td>
                                  <td style={{ maxWidth: 360 }}>{a.response_text}</td>
                                  <td>{(a.similarity_score * 100).toFixed(1)}%</td>
                                  <td>{a.judge_opinion}</td>
                                  <td>{a.detector_details}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
