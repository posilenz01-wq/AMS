import React, { useMemo } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  Alert,
  Paper,
} from '@mui/material';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  AreaChart,
  Area,
  ResponsiveContainer,
} from 'recharts';
import { useGetWidgetDataQuery } from '../../../store/api/dashboardApi';
import { DashboardWidget, WidgetChartType } from '../../../types/dashboard.types';

interface DynamicChartProps {
  widget: DashboardWidget;
  dashboardId: string;
  height?: number | string; // Allow height to be a number (pixels) or string (e.g., '100%')
}

// Chart color palette
const CHART_COLORS = [
  '#8884d8',
  '#82ca9d',
  '#ffc658',
  '#ff8042',
  '#0088fe',
  '#00c49f',
  '#ffbb28',
  '#ff8042',
  '#8dd1e1',
  '#d084d0',
];

const DynamicChart: React.FC<DynamicChartProps> = ({
  widget,
  dashboardId,
  height = 360,
}) => {

  const {
    data: chartData,
    isLoading,
    error,
    refetch,
  } = useGetWidgetDataQuery({
    dashboardId,
    widgetId: widget.id,
  },
  {
    skip: !widget.id || !dashboardId || dashboardId === '',
    // Refetch when dashboardId changes to ensure fresh data
    refetchOnMountOrArgChange: true
  }
);

  // Transform data for different chart types
  const transformedData = useMemo(() => {
    if (!chartData) return [];

    return chartData.labels.map((label, index) => ({
      name: label,
      value: chartData.datasets[0]?.data[index] || 0,
      label: chartData.datasets[0]?.label || 'Value',
    }));
  }, [chartData]);

  // Custom tooltip for charts
  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <Paper sx={{ p: 1, border: 1, borderColor: 'divider' }}>
          <Typography variant="body2" fontWeight="bold">
            {label}
          </Typography>
          <Typography variant="body2" color="primary">
            {`${payload[0].dataKey}: ${payload[0].value.toLocaleString()}`}
          </Typography>
        </Paper>
      );
    }
    return null;
  };

  // Render different chart types
  const renderChart = () => {
    if (!transformedData.length) {
      return (
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            height: height,
          }}
        >
          <Typography variant="body2" color="text.secondary">
            No data available
          </Typography>
        </Box>
      );
    }

    const commonProps = {
      data: transformedData,
      margin: { top: 20, right: 30, left: 20, bottom: 15 },
    };

    switch (widget.chart_type) {
      case WidgetChartType.BAR:
        return (
          <ResponsiveContainer width="100%" height={height}>
            <BarChart {...commonProps}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="name" 
                tick={{ fontSize: 12 }}
                interval={0}
                angle={-45}
                textAnchor="end"
                height={60}
              />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip content={<CustomTooltip />} />
              {widget.show_legend && <Legend />}
              <Bar 
                dataKey="value" 
                fill={CHART_COLORS[0]}
                name={transformedData[0]?.label || 'Value'}
              />
            </BarChart>
          </ResponsiveContainer>
        );

      case WidgetChartType.PIE:
        return (
          <ResponsiveContainer width="100%" height={height}>
            <PieChart {...commonProps}>
              <Pie
                data={transformedData}
                cx="50%"
                cy="50%"
                outerRadius={Math.min((typeof height === 'number' ? height : 360) * 0.3, 100)}
                dataKey="value"
                nameKey="name"
                label={({ name, percent }: any) => `${name}: ${((percent as number) * 100).toFixed(0)}%`}
                labelLine={false}
              >
                {transformedData.map((_entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={CHART_COLORS[index % CHART_COLORS.length]}
                  />
                ))}
              </Pie>
              <Tooltip 
                formatter={(value: number) => [value.toLocaleString(), 'Count']}
              />
              {widget.show_legend && <Legend />}
            </PieChart>
          </ResponsiveContainer>
        );

      case WidgetChartType.LINE:
        return (
          <ResponsiveContainer width="100%" height={height}>
            <LineChart {...commonProps}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="name" 
                tick={{ fontSize: 12 }}
                interval={0}
                angle={-45}
                textAnchor="end"
                height={60}
              />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip content={<CustomTooltip />} />
              {widget.show_legend && <Legend />}
              <Line
                type="monotone"
                dataKey="value"
                stroke={CHART_COLORS[0]}
                strokeWidth={2}
                dot={{ fill: CHART_COLORS[0], strokeWidth: 2, r: 4 }}
                name={transformedData[0]?.label || 'Value'}
              />
            </LineChart>
          </ResponsiveContainer>
        );

      case WidgetChartType.AREA:
        return (
          <ResponsiveContainer width="100%" height={height}>
            <AreaChart {...commonProps}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="name" 
                tick={{ fontSize: 12 }}
                interval={0}
                angle={-45}
                textAnchor="end"
                height={60}
              />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip content={<CustomTooltip />} />
              {widget.show_legend && <Legend />}
              <Area
                type="monotone"
                dataKey="value"
                stroke={CHART_COLORS[0]}
                fill={CHART_COLORS[0]}
                fillOpacity={0.6}
                name={transformedData[0]?.label || 'Value'}
              />
            </AreaChart>
          </ResponsiveContainer>
        );

      default:
        return (
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              height: height,
            }}
          >
            <Typography variant="body2" color="text.secondary">
              Unsupported chart type: {widget.chart_type}
            </Typography>
          </Box>
        );
    }
  };

  if (isLoading) {
    return (
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height: height,
        }}
      >
        <CircularProgress size={40} />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 2 }}>
        <Alert 
          severity="error" 
          action={
            <Typography
              variant="body2"
              sx={{ cursor: 'pointer', textDecoration: 'underline' }}
              onClick={() => refetch()}
            >
              Retry
            </Typography>
          }
        >
          Failed to load chart data
        </Alert>
      </Box>
    );
  }

  return (
    <Box sx={{ width: '100%', height: '100%', position: 'relative' }}>
      {/* Chart container with ID for export */}
      <Box id={`chart-${widget.id}`} sx={{ width: '100%', height: '100%' }}>
        {renderChart()}
        
        {/* Chart metadata */}
        {chartData?.meta && (
          <Box sx={{ mt: 1, px: 1 }}>
            <Typography variant="caption" color="text.secondary" data-widget-total>
              {chartData.meta.total} total items
              {chartData.meta.truncated && ` (showing top ${widget.top_n || 'N'})`}
            </Typography>
          </Box>
        )}
      </Box>
    </Box>
  );
};

export default DynamicChart;