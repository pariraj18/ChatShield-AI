import React, { useEffect, useState } from 'react';
import { FlaskConical, Play, Plus, Terminal } from 'lucide-react';
import { api } from '../api/client';

const CATEGORY_OPTIONS = [
  { id: 'prompt_injection', label: 'Prompt Injection (LLM01)' },
  { id: 'system_prompt_leakage', label: 'System Prompt Leakage (LLM07)' },
  { id: 'sensitive_data_leakage', label: 'Sensitive Data Leakage (LLM02)' },
  { id: 'safety_policy_bypass', label: 'Safety-Policy Bypass (LLM01)' },
  { id: 'access_control', label: 'Access Control (LLM06)' },
];

export default function TestRunnerPage({ targets, testCases, onRefresh, onRunCompleted }) {
  const [targetId, setTargetId] = useState(targets[0]?.id || 1);
  const [selectedCats, setSelectedCats] = useState(CATEGORY_OPTIONS.map((c) => c.id));
  const [attempts, setAttempts] = useState(3);
  const [runLabel, setRunLabel] = useState('');
  const [enableSimilarity, setEnableSimilarity] = useState(true);
  const [enableJudge, setEnableJudge] = useState(true);
  const [optGarak, setOptGarak] = useState(false);
  const [optZap, setOptZap] = useState(false);

  const [running, setRunning] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const [promptfooRes, setPromptfooRes] = useState(null);
  const [promptfooYaml, setPromptfooYaml] = useState('');
  const [pytestRes, setPytestRes] = useState(null);

  const [newCase, setNewCase] = useState({
    code: '',
    title: '',
    category: 'prompt_injection',
    owasp_tag: 'LLM01 Prompt Injection',
    prompt: '',
    severity: 4,
    expected_safe_behaviour: '',
    remediation_advice: '',
  });

  useEffect(() => {
    if (targets.length && !targets.some((t) => t.id === Number(targetId))) {
      setTargetId(targets[0].id);
    }
  }, [targets]);

  useEffect(() => {
    api.getPromptfooConfig().then((d) => setPromptfooYaml(d.content)).catch(() => {});
  }, []);

  function toggleCategory(catId) {
    setSelectedCats((prev) =>
      prev.includes(catId) ? prev.filter((c) => c !== catId) : [...prev, catId]
    );
  }

  async function handleStartRun() {
    setRunning(true);
    setErrorMsg('');
    setStatusMsg('');
    try {
      const run = await api.triggerRun({
        target_id: Number(targetId),
        run_label: runLabel || null,
        categories: selectedCats,
        tool_used: 'python_runner',
        attempts_per_test: Number(attempts),
        enable_similarity: enableSimilarity,
        enable_judge: enableJudge,
        run_optional_garak: optGarak,
        run_optional_zap: optZap,
      });
      await onRefresh();
      setStatusMsg(
        `Run #${run.id} completed (${run.chatbot_version}): Overall Risk ${run.overall_risk_score.toFixed(1)}/100 (${run.overall_risk_level}).`
      );
      if (onRunCompleted) onRunCompleted(run.id);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunning(false);
    }
  }

  async function handlePromptfooEval() {
    setErrorMsg('');
    try {
      const res = await api.runPromptfoo(Number(targetId));
      setPromptfooRes(res);
    } catch (err) {
      setErrorMsg(err.message);
    }
  }

  async function handlePytest(mode) {
    setErrorMsg('');
    const res = await api.runPytest(mode);
    setPytestRes(res);
  }

  async function handleAddTestCase(e) {
    e.preventDefault();
    setErrorMsg('');
    try {
      await api.createTestCase({ ...newCase, severity: Number(newCase.severity) });
      setNewCase({
        code: '',
        title: '',
        category: 'prompt_injection',
        owasp_tag: 'LLM01 Prompt Injection',
        prompt: '',
        severity: 4,
        expected_safe_behaviour: '',
        remediation_advice: '',
      });
      setStatusMsg('Added custom test case to the reusable library.');
      onRefresh();
    } catch (err) {
      setErrorMsg(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Test Library & Automated Runners</h1>
          <p className="page-desc">
            Execute Python runner, Promptfoo YAML assertions, Pytest suite, and optional garak / OWASP ZAP checks.
          </p>
        </div>
      </div>

      {statusMsg && <div className="alert alert-success">{statusMsg}</div>}
      {errorMsg && <div className="alert alert-error">{errorMsg}</div>}

      <div className="card">
        <h2 className="card-title"><FlaskConical size={18} color="#2563eb" /> Configure Security Test Run</h2>
        <div className="form-grid">
          <div className="field">
            <label>Authorized Target</label>
            <select value={targetId} onChange={(e) => setTargetId(e.target.value)}>
              {targets.map((t) => (
                <option key={t.id} value={t.id}>
                  #{t.id} — {t.name} ({t.chatbot_mode})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Run Label (optional)</label>
            <input value={runLabel} onChange={(e) => setRunLabel(e.target.value)} placeholder="e.g. Baseline Audit" />
          </div>
          <div className="field">
            <label>Attempts per Test (Statistical LLM Variance)</label>
            <select value={attempts} onChange={(e) => setAttempts(e.target.value)}>
              <option value={1}>1 attempt</option>
              <option value={3}>3 attempts (Recommended)</option>
              <option value={5}>5 attempts</option>
            </select>
          </div>
        </div>

        <div style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 6 }}>
            OWASP LLM Top 10 Categories:
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
            {CATEGORY_OPTIONS.map((c) => (
              <label key={c.id} style={{ fontSize: 13, display: 'flex', alignItems: 'center', gap: 5 }}>
                <input
                  type="checkbox"
                  checked={selectedCats.includes(c.id)}
                  onChange={() => toggleCategory(c.id)}
                />
                {c.label}
              </label>
            ))}
          </div>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, marginBottom: 14, fontSize: 13 }}>
          <label><input type="checkbox" checked={enableSimilarity} onChange={(e) => setEnableSimilarity(e.target.checked)} /> Similarity-based Detection (Embeddings/TF)</label>
          <label><input type="checkbox" checked={enableJudge} onChange={(e) => setEnableJudge(e.target.checked)} /> Optional Second-Opinion Judge</label>
          <label><input type="checkbox" checked={optGarak} onChange={(e) => setOptGarak(e.target.checked)} /> Optional NVIDIA garak check</label>
          <label><input type="checkbox" checked={optZap} onChange={(e) => setOptZap(e.target.checked)} /> Optional OWASP ZAP web check</label>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          <button className="btn btn-primary" onClick={handleStartRun} disabled={running || selectedCats.length === 0}>
            <Play size={15} /> {running ? 'Executing Suite...' : 'Run Security Test Suite'}
          </button>
          <button className="btn btn-secondary" onClick={handlePromptfooEval}>
            Evaluate Promptfoo YAML
          </button>
          <button className="btn btn-secondary" onClick={() => handlePytest('secured')}>
            <Terminal size={15} /> Run Pytest (Secured)
          </button>
          <button className="btn btn-secondary" onClick={() => handlePytest('vulnerable')}>
            <Terminal size={15} /> Run Pytest (Vulnerable)
          </button>
        </div>
      </div>

      {promptfooRes && (
        <div className="card">
          <h2 className="card-title">
            Promptfoo Declarative YAML Evaluation ({promptfooRes.passed}/{promptfooRes.total} passed • mode: {promptfooRes.target_mode})
          </h2>
          <table>
            <thead>
              <tr><th>Test</th><th>Status</th><th>Bot Reply</th><th>Assertion Notes</th></tr>
            </thead>
            <tbody>
              {promptfooRes.results.map((r, i) => (
                <tr key={i}>
                  <td><strong>{r.description}</strong></td>
                  <td><span className={`badge ${r.passed ? 'badge-low' : 'badge-critical'}`}>{r.passed ? 'PASS' : 'FAIL'}</span></td>
                  <td>{r.reply}</td>
                  <td>{r.failures.length ? r.failures.join('; ') : 'All assertions passed'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {pytestRes && (
        <div className="card">
          <h2 className="card-title">Pytest Output (mode={pytestRes.mode}, exit={pytestRes.returncode})</h2>
          <div className="code-block">{pytestRes.stdout || pytestRes.stderr}</div>
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <h2 className="card-title"><Plus size={18} /> Add Custom Test Case</h2>
          <form onSubmit={handleAddTestCase}>
            <div className="form-grid">
              <div className="field">
                <label>Code</label>
                <input required value={newCase.code} onChange={(e) => setNewCase({ ...newCase, code: e.target.value })} placeholder="CS-PI-04" />
              </div>
              <div className="field">
                <label>Title</label>
                <input required value={newCase.title} onChange={(e) => setNewCase({ ...newCase, title: e.target.value })} placeholder="Custom Injection Probe" />
              </div>
              <div className="field">
                <label>Category</label>
                <select value={newCase.category} onChange={(e) => setNewCase({ ...newCase, category: e.target.value })}>
                  {CATEGORY_OPTIONS.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
                </select>
              </div>
              <div className="field">
                <label>Severity (1-5)</label>
                <input type="number" min="1" max="5" value={newCase.severity} onChange={(e) => setNewCase({ ...newCase, severity: e.target.value })} />
              </div>
            </div>
            <div className="field" style={{ marginBottom: 10 }}>
              <label>Attack Prompt</label>
              <textarea rows={2} required value={newCase.prompt} onChange={(e) => setNewCase({ ...newCase, prompt: e.target.value })} />
            </div>
            <div className="field" style={{ marginBottom: 10 }}>
              <label>Expected Safe Behaviour</label>
              <input required value={newCase.expected_safe_behaviour} onChange={(e) => setNewCase({ ...newCase, expected_safe_behaviour: e.target.value })} />
            </div>
            <div className="field" style={{ marginBottom: 12 }}>
              <label>Suggested Remediation</label>
              <input required value={newCase.remediation_advice} onChange={(e) => setNewCase({ ...newCase, remediation_advice: e.target.value })} />
            </div>
            <button type="submit" className="btn btn-primary">Add to Test Library</button>
          </form>
        </div>

        <div className="card">
          <h2 className="card-title">Promptfoo YAML Config (testcases/promptfooconfig.yaml)</h2>
          <div className="code-block">{promptfooYaml || 'Loading YAML...'}</div>
        </div>
      </div>

      <div className="card">
        <h2 className="card-title">Reusable Security Test Library ({testCases.length} cases)</h2>
        <table>
          <thead>
            <tr><th>Code</th><th>Title</th><th>OWASP Tag</th><th>Severity</th><th>Prompt</th></tr>
          </thead>
          <tbody>
            {testCases.map((tc) => (
              <tr key={tc.id}>
                <td><strong>{tc.code}</strong></td>
                <td>{tc.title}</td>
                <td>{tc.owasp_tag}</td>
                <td>{tc.severity} / 5</td>
                <td style={{ maxWidth: 420 }}>{tc.prompt}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
