import { useEffect } from 'react';
import { Box, Container, Paper } from '@mui/material';
import InvitationHandler from '../../components/auth/InvitationHandler';

const InvitationPage = () => {
  // Set page title
  useEffect(() => {
    document.title = 'Complete Your Invitation - Asset Management System';
  }, []);

  return (
    <Container maxWidth="sm" sx={{ mt: 8, mb: 8 }}>
      <Paper elevation={3} sx={{ p: 4, borderRadius: 2 }}>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <InvitationHandler />
        </Box>
      </Paper>
    </Container>
  );
};

export default InvitationPage;