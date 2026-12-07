import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Typography,
  Box,
  CircularProgress,
  Alert,
} from '@mui/material';
import { TRANSFER_STATUS } from '../../config/constants';
import TransferStatusBadge from './TransferStatusBadge';

export interface TransferStatusUpdateModalProps {
  open: boolean;
  onClose: () => void;
  onUpdateStatus: (newStatus: string, reason: string) => Promise<void>;
  currentStatus: string;
  transferId: string;
  loading?: boolean;
  error?: string | null;
}

const TransferStatusUpdateModal: React.FC<TransferStatusUpdateModalProps> = ({
  open,
  onClose,
  onUpdateStatus,
  currentStatus,
  transferId,
  loading = false,
  error = null,
}) => {
  const [newStatus, setNewStatus] = useState<string>('');
  const [reason, setReason] = useState<string>('');
  const [validationError, setValidationError] = useState<string | null>(null);

  // Reset form when modal opens
  useEffect(() => {
    if (open) {
      setNewStatus('');
      setReason('');
      setValidationError(null);
    }
  }, [open]);

  const handleStatusChange = (event: React.ChangeEvent<{ value: unknown }>) => {
    setNewStatus(event.target.value as string);
    setValidationError(null);
  };

  const handleReasonChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setReason(event.target.value);
    setValidationError(null);
  };

  const handleSubmit = async () => {
    // Validate form
    if (!newStatus) {
      setValidationError('Please select a new status');
      return;
    }

    if (!reason) {
      setValidationError('Please provide a reason for the status update');
      return;
    }

    // Submit status update
    try {
      await onUpdateStatus(newStatus, reason);
      // The modal will be closed by the parent component if the update is successful
    } catch (error) {
      // Error handling is done by the parent component
    }
  };

  // Get available status transitions based on current status
  const getAvailableStatusTransitions = (currentStatus: string): string[] => {
    switch (currentStatus) {
      case TRANSFER_STATUS.DRAFT:
        return [TRANSFER_STATUS.PENDING, TRANSFER_STATUS.CANCELLED];
      case TRANSFER_STATUS.PENDING:
        return [TRANSFER_STATUS.APPROVED, TRANSFER_STATUS.REJECTED, TRANSFER_STATUS.CANCELLED];
      case TRANSFER_STATUS.APPROVED:
        return [TRANSFER_STATUS.IN_TRANSIT, TRANSFER_STATUS.CANCELLED];
      case TRANSFER_STATUS.IN_TRANSIT:
        return [TRANSFER_STATUS.ARRIVED, TRANSFER_STATUS.CANCELLED];
      case TRANSFER_STATUS.ARRIVED:
        return [TRANSFER_STATUS.RECEIVED, TRANSFER_STATUS.CANCELLED];
      case TRANSFER_STATUS.RECEIVED:
        return [TRANSFER_STATUS.COMPLETED];
      case TRANSFER_STATUS.REJECTED:
      case TRANSFER_STATUS.COMPLETED:
      case TRANSFER_STATUS.CANCELLED:
        return []; // Terminal states, no transitions allowed
      default:
        return Object.values(TRANSFER_STATUS);
    }
  };

  const availableStatusTransitions = getAvailableStatusTransitions(currentStatus);

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Update Transfer Status</DialogTitle>
      <DialogContent>
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Transfer ID
          </Typography>
          <Typography variant="body1">{transferId}</Typography>
        </Box>

        <Box sx={{ mb: 3, display: 'flex', alignItems: 'center' }}>
          <Typography variant="subtitle2" sx={{ mr: 1 }}>
            Current Status:
          </Typography>
          <TransferStatusBadge status={currentStatus} />
        </Box>

        {availableStatusTransitions.length === 0 ? (
          <Alert severity="info" sx={{ mb: 2 }}>
            This transfer is in a terminal state and cannot be updated.
          </Alert>
        ) : (
          <>
            <FormControl fullWidth sx={{ mb: 3 }}>
              <InputLabel id="new-status-label">New Status</InputLabel>
              <Select
                labelId="new-status-label"
                id="new-status"
                value={newStatus}
                onChange={handleStatusChange}
                label="New Status"
                disabled={loading}
              >
                <MenuItem value="" disabled>
                  <em>Select a new status</em>
                </MenuItem>
                {availableStatusTransitions.map((status) => (
                  <MenuItem key={status} value={status}>
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      <TransferStatusBadge status={status} size="small" sx={{ mr: 1 }} />
                      <Typography variant="body1">
                        {status === TRANSFER_STATUS.DRAFT
                          ? 'Draft'
                          : status === TRANSFER_STATUS.PENDING
                          ? 'Pending'
                          : status === TRANSFER_STATUS.APPROVED
                          ? 'Approved'
                          : status === TRANSFER_STATUS.REJECTED
                          ? 'Rejected'
                          : status === TRANSFER_STATUS.COMPLETED
                          ? 'Completed'
                          : status === TRANSFER_STATUS.CANCELLED
                          ? 'Cancelled'
                          : status === TRANSFER_STATUS.IN_TRANSIT
                          ? 'In Transit'
                          : status === TRANSFER_STATUS.ARRIVED
                          ? 'Arrived'
                          : status === TRANSFER_STATUS.RECEIVED
                          ? 'Received'
                          : 'Unknown'}
                      </Typography>
                    </Box>
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <TextField
              fullWidth
              id="reason"
              label="Reason for Status Update"
              multiline
              rows={3}
              value={reason}
              onChange={handleReasonChange}
              disabled={loading}
              required
              sx={{ mb: 2 }}
            />
          </>
        )}

        {validationError && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {validationError}
          </Alert>
        )}

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>
          Cancel
        </Button>
        <Button
          onClick={handleSubmit}
          color="primary"
          disabled={loading || availableStatusTransitions.length === 0}
          startIcon={loading ? <CircularProgress size={20} /> : null}
        >
          Update Status
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default TransferStatusUpdateModal;