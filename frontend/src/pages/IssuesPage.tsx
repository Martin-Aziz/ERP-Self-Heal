// Issues list: primary work queue for finance ops.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';

export default function IssuesPage() {
  const [items, setItems] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listIssues()
      .then((d) => setItems(d.items || []))
      .catch((e) => setError(e.message || 'Failed to load issues'));
  }, []);

  return (
    <div className="panel">
      <div className="panel-header">Issues</div>
      <div className="panel-body">
        {error && <div style={{ color: 'var(--danger)' }}>{error}</div>}
        {!error && items.length === 0 && <div style={{ color: 'var(--muted)' }}>No issues yet. Run ingestion to generate findings.</div>}

        {items.length > 0 && (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Type</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Title</th>
              </tr>
            </thead>
            <tbody>
              {items.map((it) => (
                <tr key={it.id}>
                  <td><Link to={`/issues/${it.id}`}>{it.id}</Link></td>
                  <td>{it.issueType}</td>
                  <td><span className={`badge ${it.severity}`}>{it.severity}</span></td>
                  <td>{it.status}</td>
                  <td>{it.title}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
