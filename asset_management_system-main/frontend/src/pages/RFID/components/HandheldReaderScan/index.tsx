import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Divider,
  FormControl,
  FormHelperText,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  TextField,
  Typography,
  Alert,
  Paper,
  Chip
} from '@mui/material';
import {
  QrCode as QrCodeIcon,
  Search as SearchIcon,
  DirectionsCar as DirectionsCarIcon
} from '@mui/icons-material';
import rfidService, { Vehicle } from '../../../../services/rfidService';
import toast from '../../../../utils/toast';
import { getErrorMessage } from '../../../../utils/errorUtils';

interface Reader {
  id: string;
  name: string;
  device_id: string;
  reader_type: string;
}

const HandheldReaderScan: React.FC = () => {
  const [readers, setReaders] = useState<Reader[]>([]);
  const [loadingReaders, setLoadingReaders] = useState<boolean>(false);
  const [selectedReader, setSelectedReader] = useState<string>('');
  const [epcId, setEpcId] = useState<string>('');
  const [scanning, setScanning] = useState<boolean>(false);
  const [scanResult, setScanResult] = useState<Vehicle | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchReaders();
  }, []);

  const fetchReaders = async () => {
    try {
      setLoadingReaders(true);
      const params = {
        page: 1,
        page_size: 25,
        reader_type: 'HANDHELD'
      };
      
      const response = await rfidService.getReaders(params);
      setReaders(response.results || []);
    } catch (error) {
      console.error('Error fetching readers:', error);
      toast.error('Failed to fetch handheld readers');
    } finally {
      setLoadingReaders(false);
    }
  };

  const handleReaderChange = (event: React.ChangeEvent<{ name?: string; value: unknown }>) => {
    setSelectedReader(event.target.value as string);
  };

  const handleEpcChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setEpcId(event.target.value);
  };

  const handleScan = async () => {
    if (!selectedReader || !epcId) {
      setError('Please select a reader and enter an EPC ID');
      return;
    }

    try {
      setScanning(true);
      setError(null);
      setScanResult(null);
      
      const result = await rfidService.scanVehicleWithHandheld(epcId, selectedReader);
      setScanResult(result.vehicle);
      toast.success('Vehicle scanned successfully');
    } catch (error) {
      console.error('Error scanning vehicle:', error);
      setError(getErrorMessage(error, 'Failed to scan vehicle'));
      toast.error('Failed to scan vehicle');
    } finally {
      setScanning(false);
    }
  };

  const handleClear = () => {
    setEpcId('');
    setScanResult(null);
    setError(null);
  };

  return (
    <Box>
      <Typography variant="h5" gutterBottom>
        Handheld Reader Scan
      </Typography>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <FormControl fullWidth disabled={loadingReaders || scanning}>
                <InputLabel id="reader-label">Handheld Reader</InputLabel>
                <Select
                  labelId="reader-label"
                  value={selectedReader}
                  onChange={handleReaderChange}
                  label="Handheld Reader"
                >
                  <MenuItem value="">
                    <em>Select a reader</em>
                  </MenuItem>
                  {readers.map((reader) => (
                    <MenuItem key={reader.id} value={reader.id}>
                      {reader.name} ({reader.device_id})
                    </MenuItem>
                  ))}
                </Select>
                <FormHelperText>
                  {loadingReaders 
                    ? 'Loading readers...' 
                    : 'Select the handheld reader to use for scanning'}
                </FormHelperText>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="EPC ID"
                value={epcId}
                onChange={handleEpcChange}
                disabled={scanning}
                placeholder="Enter the EPC ID to scan"
                InputProps={{
                  startAdornment: <QrCodeIcon sx={{ mr: 1, color: 'action.active' }} />
                }}
              />
            </Grid>
            
            <Grid item xs={12}>
              <Box display="flex" justifyContent="flex-end">
                <Button
                  variant="outlined"
                  onClick={handleClear}
                  disabled={scanning || (!epcId && !scanResult)}
                  sx={{ mr: 1 }}
                >
                  Clear
                </Button>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleScan}
                  disabled={scanning || !selectedReader || !epcId}
                  startIcon={scanning ? <CircularProgress size={24} /> : <SearchIcon />}
                >
                  {scanning ? 'Scanning...' : 'Scan Vehicle'}
                </Button>
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {scanResult && (
        <Paper sx={{ p: 3 }}>
          <Box display="flex" alignItems="center" mb={2}>
            <DirectionsCarIcon sx={{ mr: 2, fontSize: 40, color: 'primary.main' }} />
            <Typography variant="h6">
              Vehicle Found
            </Typography>
          </Box>
          
          <Divider sx={{ mb: 2 }} />
          
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="textSecondary">
                Name
              </Typography>
              <Typography variant="body1" gutterBottom>
                {scanResult.name}
              </Typography>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="textSecondary">
                Registration Number
              </Typography>
              <Typography variant="body1" gutterBottom>
                {scanResult.registration_number}
              </Typography>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="textSecondary">
                Manufacturer
              </Typography>
              <Typography variant="body1" gutterBottom>
                {scanResult.manufacturer_detail?.name || '-'}
              </Typography>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" color="textSecondary">
                Model
              </Typography>
              <Typography variant="body1" gutterBottom>
                {scanResult.model_detail?.name || '-'}
              </Typography>
            </Grid>
            
            <Grid item xs={12}>
              <Typography variant="subtitle2" color="textSecondary">
                EPC ID
              </Typography>
              <Chip 
                icon={<QrCodeIcon />} 
                label={scanResult.epc_id} 
                color="primary" 
                variant="outlined" 
              />
            </Grid>
            
            <Grid item xs={12} sx={{ mt: 2 }}>
              <Button
                variant="outlined"
                color="primary"
                href={`/rfid/vehicles/${scanResult.id}`}
              >
                View Vehicle Details
              </Button>
            </Grid>
          </Grid>
        </Paper>
      )}
    </Box>
  );
};

export default HandheldReaderScan;