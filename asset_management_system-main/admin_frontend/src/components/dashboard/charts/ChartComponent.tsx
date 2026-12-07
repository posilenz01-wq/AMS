import React, { useState } from 'react';
import {
  PieChart,
  Pie,
  ResponsiveContainer,
  Tooltip,
  Legend,
  Cell,
} from 'recharts';
import {
  Card,
  CardHeader,
  CardContent,
  Typography,
  CircularProgress,
  Box,
  IconButton,
  Menu,
  MenuItem,
  Divider,
  useTheme,
  alpha,
} from '@mui/material';
import {
  MoreVert as MoreVertIcon,
  FileDownload as FileDownloadIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import dashboardService from '../../../services/dashboardService';
import { DashboardSummaryData } from '@/services/dashboardMetricsService';

// Chart colors
const CHART_COLORS = [
  '#8884d8',
  '#82ca9d',
  '#ffc658',
  '#ff8042',
  '#0088fe',
  '#00c49f',
  '#ffbb28',
  '#ff8042',
];

interface ChartComponentProps {
  chartData?: DashboardSummaryData | null;
  onExport?: (format: string) => void;
  refreshInterval?: number;
  loading: boolean;
  loadDashboardSummary: () => void;
}

const ChartComponent: React.FC<ChartComponentProps> = ({
  chartData,
  onExport,
  loading,
  loadDashboardSummary
}) => {
  const theme = useTheme();
  // const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  const open = Boolean(anchorEl);

  // Handle menu actions
  const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };  

  // Export chart handler
  const handleExport = (format: string) => {
    if (onExport) {
      onExport(format);
    } else {
      dashboardService
        .exportChart('organizationStatus', format)
        .then((response) => {
          const url = window.URL.createObjectURL(new Blob([response.data]));
          const link = document.createElement('a');
          link.href = url;
          link.setAttribute(
            'download',
            `organization_status_${new Date().toISOString()}.${format}`
          );
          document.body.appendChild(link);
          link.click();
          link.remove();
        })
        .catch((err) => {
          console.error('Error exporting chart:', err);
          setError('Failed to export chart');
        });
    }
    handleMenuClose();
  };

  const handleRefresh = () => {
    loadDashboardSummary();
  };

  // Prepare Pie Chart Data
  let pieData: { label: string; value: number }[] = [];

  if (chartData?.organizations_by_status) {
    pieData = Object.entries(chartData.organizations_by_status)
      .filter(([_, value]) => (value as number) > 0)
      .map(([key, value]) => ({
        label: key.replace(/_/g, ' '),
        value: value as number,
      }));
  }

  return (
    <Card
      elevation={0}
      sx={{
        borderRadius: 2,
        border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
        overflow: 'hidden',
        height: '100%',
        transition: 'transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out',
        '&:hover': {
          transform: 'translateY(-4px)',
          boxShadow: theme.shadows[2],
        },
      }}
    >
      <CardHeader
        title={
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            Organizations by Status
          </Typography>
        }
        action={
          <>
            <IconButton aria-label="refresh" onClick={handleRefresh}>
              <RefreshIcon />
            </IconButton>
            <IconButton
              aria-label="more"
              onClick={handleMenuClick}
              aria-controls={open ? 'menu' : undefined}
              aria-haspopup="true"
            >
              <MoreVertIcon />
            </IconButton>
            <Menu anchorEl={anchorEl} open={open} onClose={handleMenuClose}>
              <MenuItem onClick={() => handleExport('png')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as PNG
              </MenuItem>
              <MenuItem onClick={() => handleExport('pdf')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as PDF
              </MenuItem>
              <Divider />
              <MenuItem onClick={() => handleExport('csv')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as CSV
              </MenuItem>
              <MenuItem onClick={() => handleExport('excel')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as Excel
              </MenuItem>
            </Menu>
          </>
        }
        sx={{
          backgroundColor: alpha(theme.palette.primary.main, 0.05),
          borderBottom: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
        }}
      />
      <CardContent sx={{ p: 3 }}>
        {loading ? (
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              height: 300,
            }}
          >
            <CircularProgress />
          </Box>
        ) : error ? (
          <Typography color="error" align="center">
            {error}
          </Typography>
        ) : pieData.length === 0 ? (
          <Typography align="center" color="text.secondary">
            No metrics found
          </Typography>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                outerRadius={100}
                dataKey="value"
                nameKey="label"
                label={({ payload, percent }) =>
                  `${payload.label}: ${(percent * 100).toFixed(0)}%`
                }
              >
                {pieData.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={CHART_COLORS[index % CHART_COLORS.length]}
                  />
                ))}
              </Pie>
              <Tooltip formatter={(value) => [`${value}`, 'Count']} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
};

export default ChartComponent;