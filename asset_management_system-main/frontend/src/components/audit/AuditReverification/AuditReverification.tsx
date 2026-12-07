import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  FormControl,
  FormControlLabel,
  RadioGroup,
  Radio,
  FormHelperText,
  CircularProgress,
  Alert
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { format } from 'date-fns';

interface AuditReverificationProps {
  onApprove: () => void;
  onDecline: (revisedEndDate: string, comments: string) => void;
  onCancel: () => void;
}

const AuditReverification: React.FC<AuditReverificationProps> = ({
  onApprove,
  onDecline,
  onCancel
}) => {
  const [action, setAction] = useState<'approve' | 'decline' | ''>('');
  const [revisedEndDate, setRevisedEndDate] = useState<Date | null>(null);
  const [comments, setComments] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [formErrors, setFormErrors] = useState<{
    action?: string;
    revisedEndDate?: string;
  }>({});

  const handleActionChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setAction(event.target.value as 'approve' | 'decline');
    setFormErrors({});
  };

  const handleCommentsChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setComments(event.target.value);
  };

  const handleDateChange = (date: Date | null) => {
    if (date && !isNaN(date.getTime())) {
      setRevisedEndDate(date);
      setFormErrors({
        ...formErrors,
        revisedEndDate: undefined
      });
    }
  };

  const validateForm = (): boolean => {
    const errors: {
      action?: string;
      revisedEndDate?: string;
    } = {};

    if (!action) {
      errors.action = 'Please select an action';
    }

    if (action === 'decline' && !revisedEndDate) {
      errors.revisedEndDate = 'Please select a revised end date';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();

    if (!validateForm()) {
      return;
    }

    setLoading(true);
    setError(null);

    try {
      if (action === 'approve') {
        onApprove();
      } else if (action === 'decline' && revisedEndDate) {
        const formattedDate = format(revisedEndDate, 'yyyy-MM-dd');
        onDecline(formattedDate, comments);
      }
    } catch (err) {
      console.error('Error submitting re-verification:', err);
      setError('Failed to submit re-verification. Please try again.');
      setLoading(false);
    }
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Audit Re-verification
      </Typography>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Please review the audit results and either approve them or decline them with a revised end date.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      <Box component="form" onSubmit={handleSubmit} noValidate>
        <FormControl 
          component="fieldset" 
          error={!!formErrors.action} 
          sx={{ mb: 3, width: '100%' }}
        >
          <Typography variant="subtitle2" gutterBottom>
            Action*
          </Typography>
          <RadioGroup
            name="action"
            value={action}
            onChange={handleActionChange}
          >
            <FormControlLabel 
              value="approve" 
              control={<Radio />} 
              label="Approve - The audit results are accurate and complete" 
            />
            <FormControlLabel 
              value="decline" 
              control={<Radio />} 
              label="Decline - The audit needs to be revised or extended" 
            />
          </RadioGroup>
          {formErrors.action && <FormHelperText>{formErrors.action}</FormHelperText>}
        </FormControl>

        {action === 'decline' && (
          <>
            <Box sx={{ mb: 3 }}>
              <Typography variant="subtitle2" gutterBottom>
                Revised End Date*
              </Typography>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  value={revisedEndDate}
                  onChange={handleDateChange}
                  slotProps={{
                    textField: {
                      fullWidth: true,
                      error: !!formErrors.revisedEndDate,
                      helperText: formErrors.revisedEndDate,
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
              fullWidth
              id="comments"
              name="comments"
              label="Comments"
              multiline
              rows={4}
              value={comments}
              onChange={handleCommentsChange}
              placeholder="Please provide reasons for declining and any specific instructions for the auditor"
              sx={{ mb: 3 }}
            />
          </>
        )}

        <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
          <Button 
            variant="outlined" 
            onClick={onCancel}
            disabled={loading}
          >
            Cancel
          </Button>
          <Button 
            type="submit" 
            variant="contained" 
            color={action === 'approve' ? 'success' : 'primary'}
            disabled={loading}
          >
            {loading ? <CircularProgress size={24} /> : action === 'approve' ? 'Approve Audit' : 'Submit Feedback'}
          </Button>
        </Box>
      </Box>
    </Paper>
  );
};

export default AuditReverification;