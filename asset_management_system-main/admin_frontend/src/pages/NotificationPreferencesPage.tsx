import { Box, Breadcrumbs, Container, Link, Typography } from '@mui/material';
import React from 'react';
import { Link as RouterLink } from 'react-router-dom';
import NotificationPreferences from '../components/notifications/NotificationPreferences';

const NotificationPreferencesPage: React.FC = () => {
  return (
    <Container maxWidth="lg">
      <Box sx={{ py: 3 }}>
        <Breadcrumbs aria-label="breadcrumb" sx={{ mb: 2 }}>
          <Link component={RouterLink} to="/" color="inherit">
            Dashboard
          </Link>
          <Typography color="text.primary">Notification Preferences</Typography>
        </Breadcrumbs>
        
        <NotificationPreferences />
      </Box>
    </Container>
  );
};

export default NotificationPreferencesPage;