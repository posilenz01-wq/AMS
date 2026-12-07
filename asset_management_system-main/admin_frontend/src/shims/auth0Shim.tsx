/**
 * Authentik build compatibility shim for @auth0/auth0-react.
 *
 * This file is substituted for @auth0/auth0-react via a Vite alias when
 * VITE_AUTH_PROVIDER=authentik. Every call-site that does:
 *   import { useAuth0, Auth0Provider } from '@auth0/auth0-react'
 * automatically receives these implementations without any code change.
 *
 * useAuth0() is mapped to react-oidc-context's useAuth() so that all
 * existing components work correctly with the Authentik OIDC session.
 */
import React, { ReactNode } from 'react';
import { useAuth } from 'react-oidc-context';
import { getStoredAccessToken } from '../utils/auth0Utils';

/** Auth0 useAuth0 compatibility — backed by react-oidc-context */
export function useAuth0() {
  const auth = useAuth();

  return {
    isAuthenticated: auth.isAuthenticated,
    user: auth.user?.profile ?? undefined,
    isLoading: auth.isLoading,
    error: auth.error,

    // loginWithRedirect → signinRedirect (state is preserved)
    loginWithRedirect: (options?: { appState?: { returnTo?: string } }) =>
      auth.signinRedirect({ state: options?.appState }),

    // logout → remove local session + Authentik end_session
    // (signoutRedirect() removes the user itself, after reading id_token_hint —
    // don't call removeUser() first or the end_session request loses the hint)
    logout: (_options?: unknown) => {
      auth.signoutRedirect();
    },

    // For API calls: return the extended JWT issued by the backend
    // (validated by ExtendedTokenAuthentication, not the raw Authentik token)
    getAccessTokenSilently: async (_options?: unknown): Promise<string> =>
      getStoredAccessToken() || '',

    // id_token claims: expose OIDC profile as-is
    getIdTokenClaims: async () => auth.user?.profile as unknown,
  };
}

/**
 * Auth0Provider shim — a transparent wrapper.
 * In the Authentik build, AuthentikProvider is already wrapping the tree
 * via AuthProvider, so this component is either never rendered (dead code
 * after the AUTH_PROVIDER build-time constant evaluation) or just a no-op.
 */
export function Auth0Provider({ children }: { children: ReactNode }) {
  return <>{children}</>;
}

// Re-export types/stubs expected by consumers
export type Auth0ContextInterface = ReturnType<typeof useAuth0>;
export const withAuth0 = () => { throw new Error('withAuth0 is not supported in Authentik mode'); };
