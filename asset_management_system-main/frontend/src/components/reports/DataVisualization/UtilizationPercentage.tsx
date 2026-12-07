import React from 'react';
import { Box, Typography, LinearProgress, Tooltip } from '@mui/material';

export interface UtilizationPercentageProps {
  value: number;
}

const UtilizationPercentage: React.FC<UtilizationPercentageProps> = ({ value }) => {
  // Determine color based on utilization percentage
  const getColor = (percentage: number) => {
    if (percentage < 30) return '#f44336'; // Red for low utilization
    if (percentage < 70) return '#ff9800'; // Orange for medium utilization
    return '#4caf50'; // Green for high utilization
  };

  const color = getColor(value);

  return (
    <Tooltip title={`${value}% utilization`} arrow>
      <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
        <Box sx={{ width: '100%', mr: 1 }}>
          <LinearProgress
            variant="determinate"
            value={value}
            sx={{
              height: 10,
              borderRadius: 5,
              backgroundColor: 'rgba(0, 0, 0, 0.1)',
              '& .MuiLinearProgress-bar': {
                backgroundColor: color,
                borderRadius: 5,
              },
            }}
          />
        </Box>
        <Box sx={{ minWidth: 35 }}>
          <Typography variant="body2" color="text.secondary">{`${Math.round(value)}%`}</Typography>
        </Box>
      </Box>
    </Tooltip>
  );
};

export default UtilizationPercentage;