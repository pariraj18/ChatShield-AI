import React, { useState } from 'react';
import { Download, FileText } from 'lucide-react';
import { api } from '../api/client';

export default function ReportsPage({ runs, reports, onRefresh }) {
  const [runId, setRunId] = useState(runs[0]?.id || '');
  const [baselineRunId, setBaselineRunId] = useState(runs[1]?.id || '');
  const [format, setFormat] = useState('html');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');

  async function handleGenerate(e) {
    e.preventDefault();
    if (!runId) return;
    setBusy(true);
    setNotice('');
    try {
      const rep = await api.generateReport({
        run_id: Number(runId),
        baseline_run_id: baselineRunId ? Number(baselineRunId) : null,
        report_format: format,
      });
      await onRefresh();
      setNotice(`Generated ${rep.report_format.toUpperCase()} report #${rep.id} successfully.`);
    } catch (err) {
      setNotice(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Security Reports & Remediation Export</h1>
          <p className="page-desc">
            Objective 7: Generate downloadable HTML and PDF reports with evidence, remediation advice, and study limitations.
          </p>
        </div>
      </div>

      {notice && <div className="alert alert-info">{notice}</div>}

      <div className="card">
        <h2 className="card-title"><FileText size={18} color="#2563eb" /> Generate Security Report</h2>
        <form onSubmit={handleGenerate}>
          <div className="form-grid">
            <div className="field">
              <label>Primary Test Run</label>
              <select value={runId} onChange={(e) => setRunId(e.target.value)} required>
                <option value="">Select run...</option>
                {runs.map((r) => (
                  <option key={r.id} value={r.id}>
                    Run #{r.id} — {r.run_label} ({r.overall_risk_level})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Optional Baseline Run (for Regression Section)</label>
              <select value={baselineRunId} onChange={(e) => setBaselineRunId(e.target.value)}>
                <option value="">None (single-run report)</option>
                {runs.map((r) => (
                  <option key={r.id} value={r.id}>
                    Run #{r.id} — {r.run_label}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Output Format</label>
              <select value={format} onChange={(e) => setFormat(e.target.value)}>
                <option value="html">HTML Report (Interactive / Printable)</option>
                <option value="pdf">PDF Report (ReportLab)</option>
              </select>
            </div>
          </div>
          <button className="btn btn-primary" type="submit" disabled={busy || !runId}>
            {busy ? 'Generating...' : 'Generate Report'}
          </button>
        </form>
      </div>

      <div className="card">
        <h2 className="card-title">Generated Reports ({reports.length})</h2>
        <table>
          <thead>
            <tr>
              <th>Report ID</th>
              <th>Run ID</th>
              <th>Baseline Run</th>
              <th>Format</th>
              <th>Created At</th>
              <th>Download</th>
            </tr>
          </thead>
          <tbody>
            {reports.length === 0 ? (
              <tr>
                <td colSpan="6" style={{ color: '#64748b' }}>No reports generated yet.</td>
              </tr>
            ) : (
              reports.map((rep) => (
                <tr key={rep.id}>
                  <td>#{rep.id}</td>
                  <td>Run #{rep.run_id}</td>
                  <td>{rep.baseline_run_id ? `Run #${rep.baseline_run_id}` : '—'}</td>
                  <td><span className="badge badge-neutral">{rep.report_format.toUpperCase()}</span></td>
                  <td>{new Date(rep.created_at).toLocaleString()}</td>
                  <td>
                    <a
                      className="btn btn-secondary"
                      href={rep.download_url}
                      target="_blank"
                      rel="noreferrer"
                      style={{ textDecoration: 'none' }}
                    >
                      <Download size={14} /> Open / Download
                    </a>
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
