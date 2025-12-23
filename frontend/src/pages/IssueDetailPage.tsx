// Issue detail: evidence, explanation, and human review controls.
import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api/client';

export default function IssueDetailPage() {
  const { id } = useParams();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [comment, setComment] = useState('');

  useEffect(() => {
    if (!id) return;
    api.getIssue(id)
      .then(setData)
      .catch((e) => setError(e.message || 'Failed to load issue'));
  }, [id]);

  async function submit(decision: 'approve' | 'reject') {
    if (!id) return;
    const res = await api.reviewIssue(id, { decision, comment });
    setData((prev: any) => ({ ...(prev || {}), lastReview: res }));
  }

  return (
    <div className="grid">
      <div className="col-8 panel">
        <div className="panel-header">Issue Details</div>
        <div className="panel-body">
          {error && <div style={{ color: 'var(--danger)' }}>{error}</div>}
          {!data && !error && <div>Loading…</div>}
          {data && (
            <div className="row" style={{ alignItems: 'flex-start' }}>
              <div style={{ flex: 1 }}>
                <div><b>ID:</b> {data.id}</div>
                <div><b>Status:</b> {data.status}</div>
                <div style={{ color: 'var(--muted)', marginTop: 8 }}>
                  Evidence + explanation will populate once detection engine is enabled.
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="col-4 panel">
        <div className="panel-header">Review</div>
        <div className="panel-body">
          <div style={{ color: 'var(--muted)', fontSize: 13, marginBottom: 8 }}>
            Approve/Reject records an immutable audit event (no writes to ERP).
          </div>
          <textarea
            className="input"
            style={{ width: '100%', minHeight: 110 }}
            placeholder="Optional comment (e.g., evidence reviewed, rationale)"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
          />
          <div className="row" style={{ marginTop: 10 }}>
            <button className="btn primary" onClick={() => submit('approve')}>Approve</button>
            <button className="btn" onClick={() => submit('reject')}>Reject</button>
          </div>
        </div>
      </div>
    </div>
  );
}
