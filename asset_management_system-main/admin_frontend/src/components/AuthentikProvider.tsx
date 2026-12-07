import React, { ReactNode } from 'react';
import { AuthProvider as OidcAuthProvider } from 'react-oidc-context';
import { WebStorageStateStore } from 'oidc-client-ts';

interface AuthentikProviderProps {
  children: ReactNode;
}

const AuthentikProvider: React.FC<AuthentikProviderProps> = ({ children }) => {
  const authority = import.meta.env.VITE_AUTHENTIK_AUTHORITY || '';
  const clientId = import.meta.env.VITE_AUTHENTIK_CLIENT_ID || '';
  // Fallbacks include '/admin' — this app is only ever served under that path
  // (vite.config.ts base: '/admin/', App.tsx basename: '/admin', and the
  // ingress-onprem.yaml admin-frontend-ingress path: '/admin' rule all agree).
  const redirectUri =
    import.meta.env.VITE_AUTHENTIK_REDIRECT_URI ||
    `${window.location.origin}/admin/callback`;
  const silentRedirectUri =
    import.meta.env.VITE_AUTHENTIK_SILENT_REDIRECT_URI ||
    `${window.location.origin}/admin/silent-renew.html`;
  const postLogoutRedirectUri =
    import.meta.env.VITE_AUTHENTIK_POST_LOGOUT_REDIRECT_URI ||
    `${window.location.origin}/admin/`;
  const scope =
    import.meta.env.VITE_AUTHENTIK_SCOPE ||
    'openid email profile offline_access ams_claims';

  if (!authority || !clientId) {
    console.warn('[AuthentikProvider] VITE_AUTHENTIK_AUTHORITY or VITE_AUTHENTIK_CLIENT_ID is not set');
  }

  return (
    <OidcAuthProvider
      authority={authority}
      client_id={clientId}
      redirect_uri={redirectUri}
      silent_redirect_uri={silentRedirectUri}
      post_logout_redirect_uri={postLogoutRedirectUri}
      scope={scope}
      response_type="code"
      // PKCE S256 is the default in oidc-client-ts; no extra config needed
      // Authentik's authority is a different origin from this app, so the default
      // 'same-origin' fetch credentials mode drops Authentik's session cookie on the
      // token-endpoint POST — breaking the ams-current-org claim, which reads that
      // session server-side. 'include' sends it cross-origin instead.
      fetchRequestCredentials="include"
      userStore={new WebStorageStateStore({ store: window.localStorage })}
      automaticSilentRenew={true}
      // Without a bound, a persistently failing silent renew (e.g. the hidden
      // iframe never getting a response) retries every 5s forever and never
      // surfaces via auth.error — cap it so a real failure becomes visible.
      maxSilentRenewTimeoutRetries={3}
      // Default is 10s. In dev mode the hidden iframe loads silent-renew.html
      // through Vite's transform pipeline (module resolution + HMR client),
      // which adds latency a production build wouldn't have — occasionally
      // enough to trip the default timeout and surface a false "IFrame timed
      // out without a response" error even though Authentik itself is fine.
      silentRequestTimeoutInSeconds={20}
      // After Authentik redirects back with ?code=&state=, clean the URL
      onSigninCallback={() => {
        window.history.replaceState({}, document.title, window.location.pathname);
      }}
    >
      {children}
    </OidcAuthProvider>
  );
};

export default AuthentikProvider;
