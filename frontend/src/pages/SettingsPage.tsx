// Settings screen: controls confidence thresholds and integration mode.
import { useEffect, useState } from 'react';
import { api } from '../api/client';

export default function SettingsPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getSettings()
      .then(setData)
      .catch((e) => setError(e.message || 'Failed to load settings'));
  }, []);

  return (
    <div className="panel">
      <div className="panel-header">Settings</div>
      <div className="panel-body">
        {error && <div style={{ color: 'var(--danger)' }}>{error}</div>}
        {!data && !error && <div>Loading…</div>}
        {data && (
          <div className="grid">
            <div className="col-6 panel">
              <div className="panel-body">
                <div className="kpi">
                  <div className="label">Confidence Threshold</div>
                  <div className="value">{data.confidenceThreshold}</div>
                </div>
                <div style={{ color: 'var(--muted)', fontSize: 13, marginTop: 8 }}>
                  Suggestions below threshold are shown as “manual review only”.
                </div>
              </div>
            </div>
            <div className="col-6 panel">
              <div className="panel-body">
                <div className="kpi">
                  <div className="label">LLM Provider</div>
                  <div className="value">{data.llmProvider}</div>
                </div>
                <div style={{ color: 'var(--muted)', fontSize: 13, marginTop: 8 }}>
                  MVP uses deterministic fallback when LLM confidence is low or provider is stub.
                </div>
              </div>
            </div>
            <div className="col-12" style={{ color: 'var(--muted)', fontSize: 13 }}>
              ERP integration is read-only in this MVP.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
