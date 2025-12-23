// Layout exists to keep navigation consistent across screens.
import React from 'react';
import { NavLink } from 'react-router-dom';

export default function Layout({ children }: { children: React.ReactNode }) {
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
        </div>
      </div>
      <main className="container">{children}</main>
    </>
  );
}
