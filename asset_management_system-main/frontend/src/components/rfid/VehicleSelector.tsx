import React, { useState, useEffect } from 'react';
import {
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Box,
  CircularProgress,
  Divider,
  FormHelperText,
} from '@mui/material';
import { Search as SearchIcon } from '@mui/icons-material';
import rfidService from '../../services/rfidService';
import { Vehicle } from '../../services/rfidService';

interface VehicleSelectorProps {
  value: string;
  onChange: (vehicleId: string) => void;
  error?: string;
  label?: string;
  required?: boolean;
  disabled?: boolean;
}

const VehicleSelector: React.FC<VehicleSelectorProps> = ({
  value,
  onChange,
  error,
  label = 'Select Vehicle',
  required = false,
  disabled = false,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedVehicle, setSelectedVehicle] = useState<Vehicle | null>(null);

  // Load vehicles when component mounts or search term changes
  useEffect(() => {
    const fetchVehicles = async () => {
      setLoading(true);
      try {
        const params: any = {};
        if (searchTerm) {
          params.search = searchTerm;
        }
        const response = await rfidService.getVehicles(params);
        setVehicles(response.results || []);
      } catch (error) {
        console.error('Error fetching vehicles:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchVehicles();
  }, [searchTerm]);

  // Load selected vehicle details when value changes
  useEffect(() => {
    const fetchVehicleDetails = async () => {
      if (value) {
        try {
          const vehicleDetails = await rfidService.getVehicleById(value);
          setSelectedVehicle(vehicleDetails);
        } catch (error) {
          console.error('Error fetching vehicle details:', error);
          setSelectedVehicle(null);
        }
      } else {
        setSelectedVehicle(null);
      }
    };

    fetchVehicleDetails();
  }, [value]);

  const handleVehicleChange = (vehicleId: string) => {
    onChange(vehicleId);
  };

  return (
    <FormControl fullWidth error={!!error} disabled={disabled}>
      <InputLabel id="vehicle-select-label">{label}{required ? ' *' : ''}</InputLabel>
      <Select
        labelId="vehicle-select-label"
        value={value}
        onChange={(e) => handleVehicleChange(e.target.value as string)}
        label={`${label}${required ? ' *' : ''}`}
        displayEmpty={!value}
        renderValue={() => {
          if (!value) return "Select a vehicle";
          return selectedVehicle ? `${selectedVehicle.name} (${selectedVehicle.registration_number})` : value;
        }}
        onOpen={() => {
          // Ensure we have some results to show when dropdown opens
          if (!searchTerm) {
            setSearchTerm("");
          }
        }}
        endAdornment={
          <Box sx={{ position: 'absolute', right: 25, top: '50%', transform: 'translateY(-50%)' }}>
            {loading && <CircularProgress size={20} />}
          </Box>
        }
      >
        <Box sx={{ p: 1, position: 'sticky', top: 0, bgcolor: 'background.paper', zIndex: 1 }}>
          <TextField
            size="small"
            autoFocus
            placeholder="Search vehicles"
            fullWidth
            InputProps={{
              startAdornment: <SearchIcon fontSize="small" sx={{ mr: 1 }} />,
            }}
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            onClick={(e) => e.stopPropagation()}
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                e.stopPropagation();
              }
            }}
          />
        </Box>
        <Divider />
        {loading ? (
          <MenuItem disabled>
            <CircularProgress size={20} /> Loading vehicles...
          </MenuItem>
        ) : vehicles.length > 0 ? (
          vehicles.map((vehicle) => (
            <MenuItem
              key={vehicle.id}
              value={vehicle.id}
            >
              {`${vehicle.name} (${vehicle.registration_number})`}
            </MenuItem>
          ))
        ) : (
          <MenuItem disabled>
            {searchTerm.length < 2
              ? "Type to search for vehicles"
              : "No vehicles found matching your search"}
          </MenuItem>
        )}
      </Select>
      {error && <FormHelperText>{error}</FormHelperText>}
    </FormControl>
  );
};

export default VehicleSelector;