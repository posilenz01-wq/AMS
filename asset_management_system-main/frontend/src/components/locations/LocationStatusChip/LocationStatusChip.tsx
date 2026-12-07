import CancelIcon from '@mui/icons-material/Cancel';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import PendingIcon from '@mui/icons-material/Pending';
import { Chip, ChipProps } from '@mui/material';
import React from 'react';

interface LocationStatusChipProps {
  isActive?: boolean;
  pendingWorkflowApproval?: boolean;
  size?: ChipProps['size'];
}

/**
 * Component to display the status of a location as a chip.
 * Shows different colors and icons based on the status:
 * - Active: Green chip with check icon
 * - Inactive: Red chip with cancel icon
 * - Pending Approval: Orange chip with pending icon
 */
const LocationStatusChip: React.FC<LocationStatusChipProps> = ({
  isActive = false,
  pendingWorkflowApproval = false,
  size = 'small',
}) => {
  if (pendingWorkflowApproval) {
    return (
      <Chip
        label="Pending Approval"
        color="warning"
        size={size}
        icon={<PendingIcon />}
      />
    );
  }

  if (isActive) {
    return (
      <Chip
        label="Active"
        color="success"
        size={size}
        icon={<CheckCircleIcon />}
      />
    );
  }

  return (
    <Chip
      label="Inactive"
      color="error"
      size={size}
      icon={<CancelIcon />}
    />
  );
};

export default LocationStatusChip;