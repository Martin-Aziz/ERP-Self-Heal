// Export screen: produces audit-ready PDF/CSV.
import { useState } from 'react';
import { api } from '../api/client';

export default function AuditExportPage() {
  const [msg, setMsg] = useState<string>('');
  const [error, setError] = useState<string>('');

  async function exportCsv() {
    setError('');
    setMsg('Generating CSV…');
    try {
      await api.exportAuditCsv();
      setMsg('CSV downloaded.');
    } catch (e: any) {
      setMsg('');
      setError(e?.message || 'Export failed');
    }
  }

  async function exportPdf() {
    setError('');
    setMsg('Generating PDF…');
    try {
      await api.exportAuditPdf();
      setMsg('PDF downloaded.');
    } catch (e: any) {
      setMsg('');
      setError(e?.message || 'Export failed');
    }
  }

  return (
    <div className="panel">
      <div className="panel-header">Audit Export</div>
      <div className="panel-body">
        <div style={{ color: 'var(--muted)', fontSize: 13, marginBottom: 10 }}>
          Exports include issues, evidence references, decisions, and hash-chain audit trail.
        </div>
        <div className="row">
          <button className="btn primary" onClick={exportCsv}>Export CSV</button>
          <button className="btn" onClick={exportPdf}>Export PDF</button>
        </div>
        {error && <div style={{ color: 'var(--danger)', marginTop: 10 }}>{error}</div>}
        {msg && <div style={{ color: 'var(--muted)', marginTop: 10 }}>{msg}</div>}
      </div>
    </div>
  );
}
