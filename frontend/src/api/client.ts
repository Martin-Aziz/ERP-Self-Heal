// Thin fetch wrapper. Keeps API usage consistent and testable.

export type ApiError = { message: string; status?: number };

const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Token provider - will be set by Auth0ProviderWrapper
let getAccessToken: (() => Promise<string>) | null = null;

export function setTokenProvider(provider: () => Promise<string>) {
  getAccessToken = provider;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(init?.headers || {}),
  };

  // Add Authorization header if token is available
  if (getAccessToken) {
    try {
      const token = await getAccessToken();
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
    } catch (error) {
      console.error('Failed to get access token:', error);
    }
  }

  const res = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    const text = await res.text();
    throw { message: text || 'Request failed', status: res.status } satisfies ApiError;
  }

  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return (await res.json()) as T;
  }
  return (await res.text()) as unknown as T;
}

async function download(path: string, filenameFallback: string, init?: RequestInit): Promise<void> {
  const headers: Record<string, string> = {
    ...(init?.headers as Record<string, string> || {}),
  };

  // Add Authorization header if token is available
  if (getAccessToken) {
    try {
      const token = await getAccessToken();
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
    } catch (error) {
      console.error('Failed to get access token:', error);
    }
  }

  const res = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    const text = await res.text();
    throw { message: text || 'Download failed', status: res.status } satisfies ApiError;
  }
  const blob = await res.blob();
  const disposition = res.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^";]+)"?/i);
  const filename = match?.[1] || filenameFallback;

  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  health: () => request<{ status: string }>('/api/health'),
  ingestSample: () => request<any>('/api/ingestion/ingest-sample', { method: 'POST' }),
  getDashboard: () => request<any>('/api/dashboard'),
  listIssues: () => request<any>('/api/issues'),
  getIssue: (id: string) => request<any>(`/api/issues/${id}`),
  reviewIssue: (id: string, body: any) => request<any>(`/api/issues/${id}/review`, { method: 'POST', body: JSON.stringify(body) }),
  exportAuditCsv: () => download('/api/exports/audit.csv', 'audit_export.csv', { method: 'POST' }),
  exportAuditPdf: () => download('/api/exports/audit.pdf', 'audit_export.pdf', { method: 'POST' }),
  getSettings: () => request<any>('/api/settings')
};
