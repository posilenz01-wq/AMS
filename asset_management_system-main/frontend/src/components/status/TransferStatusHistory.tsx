import React, { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Typography,
  Paper,
  Button,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  Edit as EditIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import {
  fetchTransferStatusHistory,
  updateTransferStatus,
  selectStatusHistory,
  selectLoading,
  selectError,
} from '../../store/slices/transferStatusAutomationSlice';
import { AppDispatch } from '../../store/store';
import TransferStatusTimeline from './TransferStatusTimeline';
import TransferStatusUpdateModal from './TransferStatusUpdateModal';
import TransferStatusBadge from './TransferStatusBadge';

interface TransferStatusHistoryProps {
  transferId: string;
  currentStatus: string;
  showUpdateButton?: boolean;
}

const TransferStatusHistory: React.FC<TransferStatusHistoryProps> = ({
  transferId,
  currentStatus,
  showUpdateButton = true,
}) => {
  const dispatch = useDispatch<AppDispatch>();
  const statusHistory = useSelector(selectStatusHistory);
  const loading = useSelector(selectLoading);
  const error = useSelector(selectError);

  const [updateModalOpen, setUpdateModalOpen] = useState(false);
  const [updateError, setUpdateError] = useState<string | null>(null);

  // Fetch status history on mount and when transferId changes
  useEffect(() => {
    if (transferId) {
      dispatch(fetchTransferStatusHistory(transferId));
    }
  }, [dispatch, transferId]);

  // Handle refresh button click
  const handleRefresh = () => {
    dispatch(fetchTransferStatusHistory(transferId));
  };

  // Handle update button click
  const handleUpdateClick = () => {
    setUpdateModalOpen(true);
    setUpdateError(null);
  };

  // Handle update modal close
  const handleUpdateModalClose = () => {
    setUpdateModalOpen(false);
  };

  // Handle status update
  const handleUpdateStatus = async (newStatus: string, reason: string) => {
    try {
      await dispatch(
        updateTransferStatus({
          transferId,
          newStatus,
          reason,
        })
      ).unwrap();
      
      // Close the modal
      setUpdateModalOpen(false);
      
      // Refresh the status history
      dispatch(fetchTransferStatusHistory(transferId));
      
      // Clear any errors
      setUpdateError(null);
    } catch (error: any) {
      // Set error message
      setUpdateError(error.message || 'Failed to update status');
    }
  };

  return (
    <Paper sx={{ p: 3, mb: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Typography variant="h6">Status History</Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          {showUpdateButton && (
            <Button
              variant="outlined"
              startIcon={<EditIcon />}
              onClick={handleUpdateClick}
              disabled={loading}
            >
              Update Status
            </Button>
          )}
          <Button
            variant="outlined"
            startIcon={<RefreshIcon />}
            onClick={handleRefresh}
            disabled={loading}
          >
            Refresh
          </Button>
        </Box>
      </Box>

      <Box sx={{ mb: 2 }}>
        <Typography variant="subtitle1" gutterBottom>
          Current Status:
        </Typography>
        <TransferStatusBadge status={currentStatus} size="medium" />
      </Box>

      {loading && !statusHistory.length ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      ) : error ? (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      ) : statusHistory.length === 0 ? (
        <Alert severity="info" sx={{ mb: 2 }}>
          No status history available
        </Alert>
      ) : (
        <TransferStatusTimeline statusHistory={statusHistory} />
      )}

      <TransferStatusUpdateModal
        open={updateModalOpen}
        onClose={handleUpdateModalClose}
        onUpdateStatus={handleUpdateStatus}
        currentStatus={currentStatus}
        transferId={transferId}
        loading={loading}
        error={updateError}
      />
    </Paper>
  );
};

export default TransferStatusHistory;