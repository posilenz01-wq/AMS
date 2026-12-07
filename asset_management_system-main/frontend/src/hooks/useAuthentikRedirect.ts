import { useEffect, useState, useRef, useCallback, useMemo } from 'react';
import { useAuth } from 'react-oidc-context';
import { useNavigate, useLocation } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { loginSuccess, setPermissions, User } from '../store/slices/authSlice';
import { getUsersRolesAndPermissions } from '../utils/getUsersRoles';
import {
  getUserProfileWithAccessToken,
  setExtendedToken,
  resetAppAuthService,
  hasValidExtendedToken,
  setTokenProvider,
} from '../services/appAuthService';
import { storeAccessToken, clearStoredAccessToken } from '../utils/auth0Utils';
import { STORAGE_KEYS } from '../utils/storageKeys';

/**
 * Authentik equivalent of useAuth0Redirect for the tenant portal.
 * Uses react-oidc-context instead of @auth0/auth0-react.
 * Returns the same shape as useAuth0Redirect for drop-in use in useAuth.ts.
 *
 * Key difference from admin portal: org context comes from `current_org_slug` /
 * `current_org_pk` claims in the Authentik token, not from namespace-prefixed claims.
 * The backend returns company info in the extended JWT from /users/auth0/me/.
 */
const useAuthentikRedirect = (forceUpdate = false) => {
  const auth = useAuth(); // react-oidc-context
  const navigate = useNavigate();
  const location = useLocation();
  const dispatch = useDispatch();
  const [isRedirecting, setIsRedirecting] = useState(false);
  const hasRedirectedRef = useRef(false);

  const isAuthenticated = auth.isAuthenticated;
  const isLoading = auth.isLoading;
  const user = auth.user;

  // Consumers (Header, audit pages) read user.name / user.email / user.sub the
  // way Auth0's flat user object exposes them, but oidc-client-ts keeps the
  // claims under user.profile — expose them flat. Authentik's full name can be
  // blank, so fall back to the username / email.
  const profileUser = useMemo(
    () =>
      user
        ? {
            ...user.profile,
            name:
              user.profile.name ||
              user.profile.preferred_username ||
              user.profile.email,
          }
        : undefined,
    [user]
  );

  // Register Authentik's silent renew as the global token provider
  useEffect(() => {
    if (isAuthenticated && user) {
      setTokenProvider(async () => {
        try {
          const freshUser = await auth.signinSilent();
          return freshUser?.access_token || user.access_token || '';
        } catch {
          return user.access_token || '';
        }
      });
    }
  }, [isAuthenticated, user]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const handleAuthentication = async () => {
      if (isRedirecting || hasRedirectedRef.current) return;
      if (location.pathname === '/callback') return;
      if (location.pathname.startsWith('/workflow-approval/')) return;
      if (!isAuthenticated || !user) return;

      try {
        setIsRedirecting(true);

        const authentikToken = user.access_token;
        if (!authentikToken) throw new Error('No Authentik access token');

        const userProfileResponse = await getUserProfileWithAccessToken(authentikToken);
        if (!userProfileResponse) throw new Error('Failed to get user profile');

        const extendedAccessToken = userProfileResponse.access_token;
        if (!extendedAccessToken) throw new Error('Extended access token not found');

        storeAccessToken(extendedAccessToken);
        setExtendedToken(extendedAccessToken);

        const { roles, permissions } = getUsersRolesAndPermissions(extendedAccessToken);
        const userRole =
          !roles || roles.length === 0 ? 'user' : roles[0].name;

        dispatch(setPermissions(permissions));

        const appUser: User = {
          id: user.profile.sub,
          username:
            (user.profile.preferred_username as string | undefined) ||
            user.profile.email ||
            '',
          email: user.profile.email || '',
          role: userRole,
          firstName: user.profile.given_name as string | undefined,
          lastName: user.profile.family_name as string | undefined,
          companyId: userProfileResponse.user?.company,
        };

        dispatch(
          loginSuccess({
            user: appUser,
            accessToken: extendedAccessToken,
            companyId: userProfileResponse.user?.company,
          })
        );

        hasRedirectedRef.current = true;

        if (location.pathname === '/') {
          navigate('/dashboard', { replace: true });
        }
      } catch (error) {
        console.error('[useAuthentikRedirect] Auth error:', error);
        // Stop retrying on every re-render after a failure — without this, the
        // `isAuthenticated && !hasValidExtendedToken()` trigger below re-fires
        // handleAuthentication() every time isRedirecting flips back to false,
        // hammering the backend in a tight loop until the tab is closed.
        hasRedirectedRef.current = true;
        if (location.pathname === '/') {
          navigate('/dashboard', { replace: true });
        }
      } finally {
        setIsRedirecting(false);
      }
    };

    if (
      (location.pathname === '/' && !hasRedirectedRef.current) ||
      (forceUpdate && location.pathname === '/') ||
      (isAuthenticated && !hasValidExtendedToken())
    ) {
      handleAuthentication();
    }
  }, [isAuthenticated, user, dispatch, navigate, location, isRedirecting, forceUpdate]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleLogout = useCallback(() => {
    clearStoredAccessToken();
    resetAppAuthService();
    // signoutRedirect() reads the id_token and removes the user itself, in that
    // order — removing the user first here would strip id_token_hint from the
    // end_session request, so Authentik can't silently end the SSO session.
    auth.signoutRedirect();
  }, [auth]);

  const signinRedirect = useCallback(
    (returnTo?: string) => {
      auth.signinRedirect({ state: { returnTo } });
    },
    [auth]
  );

  const getToken = async (): Promise<string> => {
    if (!isAuthenticated || !user) throw new Error('User is not authenticated');
    if (hasValidExtendedToken()) {
      return localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN) || '';
    }
    const authentikToken = user.access_token;
    const response = await getUserProfileWithAccessToken(authentikToken, true);
    if (!response?.access_token) throw new Error('Failed to refresh extended token');
    storeAccessToken(response.access_token);
    setExtendedToken(response.access_token);
    return response.access_token;
  };

  const updateProfile = async (userData: Partial<User>): Promise<User> => {
    if (!isAuthenticated) throw new Error('User is not authenticated');
    const token = await getToken();
    const { default: authService } = await import('../services/authService');
    return authService.updateProfile(userData, () => Promise.resolve(token));
  };

  return {
    isAuthenticated,
    isLoading: isLoading || isRedirecting,
    error: auth.error || null,
    user: profileUser,
    isRedirecting,
    logout: handleLogout,
    signinRedirect,
    getUserProfile: async () => {
      if (isAuthenticated && user) {
        const token = await getToken();
        return getUserProfileWithAccessToken(token);
      }
      return null;
    },
    getToken,
    updateProfile,
  };
};

export default useAuthentikRedirect;
