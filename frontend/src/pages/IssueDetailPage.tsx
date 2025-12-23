// Issue detail: evidence, explanation, and human review controls.
import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api/client';

export default function IssueDetailPage() {
  const { id } = useParams();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [comment, setComment] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!id) return;
    api.getIssue(id)
      .then(setData)
      .catch((e) => setError(e.message || 'Failed to load issue'));
  }, [id]);

  async function submit(decision: 'approve' | 'reject') {
    if (!id) return;
    setBusy(true);
    try {
      await api.reviewIssue(id, { decision, comment });
      const refreshed = await api.getIssue(id);
      setData(refreshed);
      setComment('');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid">
      <div className="col-8 panel">
        <div className="panel-header">Issue Details</div>
        <div className="panel-body">
          {error && <div style={{ color: 'var(--danger)' }}>{error}</div>}
          {!data && !error && <div>Loading…</div>}
          {data && (
            <div className="grid">
              <div className="col-12">
                <div className="row">
                  <div><b>ID:</b> {data.id}</div>
                  <div><b>Status:</b> {data.status}</div>
                  <div><b>Severity:</b> <span className={`badge ${data.severity}`}>{data.severity}</span></div>
                </div>
                <div style={{ marginTop: 8 }}><b>Title:</b> {data.title}</div>
                <div style={{ marginTop: 6, color: 'var(--muted)' }}><b>Type:</b> {data.issueType}</div>
              </div>

              <div className="col-12 panel">
                <div className="panel-header">Explanation</div>
                <div className="panel-body">
                  <div style={{ color: 'var(--muted)', fontSize: 13, marginBottom: 8 }}>
                    Explanation may come from LLM or deterministic fallback. Confidence indicates explanation reliability, not auto-fix.
                  </div>
                  <div className="row" style={{ marginBottom: 8 }}>
                    <div><b>Explanation Confidence:</b> {Number(data.explanationConfidence || 0).toFixed(2)}</div>
                  </div>
                  <pre className="panel" style={{ padding: 12, overflowX: 'auto', whiteSpace: 'pre-wrap' }}>
                    {data.explanation || 'No explanation available.'}
                  </pre>
                </div>
              </div>

              <div className="col-12 panel">
                <div className="panel-header">Evidence</div>
                <div className="panel-body">
                  <div style={{ color: 'var(--muted)', fontSize: 13, marginBottom: 8 }}>
                    Evidence is a minimal slice of ERP exports + documents used to justify the finding.
                  </div>
                  <pre className="panel" style={{ padding: 12, overflowX: 'auto' }}>
                    {JSON.stringify(data.evidence || {}, null, 2)}
                  </pre>
                </div>
              </div>

              <div className="col-12 panel">
                <div className="panel-header">Suggestions</div>
                <div className="panel-body">
                  {(data.suggestions || []).length === 0 && (
                    <div style={{ color: 'var(--muted)' }}>No suggestions available.</div>
                  )}
                  {(data.suggestions || []).length > 0 && (
                    <table>
                      <thead>
                        <tr>
                          <th>Action</th>
                          <th>Confidence</th>
                          <th>Eligibility</th>
                          <th>Reasoning</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(data.suggestions || []).map((s: any) => (
                          <tr key={s.id}>
                            <td>{s.suggestedAction}</td>
                            <td>{Number(s.confidence || 0).toFixed(2)}</td>
                            <td>
                              {s.eligibleForAutoSuggest ? (
                                <span className="badge low">Above Threshold</span>
                              ) : (
                                <span className="badge medium">Manual Review</span>
                              )}
                            </td>
                            <td>{s.reasoning}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>

              <div className="col-12 panel">
                <div className="panel-header">Review History</div>
                <div className="panel-body">
                  {(data.reviews || []).length === 0 && (
                    <div style={{ color: 'var(--muted)' }}>No decisions recorded yet.</div>
                  )}
                  {(data.reviews || []).length > 0 && (
                    <table>
                      <thead>
                        <tr>
                          <th>Decision</th>
                          <th>By</th>
                          <th>At</th>
                          <th>Comment</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(data.reviews || []).map((r: any) => (
                          <tr key={r.id}>
                            <td>{r.decision}</td>
                            <td>{r.decidedBy}</td>
                            <td>{new Date(r.decidedAt).toLocaleString()}</td>
                            <td>{r.comment || ''}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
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
            <button className="btn primary" onClick={() => submit('approve')} disabled={busy}>Approve</button>
            <button className="btn" onClick={() => submit('reject')} disabled={busy}>Reject</button>
          </div>
        </div>
      </div>
    </div>
  );
}
