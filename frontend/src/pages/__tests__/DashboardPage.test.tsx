import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import DashboardPage from '../DashboardPage';

// Mock Auth0
vi.mock('@auth0/auth0-react');

// Mock API client
vi.mock('../../api/client', () => ({
  api: {
    getDashboard: vi.fn(),
    ingestSample: vi.fn(),
  },
}));

describe('DashboardPage', () => {
  beforeEach(() => {
    // Mock authenticated user
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      user: { email: 'test@example.com' },
      isLoading: false,
    });
  });

  it('renders dashboard title', async () => {
    const { api } = await import('../../api/client');
    (api.getDashboard as any).mockResolvedValue({
      kpis: {
        openIssues: 10,
        estimatedHoursSaved: 15.5,
        estimatedCostAvoided: 1162.50,
      },
      trend: [],
      recentIssues: [],
    });

    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/dashboard/i)).toBeInTheDocument();
    });
  });

  it('displays KPIs correctly', async () => {
    const { api } = await import('../../api/client');
    (api.getDashboard as any).mockResolvedValue({
      kpis: {
        openIssues: 10,
        estimatedHoursSaved: 15.5,
        estimatedCostAvoided: 1162.50,
      },
      trend: [],
      recentIssues: [],
    });

    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('10')).toBeInTheDocument(); // open issues
      expect(screen.getByText(/15\.5/)).toBeInTheDocument(); // hours saved
      expect(screen.getByText(/1,?162\.50/)).toBeInTheDocument(); // cost avoided
    });
  });

  it('handles ingest sample button click', async () => {
    const { api } = await import('../../api/client');
    (api.getDashboard as any).mockResolvedValue({
      kpis: { openIssues: 0, estimatedHoursSaved: 0, estimatedCostAvoided: 0 },
      trend: [],
      recentIssues: [],
    });
    (api.ingestSample as any).mockResolvedValue({ status: 'ok' });

    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      const button = screen.getByText(/ingest sample/i);
      expect(button).toBeInTheDocument();
    });

    const button = screen.getByText(/ingest sample/i);
    fireEvent.click(button);

    await waitFor(() => {
      expect(api.ingestSample).toHaveBeenCalled();
    });
  });

  it('shows loading state', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: false,
      isLoading: true,
    });

    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    expect(screen.getByText(/loading/i)).toBeInTheDocument();
  });

  it('handles API errors gracefully', async () => {
    const { api } = await import('../../api/client');
    (api.getDashboard as any).mockRejectedValue(new Error('API Error'));

    render(
      <BrowserRouter>
        <DashboardPage />
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/error/i)).toBeInTheDocument();
    });
  });
});
