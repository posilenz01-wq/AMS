import React, { useEffect, useRef } from 'react';
import { Box, CircularProgress, Typography } from '@mui/material';
import useAuth from '../hooks/useAuth';

/**
 * Dedicated /logout route so hitting the URL directly (bookmark, link, etc.)
 * triggers the same provider logout as the Header menu — for Authentik this
 * ends the SSO session via signoutRedirect(), not just the local app session.
 */
const Logout: React.FC = () => {
  const { logout } = useAuth();
  const hasCalledRef = useRef(false);

  useEffect(() => {
    if (hasCalledRef.current) return;
    hasCalledRef.current = true;
    logout();
  }, [logout]);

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
        Signing out…
      </Typography>
    </Box>
  );
};

export default Logout;
