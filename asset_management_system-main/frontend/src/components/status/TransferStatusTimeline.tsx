import React from 'react';
import {
  Timeline,
  TimelineItem,
  TimelineSeparator,
  TimelineConnector,
  TimelineContent,
  TimelineDot,
  TimelineOppositeContent,
} from '@mui/lab';
import {
  Typography,
  Paper,
  Box,
  Tooltip,
  Chip,
} from '@mui/material';
import {
  CheckCircle as CompletedIcon,
  Error as ErrorIcon,
  HourglassEmpty as PendingIcon,
  CheckCircleOutline as ApprovedIcon,
  Cancel as RejectedIcon,
  Block as CancelledIcon,
  DriveFileRenameOutline as DraftIcon,
  Sensors as RFIDIcon,
  LocalShipping as TransitIcon,
  Place as ArrivedIcon,
  VerifiedUser as ReceivedIcon,
  Person as UserIcon,
} from '@mui/icons-material';
import { TRANSFER_STATUS } from '../../config/constants';
import { formatDate as formatDateUtil } from '../../utils/formatters';

export interface StatusHistoryItem {
  id: string;
  status: string;
  timestamp: string;
  user?: {
    id: string;
    name: string;
    email?: string;
  } | null;
  reason?: string;
  comments?: string;
  is_rfid_triggered?: boolean;
  reader_name?: string;
  location_name?: string;
}

export interface TransferStatusTimelineProps {
  statusHistory: StatusHistoryItem[];
  showOppositeContent?: boolean;
  maxItems?: number;
}

const TransferStatusTimeline: React.FC<TransferStatusTimelineProps> = ({
  statusHistory,
  showOppositeContent = true,
  maxItems,
}) => {
  // Sort status history by timestamp (newest first)
  const sortedHistory = [...statusHistory].sort((a, b) => 
    new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
  );

  // Limit the number of items if maxItems is provided
  const displayedHistory = maxItems ? sortedHistory.slice(0, maxItems) : sortedHistory;

  const getStatusIcon = (status: string, isRFIDTriggered: boolean = false) => {
    if (isRFIDTriggered) {
      return <RFIDIcon color="primary" />;
    }

    switch (status) {
      case TRANSFER_STATUS.DRAFT:
        return <DraftIcon color="action" />;
      case TRANSFER_STATUS.PENDING:
        return <PendingIcon color="warning" />;
      case TRANSFER_STATUS.APPROVED:
        return <ApprovedIcon color="success" />;
      case TRANSFER_STATUS.REJECTED:
        return <RejectedIcon color="error" />;
      case TRANSFER_STATUS.COMPLETED:
        return <CompletedIcon color="success" />;
      case TRANSFER_STATUS.CANCELLED:
        return <CancelledIcon color="error" />;
      case TRANSFER_STATUS.IN_TRANSIT:
        return <TransitIcon color="info" />;
      case TRANSFER_STATUS.ARRIVED:
        return <ArrivedIcon color="info" />;
      case TRANSFER_STATUS.RECEIVED:
        return <ReceivedIcon color="success" />;
      default:
        return <ErrorIcon color="error" />;
    }
  };

  const getStatusColor = (status: string): 'primary' | 'secondary' | 'error' | 'info' | 'success' | 'warning' | 'grey' => {
    switch (status) {
      case TRANSFER_STATUS.DRAFT:
        return 'grey';
      case TRANSFER_STATUS.PENDING:
        return 'warning';
      case TRANSFER_STATUS.APPROVED:
        return 'success';
      case TRANSFER_STATUS.REJECTED:
        return 'error';
      case TRANSFER_STATUS.COMPLETED:
        return 'success';
      case TRANSFER_STATUS.CANCELLED:
        return 'error';
      case TRANSFER_STATUS.IN_TRANSIT:
        return 'info';
      case TRANSFER_STATUS.ARRIVED:
        return 'info';
      case TRANSFER_STATUS.RECEIVED:
        return 'success';
      default:
        return 'grey';
    }
  };

  const getStatusLabel = (status: string): string => {
    switch (status) {
      case TRANSFER_STATUS.DRAFT:
        return 'Draft';
      case TRANSFER_STATUS.PENDING:
        return 'Pending';
      case TRANSFER_STATUS.APPROVED:
        return 'Approved';
      case TRANSFER_STATUS.REJECTED:
        return 'Rejected';
      case TRANSFER_STATUS.COMPLETED:
        return 'Completed';
      case TRANSFER_STATUS.CANCELLED:
        return 'Cancelled';
      case TRANSFER_STATUS.IN_TRANSIT:
        return 'In Transit';
      case TRANSFER_STATUS.ARRIVED:
        return 'Arrived';
      case TRANSFER_STATUS.RECEIVED:
        return 'Received';
      default:
        return 'Unknown';
    }
  };

  const formatDate = (dateString: string): string => formatDateUtil(dateString, 'MMM d, yyyy h:mm a', 'Invalid date');

  if (!statusHistory || statusHistory.length === 0) {
    return (
      <Paper sx={{ p: 2, bgcolor: 'background.paper' }}>
        <Typography variant="body1" color="text.secondary" align="center">
          No status history available
        </Typography>
      </Paper>
    );
  }

  return (
    <Timeline position={showOppositeContent ? 'alternate' : 'right'}>
      {displayedHistory.map((item, index) => (
        <TimelineItem key={item.id || index}>
          {showOppositeContent && (
            <TimelineOppositeContent sx={{ m: 'auto 0' }}>
              <Typography variant="body2" color="text.secondary">
                {formatDate(item.timestamp)}
              </Typography>
            </TimelineOppositeContent>
          )}
          <TimelineSeparator>
            <TimelineDot color={getStatusColor(item.status)}>
              {getStatusIcon(item.status, item.is_rfid_triggered)}
            </TimelineDot>
            {index < displayedHistory.length - 1 && <TimelineConnector />}
          </TimelineSeparator>
          <TimelineContent sx={{ py: '12px', px: 2 }}>
            <Paper elevation={3} sx={{ p: 2 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                <Typography variant="h6" component="span">
                  {getStatusLabel(item.status)}
                </Typography>
                {item.is_rfid_triggered && (
                  <Tooltip title="Triggered by RFID scan">
                    <Chip 
                      icon={<RFIDIcon />} 
                      label="RFID" 
                      size="small" 
                      color="primary" 
                      variant="outlined" 
                    />
                  </Tooltip>
                )}
              </Box>
              
              {!showOppositeContent && (
                <Typography variant="body2" color="text.secondary">
                  {formatDate(item.timestamp)}
                </Typography>
              )}
              
              {item.user && (
                <Box sx={{ display: 'flex', alignItems: 'center', mt: 1 }}>
                  <UserIcon fontSize="small" sx={{ mr: 0.5 }} />
                  <Typography variant="body2">
                    {item.user.name || item.user.email || `User ${item.user.id.substring(0, 8)}`}
                  </Typography>
                </Box>
              )}
              
              {item.reason && (
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Reason: {item.reason}
                </Typography>
              )}
              
              {item.comments && (
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Comments: {item.comments}
                </Typography>
              )}
              
              {item.is_rfid_triggered && item.reader_name && (
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Reader: {item.reader_name}
                </Typography>
              )}
              
              {item.is_rfid_triggered && item.location_name && (
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Location: {item.location_name}
                </Typography>
              )}
            </Paper>
          </TimelineContent>
        </TimelineItem>
      ))}
    </Timeline>
  );
};

export default TransferStatusTimeline;