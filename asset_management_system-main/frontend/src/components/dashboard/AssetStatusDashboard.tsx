import React, { useState } from 'react';
import {
  Box,
  Typography,
  Paper,
  useTheme,
  alpha,
  Button
} from '@mui/material';
import { FilterList as FilterIcon } from '@mui/icons-material';
import ChartComponent from './charts/ChartComponent';
import AssetStatusFilter from './filters/AssetStatusFilter';
import { AssetFilters } from '../../services/assetStatusService';
import DashboardMetricsContainer from './metrics/DashboardMetricsContainer';

const AssetStatusDashboard: React.FC = () => {
  const theme = useTheme();
  const [showGlobalFilters, setShowGlobalFilters] = useState<boolean>(false);
  const [globalFilters, setGlobalFilters] = useState<AssetFilters>({});
  
  // Toggle global filters visibility
  const toggleGlobalFilters = () => {
    setShowGlobalFilters(!showGlobalFilters);
  };
  
  // Handle global filter apply
  const handleApplyGlobalFilters = (filters: AssetFilters) => {
    setGlobalFilters(filters);
  };
  
  // Handle global filter clear
  const handleClearGlobalFilters = () => {
    setGlobalFilters({});
  };
  
  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>Asset Status Dashboard</h3>
      <div className='appGridContainer'>
        <div className='gridWrapper' style={{ padding: '20px' }}>
          {/* Dashboard header */}
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              mb: 3
            }}
          >
            <Typography
              variant="h6"
              sx={{
                fontWeight: 600,
                color: theme.palette.text.primary
              }}
            >
              Asset Status Analytics
            </Typography>
            
            <Button
              variant="outlined"
              startIcon={<FilterIcon />}
              onClick={toggleGlobalFilters}
              size="small"
            >
              {showGlobalFilters ? 'Hide Global Filters' : 'Show Global Filters'}
            </Button>
          </Box>
          
          {/* Global filters */}
          {showGlobalFilters && (
            <Box sx={{ mb: 3 }}>
              <Paper
                elevation={0}
                sx={{
                  borderRadius: 2,
                  border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
                  p: 2
                }}
              >
                <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600 }}>
                  Global Filters (Apply to All Charts)
                </Typography>
                <AssetStatusFilter
                  onApplyFilters={handleApplyGlobalFilters}
                  onClearFilters={handleClearGlobalFilters}
                  initialFilters={globalFilters}
                />
              </Paper>
            </Box>
          )}
          
          {/* Dashboard Metrics */}
          <Box sx={{ mb: 4 }}>
            <DashboardMetricsContainer filters={globalFilters} />
          </Box>
          
          {/* Charts grid */}
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 3 }}>
            {/* Main Asset Chart with dropdown */}
            <Box>
              <ChartComponent
                title="Asset Status Distribution"
                chartType="assetStatus"
                filters={globalFilters}
              />
            </Box>
            
            {/* Asset Status Trend Chart - Will be implemented in a future phase */}
            <Box sx={{
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              height: '100%',
              border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
              borderRadius: 2,
              p: 3
            }}>
              <Typography variant="body1" color="text.secondary">
                Asset Status Trend Analysis will be available in a future update
              </Typography>
            </Box>
          </Box>
          
          {/* Dashboard footer */}
          <Box sx={{ mt: 4, textAlign: 'center' }}>
            <Typography variant="caption" sx={{ color: theme.palette.text.secondary }}>
              Asset Status Dashboard provides real-time insights into your asset inventory.
              Use filters to narrow down the data and gain specific insights.
            </Typography>
          </Box>
        </div>
      </div>
    </div>
  );
};

export default AssetStatusDashboard;