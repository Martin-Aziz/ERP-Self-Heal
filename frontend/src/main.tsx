// Entry point. Keeps the app bootstrap small and predictable.
import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import App from './App';
import './styles.css';
import { Auth0ProviderWrapper } from './auth/Auth0ProviderWrapper';
import { setTokenProvider } from './api/client';

function AppWithAuth() {
  const { getAccessTokenSilently } = useAuth0();

  // Set the token provider for API client
  React.useEffect(() => {
    setTokenProvider(getAccessTokenSilently);
  }, [getAccessTokenSilently]);

  return <App />;
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Auth0ProviderWrapper>
        <AppWithAuth />
      </Auth0ProviderWrapper>
    </BrowserRouter>
  </React.StrictMode>
);
