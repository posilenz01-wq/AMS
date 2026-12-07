import React from 'react';
import { Box, Typography, Breadcrumbs, Link } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { Home as HomeIcon, Map as FloorPlanIcon } from '@mui/icons-material';
import { FloorPlanList } from '../../components/floorPlans';

const InteractiveFloorPlanPage: React.FC = () => {
  return (
    <Box sx={{ p: 3 }}>
      {/* Breadcrumbs */}
      <Breadcrumbs aria-label="breadcrumb" sx={{ mb: 3 }}>
        <Link
          component={RouterLink}
          to="/dashboard"
          color="inherit"
          sx={{ display: 'flex', alignItems: 'center' }}
        >
          <HomeIcon sx={{ mr: 0.5 }} fontSize="inherit" />
          Dashboard
        </Link>
        <Typography
          color="text.primary"
          sx={{ display: 'flex', alignItems: 'center' }}
        >
          <FloorPlanIcon sx={{ mr: 0.5 }} fontSize="inherit" />
          Interactive Floor Plans
        </Typography>
      </Breadcrumbs>

      {/* Page Title */}
      <Typography variant="h4" component="h1" gutterBottom>
        Interactive Floor Plans
      </Typography>
      <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
        View and interact with your floor plans. Click on any floor plan to open the interactive viewer with asset positioning and polygon management features.
      </Typography>

      {/* Floor Plan List Component */}
      <FloorPlanList />
    </Box>
  );
};

export default InteractiveFloorPlanPage;