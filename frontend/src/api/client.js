const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      msg = body.detail || JSON.stringify(body);
    } catch {
      // ignore json parse failure
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  getHealth: () => request('/health'),
  getScope: () => request('/scope'),
  getTargets: () => request('/targets'),
  createTarget: (data) => request('/targets', { method: 'POST', body: JSON.stringify(data) }),
  updateTarget: (id, data) => request(`/targets/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  validateScope: (id) => request(`/targets/${id}/validate-scope`),

  getDemoChatInfo: () => request('/demo-chat/info'),
  sendDemoChat: (data) => request('/demo-chat', { method: 'POST', body: JSON.stringify(data) }),

  getTestCases: (category = '') =>
    request(`/test-cases${category ? `?category=${encodeURIComponent(category)}` : ''}`),
  createTestCase: (data) => request('/test-cases', { method: 'POST', body: JSON.stringify(data) }),

  getRuns: () => request('/runs'),
  triggerRun: (data) => request('/runs', { method: 'POST', body: JSON.stringify(data) }),
  runBeforeAfterDemo: (targetId = 1, attempts = 3) =>
    request(`/runs/before-after-demo?target_id=${targetId}&attempts_per_test=${attempts}`, { method: 'POST' }),
  getRunFindings: (runId) => request(`/runs/${runId}/findings`),

  compareRuns: (baselineId, currentId) =>
    request(`/regression?baseline_run_id=${baselineId}&current_run_id=${currentId}`),

  runPromptfoo: (targetId) => request(`/runners/promptfoo/${targetId}`, { method: 'POST' }),
  getPromptfooConfig: () => request('/runners/promptfoo-config'),
  runPytest: (mode = 'secured') => request(`/runners/pytest?mode=${encodeURIComponent(mode)}`, { method: 'POST' }),

  getReports: () => request('/reports'),
  generateReport: (data) => request('/reports', { method: 'POST', body: JSON.stringify(data) }),
};
