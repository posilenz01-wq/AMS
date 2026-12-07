import React from 'react';
import {
  Card,
  CardContent,
  Typography,
  Box,
  useTheme,
  alpha,
  CircularProgress,
  SvgIconProps
} from '@mui/material';
import {
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon
} from '@mui/icons-material';

// Props interface
export interface MetricsCardProps {
  title: string;
  value: number | string;
  subtitle?: string;
  icon?: React.ReactElement<SvgIconProps>;
  color?: 'primary' | 'success' | 'warning' | 'error' | 'info';
  loading?: boolean;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  onClick?: () => void;
  clickable?: boolean;
}

const MetricsCard: React.FC<MetricsCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  color = 'primary',
  loading = false,
  trend,
  trendValue,
  onClick,
  clickable = false
}) => {
  const theme = useTheme();
  
  // Define color based on the prop
  const getColor = () => {
    switch (color) {
      case 'success':
        return theme.palette.success.main;
      case 'warning':
        return theme.palette.warning.main;
      case 'error':
        return theme.palette.error.main;
      case 'info':
        return theme.palette.info.main;
      default:
        return theme.palette.primary.main;
    }
  };
  
  // Get trend icon
  const getTrendIcon = () => {
    switch (trend) {
      case 'up':
        return <TrendingUpIcon fontSize="small" sx={{ color: theme.palette.success.main }} />;
      case 'down':
        return <TrendingDownIcon fontSize="small" sx={{ color: theme.palette.error.main }} />;
      default:
        return null;
    }
  };
  
  return (
    <Card
      elevation={0}
      onClick={clickable ? onClick : undefined}
      sx={{
        borderRadius: 2,
        border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
        overflow: 'hidden',
        height: '100%',
        cursor: clickable ? 'pointer' : 'default',
        transition: 'transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out',
        '&:hover': {
          transform: clickable ? 'translateY(-4px)' : 'translateY(-2px)',
          boxShadow: theme.shadows[2],
        },
      }}
    >
      <CardContent sx={{ p: 3 }}>
        {loading ? (
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              height: 100,
              width: '100%'
            }}
          >
            <CircularProgress size={24} />
          </Box>
        ) : (
          <>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
              <Typography
                variant="subtitle2"
                sx={{
                  color: theme.palette.text.secondary,
                  fontWeight: 500
                }}
              >
                {title}
              </Typography>
              {icon && (
                <Box
                  sx={{
                    display: 'flex',
                    justifyContent: 'center',
                    alignItems: 'center',
                    width: 40,
                    height: 40,
                    borderRadius: '50%',
                    backgroundColor: alpha(getColor(), 0.1),
                    color: getColor()
                  }}
                >
                  {icon}
                </Box>
              )}
            </Box>
            
            <Typography
              variant="h4"
              sx={{
                fontWeight: 600,
                color: theme.palette.text.primary,
                mb: 1
              }}
            >
              {value}
            </Typography>
            
            {(subtitle || trend) && (
              <Box sx={{ display: 'flex', alignItems: 'center', mt: 1 }}>
                {trend && (
                  <Box sx={{ display: 'flex', alignItems: 'center', mr: 1 }}>
                    {getTrendIcon()}
                    {trendValue && (
                      <Typography
                        variant="caption"
                        sx={{
                          ml: 0.5,
                          color: trend === 'up' ? theme.palette.success.main : 
                                 trend === 'down' ? theme.palette.error.main : 
                                 theme.palette.text.secondary
                        }}
                      >
                        {trendValue}
                      </Typography>
                    )}
                  </Box>
                )}
                
                {subtitle && (
                  <Typography
                    variant="caption"
                    sx={{
                      color: theme.palette.text.secondary
                    }}
                  >
                    {subtitle}
                  </Typography>
                )}
              </Box>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
};

export default MetricsCard;