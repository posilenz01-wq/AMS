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

export interface BarChartDataItem {
  label: string;
  value: number;
  color?: string;
}

export interface SimpleBarChartProps {
  title?: string;
  data: BarChartDataItem[];
  height?: number;
  horizontal?: boolean;
  showValues?: boolean;
  maxValue?: number;
  valueFormatter?: (value: number) => string;
  emptyMessage?: string;
}

const SimpleBarChart: React.FC<SimpleBarChartProps> = ({
  title,
  data,
  height = 300,
  horizontal = false,
  showValues = true,
  maxValue: customMaxValue,
  valueFormatter = (value) => value.toString(),
  emptyMessage = 'No data available'
}) => {
  const theme = useTheme();
  
  // Ensure data is an array
  const safeData = Array.isArray(data) ? data : [];
  
  // Calculate the maximum and minimum values for scaling
  const values = safeData.map(item => item.value);
  const actualMaxValue = Math.max(...values);
  const actualMinValue = Math.min(...values);
  
  // Determine the range based on actual data
  const hasPositive = actualMaxValue > 0;
  const hasNegative = actualMinValue < 0;
  
  // Set range boundaries - always include 0 as reference
   const allZero = !hasPositive && !hasNegative;
  
  // Set range boundaries - always include 0 as reference
  // If all values are zero, default to a small positive-only range
  const effectiveMax =
    customMaxValue !== undefined
      ? customMaxValue
      : hasPositive
        ? actualMaxValue * 1.1
        : 0;
  const maxValue = allZero && customMaxValue === undefined ? 1 : effectiveMax;
  const minValue = hasNegative ? actualMinValue * 1.1 : 0;
  const range = Math.max(Math.abs(maxValue), Math.abs(minValue));
  
  // Default colors based on theme
  const defaultColors = [
    theme.palette.primary.main,
    theme.palette.secondary.main,
    theme.palette.success.main,
    theme.palette.warning.main,
    theme.palette.error.main,
    theme.palette.info.main,
  ];
  
  if (safeData.length === 0) {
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
          height: title ? height - 50 : height,
          position: 'relative',
          pt: 2,
          pb: 4,
          px: 2,
        }}
      >
        {horizontal ? (
          // SVG-based horizontal bar chart with axes
          <svg width="100%" height="100%" viewBox="0 0 600 300" style={{ overflow: 'visible' }}>
            {/* Y-axis */}
            <line x1="80" y1="20" x2="80" y2="250" stroke={theme.palette.divider} strokeWidth="2" />
            
            {/* X-axis */}
            <line x1="80" y1="250" x2="580" y2="250" stroke={theme.palette.divider} strokeWidth="2" />
            
            {/* Y-axis ticks and labels */}
            {safeData.map((item, index) => {
              const y = 40 + index * 40;
              return (
                <g key={`y-tick-${index}`}>
                  <line x1="75" y1={y} x2="80" y2={y} stroke={theme.palette.divider} strokeWidth="1" />
                  <text x="70" y={y + 5} textAnchor="end" fontSize="12" fill={theme.palette.text.secondary}>
                    {item.label}
                  </text>
                </g>
              );
            })}
            
            {/* X-axis ticks and grid lines */}
            {(() => {
              let ticks: number[];
              
              // Generate ticks based on actual data range
              if (hasPositive && hasNegative) {
                // Mixed data: show both sides
                const posStep = maxValue <= 5 ? 1 : maxValue <= 10 ? 2 : Math.ceil(maxValue / 4);
                const negStep = Math.abs(minValue) <= 5 ? 1 : Math.abs(minValue) <= 10 ? 2 : Math.ceil(Math.abs(minValue) / 4);
                
                ticks = [0]; // Always include zero
                
                // Add positive ticks
                for (let i = posStep; i <= maxValue; i += posStep) {
                  ticks.push(i);
                }
                
                // Add negative ticks
                for (let i = -negStep; i >= minValue; i -= negStep) {
                  ticks.push(i);
                }
              } else if (hasPositive) {
                // Only positive data: start from 0
                const step = maxValue <= 5 ? 1 : maxValue <= 10 ? 2 : Math.ceil(maxValue / 5);
                ticks = [];
                for (let i = 0; i <= maxValue; i += step) {
                  ticks.push(i);
                }
              } else {
                // Only negative data: end at 0
                const step = Math.abs(minValue) <= 5 ? 1 : Math.abs(minValue) <= 10 ? 2 : Math.ceil(Math.abs(minValue) / 5);
                ticks = [];
                for (let i = 0; i >= minValue; i -= step) {
                  ticks.push(i);
                }
              }
              
              // Remove duplicates and sort
              ticks = [...new Set(ticks)].sort((a, b) => a - b);
              
              return ticks.map((value, i) => {
                // Calculate position based on data range
                let x: number;
                if (hasPositive && hasNegative) {
                  // Mixed: zero at center
                  const zeroX = 80 + 250;
                  x = zeroX + (value / range) * 250;
                } else if (hasPositive) {
                  // Positive only: zero at left
                  x = 80 + (value / maxValue) * 500;
                } else {
                  // Negative only: zero at right
                  x = 580 + (value / minValue) * 500;
                }
                
                return (
                  <g key={`x-tick-${i}`}>
                    <line x1={x} y1="250" x2={x} y2="255" stroke={theme.palette.divider} strokeWidth="1" />
                    <text x={x} y="270" textAnchor="middle" fontSize="12" fill={theme.palette.text.secondary}>
                      {valueFormatter(value)}
                    </text>
                    {/* Grid line */}
                    {value !== 0 && (
                      <line
                        x1={x}
                        y1="20"
                        x2={x}
                        y2="250"
                        stroke={alpha(theme.palette.divider, 0.5)}
                        strokeWidth="1"
                        strokeDasharray="4,4"
                      />
                    )}
                    {/* Zero line - make it more prominent */}
                    {value === 0 && (
                      <line
                        x1={x}
                        y1="20"
                        x2={x}
                        y2="250"
                        stroke={theme.palette.divider}
                        strokeWidth="2"
                      />
                    )}
                  </g>
                );
              });
            })()}
            
            {/* Bars */}
            {safeData.map((item, index) => {
              const barColor = item.color || defaultColors[index % defaultColors.length];
              const y = 25 + index * 40;
              
              let barX: number, barWidth: number;
              
              if (hasPositive && hasNegative) {
                // Mixed data: zero at center
                const zeroX = 80 + 250;
                barWidth = Math.abs((item.value / range) * 250);
                barX = item.value >= 0 ? zeroX : zeroX - barWidth;
              } else if (hasPositive) {
                // Positive only: zero at left
                barWidth = (item.value / maxValue) * 500;
                barX = 80;
              } else {
                // Negative only: zero at right
                barWidth = Math.abs((item.value / minValue) * 500);
                barX = 580 - barWidth;
              }
              
              return (
                <g key={`bar-${index}`}>
                  <Tooltip title={`${item.label}: ${valueFormatter(item.value)}`}>
                    <rect
                      x={barX}
                      y={y}
                      width={barWidth}
                      height="30"
                      fill={barColor}
                      rx="4"
                      ry="4"
                    />
                  </Tooltip>
                  {showValues && (
                    <text
                      x={hasPositive && hasNegative
                        ? (item.value >= 0 ? barX + barWidth + 5 : barX - 5)
                        : hasPositive
                        ? barX + barWidth + 5
                        : barX - 5
                      }
                      y={y + 15}
                      fontSize="12"
                      fill={theme.palette.text.secondary}
                      dominantBaseline="middle"
                      textAnchor={hasPositive && hasNegative
                        ? (item.value >= 0 ? "start" : "end")
                        : hasPositive
                        ? "start"
                        : "end"
                      }
                    >
                      {valueFormatter(item.value)}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        ) : (
          // SVG-based vertical bar chart with axes - wider version
          <svg width="100%" height="100%" viewBox="0 0 550 250" style={{ overflow: 'visible' }}>
            {/* Y-axis */}
            <line x1="50" y1="20" x2="50" y2="200" stroke={theme.palette.divider} strokeWidth="2" />
            
            {/* X-axis */}
            <line x1="50" y1="200" x2="520" y2="200" stroke={theme.palette.divider} strokeWidth="2" />
            
            {/* Y-axis ticks and grid lines */}
            {(() => {
              let ticks: number[];
              
              // Generate ticks based on actual data range
              if (hasPositive && hasNegative) {
                // Mixed data: show both sides
                const posStep = maxValue <= 5 ? 1 : maxValue <= 10 ? 2 : Math.ceil(maxValue / 4);
                const negStep = Math.abs(minValue) <= 5 ? 1 : Math.abs(minValue) <= 10 ? 2 : Math.ceil(Math.abs(minValue) / 4);
                
                ticks = [0]; // Always include zero
                
                // Add positive ticks
                for (let i = posStep; i <= maxValue; i += posStep) {
                  ticks.push(i);
                }
                
                // Add negative ticks
                for (let i = -negStep; i >= minValue; i -= negStep) {
                  ticks.push(i);
                }
              } else if (hasPositive) {
                // Only positive data: start from 0
                const step = maxValue <= 5 ? 1 : maxValue <= 10 ? 2 : Math.ceil(maxValue / 5);
                ticks = [];
                for (let i = 0; i <= maxValue; i += step) {
                  ticks.push(i);
                }
              } else {
                // Only negative data: end at 0
                const step = Math.abs(minValue) <= 5 ? 1 : Math.abs(minValue) <= 10 ? 2 : Math.ceil(Math.abs(minValue) / 5);
                ticks = [];
                for (let i = 0; i >= minValue; i -= step) {
                  ticks.push(i);
                }
              }
              
              // Remove duplicates and sort
              ticks = [...new Set(ticks)].sort((a, b) => a - b);
              
              return ticks.map((value, i) => {
                // Calculate position based on data range
                let y: number;
                if (hasPositive && hasNegative) {
                  // Mixed: zero at center
                  const zeroY = 200 - 90;
                  y = zeroY - (value / range) * 90;
                } else if (hasPositive) {
                  // Positive only: zero at bottom
                  y = 200 - (value / maxValue) * 180;
                } else {
                  // Negative only: zero at top (y=20), negative values below
                  // For value = 0: y = 20
                  // For value = minValue: y = 200
                  y = 20 + (Math.abs(value) / Math.abs(minValue)) * 180;
                }
                return (
                  <g key={`y-tick-${i}`}>
                    <line x1="45" y1={y} x2="50" y2={y} stroke={theme.palette.divider} strokeWidth="1" />
                    <text
                      x="40"
                      y={y + 4}
                      textAnchor="end"
                      fontSize="12"
                      fontWeight="bold"
                      fill={theme.palette.text.primary}
                    >
                      {valueFormatter(value)}
                    </text>
                    {/* Grid line */}
                    {value !== 0 && (
                      <line
                        x1="50"
                        y1={y}
                        x2="520"
                        y2={y}
                        stroke={alpha(theme.palette.divider, 0.3)}
                        strokeWidth="1"
                        strokeDasharray="3,3"
                      />
                    )}
                    {/* Zero line - make it more prominent */}
                    {value === 0 && (
                      <line
                        x1="50"
                        y1={y}
                        x2="520"
                        y2={y}
                        stroke={theme.palette.divider}
                        strokeWidth="2"
                      />
                    )}
                  </g>
                );
              });
            })()}
            
            {/* X-axis ticks and labels */}
            {safeData.map((item, index) => {
              // Calculate bar positions with wider spacing
              const barWidth = Math.min(80, 400 / safeData.length - 10); // Wider adaptive width based on data count
              const spacing = 15;
              const totalWidth = safeData.length * (barWidth + spacing) - spacing; // Subtract last spacing
              const startX = 285 - totalWidth / 2;
              const x = startX + index * (barWidth + spacing);
              
              // Truncate label if too long
              const truncatedLabel = item.label.length > 15
                ? item.label.substring(0, 12) + '...'
                : item.label;
              
              return (
                <g key={`x-tick-${index}`}>
                  <line x1={x + barWidth/2} y1="200" x2={x + barWidth/2} y2="205" stroke={theme.palette.divider} strokeWidth="1" />
                  {/* Rotate labels to prevent overlap with tooltip for full text */}
                  <Tooltip title={item.label}>
                    <text
                      x={x + barWidth/2}
                      y="210"
                      textAnchor="end"
                      fontSize="11"
                      fontWeight="bold"
                      fill={theme.palette.text.primary}
                      transform={`rotate(-45, ${x + barWidth/2}, 210)`}
                      style={{ cursor: 'default' }}
                    >
                      {truncatedLabel}
                    </text>
                  </Tooltip>
                </g>
              );
            })}
            
            {/* Bars */}
            {safeData.map((item, index) => {
              const barColor = item.color || defaultColors[index % defaultColors.length];
              
              // Calculate bar positions with wider spacing
              const barWidth = Math.min(80, 400 / safeData.length - 10); // Wider adaptive width based on data count
              const spacing = 15;
              const totalWidth = safeData.length * (barWidth + spacing) - spacing; // Subtract last spacing
              const startX = 285 - totalWidth / 2;
              const x = startX + index * (barWidth + spacing);
              
              let barY: number, barHeight: number;
              
              if (hasPositive && hasNegative) {
                // Mixed data: zero at center
                const zeroY = 200 - 90;
                barHeight = Math.abs((item.value / range) * 90);
                barY = item.value >= 0 ? zeroY - barHeight : zeroY;
              } else if (hasPositive) {
                // Positive only: zero at bottom
                barHeight = (item.value / maxValue) * 180;
                barY = 200 - barHeight;
              } else {
                // Negative only: zero at top (y=20), bars extend downward
                barHeight = Math.abs((item.value / minValue) * 180);
                barY = 20; // Start from zero line at top
              }
              
              return (
                <g key={`bar-${index}`}>
                  <Tooltip title={`${item.label}: ${valueFormatter(item.value)}`}>
                    <rect
                      x={x}
                      y={barY}
                      width={barWidth}
                      height={barHeight}
                      fill={barColor}
                      rx="3"
                      ry="3"
                    />
                  </Tooltip>
                  {showValues && (
                    <text
                      x={x + barWidth / 2}
                      y={hasPositive && hasNegative
                        ? (item.value >= 0 ? barY - 5 : barY + barHeight + 15)
                        : hasPositive
                        ? barY - 5
                        : barY + barHeight + 15
                      }
                      textAnchor="middle"
                      fontSize="14"
                      fontWeight="bold"
                      fill={theme.palette.text.primary}
                    >
                      {valueFormatter(item.value)}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        )}
      </Box>
    </Paper>
  );
};

export default SimpleBarChart;