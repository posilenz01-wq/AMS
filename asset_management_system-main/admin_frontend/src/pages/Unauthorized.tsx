import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Box, Typography, Button, Container } from '@mui/material';
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutline';
import useAuth from '../../src/hooks/useAuth';

const Unauthorized: React.FC = () => {
  const { user, logout } = useAuth();
    const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);
    const open = Boolean(anchorEl);
  

  const handleClose = () => {
    setAnchorEl(null);
  };
   
 const handleLogout = () => {
    handleClose();
    logout();
  };

  return (
    <Container maxWidth="md">
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          minHeight: '80vh',
          textAlign: 'center',
          py: 4,
        }}
      >
        <ErrorOutlineIcon sx={{ fontSize: 80, color: 'error.main', mb: 2 }} />
        
        <Typography variant="h3" component="h1" gutterBottom>
          Access Denied
        </Typography>
        
        <Typography variant="h5" component="h2" gutterBottom>
          You don't have permission to access this page.
        </Typography>
        
        <Typography variant="body1" color="text.secondary" paragraph sx={{ maxWidth: 600, mb: 4 }}>
          This area is restricted to authorized users only. If you believe you should have access,
          please contact your system administrator.
        </Typography>
        
        <Button 
          onClick={handleLogout}
          variant="contained" 
          color="primary" 
          size="large"
        >
          Go to Login
        </Button>
      </Box>
    </Container>
  );
};

export default Unauthorized;

