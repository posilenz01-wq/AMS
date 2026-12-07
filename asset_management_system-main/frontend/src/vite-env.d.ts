/// <reference types="vite/client" />

interface ImportMetaEnv {
  // Auth provider selection — 'auth0' (default) or 'authentik'
  readonly VITE_AUTH_PROVIDER: string;

  // Auth0 variables (used when VITE_AUTH_PROVIDER=auth0)
  readonly VITE_AUTH0_DOMAIN: string;
  readonly VITE_AUTH0_CLIENT_ID: string;
  readonly VITE_AUTH0_AUDIENCE: string;
  readonly VITE_AUTH0_REDIRECT_URI: string;
  readonly VITE_AUTH0_SCOPE: string;

  // Authentik variables (used when VITE_AUTH_PROVIDER=authentik)
  readonly VITE_AUTHENTIK_AUTHORITY: string;
  readonly VITE_AUTHENTIK_CLIENT_ID: string;
  readonly VITE_AUTHENTIK_REDIRECT_URI: string;
  readonly VITE_AUTHENTIK_SILENT_REDIRECT_URI: string;
  readonly VITE_AUTHENTIK_SCOPE: string;

  // API
  readonly VITE_API_URL: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
