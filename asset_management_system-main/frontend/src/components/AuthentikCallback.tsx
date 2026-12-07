import React, { useEffect } from 'react';
import { useAuth } from 'react-oidc-context';
import { useNavigate } from 'react-router-dom';
import { Box, CircularProgress, Typography } from '@mui/material';

/**
 * Handles the Authentik OIDC authorization code callback.
 * react-oidc-context processes the ?code=&state= params automatically
 * once this component mounts inside the AuthProvider tree.
 * After exchange completes, we navigate to root to trigger post-login logic.
 */
const AuthentikCallback: React.FC = () => {
  const auth = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (!auth.isLoading) {
      if (auth.error) {
        console.error('[AuthentikCallback] Auth error:', auth.error);
      }
      // Navigate to root — AuthReadinessContext (Authentik path) handles post-login routing
      navigate('/', { replace: true });
    }
  }, [auth.isLoading, auth.error, navigate]);

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        width: '100vw',
      }}
    >
      <CircularProgress size={30} sx={{ mb: 1 }} />
      <Typography variant="body1" color="text.secondary">
        Completing sign-in…
      </Typography>
    </Box>
  );
};

export default AuthentikCallback;
