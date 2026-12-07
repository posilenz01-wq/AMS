import { useAuthReadiness } from './contexts/AuthReadinessContext';
import CircularProgress from '@mui/material/CircularProgress';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Typography from '@mui/material/Typography';
import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import routes from './routes';
import { performLogout } from './services/logoutService';

// Create router
const router = createBrowserRouter(routes);

export const AppContent = () => {
  const { isAuthReady, isLoading, error } = useAuthReadiness();

  // Checked before the spinner — a failed sign-in used to show "Loading..." forever
  if (error && !isLoading) {
    return (
      <Box display="flex" flexDirection="column" justifyContent="center" alignItems="center" height="100vh" gap={2}>
        <Typography>We couldn't sign you in. Please log in again.</Typography>
        <Button variant="contained" onClick={() => performLogout()}>
          Log in again
        </Button>
      </Box>
    );
  }

  if (isLoading || !isAuthReady) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" height="100vh">
        <CircularProgress />
        < Box m={2}>Loading...</Box>
      </Box>
    );
  }

  return <RouterProvider router={router} />;
};
