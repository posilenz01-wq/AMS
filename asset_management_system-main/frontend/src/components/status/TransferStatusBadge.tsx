import React from 'react';
import { Chip, Tooltip, Box, Typography } from '@mui/material';
import {
  CheckCircle as CompletedIcon,
  Error as ErrorIcon,
  HourglassEmpty as PendingIcon,
  CheckCircleOutline as ApprovedIcon,
  Cancel as RejectedIcon,
  Block as CancelledIcon,
  DriveFileRenameOutline as DraftIcon,
} from '@mui/icons-material';
import { TRANSFER_STATUS } from '../../config/constants';

export interface TransferStatusBadgeProps {
  status: string;
  showLabel?: boolean;
  showIcon?: boolean;
  size?: 'small' | 'medium';
  tooltipPlacement?: 'top' | 'bottom' | 'left' | 'right';
  animated?: boolean;
  onClick?: () => void;
}

const TransferStatusBadge: React.FC<TransferStatusBadgeProps> = ({
  status,
  showLabel = true,
  showIcon = true,
  size = 'medium',
  tooltipPlacement = 'top',
  animated = false,
  onClick,
}) => {
  const getStatusConfig = (status: string) => {
    switch (status) {
      case TRANSFER_STATUS.DRAFT:
        return {
          label: 'Draft',
          color: 'default' as const,
          icon: <DraftIcon />,
          description: 'Transfer request is in draft state and has not been submitted yet.',
        };
      case TRANSFER_STATUS.PENDING:
        return {
          label: 'Pending',
          color: 'warning' as const,
          icon: <PendingIcon />,
          description: 'Transfer request is pending approval.',
        };
      case TRANSFER_STATUS.APPROVED:
        return {
          label: 'Approved',
          color: 'success' as const,
          icon: <ApprovedIcon />,
          description: 'Transfer request has been approved and is ready for processing.',
        };
      case TRANSFER_STATUS.REJECTED:
        return {
          label: 'Rejected',
          color: 'error' as const,
          icon: <RejectedIcon />,
          description: 'Transfer request has been rejected.',
        };
      case TRANSFER_STATUS.COMPLETED:
        return {
          label: 'Completed',
          color: 'primary' as const,
          icon: <CompletedIcon />,
          description: 'Transfer has been completed successfully.',
        };
      case TRANSFER_STATUS.CANCELLED:
        return {
          label: 'Cancelled',
          color: 'default' as const,
          icon: <CancelledIcon />,
          description: 'Transfer request has been cancelled.',
        };
      case TRANSFER_STATUS.IN_TRANSIT:
        return {
          label: 'In Transit',
          color: 'info' as const,
          icon: <PendingIcon />,
          description: 'Assets are currently in transit.',
        };
      case TRANSFER_STATUS.ARRIVED:
        return {
          label: 'Arrived',
          color: 'info' as const,
          icon: <ApprovedIcon />,
          description: 'Assets have arrived at the destination.',
        };
      case TRANSFER_STATUS.RECEIVED:
        return {
          label: 'Received',
          color: 'success' as const,
          icon: <CompletedIcon />,
          description: 'Assets have been received and verified.',
        };
      default:
        return {
          label: 'Unknown',
          color: 'default' as const,
          icon: <ErrorIcon />,
          description: 'Unknown transfer status.',
        };
    }
  };

  const statusConfig = getStatusConfig(status);

  const chipContent = (
    <Chip
      label={showLabel ? statusConfig.label : undefined}
      color={statusConfig.color}
      size={size}
      icon={showIcon ? statusConfig.icon : undefined}
      onClick={onClick}
      sx={{
        animation: animated ? 'pulse 1.5s infinite' : 'none',
        '@keyframes pulse': {
          '0%': {
            boxShadow: '0 0 0 0 rgba(0, 0, 0, 0.2)',
          },
          '70%': {
            boxShadow: '0 0 0 6px rgba(0, 0, 0, 0)',
          },
          '100%': {
            boxShadow: '0 0 0 0 rgba(0, 0, 0, 0)',
          },
        },
      }}
    />
  );

  return (
    <Tooltip title={statusConfig.description} placement={tooltipPlacement} arrow>
      {chipContent}
    </Tooltip>
  );
};

export default TransferStatusBadge;