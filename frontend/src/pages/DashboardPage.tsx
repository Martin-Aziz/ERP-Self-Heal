// Dashboard: KPIs + trend + recent issues for finance ops prioritization.
import { useEffect, useState } from 'react';
import { api } from '../api/client';

export default function DashboardPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<boolean>(false);

  useEffect(() => {
    api.getDashboard()
      .then(setData)
      .catch((e) => setError(e.message || 'Failed to load dashboard'));
  }, []);

  async function ingestSample() {
    setBusy(true);
    setError(null);
    try {
      await api.ingestSample();
      const refreshed = await api.getDashboard();
      setData(refreshed);
    } catch (e: any) {
      setError(e?.message || 'Failed to ingest sample');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid">
      <div className="col-12 panel">
        <div className="panel-header">ROI Dashboard</div>
        <div className="panel-body">
          {error && <div style={{ color: 'var(--danger)' }}>{error}</div>}
          {!data && !error && <div>Loading…</div>}
          {data && (
            <div className="grid">
              <div className="col-12">
                <button className="btn primary" onClick={ingestSample} disabled={busy}>
                  {busy ? 'Ingesting…' : 'Ingest Sample Data'}
                </button>
                <span style={{ marginLeft: 10, color: 'var(--muted)', fontSize: 13 }}>
                  Generates mock ERP exports + PDF + email, then runs detection.
                </span>
              </div>
              <div className="col-4 panel">
                <div className="panel-body kpi">
                  <div className="label">Open Issues</div>
                  <div className="value">{data.kpis.openIssues}</div>
                </div>
              </div>
              <div className="col-4 panel">
                <div className="panel-body kpi">
                  <div className="label">Estimated Hours Saved</div>
                  <div className="value">{data.kpis.estimatedHoursSaved}</div>
                </div>
              </div>
              <div className="col-4 panel">
                <div className="panel-body kpi">
                  <div className="label">Estimated Cost Avoided</div>
                  <div className="value">{data.kpis.estimatedCostAvoided}</div>
                </div>
              </div>

              <div className="col-12" style={{ color: 'var(--muted)', fontSize: 13 }}>
                Trend and recent issues reflect ingested exports and deterministic detection results.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
