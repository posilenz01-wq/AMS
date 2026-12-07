import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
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
  EventNote as EventNoteIcon
} from '@mui/icons-material';
import MetricsCard from './MetricsCard';
import dashboardMetricsService, { DashboardSummaryData, DashboardFilters } from '../../../services/dashboardMetricsService';

// Props interface
interface DashboardMetricsContainerProps {
  filters?: DashboardFilters;
}

const DashboardMetricsContainer: React.FC<DashboardMetricsContainerProps> = ({
  filters
}) => {
  const theme = useTheme();
  const navigate = useNavigate();
  const [summaryData, setSummaryData] = useState<DashboardSummaryData | null>(null);
  const [enabledMetrics, setEnabledMetrics] = useState<string[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  
  // Load dashboard summary data
  const loadDashboardSummary = () => {
    setLoading(true);
    setError(null);
    
    Promise.allSettled([
      dashboardMetricsService.getDashboardConfig(),
      dashboardMetricsService.getDashboardSummary(filters)
    ])
      .then((results) => {
        const [configResult, summaryResult] = results;
        
        // Handle config result
        if (configResult.status === 'fulfilled') {
          const metrics = configResult.value.data?.allowed_metrics || [];
          setEnabledMetrics(metrics);
        } else {
          console.error('Config API failed:', configResult.reason);
          // Show all metrics if config fails
          setEnabledMetrics(['asset_summary', 'transfer_summary', 'disposal_summary', 'workflow_summary', 'audit_summary', 'activity_summary']);
        }
        
        // Handle summary result
        if (summaryResult.status === 'fulfilled') {
          setSummaryData(summaryResult.value.data);
          setLastUpdated(new Date().toLocaleTimeString());
        } else {
          console.error('Summary API failed:', summaryResult.reason);
          if (!summaryData) {
            setError('Failed to load dashboard metrics');
          }
        }
        
        setLoading(false);
      });
  };
  
  // Handle refresh
  const handleRefresh = () => {
    loadDashboardSummary();
  };

  // Click handler for Total Assets card
  const handleTotalAssetsClick = () => {
    navigate('/assets');
  };

  // Click handler for New Assets card
  const handleNewAssetsClick = () => {
    navigate('/assets?filter=new');
  };

  // Click handler for Asset Transferred card
  const handleAssetTransferredClick = () => {
    navigate('/asset-transfer?filter=this_month');
  };

  // Click handler for Asset Disposed card
  const handleAssetDisposedClick = () => {
    navigate('/asset-disposal?filter=this_month');
  };

  // Click handler for Pending Workflow Approvals card
  const handlePendingWorkflowApprovalsClick = () => {
    navigate('/approval-tasks?tab=pending');
  };

  // Click handler for Workflow Approved card
  const handleWorkflowApprovedClick = () => {
    navigate('/approval-tasks?tab=approved');
  };

  // Click handler for Pending Activities card
  const handlePendingActivitiesClick = () => {
    navigate('/schedule-management/activities', {
      state: { status: 'PENDING' }
    });
  };

  // Click handler for Pending Audits card
  const handlePendingAuditsClick = () => {
    navigate('/audit/pending');
  };
  
  // Load data on mount and when filters change
  useEffect(() => {
    loadDashboardSummary();
    
    // Set up auto-refresh (every 5 minutes)
    const interval = setInterval(() => {
      loadDashboardSummary();
    }, 300000);
    
    // Clean up interval on unmount
    return () => clearInterval(interval);
  }, [JSON.stringify(filters)]);
  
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
      {enabledMetrics.length === 0 ? (
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            p: 4,
            textAlign: 'center'
          }}
        >
          <Typography color="text.secondary">
            No metrics available to display
          </Typography>
        </Box>
      ) : (
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: '1fr 1fr 1fr 1fr' }, gap: 3 }}>        
          {/* Asset Summary */}
          {enabledMetrics.includes('asset_summary') && (
            <>
              <Box>
                <MetricsCard
                  title="Total Assets"
                  value={summaryData?.chart_data?.asset_summary?.total_assets?.toString() || '0'}
                  subtitle="Assets in the system"
                  icon={<InventoryIcon />}
                  color="primary"
                  loading={loading}
                  onClick={handleTotalAssetsClick}
                  clickable={true}
                />
              </Box>
              
              <Box>
                <MetricsCard
                  title="New Assets"
                  value={summaryData?.chart_data?.asset_summary?.assets_created_this_month?.toString() || '0'}
                  subtitle="Created this month"
                  icon={<InventoryIcon />}
                  color="success"
                  loading={loading}
                  onClick={handleNewAssetsClick}
                  clickable={true}
                />
              </Box>
            </>
          )}
          
          {/* Transfer Summary */}
          {enabledMetrics.includes('transfer_summary') && (
            <Box>
              <MetricsCard
                title="Asset Transferred"
                value={summaryData?.chart_data?.transfer_summary?.total_transfers_this_month?.toString() || '0'}
                subtitle="this month"
                icon={<SwapHorizIcon />}
                color="info"
                loading={loading}
                onClick={handleAssetTransferredClick}
                clickable={true}
              />
            </Box>
          )}
          
          {/* Disposal Summary */}
          {enabledMetrics.includes('disposal_summary') && (
            <Box>
              <MetricsCard
                title="Assets Disposed"
                value={summaryData?.chart_data?.disposal_summary?.total_disposals_this_month?.toString() || '0'}
                subtitle="this month"
                icon={<DeleteOutlineIcon />}
                color="error"
                loading={loading}
                onClick={handleAssetDisposedClick}
                clickable={true}
              />
            </Box>
          )}
          
          {/* Audit Summary */}
          {enabledMetrics.includes('audit_summary') && (
            <Box>
              <MetricsCard
                title="Pending Audits"
                value={summaryData?.chart_data?.audit_summary?.pending_audits?.toString() || '0'}
                subtitle="Awaiting action"
                icon={<AssignmentTurnedInIcon />}
                color="warning"
                loading={loading}
                onClick={handlePendingAuditsClick}
                clickable={true}
              />
            </Box>
          )}
          
          {/* Workflow Summary */}
          {enabledMetrics.includes('workflow_summary') && (
            <>
              <Box>
                <MetricsCard
                  title="Workflow Approved"
                  value={summaryData?.chart_data?.workflow_summary?.approved_this_month?.toString() || '0'}
                  subtitle="this month"
                  icon={<CheckCircleOutlineIcon />}
                  color="success"
                  loading={loading}
                  onClick={handleWorkflowApprovedClick}
                  clickable={true}
                />
              </Box>
              
              <Box>
                <MetricsCard
                  title="Pending Workflow Approvals"
                  value={summaryData?.chart_data?.workflow_summary?.pending_approvals?.toString() || '0'}
                  subtitle="Awaiting action"
                  icon={<PendingActionsIcon />}
                  color="warning"
                  loading={loading}
                  onClick={handlePendingWorkflowApprovalsClick}
                  clickable={true}
                />
              </Box>
            </>
          )}
          
          {/* Activity Summary */}
          {enabledMetrics.includes('activity_summary') && (
            <Box>
              <MetricsCard
                title="Pending Activities"
                value={summaryData?.chart_data?.activity_summary?.pending_activities?.toString() || '0'}
                subtitle="Awaiting action"
                icon={<EventNoteIcon />}
                color="warning"
                loading={loading}
                onClick={handlePendingActivitiesClick}
                clickable={true}
              />
            </Box>
          )}
        </Box>
      )}
    </Box>
  );
};

export default DashboardMetricsContainer;