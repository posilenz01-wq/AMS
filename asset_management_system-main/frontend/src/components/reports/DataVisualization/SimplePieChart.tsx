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

export interface PieChartDataItem {
  label: string;
  value: number;
  color?: string;
}

export interface SimplePieChartProps {
  title?: string;
  data: PieChartDataItem[];
  height?: number;
  showLegend?: boolean;
  showPercentage?: boolean;
  valueFormatter?: (value: number) => string;
  emptyMessage?: string;
}

const SimplePieChart: React.FC<SimplePieChartProps> = ({
  title,
  data,
  height = 300,
  showLegend = true,
  showPercentage = true,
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
    alpha(theme.palette.primary.main, 0.7),
    alpha(theme.palette.secondary.main, 0.7),
    alpha(theme.palette.success.main, 0.7),
    alpha(theme.palette.warning.main, 0.7),
    alpha(theme.palette.error.main, 0.7),
    alpha(theme.palette.info.main, 0.7),
  ];
  
  // Calculate total for percentages
  const total = data.reduce((sum, item) => sum + item.value, 0);
  
  if (data.length === 0 || total === 0) {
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
  
  // Calculate the segments
  let startAngle = 0;
  const segments = data.map((item, index) => {
    const percentage = (item.value / total) * 100;
    const angle = (percentage / 100) * 360;
    const segment = {
      ...item,
      percentage,
      startAngle,
      endAngle: startAngle + angle,
      color: item.color || defaultColors[index % defaultColors.length]
    };
    startAngle += angle;
    return segment;
  });
  
  return (
    <Paper
      elevation={0}
      sx={{
        p: 2,
        borderRadius: 2,
        border: `1px solid ${theme.palette.divider}`,
        height,
      }}
    >
      {title && (
        <Typography variant="h6" gutterBottom align="center">
          {title}
        </Typography>
      )}
      
      <Box
        sx={{
          display: 'flex',
          flexDirection: showLegend ? 'row' : 'column',
          alignItems: 'center',
          justifyContent: 'center',
          height: title ? height - 50 : height,
        }}
      >
        {/* Pie Chart */}
        <Box
          sx={{
            position: 'relative',
            width: showLegend ? '60%' : '100%',
            height: '100%',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <Box
            sx={{
              width: 200,
              height: 200,
              position: 'relative',
              borderRadius: '50%',
              overflow: 'hidden',
            }}
          >
            {/* SVG-based pie chart for better color support */}
            <svg width="100%" height="100%" viewBox="0 0 100 100" style={{ position: 'absolute' }}>
              <g transform="translate(50,50)">
                {segments.map((segment, index) => {
                  // Calculate SVG arc path
                  const startAngleRad = (segment.startAngle - 90) * (Math.PI / 180);
                  const endAngleRad = (segment.endAngle - 90) * (Math.PI / 180);
                  
                  const x1 = 50 * Math.cos(startAngleRad);
                  const y1 = 50 * Math.sin(startAngleRad);
                  const x2 = 50 * Math.cos(endAngleRad);
                  const y2 = 50 * Math.sin(endAngleRad);
                  
                  // Determine if the arc should be drawn as a large arc
                  const largeArcFlag = segment.endAngle - segment.startAngle > 180 ? 1 : 0;
                  
                  // Create the SVG path for the arc
                  const pathData = `M 0 0 L ${x1} ${y1} A 50 50 0 ${largeArcFlag} 1 ${x2} ${y2} Z`;
                  
                  return (
                    <Tooltip
                      key={index}
                      title={`${segment.label}: ${valueFormatter(segment.value)} (${segment.percentage.toFixed(1)}%)`}
                    >
                      <path
                        d={pathData}
                        fill={segment.color}
                        stroke={theme.palette.background.paper}
                        strokeWidth="0.5"
                      />
                    </Tooltip>
                  );
                })}
              </g>
            </svg>
            
            {/* Center circle for donut effect */}
            <Box
              sx={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                width: '60%',
                height: '60%',
                borderRadius: '50%',
                background: theme.palette.background.paper,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexDirection: 'column',
              }}
            >
              <Typography variant="h6" align="center">
                {total}
              </Typography>
              <Typography variant="caption" color="text.secondary" align="center">
                Total
              </Typography>
            </Box>
          </Box>
        </Box>
        
        {/* Legend */}
        {showLegend && (
          <Box
            sx={{
              width: '40%',
              height: '100%',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              pl: 2,
            }}
          >
            <Stack spacing={1}>
              {segments.map((segment, index) => (
                <Box
                  key={index}
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                  }}
                >
                  <Box
                    sx={{
                      width: 16,
                      height: 16,
                      borderRadius: 1,
                      bgcolor: segment.color,
                      mr: 1,
                    }}
                  />
                  <Typography
                    variant="body2"
                    sx={{
                      flex: 1,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {segment.label}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {valueFormatter(segment.value)}
                    {showPercentage && ` (${segment.percentage.toFixed(1)}%)`}
                  </Typography>
                </Box>
              ))}
            </Stack>
          </Box>
        )}
      </Box>
    </Paper>
  );
};

export default SimplePieChart;