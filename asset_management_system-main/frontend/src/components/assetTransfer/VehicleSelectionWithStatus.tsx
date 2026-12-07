import React, { useEffect, useState } from 'react';
import {
  Box,
  CircularProgress,
  FormControl,
  FormHelperText,
  InputLabel,
  MenuItem,
  Select,
  Typography,
  Chip,
  Tooltip,
} from '@mui/material';
import rfidService from '../../services/rfidService';

interface VehicleSelectionWithStatusProps {
  value: string;
  onChange: (value: string) => void;
  error?: string;
  disabled?: boolean;
  required?: boolean;
}

interface Vehicle {
  id: string;
  name: string;
  registration_number: string;
  manufacturer_detail?: { id: string; name: string } | null;
  model_detail?: { id: string; name: string } | null;
  epc_id?: string | null;
  available?: boolean;
  active_transfer?: {
    transfer_id: string;
    status: string;
    status_display: string;
  } | null;
}

const VehicleSelectionWithStatus: React.FC<VehicleSelectionWithStatusProps> = ({
  value,
  onChange,
  error,
  disabled = false,
  required = false,
}) => {
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [loadingError, setLoadingError] = useState<string | null>(null);
  const [selectedVehicle, setSelectedVehicle] = useState<Vehicle | null>(null);
  const [checkingAvailability, setCheckingAvailability] = useState<boolean>(false);

  // Fetch vehicles
  useEffect(() => {
    const fetchVehicles = async () => {
      setLoading(true);
      setLoadingError(null);
      try {
        const params = {
          page: 1,
          page_size: 25,
          has_epc: true, // Only get vehicles with RFID tags
        };
        const response = await rfidService.getVehicles(params);
        setVehicles(response.results || []);
      } catch (error) {
        console.error('Error fetching vehicles:', error);
        setLoadingError('Failed to load vehicles. Please try again later.');
      } finally {
        setLoading(false);
      }
    };

    fetchVehicles();
  }, []);

  // Check availability when a vehicle is selected
  useEffect(() => {
    const checkAvailability = async () => {
      if (!value) {
        setSelectedVehicle(null);
        return;
      }

      const vehicle = vehicles.find(v => v.id === value);
      if (!vehicle) return;

      setCheckingAvailability(true);
      try {
        const availabilityData = await rfidService.checkVehicleAvailability(value);
        
        // Update the vehicle with availability information
        const updatedVehicle = {
          ...vehicle,
          available: availabilityData.available,
          active_transfer: availabilityData.active_transfer
        };
        
        setSelectedVehicle(updatedVehicle);
        
        // If vehicle is not available and it's currently selected, show a warning
        // but don't automatically deselect it (let the user decide)
      } catch (error) {
        console.error('Error checking vehicle availability:', error);
      } finally {
        setCheckingAvailability(false);
      }
    };

    checkAvailability();
  }, [value, vehicles]);

  const handleChange = (event: React.ChangeEvent<{ value: unknown }>) => {
    onChange(event.target.value as string);
  };

  const getVehicleStatusColor = (vehicle: Vehicle) => {
    if (!vehicle.epc_id) return 'error';
    if (vehicle.available === false) return 'warning';
    return 'success';
  };

  const getVehicleStatusLabel = (vehicle: Vehicle) => {
    if (!vehicle.epc_id) return 'No RFID Tag';
    if (vehicle.available === false) return 'In Use';
    return 'Available';
  };

  const getVehicleStatusTooltip = (vehicle: Vehicle) => {
    if (!vehicle.epc_id) return 'This vehicle does not have an RFID tag assigned';
    if (vehicle.available === false) {
      return `This vehicle is currently in use in transfer ${vehicle.active_transfer?.transfer_id} (${vehicle.active_transfer?.status_display})`;
    }
    return 'This vehicle is available for use';
  };

  return (
    <FormControl fullWidth error={!!error} disabled={disabled}>
      <InputLabel id="vehicle-selection-label">
        {required ? 'Transport Vehicle *' : 'Transport Vehicle'}
      </InputLabel>
      <Select
        labelId="vehicle-selection-label"
        id="vehicle-selection"
        value={value}
        onChange={handleChange}
        label={required ? 'Transport Vehicle *' : 'Transport Vehicle'}
        required={required}
      >
        <MenuItem value="">
          <em>None</em>
        </MenuItem>
        {loading ? (
          <MenuItem disabled>
            <CircularProgress size={20} /> Loading vehicles...
          </MenuItem>
        ) : loadingError ? (
          <MenuItem disabled>
            <Typography color="error">Error loading vehicles</Typography>
          </MenuItem>
        ) : vehicles.length === 0 ? (
          <MenuItem disabled>
            No vehicles available
          </MenuItem>
        ) : (
          vehicles.map((vehicle) => (
            <MenuItem key={vehicle.id} value={vehicle.id}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', width: '100%', alignItems: 'center' }}>
                <Typography>
                  {vehicle.name} ({vehicle.registration_number})
                </Typography>
                <Tooltip title={getVehicleStatusTooltip(vehicle)}>
                  <Chip 
                    label={getVehicleStatusLabel(vehicle)} 
                    color={getVehicleStatusColor(vehicle)} 
                    size="small" 
                    sx={{ ml: 1 }}
                  />
                </Tooltip>
              </Box>
            </MenuItem>
          ))
        )}
      </Select>
      {error && <FormHelperText>{error}</FormHelperText>}
      
      {selectedVehicle && !selectedVehicle.available && (
        <FormHelperText error>
          Warning: This vehicle is currently in use in another transfer
        </FormHelperText>
      )}
      
      {selectedVehicle && !selectedVehicle.epc_id && (
        <FormHelperText error>
          Warning: This vehicle does not have an RFID tag assigned
        </FormHelperText>
      )}
      
      {checkingAvailability && (
        <Box sx={{ display: 'flex', alignItems: 'center', mt: 1 }}>
          <CircularProgress size={16} sx={{ mr: 1 }} />
          <Typography variant="caption">Checking vehicle availability...</Typography>
        </Box>
      )}
    </FormControl>
  );
};

export default VehicleSelectionWithStatus;