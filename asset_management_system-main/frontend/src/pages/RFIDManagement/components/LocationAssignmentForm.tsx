import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Autocomplete,
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  TextField,
  Typography,
} from '@mui/material';
import { useSnackbar } from 'notistack';
import rfidService from '../../../services/rfidService';
import { RFIDReader, ReaderLocationAssignmentRequest } from '../../../types/rfid';
import api from '../../../services/api';
import { API_URL } from '../../../config/api.config';

/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */

interface Location {
  id: string;
  name: string;
  code: string;
  parent?: string;
  full_path?: string;
}

const LocationAssignmentForm: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { enqueueSnackbar } = useSnackbar();
  const [loading, setLoading] = useState<boolean>(false);
  const [reader, setReader] = useState<RFIDReader | null>(null);
  const [locations, setLocations] = useState<Location[]>([]);
  const [selectedLocation, setSelectedLocation] = useState<Location | null>(null);
  const [notes, setNotes] = useState<string>('');
  const [loadingLocations, setLoadingLocations] = useState<boolean>(false);

  useEffect(() => {
    if (id) {
      fetchReaderData(id);
      fetchLocations();
    }
  }, [id]);

  const fetchReaderData = async (readerId: string) => {
    setLoading(true);
    try {
      const response = await rfidService.getReaderById(readerId);
      setReader(response.data);
      
      // If reader already has a location, set it as selected
      if (response.data.location) {
        const locationResponse = await api.get(`${API_URL}/locations/${response.data.location}/`);
        setSelectedLocation(locationResponse.data);
      }
    } catch (error) {
      console.error('Error fetching reader data:', error);
      enqueueSnackbar('Failed to load reader data', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const fetchLocations = async () => {
    setLoadingLocations(true);
    try {
      const response = await api.get(`${API_URL}/locations/`);
      setLocations(response.data);
    } catch (error) {
      console.error('Error fetching locations:', error);
      enqueueSnackbar('Failed to load locations', { variant: 'error' });
    } finally {
      setLoadingLocations(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!selectedLocation) {
      enqueueSnackbar('Please select a location', { variant: 'error' });
      return;
    }
    
    setLoading(true);
    try {
      const assignmentData: ReaderLocationAssignmentRequest = {
        location: selectedLocation.id,
        notes: notes,
        is_current: true,
      };
      
      await rfidService.assignReaderLocation(id!, assignmentData);
      enqueueSnackbar('Location assigned successfully', { variant: 'success' });
      
      // Navigate back to the reader list
      navigate('/rfid-management');
    } catch (error) {
      console.error('Error assigning location:', error);
      enqueueSnackbar('Failed to assign location', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Container maxWidth="md">
      <Box sx={{ my: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Assign Location to Reader
        </Typography>
        
        {reader && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="h6">
              Reader: {reader.device_name} ({reader.device_id})
            </Typography>
            <Typography variant="body1">
              Type: {reader.reader_type_display || reader.reader_type}
            </Typography>
            <Typography variant="body1">
              Current Location: {reader.location_name || 'Not assigned'}
            </Typography>
          </Box>
        )}
        
        <Card>
          <CardContent>
            <form onSubmit={handleSubmit}>
              <Box sx={{ mb: 3 }}>
                <Autocomplete
                  id="location-select"
                  options={locations}
                  getOptionLabel={(option) => option.full_path || option.name}
                  value={selectedLocation}
                  onChange={(_, newValue) => {
                    setSelectedLocation(newValue);
                  }}
                  loading={loadingLocations}
                  renderInput={(params) => (
                    <TextField
                      {...params}
                      label="Location"
                      required
                      fullWidth
                      InputProps={{
                        ...params.InputProps,
                        endAdornment: (
                          <>
                            {loadingLocations ? <CircularProgress color="inherit" size={20} /> : null}
                            {params.InputProps.endAdornment}
                          </>
                        ),
                      }}
                    />
                  )}
                />
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <TextField
                  id="notes"
                  name="notes"
                  label="Notes"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  multiline
                  rows={3}
                  fullWidth
                />
              </Box>
              
              <Box sx={{ display: 'flex', justifyContent: 'flex-end' }}>
                <Button
                  variant="outlined"
                  color="secondary"
                  onClick={() => navigate('/rfid-management')}
                  sx={{ mr: 1 }}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="contained"
                  color="primary"
                  disabled={loading || !selectedLocation}
                >
                  {loading ? <CircularProgress size={24} /> : 'Assign Location'}
                </Button>
              </Box>
            </form>
          </CardContent>
        </Card>
      </Box>
    </Container>
  );
};

export default LocationAssignmentForm;