import React, { useState } from 'react';
import {
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  TextField,
  CircularProgress
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { format } from 'date-fns';
import { CheckCircle as ApproveIcon, Cancel as DeclineIcon } from '@mui/icons-material';

interface ReverificationActionsProps {
  onApprove: (comments: string) => void;
  onDecline: (revisedEndDate: string, comments: string) => void;
  onCancel: () => void;
}

const ReverificationActions: React.FC<ReverificationActionsProps> = ({
  onApprove,
  onDecline,
  onCancel
}) => {
  const [approveDialogOpen, setApproveDialogOpen] = useState(false);
  const [declineDialogOpen, setDeclineDialogOpen] = useState(false);
  const [comments, setComments] = useState('');
  const [revisedEndDate, setRevisedEndDate] = useState<Date | null>(null);
  const [loading, setLoading] = useState(false);
  const [dateError, setDateError] = useState<string | null>(null);

  const handleApproveClick = () => {
    setApproveDialogOpen(true);
  };

  const handleDeclineClick = () => {
    setDeclineDialogOpen(true);
  };

  const handleApproveConfirm = () => {
    setLoading(true);
    onApprove(comments);
    setApproveDialogOpen(false);
    setLoading(false);
  };

  const handleDeclineConfirm = () => {
    if (!revisedEndDate) {
      setDateError('Please select a revised end date');
      return;
    }

    setLoading(true);
    const formattedDate = format(revisedEndDate, 'yyyy-MM-dd');
    onDecline(formattedDate, comments);
    setDeclineDialogOpen(false);
    setLoading(false);
  };

  const handleCommentsChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setComments(event.target.value);
  };

  const handleDateChange = (date: Date | null) => {
    if (date && !isNaN(date.getTime())) {
      setRevisedEndDate(date);
      setDateError(null);
    }
  };

  return (
    <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2, mt: 3 }}>
      <Button
        variant="outlined"
        color="inherit"
        onClick={onCancel}
        disabled={loading}
      >
        Cancel
      </Button>
      <Button
        variant="outlined"
        color="error"
        startIcon={<DeclineIcon />}
        onClick={handleDeclineClick}
        disabled={loading}
      >
        Decline
      </Button>
      <Button
        variant="contained"
        color="success"
        startIcon={<ApproveIcon />}
        onClick={handleApproveClick}
        disabled={loading}
      >
        {loading ? <CircularProgress size={24} /> : 'Approve'}
      </Button>

      {/* Approve Confirmation Dialog */}
      <Dialog
        open={approveDialogOpen}
        onClose={() => setApproveDialogOpen(false)}
        aria-labelledby="approve-dialog-title"
        aria-describedby="approve-dialog-description"
      >
        <DialogTitle id="approve-dialog-title">
          Approve Audit
        </DialogTitle>
        <DialogContent>
          <DialogContentText id="approve-dialog-description">
            Are you sure you want to approve this audit? This will mark the audit as completed.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            id="comments"
            label="Comments (Optional)"
            type="text"
            fullWidth
            multiline
            rows={4}
            value={comments}
            onChange={handleCommentsChange}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setApproveDialogOpen(false)} color="inherit">
            Cancel
          </Button>
          <Button
            onClick={handleApproveConfirm}
            color="success"
            variant="contained"
            size="medium"
            sx={{
              minWidth: '100px',
              height: '40px',
              fontSize: '0.875rem',
              whiteSpace: 'nowrap'
            }}
          >
            Approve
          </Button>
        </DialogActions>
      </Dialog>

      {/* Decline Confirmation Dialog */}
      <Dialog
        open={declineDialogOpen}
        onClose={() => setDeclineDialogOpen(false)}
        aria-labelledby="decline-dialog-title"
        aria-describedby="decline-dialog-description"
      >
        <DialogTitle id="decline-dialog-title">
          Decline Audit
        </DialogTitle>
        <DialogContent>
          <DialogContentText id="decline-dialog-description">
            Are you sure you want to decline this audit? This will reset all asset statuses and return the audit to pending status.
          </DialogContentText>
          <Box sx={{ mt: 2, mb: 2 }}>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                label="Revised End Date *"
                value={revisedEndDate}
                onChange={handleDateChange}
                slotProps={{
                  textField: {
                    fullWidth: true,
                    error: !!dateError,
                    helperText: dateError,
                    required: true
                  },
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
              />
            </LocalizationProvider>
          </Box>
          <TextField
            margin="dense"
            id="decline-comments"
            label="Comments (Optional)"
            type="text"
            fullWidth
            multiline
            rows={4}
            value={comments}
            onChange={handleCommentsChange}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeclineDialogOpen(false)} color="inherit">
            Cancel
          </Button>
          <Button
            onClick={handleDeclineConfirm}
            color="error"
            variant="contained"
            size="medium"
            sx={{
              minWidth: '100px',
              height: '40px',
              fontSize: '0.875rem',
              whiteSpace: 'nowrap'
            }}
          >
            Decline
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default ReverificationActions;