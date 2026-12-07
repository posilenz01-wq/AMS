import React from 'react';
import { Box, Typography, Paper } from '@mui/material';
import EmailIcon from '@mui/icons-material/Email';

interface UserEmailDisplayProps {
  value: string;
}

const UserEmailDisplay: React.FC<UserEmailDisplayProps> = ({ value }) => {
  return (
    <Paper 
      elevation={0} 
      sx={{ 
        p: 2, 
        mb: 3, 
        backgroundColor: 'rgba(0, 0, 0, 0.03)',
        borderRadius: 1
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center' }}>
        <EmailIcon sx={{ mr: 1, color: 'primary.main' }} />
        <Box>
          <Typography variant="caption" color="text.secondary">
            Your Email
          </Typography>
          <Typography variant="body1" sx={{ fontWeight: 'medium' }}>
            {value}
          </Typography>
        </Box>
      </Box>
    </Paper>
  );
};

export default UserEmailDisplay;