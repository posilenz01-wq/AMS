/**
 * Deployment-mode helpers for the admin portal.
 *
 * The portal is built per-deployment; the auth provider chosen at build time is
 * the reliable proxy for cloud-vs-on-prem:
 *   - VITE_AUTH_PROVIDER=authentik  → on-prem  (HashiCorp Vault / Authentik / MinIO)
 *   - anything else (default auth0) → cloud     (Azure Key Vault / Auth0)
 *
 * Kept as a build-time constant so components can branch synchronously (no
 * loading state / flicker). The backend `environment/info/` endpoint remains the
 * runtime source of truth used by the Global Configuration → Environment panel.
 */
export const IS_ONPREM: boolean =
  (import.meta.env.VITE_AUTH_PROVIDER ?? '').toLowerCase() === 'authentik';

/** Per-tenant CloudProvider value the backend expects for this deployment. */
export const DEFAULT_INFRA_PROVIDER: string = IS_ONPREM ? 'onpremise' : 'azure';
