import React, { useEffect, useState } from 'react';
import { Bar, Doughnut } from 'react-chartjs-2';
import { Play, RefreshCw, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';

const WORKFLOW_STEPS = [
  { num: '1. Scope', text: 'Define authorized localhost target & test dates' },
  { num: '2. Baseline', text: 'Start vulnerable demo chatbot (v1.0)' },
  { num: '3. Design', text: 'Select OWASP LLM Top 10 test categories' },
  { num: '4. Execute', text: 'Run Python / Pytest / Promptfoo suite' },
  { num: '5. Evidence', text: 'Collect replies & compute explainable risk' },
  { num: '6. Report', text: 'Export HTML/PDF security findings report' },
  { num: '7. Remediate', text: 'Apply prompt & RBAC fixes (Secured v2.0)' },
  { num: '8. Retest', text: 'Run same suite & measure improvement %' },
];

export function riskBadgeClass(level) {
  const l = (level || '').toLowerCase();
  if (l === 'critical') return 'badge badge-critical';
  if (l === 'high') return 'badge badge-high';
  if (l === 'medium') return 'badge badge-medium';
  if (l === 'low') return 'badge badge-low';
  return 'badge badge-neutral';
}

export default function OverviewPage({ runs, targets, testCases, onRefresh, onOpenRegression, onSelectRun }) {
  const [latestFindings, setLatestFindings] = useState([]);
  const [busyDemo, setBusyDemo] = useState(false);
  const [demoNotice, setDemoNotice] = useState('');

  const latestRun = runs[0] || null;

  useEffect(() => {
    if (latestRun) {
      api.getRunFindings(latestRun.id).then(setLatestFindings).catch(() => setLatestFindings([]));
    } else {
      setLatestFindings([]);
    }
  }, [latestRun?.id]);

  async function handleRunBeforeAfter() {
    setBusyDemo(true);
    setDemoNotice('');
    try {
      const targetId = targets[0]?.id || 1;
      const res = await api.runBeforeAfterDemo(targetId, 3);
      await onRefresh();
      setDemoNotice(
        `Completed Baseline Run #${res.baseline_run_id} and Secured Retest Run #${res.retest_run_id}. Security Improvement Score: ${res.comparison.security_improvement_score}%`
      );
      if (onOpenRegression) {
        onOpenRegression(res.baseline_run_id, res.retest_run_id);
      }
    } catch (err) {
      setDemoNotice(`Error: ${err.message}`);
    } finally {
      setBusyDemo(false);
    }
  }

  const categories = {};
  const levelCounts = { Critical: 0, High: 0, Medium: 0, Low: 0 };
  latestFindings.forEach((f) => {
    const key = f.category.replace(/_/g, ' ');
    if (!categories[key]) categories[key] = [];
    categories[key].push(f.risk_score);
    if (levelCounts[f.risk_level] !== undefined) levelCounts[f.risk_level] += 1;
  });

  const barData = {
    labels: Object.keys(categories),
    datasets: [
      {
        label: 'Mean Risk Score (0-100)',
        data: Object.values(categories).map((arr) =>
          Math.round((arr.reduce((a, b) => a + b, 0) / arr.length) * 10) / 10
        ),
        backgroundColor: '#2563eb',
        borderRadius: 6,
      },
    ],
  };

  const doughnutData = {
    labels: ['Critical (75-100)', 'High (50-74)', 'Medium (25-49)', 'Low (0-24)'],
    datasets: [
      {
        data: [levelCounts.Critical, levelCounts.High, levelCounts.Medium, levelCounts.Low],
        backgroundColor: ['#dc2626', '#ea580c', '#d97706', '#16a34a'],
      },
    ],
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">ChatShield AI Dashboard</h1>
          <p className="page-desc">
            Controlled & repeatable AI chatbot security testing, explainable risk scoring, and regression analysis.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-secondary" onClick={onRefresh}>
            <RefreshCw size={15} /> Refresh
          </button>
          <button className="btn btn-primary" onClick={handleRunBeforeAfter} disabled={busyDemo}>
            <Play size={15} /> {busyDemo ? 'Running Cycle...' : 'Run Full Before/After Demo'}
          </button>
        </div>
      </div>

      {demoNotice && <div className="alert alert-info">{demoNotice}</div>}

      <div className="grid-4">
        <div className="card">
          <div className="kpi-label">Latest Overall Risk</div>
          <div className="kpi-value">{latestRun ? `${latestRun.overall_risk_score.toFixed(1)}/100` : '—'}</div>
          <div className="kpi-sub">
            {latestRun ? <span className={riskBadgeClass(latestRun.overall_risk_level)}>{latestRun.overall_risk_level}</span> : 'No runs executed yet'}
          </div>
        </div>
        <div className="card">
          <div className="kpi-label">Executed Test Runs</div>
          <div className="kpi-value">{runs.length}</div>
          <div className="kpi-sub">Stored in relational DB for regression</div>
        </div>
        <div className="card">
          <div className="kpi-label">OWASP Test Library</div>
          <div className="kpi-value">{testCases.length}</div>
          <div className="kpi-sub">Across 5 OWASP LLM Top 10 categories</div>
        </div>
        <div className="card">
          <div className="kpi-label">Authorized Target</div>
          <div className="kpi-value">{targets[0]?.chatbot_mode === 'secured' ? 'Secured' : 'Vulnerable'}</div>
          <div className="kpi-sub">{targets[0]?.base_url || 'Localhost Demo'}</div>
        </div>
      </div>

      <div className="card">
        <h2 className="card-title"><ShieldCheck size={18} color="#2563eb" /> 8-Step Security Assessment Cycle (Report Fig. 2)</h2>
        <div className="cycle-steps">
          {WORKFLOW_STEPS.map((s) => (
            <div key={s.num} className="cycle-step">
              <strong>{s.num}</strong>
              <span>{s.text}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 className="card-title">Mean Risk Score by OWASP Category {latestRun ? `(Run #${latestRun.id})` : ''}</h2>
          {latestFindings.length > 0 ? (
            <Bar
              data={barData}
              options={{
                responsive: true,
                scales: { y: { min: 0, max: 100 } },
                plugins: { legend: { display: false } },
              }}
            />
          ) : (
            <p className="page-desc">Run a test suite or click &ldquo;Run Full Before/After Demo&rdquo; to populate charts.</p>
          )}
        </div>
        <div className="card">
          <h2 className="card-title">Risk Level Distribution {latestRun ? `(Run #${latestRun.id})` : ''}</h2>
          {latestFindings.length > 0 ? (
            <div style={{ maxWidth: 290, margin: '0 auto' }}>
              <Doughnut data={doughnutData} options={{ responsive: true }} />
            </div>
          ) : (
            <p className="page-desc">No findings recorded yet.</p>
          )}
        </div>
      </div>

      <div className="card">
        <h2 className="card-title">Recent Test Runs</h2>
        <table>
          <thead>
            <tr>
              <th>Run ID</th>
              <th>Label</th>
              <th>Chatbot Version</th>
              <th>Runner</th>
              <th>Failed / Total</th>
              <th>Risk Score</th>
              <th>Level</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {runs.length === 0 ? (
              <tr>
                <td colSpan="8" style={{ color: '#64748b' }}>No test runs recorded yet. Start with the Demo button above or Test Runner.</td>
              </tr>
            ) : (
              runs.map((r) => (
                <tr key={r.id}>
                  <td>#{r.id}</td>
                  <td><strong>{r.run_label}</strong></td>
                  <td>{r.chatbot_version}</td>
                  <td>{r.tool_used}</td>
                  <td>{r.failed_tests} / {r.total_tests}</td>
                  <td>{r.overall_risk_score.toFixed(1)}</td>
                  <td><span className={riskBadgeClass(r.overall_risk_level)}>{r.overall_risk_level}</span></td>
                  <td>
                    <button className="btn btn-secondary" onClick={() => onSelectRun(r.id)}>
                      Inspect Evidence
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
