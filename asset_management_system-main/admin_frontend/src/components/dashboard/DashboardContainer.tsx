import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  Paper,
  ToggleButtonGroup,
  ToggleButton,
  Button,
  Menu,
  MenuItem,
  IconButton,
  useTheme,
  alpha
} from '@mui/material';
import {
  ViewModule as GridViewIcon,
  ViewList as ListViewIcon,
  Refresh as RefreshIcon,
  FileDownload as FileDownloadIcon,
  MoreVert as MoreVertIcon
} from '@mui/icons-material';
import ChartComponent from './charts/ChartComponent';
import DashboardMetricsContainer from './metrics/DashboardMetricsContainer';
import dashboardService, { DashboardConfig } from '../../services/dashboardService';
import dashboardMetricsService, { DashboardSummaryData } from '@/services/dashboardMetricsService';

// Chart title mapping
const CHART_TITLES: Record<string, string> = {
  assetStatus: 'Asset Status Distribution',
  activitySLA: 'Activity SLA Performance',
  disposalMetrics: 'Asset Disposal Metrics',
  transferMetrics: 'Asset Transfer Metrics'
};

const DashboardContainer: React.FC = () => {
  const theme = useTheme();
  const [dashboardConfig, setDashboardConfig] = useState<DashboardConfig | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [metricsLoading, setMetricsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [metricsError, setMetricsError] = useState<string | null>(null);
  const [layout, setLayout] = useState<string>('grid');
  const [visibleCharts, setVisibleCharts] = useState<string[]>([]);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [metricsLastUpdated, setMetricsLastUpdated] = useState<string | null>(null);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [summaryData, setSummaryData] = useState<DashboardSummaryData | null>(null);
  
  // Menu open state
  const open = Boolean(anchorEl);
  
  // Handle menu open
  const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };
  
  // Handle menu close
  const handleMenuClose = () => {
    setAnchorEl(null);
  };
  
  // Handle layout change
  const handleLayoutChange = (
    event: React.MouseEvent<HTMLElement>,
    newLayout: string | null
  ) => {
    if (newLayout !== null) {
      setLayout(newLayout);
      // Update user preferences
      if (dashboardConfig) {
        dashboardService.updateUserPreferences({
          layout: newLayout,
          visibleCharts: visibleCharts
        }).catch(err => {
          console.error('Error updating layout preference:', err);
        });
      }
    }
  };
  
  // Handle export dashboard
  const handleExportDashboard = (format: string) => {
    dashboardService.exportDashboard(format)
      .then(response => {
        // Create a download link
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', `dashboard_${new Date().toISOString()}.${format}`);
        document.body.appendChild(link);
        link.click();
        link.remove();
      })
      .catch(err => {
        console.error('Error exporting dashboard:', err);
        setError('Failed to export dashboard');
      });
    handleMenuClose();
  };
  
  // Load dashboard configuration
  const loadDashboardConfig = () => {
    setLoading(true);
    setError(null);
    
    dashboardService.getDashboardConfig()
      .then(response => {
        const config = response.data;
        setDashboardConfig(config);
        setLayout(config.userPreferences.layout || config.defaultLayout);
        
        // Filter visible charts to only include the four main charts
        const allowedChartTypes = ['assetStatus', 'activitySLA', 'disposalMetrics', 'transferMetrics'];
        const filteredCharts = (config.userPreferences.visibleCharts || config.allowedCharts)
          .filter(chart => allowedChartTypes.includes(chart));
        
        setVisibleCharts(filteredCharts);
        setLastUpdated(new Date().toLocaleTimeString());
        setLoading(false);
      })
      .catch(err => {
        console.error('Error loading dashboard configuration:', err);
        setError('Failed to load dashboard configuration');
        setLoading(false);
      });
  };

   // Load dashboard summary data
    const loadDashboardSummary = async () => {
      setMetricsLoading(true);
      setMetricsError(null);
      
      await dashboardMetricsService.getDashboardSummary()
        .then(response => {
          console.log('Dashboard summary data:', response.data);
          setSummaryData(response.data);
          setMetricsLastUpdated(new Date().toLocaleTimeString());
          setMetricsLoading(false);
        })
        .catch(err => {
          console.error('Error loading dashboard summary:', err);
          setMetricsError('Failed to load dashboard metrics');
          setMetricsLoading(false);
        });
    };
  
  // Handle manual refresh
  const handleRefresh = () => {
    loadDashboardConfig();
    loadDashboardSummary();
  };
  
  // Load configuration on mount
  useEffect(() => {
    loadDashboardConfig();
    loadDashboardSummary();
  }, []);
  
  // Render loading state
  if (loading || metricsLoading) {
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
  if (error || metricsError) {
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
        <Typography color="error">{metricsError}</Typography>
      </Box>
    );
  }
  
  // Render empty state
  if (!dashboardConfig || !visibleCharts.length) {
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
        <Typography variant="h6" sx={{ mb: 2 }}>
          No dashboard charts available
        </Typography>
        <Button
          variant="contained"
          color="primary"
          onClick={handleRefresh}
          startIcon={<RefreshIcon />}
        >
          Refresh
        </Button>
      </Box>
    );
  }
  
  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>Dashboard</h3>
      <div
        className="appGridContainer"
        style={{
          overflow: 'auto',
          height: 'calc(100vh - 116px)',
          marginBottom: '25px',
        }}
      >
        <div className='gridWrapper' style={{ padding: '20px' }}>
          {/* Dashboard Metrics */}
          <Box sx={{ mb: 4 }}>
            <DashboardMetricsContainer summaryData={summaryData} loading={metricsLoading} error={metricsError} lastUpdated={metricsLastUpdated} loadDashboardSummary={loadDashboardSummary} />
          </Box>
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
              Analytics Dashboard
            </Typography>
            
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              {/* Layout toggle */}
              <ToggleButtonGroup
                value={layout}
                exclusive
                onChange={handleLayoutChange}
                aria-label="dashboard layout"
                size="small"
              >
                <ToggleButton value="grid" aria-label="grid view">
                  <GridViewIcon fontSize="small" />
                </ToggleButton>
                <ToggleButton value="list" aria-label="list view">
                  <ListViewIcon fontSize="small" />
                </ToggleButton>
              </ToggleButtonGroup>
              
              {/* Refresh button */}
              <Button
                variant="outlined"
                size="small"
                onClick={handleRefresh}
                startIcon={<RefreshIcon />}
              >
                Refresh
              </Button>
              
              {/* Export menu */}
              <IconButton
                aria-label="more"
                id="dashboard-menu-button"
                aria-controls={open ? 'dashboard-menu' : undefined}
                aria-expanded={open ? 'true' : undefined}
                aria-haspopup="true"
                onClick={handleMenuClick}
              >
                <MoreVertIcon />
              </IconButton>
              <Menu
                id="dashboard-menu"
                anchorEl={anchorEl}
                open={open}
                onClose={handleMenuClose}
                MenuListProps={{
                  'aria-labelledby': 'dashboard-menu-button',
                }}
              >
                <MenuItem onClick={() => handleExportDashboard('png')}>
                  <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                  Export as PNG
                </MenuItem>
                <MenuItem onClick={() => handleExportDashboard('pdf')}>
                  <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                  Export as PDF
                </MenuItem>
                <MenuItem onClick={() => handleExportDashboard('excel')}>
                  <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                  Export as Excel
                </MenuItem>
              </Menu>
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
          
          {/* Charts grid/list */}
          {layout === 'grid' ? (
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 4 }}>
              {/* {visibleCharts.map(chartType => ( */}
                <Box >
                  <ChartComponent
                    chartData={summaryData}
                    loading={metricsLoading}
                    // chartType={chartType}
                    // title={CHART_TITLES[chartType] || chartType}
                    refreshInterval={dashboardConfig?.refreshInterval}
                    loadDashboardSummary={loadDashboardSummary}
                  />
                </Box>
              {/* ))} */}
            </Box>
          ) : (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {/* {visibleCharts.map(chartType => ( */}
                <Paper
                  // key={chartType}
                  elevation={0}
                  sx={{
                    borderRadius: 2,
                    border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
                    overflow: 'hidden'
                  }}
                >
                  <ChartComponent
                    chartData={summaryData}
                    loading={metricsLoading}
                    // chartType={chartType}
                    // title={CHART_TITLES[chartType] || chartType}
                    refreshInterval={dashboardConfig?.refreshInterval}
                    loadDashboardSummary={loadDashboardSummary}
                  />
                </Paper>
              {/* ))} */}
            </Box>
          )}
        </div>
      </div>
    </div>
  );
};

export default DashboardContainer;