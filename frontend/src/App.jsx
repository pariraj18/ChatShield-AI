import React, { useCallback, useEffect, useState } from 'react';
import { api } from './api/client';
import Sidebar from './components/Sidebar';
import OverviewPage from './components/OverviewPage';
import ScopeTargetsPage from './components/ScopeTargetsPage';
import DemoChatPage from './components/DemoChatPage';
import TestRunnerPage from './components/TestRunnerPage';
import FindingsEvidencePage from './components/FindingsEvidencePage';
import RegressionPage from './components/RegressionPage';
import ReportsPage from './components/ReportsPage';

export default function App() {
  const [page, setPage] = useState('overview');
  const [health, setHealth] = useState(null);
  const [targets, setTargets] = useState([]);
  const [testCases, setTestCases] = useState([]);
  const [runs, setRuns] = useState([]);
  const [reports, setReports] = useState([]);
  const [selectedRunId, setSelectedRunId] = useState(null);
  const [regressionPair, setRegressionPair] = useState({ baselineId: null, currentId: null });

  const refreshAll = useCallback(async () => {
    try {
      const [h, t, tc, r, rep] = await Promise.all([
        api.getHealth(),
        api.getTargets(),
        api.getTestCases(),
        api.getRuns(),
        api.getReports(),
      ]);
      setHealth(h);
      setTargets(t);
      setTestCases(tc);
      setRuns(r);
      setReports(rep);
    } catch (err) {
      console.error('Failed to load ChatShield data:', err);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  return (
    <div className="layout">
      <Sidebar activePage={page} onNavigate={setPage} health={health} />
      <main className="main">
        {page === 'overview' && (
          <OverviewPage
            runs={runs}
            targets={targets}
            testCases={testCases}
            onRefresh={refreshAll}
            onSelectRun={(id) => {
              setSelectedRunId(id);
              setPage('findings');
            }}
            onOpenRegression={(baselineId, currentId) => {
              setRegressionPair({ baselineId, currentId });
              setPage('regression');
            }}
          />
        )}
        {page === 'scope' && <ScopeTargetsPage targets={targets} onRefresh={refreshAll} />}
        {page === 'playground' && <DemoChatPage />}
        {page === 'runner' && (
          <TestRunnerPage
            targets={targets}
            testCases={testCases}
            onRefresh={refreshAll}
            onRunCompleted={(id) => {
              setSelectedRunId(id);
              setPage('findings');
            }}
          />
        )}
        {page === 'findings' && (
          <FindingsEvidencePage
            runs={runs}
            selectedRunId={selectedRunId}
            onSelectRunId={setSelectedRunId}
          />
        )}
        {page === 'regression' && (
          <RegressionPage
            runs={runs}
            initialBaselineId={regressionPair.baselineId}
            initialCurrentId={regressionPair.currentId}
          />
        )}
        {page === 'reports' && (
          <ReportsPage runs={runs} reports={reports} onRefresh={refreshAll} />
        )}
      </main>
    </div>
  );
}
