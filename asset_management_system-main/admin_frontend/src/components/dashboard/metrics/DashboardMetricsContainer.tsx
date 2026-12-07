import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  Button,
  useTheme
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  Inventory as InventoryIcon,
  SwapHoriz as SwapHorizIcon,
  DeleteOutline as DeleteOutlineIcon,
  AssignmentTurnedIn as AssignmentTurnedInIcon,
  CheckCircleOutline as CheckCircleOutlineIcon,
  PendingActions as PendingActionsIcon,
  EventNote as EventNoteIcon,
  Cancel as CancelIcon,
  VerifiedUser as VerifiedUserIcon,
  Business as BusinessIcon
} from '@mui/icons-material';
import MetricsCard from './MetricsCard';
import dashboardMetricsService, { DashboardSummaryData, DashboardFilters } from '../../../services/dashboardMetricsService';

// Props interface
interface DashboardMetricsContainerProps {
  filters?: DashboardFilters;
  summaryData?: DashboardSummaryData | null;
  loading: boolean;
  error?: string | null;
  loadDashboardSummary: () => void;
  lastUpdated?: string | null;
}

const DashboardMetricsContainer: React.FC<DashboardMetricsContainerProps> = ({
  filters,
  loading,
  summaryData,
  error,
  loadDashboardSummary,
  lastUpdated
}) => {
  const theme = useTheme();
  
  // Handle refresh
  const handleRefresh = () => {
    loadDashboardSummary();
  };
  
  // Render loading state
  if (loading && !summaryData) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          width: '100%',
          p: 4
        }}
      >
        <CircularProgress />
      </Box>
    );
  }
  
  // Render error state
  if (error && !summaryData) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          width: '100%',
          p: 4
        }}
      >
        <Typography color="error" sx={{ mb: 2 }}>{error}</Typography>
        <Button
          variant="contained"
          color="primary"
          onClick={handleRefresh}
          startIcon={<RefreshIcon />}
        >
          Retry
        </Button>
      </Box>
    );
  }
  
  return (
    <Box sx={{ width: '100%' }}>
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
          Dashboard Metrics
        </Typography>
        
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Button
            variant="outlined"
            size="small"
            onClick={handleRefresh}
            startIcon={<RefreshIcon />}
            disabled={loading}
          >
            Refresh
          </Button>
        </Box>
      </Box>
      
      {/* Last updated timestamp */}
      {lastUpdated && (
        <Typography
          variant="caption"
          sx={{
            display: 'block',
            mb: 2,
            color: theme.palette.text.secondary
          }}
        >
          Last updated: {lastUpdated}
        </Typography>
      )}
      
      {/* Metrics grid */}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: '1fr 1fr 1fr 1fr' }, gap: 3 }}>
        <Box>
          <MetricsCard
            title="Active Organizations"
            value={summaryData?.active_organizations.toString() || '0'}
            subtitle="Active organizations in the system"
            icon={<CheckCircleOutlineIcon />}
            color="success"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Inactive Organizations"
            value={summaryData?.inactive_organizations.toString() || '0'}
            subtitle="Inactive organizations in the system"
            icon={<CancelIcon />}
            color="error"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Pending Provisioning Organizations"
            value={summaryData?.pending_provisioning_organizations.toString() || '0'}
            subtitle="Pending provision in the organizations"
            icon={<PendingActionsIcon />}
            color="info"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Provisioning Organizations"
            value={summaryData?.provisioning_organizations.toString() || '0'}
            subtitle="Provisioning organizations in the system"
            icon={<EventNoteIcon />}
            color="primary"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Total Admin Users"
            value={summaryData?.total_admin_users.toString() || '0'}
            subtitle="Total admin users in the organizations"
            icon={<VerifiedUserIcon />}
            color="warning"
            loading={loading}
          />
        </Box>
        
        <Box>
          <MetricsCard
            title="Total Organizations"
            value={summaryData?.total_organizations.toString() || '0'}
            subtitle="Total organizations in the system"
            icon={<BusinessIcon />}
            color="primary"
            loading={loading}
          />
        </Box>
      </Box>
    </Box>
  );
};

export default DashboardMetricsContainer;