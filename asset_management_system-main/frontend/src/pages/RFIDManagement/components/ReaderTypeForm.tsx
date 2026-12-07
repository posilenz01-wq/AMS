import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  FormControlLabel,
  Grid,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import { useSnackbar } from 'notistack';
import rfidService from '../../../services/rfidService';
import { ReaderType, ReaderTypeCreateRequest } from '../../../types/rfid';

/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderTypeForm/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */

interface FormValues {
  name: string;
  code: string;
  description: string;
  is_active: boolean;
}

const ReaderTypeForm: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { enqueueSnackbar } = useSnackbar();
  const [loading, setLoading] = useState<boolean>(false);
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [formValues, setFormValues] = useState<FormValues>({
    name: '',
    code: '',
    description: '',
    is_active: true,
  });

  useEffect(() => {
    if (id) {
      setIsEditing(true);
      fetchReaderTypeData(id);
    }
  }, [id]);

  const fetchReaderTypeData = async (readerTypeId: string) => {
    setLoading(true);
    try {
      const response = await rfidService.getReaderTypeById(readerTypeId);
      const readerType = response.data;
      
      setFormValues({
        name: readerType.name,
        code: readerType.code,
        description: readerType.description || '',
        is_active: readerType.is_active,
      });
    } catch (error) {
      console.error('Error fetching reader type data:', error);
      enqueueSnackbar('Failed to load reader type data', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormValues({
      ...formValues,
      [name]: value,
    });
  };

  const handleSwitchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = e.target;
    setFormValues({
      ...formValues,
      [name]: checked,
    });
  };

  const validateForm = (): boolean => {
    if (!formValues.name) {
      enqueueSnackbar('Name is required', { variant: 'error' });
      return false;
    }
    if (!formValues.code) {
      enqueueSnackbar('Code is required', { variant: 'error' });
      return false;
    }
    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }
    
    setLoading(true);
    try {
      const readerTypeData: ReaderTypeCreateRequest = {
        name: formValues.name,
        code: formValues.code,
        description: formValues.description,
        is_active: formValues.is_active,
      };
      
      if (isEditing) {
        await rfidService.updateReaderType(id!, readerTypeData);
        enqueueSnackbar('Reader type updated successfully', { variant: 'success' });
      } else {
        await rfidService.createReaderType(readerTypeData);
        enqueueSnackbar('Reader type created successfully', { variant: 'success' });
      }
      
      // Navigate back to the reader types list
      navigate('/rfid-management');
    } catch (error) {
      console.error('Error saving reader type:', error);
      enqueueSnackbar('Failed to save reader type', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  if (loading && isEditing) {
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
          {isEditing ? 'Edit Reader Type' : 'Add Reader Type'}
        </Typography>
        
        <Card>
          <CardContent>
            <form onSubmit={handleSubmit}>
              <Grid container spacing={2}>
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    id="name"
                    name="name"
                    label="Name"
                    value={formValues.name}
                    onChange={handleInputChange}
                    required
                    margin="normal"
                  />
                </Grid>
                <Grid xs={12} md={6}>
                  <TextField
                    fullWidth
                    id="code"
                    name="code"
                    label="Code"
                    value={formValues.code}
                    onChange={handleInputChange}
                    required
                    margin="normal"
                    helperText="Unique code for this reader type (e.g., FIXED, HANDHELD)"
                  />
                </Grid>
                <Grid xs={12}>
                  <TextField
                    fullWidth
                    id="description"
                    name="description"
                    label="Description"
                    value={formValues.description}
                    onChange={handleInputChange}
                    multiline
                    rows={3}
                    margin="normal"
                  />
                </Grid>
                <Grid xs={12}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={formValues.is_active}
                        onChange={handleSwitchChange}
                        name="is_active"
                        color="primary"
                      />
                    }
                    label="Active"
                  />
                </Grid>
                <Grid xs={12} sx={{ mt: 2, display: 'flex', justifyContent: 'flex-end' }}>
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
                    disabled={loading}
                  >
                    {loading ? <CircularProgress size={24} /> : isEditing ? 'Update' : 'Create'}
                  </Button>
                </Grid>
              </Grid>
            </form>
          </CardContent>
        </Card>
      </Box>
    </Container>
  );
};

export default ReaderTypeForm;