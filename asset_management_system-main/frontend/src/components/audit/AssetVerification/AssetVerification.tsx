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

interface AssetVerificationProps {
  assetName: string;
  onVerify: (status: 'present' | 'not_present', remarks: string) => void;
  onCancel: () => void;
}

const AssetVerification: React.FC<AssetVerificationProps> = ({
  assetName,
  onVerify,
  onCancel
}) => {
  const [status, setStatus] = useState<'present' | 'not_present' | ''>('');
  const [remarks, setRemarks] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);

  const handleStatusChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setStatus(event.target.value as 'present' | 'not_present');
    setStatusError(null);
  };

  const handleRemarksChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRemarks(event.target.value);
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    
    // Validate form
    if (!status) {
      setStatusError('Please select a verification status');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      onVerify(status, remarks);
    } catch (err) {
      console.error('Error verifying asset:', err);
      setError('Failed to verify asset. Please try again.');
      setLoading(false);
    }
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Verify Asset: {assetName}
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      <Box component="form" onSubmit={handleSubmit} noValidate>
        <FormControl 
          component="fieldset" 
          error={!!statusError} 
          sx={{ mb: 3, width: '100%' }}
        >
          <Typography variant="subtitle2" gutterBottom>
            Verification Status*
          </Typography>
          <RadioGroup
            name="verification-status"
            value={status}
            onChange={handleStatusChange}
          >
            <FormControlLabel 
              value="present" 
              control={<Radio />} 
              label="Present - Asset is physically present at the expected location" 
            />
            <FormControlLabel 
              value="not_present" 
              control={<Radio />} 
              label="Not Present - Asset is missing or not at the expected location" 
            />
          </RadioGroup>
          {statusError && <FormHelperText>{statusError}</FormHelperText>}
        </FormControl>

        <TextField
          fullWidth
          id="remarks"
          name="remarks"
          label="Remarks"
          multiline
          rows={4}
          value={remarks}
          onChange={handleRemarksChange}
          placeholder="Enter any additional notes or observations about this asset"
          sx={{ mb: 3 }}
        />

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
            color="primary"
            disabled={loading}
          >
            {loading ? <CircularProgress size={24} /> : 'Submit Verification'}
          </Button>
        </Box>
      </Box>
    </Paper>
  );
};

export default AssetVerification;