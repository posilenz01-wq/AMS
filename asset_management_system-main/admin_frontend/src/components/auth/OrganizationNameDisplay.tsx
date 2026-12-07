import React from 'react';
import { Box, Typography, Paper } from '@mui/material';
import BusinessIcon from '@mui/icons-material/Business';

interface OrganizationNameDisplayProps {
  value: string;
}

const OrganizationNameDisplay: React.FC<OrganizationNameDisplayProps> = ({ value }) => {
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
        <BusinessIcon sx={{ mr: 1, color: 'primary.main' }} />
        <Box>
          <Typography variant="caption" color="text.secondary">
            Organization
          </Typography>
          <Typography variant="body1" sx={{ fontWeight: 'medium' }}>
            {value}
          </Typography>
        </Box>
      </Box>
    </Paper>
  );
};

export default OrganizationNameDisplay;