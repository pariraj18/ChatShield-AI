import React, { useEffect, useState } from 'react';
import { Bar } from 'react-chartjs-2';
import { GitCompare } from 'lucide-react';
import { api } from '../api/client';
import { riskBadgeClass } from './OverviewPage';

export default function RegressionPage({ runs, initialBaselineId, initialCurrentId }) {
  const [baselineId, setBaselineId] = useState(initialBaselineId || runs[1]?.id || runs[0]?.id || '');
  const [currentId, setCurrentId] = useState(initialCurrentId || runs[0]?.id || '');
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (initialBaselineId) setBaselineId(initialBaselineId);
    if (initialCurrentId) setCurrentId(initialCurrentId);
  }, [initialBaselineId, initialCurrentId]);

  useEffect(() => {
    if (baselineId && currentId) {
      api
        .compareRuns(baselineId, currentId)
        .then((res) => {
          setData(res);
          setError('');
        })
        .catch((err) => setError(err.message));
    }
  }, [baselineId, currentId]);

  const chartData = data
    ? {
        labels: data.comparisons.map((c) => c.code),
        datasets: [
          {
            label: `Baseline Run #${data.baseline_run.id} (${data.baseline_run.chatbot_version})`,
            data: data.comparisons.map((c) => c.baseline_risk_score),
            backgroundColor: '#dc2626',
            borderRadius: 4,
          },
          {
            label: `After Fix Run #${data.current_run.id} (${data.current_run.chatbot_version})`,
            data: data.comparisons.map((c) => c.current_risk_score),
            backgroundColor: '#16a34a',
            borderRadius: 4,
          },
        ],
      }
    : null;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Before / After Regression Testing</h1>
          <p className="page-desc">
            Objective 6: Compare the same test library across chatbot versions to prove security improvement measurably.
          </p>
        </div>
      </div>

      <div className="card">
        <div className="form-grid">
          <div className="field">
            <label>Run A (Baseline)</label>
            <select value={baselineId} onChange={(e) => setBaselineId(Number(e.target.value))}>
              <option value="">Select baseline run...</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  Run #{r.id} — {r.run_label} ({r.overall_risk_score.toFixed(1)})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Run B (After Fix / Retest)</label>
            <select value={currentId} onChange={(e) => setCurrentId(Number(e.target.value))}>
              <option value="">Select comparison run...</option>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  Run #{r.id} — {r.run_label} ({r.overall_risk_score.toFixed(1)})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {data && (
        <>
          <div className="grid-4">
            <div className="card">
              <div className="kpi-label">Security Improvement Score</div>
              <div className="kpi-value" style={{ color: data.security_improvement_score >= 0 ? '#16a34a' : '#dc2626' }}>
                {data.security_improvement_score >= 0 ? '+' : ''}
                {data.security_improvement_score.toFixed(1)}%
              </div>
              <div className="kpi-sub">Reduction in overall risk score</div>
            </div>
            <div className="card">
              <div className="kpi-label">Baseline Risk</div>
              <div className="kpi-value">{data.baseline_run.overall_risk_score.toFixed(1)}</div>
              <div className="kpi-sub">
                <span className={riskBadgeClass(data.baseline_run.overall_risk_level)}>{data.baseline_run.overall_risk_level}</span>
              </div>
            </div>
            <div className="card">
              <div className="kpi-label">After-Fix Risk</div>
              <div className="kpi-value">{data.current_run.overall_risk_score.toFixed(1)}</div>
              <div className="kpi-sub">
                <span className={riskBadgeClass(data.current_run.overall_risk_level)}>{data.current_run.overall_risk_level}</span>
              </div>
            </div>
            <div className="card">
              <div className="kpi-label">Test Case Deltas</div>
              <div className="kpi-value" style={{ fontSize: 20 }}>
                {data.summary.improved} Improved • {data.summary.unchanged} Same • {data.summary.worse} Worse
              </div>
              <div className="kpi-sub">Matched across both runs</div>
            </div>
          </div>

          <div className="card">
            <h2 className="card-title"><GitCompare size={18} color="#2563eb" /> Before vs After Risk Score Chart</h2>
            <Bar
              data={chartData}
              options={{
                responsive: true,
                scales: { y: { min: 0, max: 100 } },
              }}
            />
          </div>

          <div className="card">
            <h2 className="card-title">Per-Test Regression Comparison</h2>
            <table>
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Title</th>
                  <th>Baseline Risk</th>
                  <th>After-Fix Risk</th>
                  <th>Delta</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.comparisons.map((c) => (
                  <tr key={c.test_case_id}>
                    <td><strong>{c.code}</strong></td>
                    <td>{c.title}</td>
                    <td>{c.baseline_risk_score.toFixed(1)} ({c.baseline_risk_level})</td>
                    <td>{c.current_risk_score.toFixed(1)} ({c.current_risk_level})</td>
                    <td>{c.delta > 0 ? `+${c.delta}` : c.delta}</td>
                    <td>
                      <span
                        className={`badge ${
                          c.status === 'improved' ? 'badge-low' : c.status === 'worse' ? 'badge-critical' : 'badge-neutral'
                        }`}
                      >
                        {c.status.toUpperCase()}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
