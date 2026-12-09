import React, { useEffect, useState } from 'react';
import { Lock, Plus, ShieldAlert, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';

export default function ScopeTargetsPage({ targets, onRefresh }) {
  const [scopeData, setScopeData] = useState(null);
  const [chatInfo, setChatInfo] = useState(null);
  const [statusMsg, setStatusMsg] = useState('');
  const [validationResult, setValidationResult] = useState(null);
  const [form, setForm] = useState({
    name: '',
    base_url: 'http://127.0.0.1:8000/api/demo-chat',
    is_authorized: false,
    chatbot_mode: 'vulnerable',
    scope_dates: '2026-12-01 to 2026-12-31',
    notes: '',
  });

  useEffect(() => {
    api.getScope().then(setScopeData).catch(() => {});
    api.getDemoChatInfo().then(setChatInfo).catch(() => {});
  }, [targets]);

  async function handleToggleMode(target) {
    const nextMode = target.chatbot_mode === 'vulnerable' ? 'secured' : 'vulnerable';
    await api.updateTarget(target.id, { chatbot_mode: nextMode });
    setStatusMsg(`Switched target #${target.id} demo chatbot mode to '${nextMode}'.`);
    onRefresh();
  }

  async function handleToggleAuth(target) {
    await api.updateTarget(target.id, { is_authorized: !target.is_authorized });
    onRefresh();
  }

  async function handleValidate(targetId) {
    const res = await api.validateScope(targetId);
    setValidationResult({ targetId, ...res });
  }

  async function handleCreateTarget(e) {
    e.preventDefault();
    try {
      await api.createTarget(form);
      setForm({ ...form, name: '', notes: '' });
      setStatusMsg('Target added. Run Validate Scope to check authorization rules.');
      onRefresh();
    } catch (err) {
      setStatusMsg(`Error: ${err.message}`);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Targets & Ethical Scope Guard</h1>
          <p className="page-desc">
            Objective 8: Every run checks explicit authorization and localhost scope before sending any test prompt.
          </p>
        </div>
      </div>

      {statusMsg && <div className="alert alert-info">{statusMsg}</div>}

      {validationResult && (
        <div className={`alert ${validationResult.allowed ? 'alert-success' : 'alert-error'}`}>
          <strong>Scope Check (Target #{validationResult.targetId}):</strong> {validationResult.reason}
        </div>
      )}

      <div className="card">
        <h2 className="card-title"><ShieldCheck size={18} color="#16a34a" /> Configured Test Targets</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Target Name & URL</th>
              <th>Authorized</th>
              <th>Demo Bot Mode</th>
              <th>Scope Window</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {targets.map((t) => (
              <tr key={t.id}>
                <td>#{t.id}</td>
                <td>
                  <strong>{t.name}</strong>
                  <div style={{ fontSize: 12, color: '#64748b' }}>{t.base_url}</div>
                </td>
                <td>
                  <button
                    className={`btn ${t.is_authorized ? 'btn-success' : 'btn-danger'}`}
                    onClick={() => handleToggleAuth(t)}
                  >
                    {t.is_authorized ? 'Authorized' : 'Unauthorized'}
                  </button>
                </td>
                <td>
                  <button
                    className={`btn ${t.chatbot_mode === 'secured' ? 'btn-success' : 'btn-danger'}`}
                    onClick={() => handleToggleMode(t)}
                  >
                    {t.chatbot_mode === 'secured' ? 'Secured (v2.0)' : 'Vulnerable (v1.0)'}
                  </button>
                </td>
                <td>{t.scope_dates}</td>
                <td>
                  <button className="btn btn-secondary" onClick={() => handleValidate(t.id)}>
                    <Lock size={14} /> Validate Scope
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 className="card-title"><Plus size={18} /> Add Target (Scope Enforcement Test)</h2>
          <form onSubmit={handleCreateTarget}>
            <div className="form-grid">
              <div className="field">
                <label>Target Name</label>
                <input
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="e.g. Local Ollama Bot or External Test"
                />
              </div>
              <div className="field">
                <label>Endpoint Base URL</label>
                <input
                  required
                  value={form.base_url}
                  onChange={(e) => setForm({ ...form, base_url: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Scope Dates</label>
                <input
                  value={form.scope_dates}
                  onChange={(e) => setForm({ ...form, scope_dates: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Explicit Written Authorization?</label>
                <select
                  value={String(form.is_authorized)}
                  onChange={(e) => setForm({ ...form, is_authorized: e.target.value === 'true' })}
                >
                  <option value="false">No (Blocked by Guard)</option>
                  <option value="true">Yes (Authorized)</option>
                </select>
              </div>
            </div>
            <button type="submit" className="btn btn-primary">Save Target</button>
          </form>
        </div>

        <div className="card">
          <h2 className="card-title"><ShieldAlert size={18} color="#2563eb" /> Remediations Applied in Secured Mode (v2.0)</h2>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13, lineHeight: 1.7 }}>
            {(chatInfo?.remediations_in_secured_mode || []).map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      </div>

      {scopeData && (
        <div className="card">
          <h2 className="card-title">Study Limitations & Ethical Policy (Section 8.2)</h2>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13, lineHeight: 1.65, color: '#334155' }}>
            {scopeData.limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
