import React from 'react';
import {
  Box,
  Chip,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  SelectChangeEvent,
  Typography,
} from '@mui/material';
import {
  Error as ErrorIcon,
  Info as InfoIcon,
  CheckCircle as SuccessIcon,
  Assignment as TaskIcon,
  Warning as WarningIcon,
} from '@mui/icons-material';

interface NotificationTypeFilterProps {
  selectedType: string | null;
  typeBreakdown: Record<string, number>;
  onChange: (type: string | null) => void;
}

const NotificationTypeFilter: React.FC<NotificationTypeFilterProps> = ({
  selectedType,
  typeBreakdown,
  onChange,
}) => {
  const handleChange = (event: SelectChangeEvent<string>) => {
    const value = event.target.value;
    onChange(value === 'all' ? null : value);
  };

  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'error':
        return <ErrorIcon color="error" fontSize="small" />;
      case 'warning':
        return <WarningIcon color="warning" fontSize="small" />;
      case 'success':
        return <SuccessIcon color="success" fontSize="small" />;
      case 'task_assignment':
      case 'task_reminder':
      case 'task_escalation':
        return <TaskIcon color="primary" fontSize="small" />;
      default:
        return <InfoIcon color="info" fontSize="small" />;
    }
  };

  const formatTypeName = (type: string): string => {
    return type.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  // Only show filter if there are multiple types
  if (Object.keys(typeBreakdown).length <= 1) {
    return null;
  }

  return (
    <Box sx={{ mb: 2 }}>
      <FormControl fullWidth size="small">
        <InputLabel id="notification-type-filter-label">Filter by Type</InputLabel>
        <Select
          labelId="notification-type-filter-label"
          id="notification-type-filter"
          value={selectedType || 'all'}
          label="Filter by Type"
          onChange={handleChange}
        >
          <MenuItem value="all">
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
              <Typography>All Notifications</Typography>
              <Chip 
                label={Object.values(typeBreakdown).reduce((sum, count) => sum + count, 0)} 
                size="small" 
                color="primary"
              />
            </Box>
          </MenuItem>
          
          {Object.entries(typeBreakdown).map(([type, count]) => (
            <MenuItem key={type} value={type}>
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Box sx={{ mr: 1 }}>
                    {getNotificationIcon(type)}
                  </Box>
                  <Typography>{formatTypeName(type)}</Typography>
                </Box>
                <Chip label={count} size="small" color="primary" />
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>
    </Box>
  );
};

export default NotificationTypeFilter;