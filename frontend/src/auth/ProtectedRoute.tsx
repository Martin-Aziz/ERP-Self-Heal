import { useAuth0 } from '@auth0/auth0-react';
import { Navigate, useLocation } from 'react-router-dom';
import { ReactNode } from 'react';

interface ProtectedRouteProps {
  children: ReactNode;
  requiredRole?: string;
}

export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps) {
  const { isAuthenticated, isLoading, loginWithRedirect, user } = useAuth0();
  const location = useLocation();

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <div>Loading...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    // Redirect to Auth0 login
    loginWithRedirect({
      appState: { returnTo: location.pathname },
    });
    return null;
  }

  // Check role if required
  if (requiredRole) {
    const userRoles = (user as any)?.[`${import.meta.env.VITE_AUTH0_AUDIENCE}/roles`] || [];
    
    if (!userRoles.includes(requiredRole)) {
      return (
        <div style={{ padding: '2rem', textAlign: 'center' }}>
          <h2>Access Denied</h2>
          <p>You do not have the required role ({requiredRole}) to access this page.</p>
        </div>
      );
    }
  }

  return <>{children}</>;
}
