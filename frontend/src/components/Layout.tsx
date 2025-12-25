// Layout exists to keep navigation consistent across screens.
import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';

export default function Layout({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, loginWithRedirect, logout, user } = useAuth0();

  return (
    <>
      <div className="topbar">
        <div className="container topbar-inner">
          <div className="brand">ERP-Self-Heal MVP</div>
          <nav className="nav">
            <NavLink to="/dashboard">Dashboard</NavLink>
            <NavLink to="/issues">Issues</NavLink>
            <NavLink to="/exports">Audit Export</NavLink>
            <NavLink to="/settings">Settings</NavLink>
          </nav>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '1rem' }}>
            {isAuthenticated ? (
              <>
                <span style={{ fontSize: '0.9rem', color: '#666' }}>
                  {user?.email}
                </span>
                <button
                  onClick={() => logout({ logoutParams: { returnTo: window.location.origin } })}
                  style={{
                    padding: '0.5rem 1rem',
                    background: '#dc3545',
                    color: 'white',
                    border: 'none',
                    borderRadius: '4px',
                    cursor: 'pointer',
                  }}
                >
                  Logout
                </button>
              </>
            ) : (
              <button
                onClick={() => loginWithRedirect()}
                style={{
                  padding: '0.5rem 1rem',
                  background: '#007bff',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer',
                }}
              >
                Login
              </button>
            )}
          </div>
        </div>
      </div>
      <main className="container">{children}</main>
    </>
  );
}
