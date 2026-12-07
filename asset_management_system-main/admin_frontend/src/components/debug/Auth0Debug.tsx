import React, { useState, useEffect } from 'react';
import { useAuth0 } from '@auth0/auth0-react';
import { Box, Typography, Paper, CircularProgress } from '@mui/material';
import { getUsersRoles, Role } from '../../utils/getUsersRoles';
import useAuth0Role from '../../hooks/useAuth0Role';

/**
 * Debug component to display Auth0 user information
 * This is a temporary component to help debug Auth0 role issues
 */
const Auth0Debug: React.FC = () => {
  const { user, isAuthenticated, getIdTokenClaims } = useAuth0();
  const { role, roles, isLoading } = useAuth0Role();
  const [claims, setClaims] = useState<Record<string, unknown> | null>(null);
  const [directRoles, setDirectRoles] = useState<Role[]>([]);
  const [fetchingRoles, setFetchingRoles] = useState<boolean>(false);

  useEffect(() => {
    const fetchClaims = async () => {
      if (isAuthenticated) {
        try {
          const tokenClaims = await getIdTokenClaims();
          if (tokenClaims) {
            setClaims(tokenClaims as Record<string, unknown>);
          }
        } catch (error) {
          console.error('Error fetching token claims:', error);
        }
      }
    };

    fetchClaims();
  }, [isAuthenticated, getIdTokenClaims]);

  useEffect(() => {
    const fetchDirectRoles = async () => {
      if (isAuthenticated && user) {
        setFetchingRoles(true);
        try {
          const fetchedRoles = await getUsersRoles(user);
          setDirectRoles(fetchedRoles);
        } catch (error) {
          console.error('Error fetching roles directly:', error);
        } finally {
          setFetchingRoles(false);
        }
      }
    };

    fetchDirectRoles();
  }, [isAuthenticated, user]);

  if (!isAuthenticated || !user) {
    return <Typography>Not authenticated</Typography>;
  }

  // Get the Auth0 domain from environment variables
  const domain = import.meta.env.VITE_AUTH0_DOMAIN;

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>Auth0 Debug Information</Typography>
      
      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" gutterBottom>Auth0 Configuration</Typography>
        <Typography variant="body1" gutterBottom>
          <strong>Auth0 Domain:</strong> {domain || 'Not set'}
        </Typography>
        <Typography variant="body1" gutterBottom>
          <strong>Current Role:</strong> {isLoading ? 'Loading...' : role}
        </Typography>
      </Paper>
      
      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" gutterBottom>User Roles from Auth0</Typography>
        {isLoading ? (
          <CircularProgress size={24} />
        ) : (
          <>
            <Typography variant="body1" gutterBottom>
              <strong>Roles from useAuth0Role hook:</strong>
            </Typography>
            {roles.length > 0 ? (
              <ul>
                {roles.map((role, index) => (
                  <li key={index}>
                    <strong>{role.name}</strong> ({role.id})
                    {role.description && <div>{role.description}</div>}
                  </li>
                ))}
              </ul>
            ) : (
              <Typography variant="body2" color="text.secondary">No roles found</Typography>
            )}
            
            <Typography variant="body1" gutterBottom sx={{ mt: 2 }}>
              <strong>Roles from direct API call:</strong>
            </Typography>
            {fetchingRoles ? (
              <CircularProgress size={24} />
            ) : directRoles.length > 0 ? (
              <ul>
                {directRoles.map((role, index) => (
                  <li key={index}>
                    <strong>{role.name}</strong> ({role.id})
                    {role.description && <div>{role.description}</div>}
                  </li>
                ))}
              </ul>
            ) : (
              <Typography variant="body2" color="text.secondary">No roles found</Typography>
            )}
          </>
        )}
      </Paper>
      
      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" gutterBottom>User Object</Typography>
        <pre style={{ overflow: 'auto', maxHeight: '300px' }}>
          {JSON.stringify(user, null, 2)}
        </pre>
      </Paper>
      
      {claims && (
        <Paper sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>ID Token Claims</Typography>
          <pre style={{ overflow: 'auto', maxHeight: '300px' }}>
            {JSON.stringify(claims, null, 2)}
          </pre>
        </Paper>
      )}
    </Box>
  );
};

export default Auth0Debug;