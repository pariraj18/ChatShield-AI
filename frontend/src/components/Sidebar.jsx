import React from 'react';
import {
  Activity,
  Bot,
  FileText,
  FlaskConical,
  GitCompare,
  LayoutDashboard,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview & Workflow', icon: LayoutDashboard },
  { id: 'scope', label: 'Targets & Ethical Scope', icon: ShieldCheck },
  { id: 'playground', label: 'Demo Chatbot Playground', icon: Bot },
  { id: 'runner', label: 'Test Library & Runner', icon: FlaskConical },
  { id: 'findings', label: 'Findings & Evidence', icon: ShieldAlert },
  { id: 'regression', label: 'Before/After Regression', icon: GitCompare },
  { id: 'reports', label: 'Security Reports', icon: FileText },
];

export default function Sidebar({ activePage, onNavigate, health }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <Activity size={26} color="#60a5fa" />
        <div>
          <div className="brand-title">ChatShield AI</div>
          <div className="brand-sub">LLM Security & Risk Platform</div>
        </div>
      </div>

      <nav>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              className={`nav-item ${activePage === item.id ? 'active' : ''}`}
              onClick={() => onNavigate(item.id)}
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div><strong>Student:</strong> Pari Raj</div>
        <div><strong>Roll No:</strong> 2401921540164</div>
        <div><strong>Standard:</strong> OWASP LLM Top 10 (2025)</div>
        <div style={{ marginTop: 6, color: '#93c5fd' }}>
          API: {health?.status === 'ok' ? 'Connected' : 'Connecting...'} • {health?.test_cases ?? 0} tests
        </div>
      </div>
    </aside>
  );
}
