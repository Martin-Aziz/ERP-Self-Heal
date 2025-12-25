import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import { ProtectedRoute } from '../ProtectedRoute';

vi.mock('@auth0/auth0-react');

describe('ProtectedRoute', () => {
  it('shows loading state when checking auth', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: false,
      isLoading: true,
    });

    render(
      <BrowserRouter>
        <ProtectedRoute>
          <div>Protected Content</div>
        </ProtectedRoute>
      </BrowserRouter>
    );

    expect(screen.getByText(/loading/i)).toBeInTheDocument();
  });

  it('redirects to login when not authenticated', () => {
    const loginWithRedirect = vi.fn();
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: false,
      isLoading: false,
      loginWithRedirect,
    });

    render(
      <BrowserRouter>
        <ProtectedRoute>
          <div>Protected Content</div>
        </ProtectedRoute>
      </BrowserRouter>
    );

    expect(loginWithRedirect).toHaveBeenCalled();
  });

  it('renders children when authenticated', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      isLoading: false,
      user: { email: 'test@example.com' },
    });

    render(
      <BrowserRouter>
        <ProtectedRoute>
          <div>Protected Content</div>
        </ProtectedRoute>
      </BrowserRouter>
    );

    expect(screen.getByText('Protected Content')).toBeInTheDocument();
  });

  it('blocks access when user lacks required role', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      isLoading: false,
      user: {
        email: 'test@example.com',
        'https://erp-self-heal-api/roles': ['viewer'],
      },
    });

    render(
      <BrowserRouter>
        <ProtectedRoute requiredRole="admin">
          <div>Admin Content</div>
        </ProtectedRoute>
      </BrowserRouter>
    );

    expect(screen.getByText(/access denied/i)).toBeInTheDocument();
    expect(screen.queryByText('Admin Content')).not.toBeInTheDocument();
  });

  it('allows access when user has required role', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      isLoading: false,
      user: {
        email: 'admin@example.com',
        'https://erp-self-heal-api/roles': ['admin'],
      },
    });

    render(
      <BrowserRouter>
        <ProtectedRoute requiredRole="admin">
          <div>Admin Content</div>
        </ProtectedRoute>
      </BrowserRouter>
    );

    expect(screen.getByText('Admin Content')).toBeInTheDocument();
  });
});
