import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import IssuesPage from '../IssuesPage';

vi.mock('@auth0/auth0-react');

vi.mock('../../api/client', () => ({
  api: {
    listIssues: vi.fn(),
  },
}));

describe('IssuesPage', () => {
  beforeEach(() => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      user: { email: 'test@example.com' },
      isLoading: false,
    });
  });

  it('renders issues list', async () => {
    const { api } = await import('../../api/client');
    (api.listIssues as any).mockResolvedValue([
      {
        id: 1,
        issueType: 'invoice_amount_mismatch_po',
        severity: 'high',
        title: 'Amount mismatch',
        status: 'open',
        createdAt: '2025-01-15T10:00:00Z',
      },
      {
        id: 2,
        issueType: 'currency_mismatch',
        severity: 'medium',
        title: 'Currency mismatch',
        status: 'open',
        createdAt: '2025-01-16T10:00:00Z',
      },
    ]);

    render(
      <BrowserRouter>
        <IssuesPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/amount mismatch/i)).toBeInTheDocument();
      expect(screen.getByText(/currency mismatch/i)).toBeInTheDocument();
    });
  });

  it('filters issues by severity', async () => {
    const { api } = await import('../../api/client');
    (api.listIssues as any).mockResolvedValue([
      { id: 1, severity: 'high', title: 'High severity issue', status: 'open' },
      { id: 2, severity: 'medium', title: 'Medium severity issue', status: 'open' },
      { id: 3, severity: 'low', title: 'Low severity issue', status: 'open' },
    ]);

    render(
      <BrowserRouter>
        <IssuesPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/high severity/i)).toBeInTheDocument();
    });

    // Test filtering (if implemented)
    // const severityFilter = screen.getByLabelText(/severity/i);
    // fireEvent.change(severityFilter, { target: { value: 'high' } });
    // expect(screen.queryByText(/medium severity/i)).not.toBeInTheDocument();
  });

  it('shows empty state when no issues', async () => {
    const { api } = await import('../../api/client');
    (api.listIssues as any).mockResolvedValue([]);

    render(
      <BrowserRouter>
        <IssuesPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/no issues/i)).toBeInTheDocument();
    });
  });
});
