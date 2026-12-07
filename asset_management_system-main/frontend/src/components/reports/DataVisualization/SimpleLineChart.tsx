import React from 'react';
import {
  Box,
  Paper,
  Typography,
  useTheme,
  Tooltip,
  alpha,
  Stack
} from '@mui/material';

export interface LineChartDataPoint {
  x: number;
  y: number;
}

export interface LineChartSeries {
  label: string;
  data: LineChartDataPoint[];
  color?: string;
}

export interface SimpleLineChartProps {
  title?: string;
  series: LineChartSeries[];
  height?: number;
  width?: number;
  xLabels?: string[];
  yAxisLabel?: string;
  xAxisLabel?: string;
  showLegend?: boolean;
  valueFormatter?: (value: number) => string;
  emptyMessage?: string;
}

const SimpleLineChart: React.FC<SimpleLineChartProps> = ({
  title,
  series,
  height = 300,
  width = 800,
  xLabels = [],
  yAxisLabel,
  xAxisLabel,
  showLegend = true,
  valueFormatter = (value) => value.toString(),
  emptyMessage = 'No data available'
}) => {
  const theme = useTheme();
  
  // Default colors based on theme
  const defaultColors = [
    theme.palette.primary.main,
    theme.palette.secondary.main,
    theme.palette.success.main,
    theme.palette.warning.main,
    theme.palette.error.main,
    theme.palette.info.main,
  ];
  
  // Check if we have data
  const hasData = series.some(s => s.data.length > 0);
  
  if (!hasData) {
    return (
      <Paper
        elevation={0}
        sx={{
          p: 2,
          borderRadius: 2,
          border: `1px solid ${theme.palette.divider}`,
          height,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}
      >
        <Typography variant="body2" color="text.secondary">
          {emptyMessage}
        </Typography>
      </Paper>
    );
  }
  
  // Find min and max values for scaling
  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  
  series.forEach(s => {
    s.data.forEach(point => {
      minX = Math.min(minX, point.x);
      maxX = Math.max(maxX, point.x);
      minY = Math.min(minY, point.y);
      maxY = Math.max(maxY, point.y);
    });
  });
  
  // Add some padding to the max/min values
  minY = Math.max(0, minY - (maxY - minY) * 0.1);
  maxY = maxY + (maxY - minY) * 0.1;
  
  // If we only have one point, create a range
  if (minX === maxX) {
    minX = minX - 1;
    maxX = maxX + 1;
  }
  
  if (minY === maxY) {
    minY = minY === 0 ? 0 : minY * 0.9;
    maxY = maxY === 0 ? 10 : maxY * 1.1;
  }
  
  // Chart dimensions
  const chartWidth = width - 80; // Left padding for y-axis labels
  const chartHeight = height - 80; // Bottom padding for x-axis labels
  const chartTop = 20;
  const chartLeft = 60;
  
  // Function to convert data point to SVG coordinates
  const toSvgX = (x: number) => chartLeft + ((x - minX) / (maxX - minX)) * chartWidth;
  const toSvgY = (y: number) => chartTop + chartHeight - ((y - minY) / (maxY - minY)) * chartHeight;
  
  // Generate SVG path for each series
  const generatePath = (data: LineChartDataPoint[]) => {
    if (data.length === 0) return '';
    
    // Sort data by x value
    const sortedData = [...data].sort((a, b) => a.x - b.x);
    
    return sortedData.reduce((path, point, index) => {
      const svgX = toSvgX(point.x);
      const svgY = toSvgY(point.y);
      
      if (index === 0) {
        return `M ${svgX} ${svgY}`;
      }
      return `${path} L ${svgX} ${svgY}`;
    }, '');
  };
  
  // Generate tick marks for axes
  const yTicks = Array.from({ length: 5 }, (_, i) => minY + (maxY - minY) * (i / 4));
  const xTicks = xLabels.length > 0 
    ? xLabels.map((_, i) => minX + (maxX - minX) * (i / (xLabels.length - 1)))
    : Array.from({ length: 5 }, (_, i) => minX + (maxX - minX) * (i / 4));
  
  return (
    <Paper
      elevation={0}
      sx={{
        p: 2,
        borderRadius: 2,
        border: `1px solid ${theme.palette.divider}`,
        height: height + (showLegend ? 50 : 0),
        width: '100%',
      }}
    >
      {title && (
        <Typography variant="h6" gutterBottom align="center">
          {title}
        </Typography>
      )}
      
      <Box
        sx={{
          position: 'relative',
          height,
          width: '100%',
        }}
      >
        <svg
          width="100%"
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          preserveAspectRatio="xMidYMid meet"
        >
          {/* Y-axis */}
          <line
            x1={chartLeft}
            y1={chartTop}
            x2={chartLeft}
            y2={chartTop + chartHeight}
            stroke={theme.palette.divider}
            strokeWidth={1}
          />
          
          {/* X-axis */}
          <line
            x1={chartLeft}
            y1={chartTop + chartHeight}
            x2={chartLeft + chartWidth}
            y2={chartTop + chartHeight}
            stroke={theme.palette.divider}
            strokeWidth={1}
          />
          
          {/* Y-axis ticks and labels */}
          {yTicks.map((tick, i) => (
            <React.Fragment key={`y-tick-${i}`}>
              <line
                x1={chartLeft - 5}
                y1={toSvgY(tick)}
                x2={chartLeft}
                y2={toSvgY(tick)}
                stroke={theme.palette.divider}
                strokeWidth={1}
              />
              <text
                x={chartLeft - 10}
                y={toSvgY(tick)}
                textAnchor="end"
                dominantBaseline="middle"
                fill={theme.palette.text.secondary}
                fontSize={10}
              >
                {valueFormatter(tick)}
              </text>
              
              {/* Horizontal grid line */}
              <line
                x1={chartLeft}
                y1={toSvgY(tick)}
                x2={chartLeft + chartWidth}
                y2={toSvgY(tick)}
                stroke={alpha(theme.palette.divider, 0.3)}
                strokeWidth={1}
                strokeDasharray="4,4"
              />
            </React.Fragment>
          ))}
          
          {/* X-axis ticks and labels */}
          {xTicks.map((tick, i) => (
            <React.Fragment key={`x-tick-${i}`}>
              <line
                x1={toSvgX(tick)}
                y1={chartTop + chartHeight}
                x2={toSvgX(tick)}
                y2={chartTop + chartHeight + 5}
                stroke={theme.palette.divider}
                strokeWidth={1}
              />
              <text
                x={toSvgX(tick)}
                y={chartTop + chartHeight + 20}
                textAnchor="middle"
                fill={theme.palette.text.secondary}
                fontSize={10}
              >
                {xLabels[i] || valueFormatter(tick)}
              </text>
            </React.Fragment>
          ))}
          
          {/* Y-axis label */}
          {yAxisLabel && (
            <text
              x={10}
              y={chartTop + chartHeight / 2}
              textAnchor="middle"
              fill={theme.palette.text.secondary}
              fontSize={12}
              transform={`rotate(-90, 10, ${chartTop + chartHeight / 2})`}
            >
              {yAxisLabel}
            </text>
          )}
          
          {/* X-axis label */}
          {xAxisLabel && (
            <text
              x={chartLeft + chartWidth / 2}
              y={height - 10}
              textAnchor="middle"
              fill={theme.palette.text.secondary}
              fontSize={12}
            >
              {xAxisLabel}
            </text>
          )}
          
          {/* Data lines */}
          {series.map((s, i) => {
            const color = s.color || defaultColors[i % defaultColors.length];
            const path = generatePath(s.data);
            
            return (
              <g key={`series-${i}`}>
                <path
                  d={path}
                  fill="none"
                  stroke={color}
                  strokeWidth={2}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
                
                {/* Data points */}
                {s.data.map((point, j) => (
                  <circle
                    key={`point-${i}-${j}`}
                    cx={toSvgX(point.x)}
                    cy={toSvgY(point.y)}
                    r={4}
                    fill={theme.palette.background.paper}
                    stroke={color}
                    strokeWidth={2}
                  />
                ))}
              </g>
            );
          })}
        </svg>
      </Box>
      
      {/* Legend */}
      {showLegend && (
        <Stack
          direction="row"
          spacing={2}
          justifyContent="center"
          sx={{ mt: 2 }}
        >
          {series.map((s, i) => {
            const color = s.color || defaultColors[i % defaultColors.length];
            
            return (
              <Box
                key={`legend-${i}`}
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                }}
              >
                <Box
                  sx={{
                    width: 16,
                    height: 3,
                    bgcolor: color,
                    mr: 1,
                  }}
                />
                <Typography variant="caption">
                  {s.label}
                </Typography>
              </Box>
            );
          })}
        </Stack>
      )}
    </Paper>
  );
};

export default SimpleLineChart;