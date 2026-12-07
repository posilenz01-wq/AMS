import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  FormControl,
  FormControlLabel,
  FormHelperText,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import { useSnackbar } from 'notistack';
import rfidService from '../../../services/rfidService';
import {
  RFIDReader,
  RFIDReaderCreateRequest,
  ReaderType,
  HandheldReaderCreateRequest,
  FixedReaderCreateRequest,
} from '../../../types/rfid';

/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderForm/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */

interface ReaderFormProps {
  readerType?: 'fixed' | 'handheld' | 'all';
}

interface FormValues {
  device_id: string;
  device_name: string;
  reader_type: string;
  ip_address: string;
  port: number;
  mac_address: string;
  firmware_version: string;
  model_number: string;
  manufacturer: string;
  description: string;
  is_active: boolean;
  scan_interval: number;
  debounce_time: number;
  threshold_time: number;
  // Handheld reader fields
  imei: string;
  assigned_user: string;
  battery_level: number;
  os_version: string;
  app_version: string;
  // Fixed reader fields
  installation_date: string;
  power_supply: string;
  antenna_count: number;
  mounting_type: string;
  enclosure_type: string;
}

const ReaderForm: React.FC<ReaderFormProps> = ({ readerType = 'all' }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { enqueueSnackbar } = useSnackbar();
  const [loading, setLoading] = useState<boolean>(false);
  const [readerTypes, setReaderTypes] = useState<ReaderType[]>([]);
  const [selectedReaderType, setSelectedReaderType] = useState<string>('');
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [formValues, setFormValues] = useState<FormValues>({
    device_id: '',
    device_name: '',
    reader_type: '',
    ip_address: '',
    port: 0,
    mac_address: '',
    firmware_version: '',
    model_number: '',
    manufacturer: '',
    description: '',
    is_active: true,
    scan_interval: 5,
    debounce_time: 2,
    threshold_time: 10,
    // Handheld reader fields
    imei: '',
    assigned_user: '',
    battery_level: 100,
    os_version: '',
    app_version: '',
    // Fixed reader fields
    installation_date: '',
    power_supply: '',
    antenna_count: 1,
    mounting_type: '',
    enclosure_type: '',
  });

  useEffect(() => {
    fetchReaderTypes();
    if (id) {
      setIsEditing(true);
      fetchReaderData(id);
    }
  }, [id]);

  const fetchReaderTypes = async () => {
    try {
      const response = await rfidService.getReaderTypes();
      
      // Handle paginated response (with results array)
      // Use type assertion to tell TypeScript about the possible structure
      const data = response.data as any;
      
      if (data && data.results && Array.isArray(data.results)) {
        // Paginated response with results array
        setReaderTypes(data.results);
      } else if (Array.isArray(data)) {
        // Direct array response
        setReaderTypes(data);
      } else {
        console.error('Unexpected response format:', data);
        setReaderTypes([]);
      }
    } catch (error) {
      console.error('Error fetching reader types:', error);
      enqueueSnackbar('Failed to load reader types', { variant: 'error' });
      // Set to empty array on error
      setReaderTypes([]);
    }
  };

  const fetchReaderData = async (readerId: string) => {
    setLoading(true);
    try {
      const readerResponse = await rfidService.getReaderById(readerId);
      const reader = readerResponse.data;
      
      setSelectedReaderType(reader.reader_type);
      
      // Set base reader values
      const baseValues = {
        device_id: reader.device_id,
        device_name: reader.device_name,
        reader_type: reader.reader_type,
        ip_address: reader.ip_address || '',
        port: reader.port || 0,
        mac_address: reader.mac_address || '',
        firmware_version: reader.firmware_version || '',
        model_number: reader.model_number || '',
        manufacturer: reader.manufacturer || '',
        description: reader.description || '',
        is_active: reader.is_active,
        scan_interval: reader.scan_interval,
        debounce_time: reader.debounce_time,
        threshold_time: reader.threshold_time,
        // Initialize with default values
        imei: '',
        assigned_user: '',
        battery_level: 100,
        os_version: '',
        app_version: '',
        installation_date: '',
        power_supply: '',
        antenna_count: 1,
        mounting_type: '',
        enclosure_type: '',
      };
      
      // Check if it's a handheld or fixed reader and fetch additional data
      if (reader.reader_type_display?.toLowerCase().includes('handheld') || readerType === 'handheld') {
        try {
          // Find the handheld reader that matches this reader ID
          const handheldResponse = await rfidService.getHandheldReaders();
          const handheldReader = handheldResponse.data.find(
            (hr) => typeof hr.reader === 'string' ? hr.reader === readerId : hr.reader.id === readerId
          );
          
          if (handheldReader) {
            setFormValues({
              ...baseValues,
              imei: handheldReader.imei || '',
              assigned_user: handheldReader.assigned_user || '',
              battery_level: handheldReader.battery_level || 100,
              os_version: handheldReader.os_version || '',
              app_version: handheldReader.app_version || '',
            });
          } else {
            setFormValues(baseValues);
          }
        } catch (error) {
          console.error('Error fetching handheld reader details:', error);
          setFormValues(baseValues);
        }
      } else if (reader.reader_type_display?.toLowerCase().includes('fixed') || readerType === 'fixed') {
        try {
          // Find the fixed reader that matches this reader ID
          const fixedResponse = await rfidService.getFixedReaders();
          const fixedReader = fixedResponse.data.find(
            (fr) => typeof fr.reader === 'string' ? fr.reader === readerId : fr.reader.id === readerId
          );
          
          if (fixedReader) {
            setFormValues({
              ...baseValues,
              installation_date: fixedReader.installation_date || '',
              power_supply: fixedReader.power_supply || '',
              antenna_count: fixedReader.antenna_count || 1,
              mounting_type: fixedReader.mounting_type || '',
              enclosure_type: fixedReader.enclosure_type || '',
            });
          } else {
            setFormValues(baseValues);
          }
        } catch (error) {
          console.error('Error fetching fixed reader details:', error);
          setFormValues(baseValues);
        }
      } else {
        setFormValues(baseValues);
      }
    } catch (error) {
      console.error('Error fetching reader data:', error);
      enqueueSnackbar('Failed to load reader data', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | { name?: string; value: unknown }>) => {
    const { name, value } = e.target;
    if (name) {
      setFormValues({
        ...formValues,
        [name]: value,
      });
    }
  };

  const handleSwitchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = e.target;
    setFormValues({
      ...formValues,
      [name]: checked,
    });
  };

  const handleReaderTypeChange = (e: React.ChangeEvent<{ name?: string; value: unknown }>) => {
    const readerTypeId = e.target.value as string;
    setSelectedReaderType(readerTypeId);
    setFormValues({
      ...formValues,
      reader_type: readerTypeId,
    });
  };

  const validateForm = (): boolean => {
    // Basic validation
    if (!formValues.device_id) {
      enqueueSnackbar('Device ID is required', { variant: 'error' });
      return false;
    }
    if (!formValues.device_name) {
      enqueueSnackbar('Device name is required', { variant: 'error' });
      return false;
    }
    if (!formValues.reader_type) {
      enqueueSnackbar('Reader type is required', { variant: 'error' });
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
      const readerTypeObj = readerTypes.find(rt => rt.id === formValues.reader_type);
      const isHandheld = readerTypeObj?.code.toLowerCase().includes('handheld');
      const isFixed = readerTypeObj?.code.toLowerCase().includes('fixed');
      
      // Prepare base reader data
      const readerData: RFIDReaderCreateRequest = {
        device_id: formValues.device_id,
        device_name: formValues.device_name,
        reader_type: formValues.reader_type,
        // Include location field as required by the API
        // Since we don't have a location field in the form, we'll set it to null
        // The backend will handle this appropriately
        location: undefined, // This will be handled by the backend
        ip_address: formValues.ip_address,
        port: formValues.port || undefined,
        mac_address: formValues.mac_address,
        firmware_version: formValues.firmware_version,
        model_number: formValues.model_number,
        manufacturer: formValues.manufacturer,
        description: formValues.description,
        is_active: formValues.is_active,
        scan_interval: formValues.scan_interval,
        debounce_time: formValues.debounce_time,
        threshold_time: formValues.threshold_time,
      };
      
      if (isEditing) {
        // Update existing reader
        if (isHandheld) {
          // Update handheld reader
          const handheldData: Partial<HandheldReaderCreateRequest> = {
            reader: readerData,
            imei: formValues.imei,
            assigned_user: formValues.assigned_user,
            battery_level: formValues.battery_level,
            os_version: formValues.os_version,
            app_version: formValues.app_version,
          };
          
          // First update the base reader
          await rfidService.updateReader(id!, readerData);
          
          // Then update the handheld reader
          const handheldResponse = await rfidService.getHandheldReaders();
          const handheldReader = handheldResponse.data.find(
            (hr) => typeof hr.reader === 'string' ? hr.reader === id : hr.reader.id === id
          );
          
          if (handheldReader) {
            await rfidService.updateHandheldReader(id!, handheldData);
          } else {
            await rfidService.createHandheldReader(handheldData as HandheldReaderCreateRequest);
          }
        } else if (isFixed) {
          // Update fixed reader
          const fixedData: Partial<FixedReaderCreateRequest> = {
            reader: readerData,
            installation_date: formValues.installation_date,
            power_supply: formValues.power_supply,
            antenna_count: formValues.antenna_count,
            mounting_type: formValues.mounting_type,
            enclosure_type: formValues.enclosure_type,
          };
          
          // First update the base reader
          await rfidService.updateReader(id!, readerData);
          
          // Then update the fixed reader
          const fixedResponse = await rfidService.getFixedReaders();
          const fixedReader = fixedResponse.data.find(
            (fr) => typeof fr.reader === 'string' ? fr.reader === id : fr.reader.id === id
          );
          
          if (fixedReader) {
            await rfidService.updateFixedReader(id!, fixedData);
          } else {
            await rfidService.createFixedReader(fixedData as FixedReaderCreateRequest);
          }
        } else {
          // Just update the base reader
          await rfidService.updateReader(id!, readerData);
        }
        
        enqueueSnackbar('Reader updated successfully', { variant: 'success' });
      } else {
        // Create new reader
        if (isHandheld) {
          // Create handheld reader
          const handheldData: HandheldReaderCreateRequest = {
            reader: readerData,
            imei: formValues.imei,
            assigned_user: formValues.assigned_user,
            battery_level: formValues.battery_level,
            os_version: formValues.os_version,
            app_version: formValues.app_version,
          };
          
          await rfidService.createHandheldReader(handheldData);
        } else if (isFixed) {
          // For fixed readers, directly call the base readers API endpoint
          // with the reader data instead of using the fixed-readers endpoint
          await rfidService.createReader(readerData);
          
          // After creating the base reader, we can create the fixed reader details if needed
          // This would be a separate API call that associates additional fixed reader details
          // with the newly created reader
        } else {
          // Just create the base reader
          await rfidService.createReader(readerData);
        }
        
        enqueueSnackbar('Reader created successfully', { variant: 'success' });
      }
      
      // Navigate back to the reader list
      navigate('/rfid-management');
    } catch (error) {
      console.error('Error saving reader:', error);
      enqueueSnackbar('Failed to save reader', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const getReaderTypeSpecificFields = () => {
    const readerTypeObj = readerTypes.find(rt => rt.id === formValues.reader_type);
    const isHandheld = readerTypeObj?.code.toLowerCase().includes('handheld');
    const isFixed = readerTypeObj?.code.toLowerCase().includes('fixed');
    
    if (isHandheld) {
      return (
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Handheld Reader Details
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                id="imei"
                name="imei"
                label="IMEI Number"
                value={formValues.imei}
                onChange={handleInputChange}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                id="assigned_user"
                name="assigned_user"
                label="Assigned User ID"
                value={formValues.assigned_user}
                onChange={handleInputChange}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                id="battery_level"
                name="battery_level"
                label="Battery Level (%)"
                type="number"
                value={formValues.battery_level}
                onChange={handleInputChange}
                InputProps={{ inputProps: { min: 0, max: 100 } }}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                id="os_version"
                name="os_version"
                label="OS Version"
                value={formValues.os_version}
                onChange={handleInputChange}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                id="app_version"
                name="app_version"
                label="App Version"
                value={formValues.app_version}
                onChange={handleInputChange}
              />
            </Grid>
          </Grid>
        </Box>
      );
    } else if (isFixed) {
      return (
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Fixed Reader Details
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                id="installation_date"
                name="installation_date"
                label="Installation Date"
                type="date"
                value={formValues.installation_date}
                onChange={handleInputChange}
                InputLabelProps={{ shrink: true }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                id="power_supply"
                name="power_supply"
                label="Power Supply"
                value={formValues.power_supply}
                onChange={handleInputChange}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                id="antenna_count"
                name="antenna_count"
                label="Antenna Count"
                type="number"
                value={formValues.antenna_count}
                onChange={handleInputChange}
                InputProps={{ inputProps: { min: 1, max: 8 } }}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                id="mounting_type"
                name="mounting_type"
                label="Mounting Type"
                value={formValues.mounting_type}
                onChange={handleInputChange}
              />
            </Grid>
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                id="enclosure_type"
                name="enclosure_type"
                label="Enclosure Type"
                value={formValues.enclosure_type}
                onChange={handleInputChange}
              />
            </Grid>
          </Grid>
        </Box>
      );
    }
    
    return null;
  };

  if (loading && isEditing) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Container maxWidth="lg">
      <Box sx={{ my: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          {isEditing ? 'Edit RFID Reader' : 'Add RFID Reader'}
        </Typography>
        
        <Card>
          <CardContent>
            <form onSubmit={handleSubmit}>
              <Box sx={{ mb: 3 }}>
                <Typography variant="h6" gutterBottom>
                  Basic Information
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="device_id"
                      name="device_id"
                      label="Device ID"
                      value={formValues.device_id}
                      onChange={handleInputChange}
                      required
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="device_name"
                      name="device_name"
                      label="Device Name"
                      value={formValues.device_name}
                      onChange={handleInputChange}
                      required
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <FormControl fullWidth required>
                      <InputLabel id="reader-type-label">Reader Type</InputLabel>
                      <Select
                        labelId="reader-type-label"
                        id="reader_type"
                        name="reader_type"
                        value={formValues.reader_type}
                        onChange={handleReaderTypeChange as any}
                        label="Reader Type"
                        MenuProps={{
                          anchorOrigin: {
                            vertical: 'bottom',
                            horizontal: 'left',
                          },
                          transformOrigin: {
                            vertical: 'top',
                            horizontal: 'left',
                          },
                          PaperProps: {
                            style: {
                              maxHeight: 300,
                            },
                          },
                        }}
                      >
                        {Array.isArray(readerTypes) ? readerTypes.map((type) => (
                          <MenuItem key={type.id} value={type.id}>
                            {type.name}
                          </MenuItem>
                        )) : null}
                      </Select>
                    </FormControl>
                  </Grid>
                  <Grid item xs={12} md={6}>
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
                </Grid>
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <Typography variant="h6" gutterBottom>
                  Network Configuration
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="ip_address"
                      name="ip_address"
                      label="IP Address"
                      value={formValues.ip_address}
                      onChange={handleInputChange}
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="port"
                      name="port"
                      label="Port"
                      type="number"
                      value={formValues.port}
                      onChange={handleInputChange}
                      InputProps={{ inputProps: { min: 0, max: 65535 } }}
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="mac_address"
                      name="mac_address"
                      label="MAC Address"
                      value={formValues.mac_address}
                      onChange={handleInputChange}
                    />
                  </Grid>
                </Grid>
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <Typography variant="h6" gutterBottom>
                  Hardware Details
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="firmware_version"
                      name="firmware_version"
                      label="Firmware Version"
                      value={formValues.firmware_version}
                      onChange={handleInputChange}
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="model_number"
                      name="model_number"
                      label="Model Number"
                      value={formValues.model_number}
                      onChange={handleInputChange}
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="manufacturer"
                      name="manufacturer"
                      label="Manufacturer"
                      value={formValues.manufacturer}
                      onChange={handleInputChange}
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <TextField
                      fullWidth
                      id="description"
                      name="description"
                      label="Description"
                      multiline
                      rows={2}
                      value={formValues.description}
                      onChange={handleInputChange}
                    />
                  </Grid>
                </Grid>
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <Typography variant="h6" gutterBottom>
                  Scan Configuration
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={4}>
                    <TextField
                      fullWidth
                      id="scan_interval"
                      name="scan_interval"
                      label="Scan Interval (seconds)"
                      type="number"
                      value={formValues.scan_interval}
                      onChange={handleInputChange}
                      InputProps={{ inputProps: { min: 1, max: 3600 } }}
                      required
                    />
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <TextField
                      fullWidth
                      id="debounce_time"
                      name="debounce_time"
                      label="Debounce Time (seconds)"
                      type="number"
                      value={formValues.debounce_time}
                      onChange={handleInputChange}
                      InputProps={{ inputProps: { min: 0, max: 60 } }}
                      required
                    />
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <TextField
                      fullWidth
                      id="threshold_time"
                      name="threshold_time"
                      label="Threshold Time (seconds)"
                      type="number"
                      value={formValues.threshold_time}
                      onChange={handleInputChange}
                      InputProps={{ inputProps: { min: 0, max: 3600 } }}
                      required
                    />
                  </Grid>
                </Grid>
              </Box>
              
              {getReaderTypeSpecificFields()}
              
              <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end' }}>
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
              </Box>
            </form>
          </CardContent>
        </Card>
      </Box>
    </Container>
  );
};

export default ReaderForm;