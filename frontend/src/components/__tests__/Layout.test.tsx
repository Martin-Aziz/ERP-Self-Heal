import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import Layout from '../Layout';

vi.mock('@auth0/auth0-react');

describe('Layout', () => {
  it('shows login button when not authenticated', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: false,
      loginWithRedirect: vi.fn(),
    });

    render(
      <BrowserRouter>
        <Layout>
          <div>Test Content</div>
        </Layout>
      </BrowserRouter>
    );

    const loginButton = screen.getByText(/login/i);
    expect(loginButton).toBeInTheDocument();
  });

  it('shows logout button when authenticated', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      user: { email: 'test@example.com' },
      logout: vi.fn(),
    });

    render(
      <BrowserRouter>
        <Layout>
          <div>Test Content</div>
        </Layout>
      </BrowserRouter>
    );

    const logoutButton = screen.getByText(/logout/i);
    expect(logoutButton).toBeInTheDocument();
    expect(screen.getByText('test@example.com')).toBeInTheDocument();
  });

  it('calls loginWithRedirect when login button clicked', () => {
    const loginWithRedirect = vi.fn();
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: false,
      loginWithRedirect,
    });

    render(
      <BrowserRouter>
        <Layout>
          <div>Test Content</div>
        </Layout>
      </BrowserRouter>
    );

    const loginButton = screen.getByText(/login/i);
    fireEvent.click(loginButton);

    expect(loginWithRedirect).toHaveBeenCalled();
  });

  it('calls logout when logout button clicked', () => {
    const logout = vi.fn();
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      user: { email: 'test@example.com' },
      logout,
    });

    render(
      <BrowserRouter>
        <Layout>
          <div>Test Content</div>
        </Layout>
      </BrowserRouter>
    );

    const logoutButton = screen.getByText(/logout/i);
    fireEvent.click(logoutButton);

    expect(logout).toHaveBeenCalledWith({
      logoutParams: { returnTo: window.location.origin },
    });
  });

  it('renders navigation links', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      user: { email: 'test@example.com' },
      logout: vi.fn(),
    });

    render(
      <BrowserRouter>
        <Layout>
          <div>Test Content</div>
        </Layout>
      </BrowserRouter>
    );

    expect(screen.getByText(/dashboard/i)).toBeInTheDocument();
    expect(screen.getByText(/issues/i)).toBeInTheDocument();
    expect(screen.getByText(/audit export/i)).toBeInTheDocument();
    expect(screen.getByText(/settings/i)).toBeInTheDocument();
  });

  it('renders children content', () => {
    (useAuth0 as any).mockReturnValue({
      isAuthenticated: true,
      user: { email: 'test@example.com' },
      logout: vi.fn(),
    });

    render(
      <BrowserRouter>
        <Layout>
          <div>Test Content Here</div>
        </Layout>
      </BrowserRouter>
    );

    expect(screen.getByText('Test Content Here')).toBeInTheDocument();
  });
});
