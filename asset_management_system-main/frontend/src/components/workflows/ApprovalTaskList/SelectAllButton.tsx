import React from 'react';
import {
  Button,
  Tooltip,
  Box,
  Typography,
  Chip,
} from '@mui/material';
import {
  SelectAll as SelectAllIcon,
  Deselect as DeselectIcon,
} from '@mui/icons-material';

interface SelectAllButtonProps {
  selectedCount: number;
  totalSelectable: number;
  totalOnPage: number;
  isAllSelected: boolean;
  onSelectAll: () => void;
  disabled?: boolean;
  isAllTasksView?: boolean;
}

const SelectAllButton: React.FC<SelectAllButtonProps> = ({
  selectedCount,
  totalSelectable,
  totalOnPage,
  isAllSelected,
  onSelectAll,
  disabled = false,
  isAllTasksView = false,
}) => {
  const getButtonText = () => {
    if (isAllSelected) {
      return 'Deselect All';
    }
    return 'Select All';
  };

  const getTooltipText = () => {
    if (isAllTasksView) {
      return `Select all ${totalSelectable} pending tasks on this page (${totalOnPage} total tasks shown)`;
    }
    return `Select all ${totalSelectable} tasks on this page`;
  };

  const getStatusText = () => {
    if (selectedCount > 0) {
      return `${selectedCount} of ${totalSelectable} selected`;
    }
    if (isAllTasksView && totalSelectable < totalOnPage) {
      return `${totalSelectable} pending tasks available to select`;
    }
    return `${totalSelectable} tasks available to select`;
  };

  return (
    <Box
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 2,
        p: 2,
        backgroundColor: 'background.paper',
        borderRadius: 1,
        border: '1px solid',
        borderColor: 'divider',
      }}
    >
      {/* Enhanced Select All Button */}
      <Tooltip title={getTooltipText()} arrow>
        <Button
          variant={isAllSelected ? 'outlined' : 'contained'}
          color={isAllSelected ? 'primary' : 'primary'}
          size="medium"
          startIcon={isAllSelected ? <DeselectIcon /> : <SelectAllIcon />}
          onClick={onSelectAll}
          disabled={disabled || totalSelectable === 0}
          sx={{
            minWidth: 140,
            fontWeight: 600,
            textTransform: 'none',
            boxShadow: isAllSelected ? 'none' : 1,
            borderRadius: 2,
            px: 3,
            py: 1,
            color: isAllSelected ? 'primary.main' : 'white',
            borderColor: isAllSelected ? 'primary.main' : 'primary.main',
            backgroundColor: isAllSelected ? 'transparent' : 'primary.main',
            '&:hover': {
              boxShadow: isAllSelected ? 1 : 2,
              transform: 'translateY(-1px)',
              color: isAllSelected ? 'primary.dark' : 'white',
              borderColor: isAllSelected ? 'primary.dark' : 'primary.dark',
              backgroundColor: isAllSelected ? 'primary.light' : 'primary.dark',
            },
            transition: 'all 0.2s ease-in-out',
          }}
        >
          {getButtonText()}
        </Button>
      </Tooltip>

      {/* Status Information */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, ml: 'auto' }}>
        <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 500 }}>
          {getStatusText()}
        </Typography>
        
        {isAllTasksView && totalSelectable < totalOnPage && (
          <Tooltip title="Only pending tasks can be selected in All Tasks view" arrow>
            <Chip
              label="Pending only"
              size="small"
              color="warning"
              variant="outlined"
              sx={{ fontSize: '0.75rem', height: 20 }}
            />
          </Tooltip>
        )}
      </Box>
    </Box>
  );
};

export default SelectAllButton;