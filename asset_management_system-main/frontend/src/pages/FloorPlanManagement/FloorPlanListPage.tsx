import React from 'react';
import { Box } from '@mui/material';
import { FloorPlanList } from '../../components/floorPlans';

const FloorPlanListPage: React.FC = () => {
  return (
    <Box>
      {/* Floor Plan List Component */}
      <FloorPlanList />
    </Box>
  );
};

export default FloorPlanListPage;