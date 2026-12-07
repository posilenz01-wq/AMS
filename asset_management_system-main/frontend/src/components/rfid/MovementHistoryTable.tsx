import React, { useState } from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  Box,
  Typography,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { formatDate as formatDateUtil } from '@/utils/formatters';

export interface Movement {
  id: string;
  assetName?: string;
  vehicleName?: string;
  movementType: 'ENTRY' | 'EXIT' | 'PRESENCE';
  readerName: string;
  locationName: string;
  timestamp: string;
}

interface MovementHistoryTableProps {
  movements: Movement[];
  title?: string;
  showFilters?: boolean;
  onFilterChange?: (filters: MovementFilters) => void;
}

export interface MovementFilters {
  startDate?: Date | null;
  endDate?: Date | null;
  movementType?: string;
}

const MovementHistoryTable: React.FC<MovementHistoryTableProps> = ({
  movements,
  title = 'Movement History',
  showFilters = false,
  onFilterChange,
}) => {
  const [filters, setFilters] = useState<MovementFilters>({
    startDate: null,
    endDate: null,
    movementType: '',
  });

  const handleFilterChange = (name: string, value: any) => {
    const newFilters = { ...filters, [name]: value };
    setFilters(newFilters);
    if (onFilterChange) {
      onFilterChange(newFilters);
    }
  };

  const formatDateTime = (dateString: string) => formatDateUtil(dateString, 'MMM dd, yyyy HH:mm:ss', dateString);

  return (
    <Box>
      {title && (
        <Typography variant="h6" gutterBottom>
          {title}
        </Typography>
      )}

      {showFilters && (
        <Box sx={{ mb: 3 }}>
          <Grid container spacing={2}>
            <Grid item xs={12} sm={4}>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  label="Start Date"
                  value={filters.startDate}
                  onChange={(date) => handleFilterChange('startDate', date)}
                  slotProps={{ 
                    textField: { fullWidth: true, size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    } 
                  }}
                />
              </LocalizationProvider>
            </Grid>
            <Grid item xs={12} sm={4}>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  label="End Date"
                  value={filters.endDate}
                  onChange={(date) => handleFilterChange('endDate', date)}
                  slotProps={{
                    textField: { fullWidth: true, size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    },
                   }}
                />
              </LocalizationProvider>
            </Grid>
            <Grid item xs={12} sm={4}>
              <FormControl fullWidth size="small">
                <InputLabel>Movement Type</InputLabel>
                <Select
                  value={filters.movementType}
                  onChange={(e) => handleFilterChange('movementType', e.target.value)}
                  label="Movement Type"
                >
                  <MenuItem value="">All Types</MenuItem>
                  <MenuItem value="ENTRY">Check In</MenuItem>
                  <MenuItem value="EXIT">Check Out</MenuItem>
                  <MenuItem value="PRESENCE">Presence</MenuItem>
                </Select>
              </FormControl>
            </Grid>
          </Grid>
        </Box>
      )}

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Asset/Vehicle</TableCell>
              <TableCell>Movement Type</TableCell>
              <TableCell>Reader</TableCell>
              <TableCell>Location</TableCell>
              <TableCell>Timestamp</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {movements.length > 0 ? (
              movements.map((movement) => (
                <TableRow key={movement.id}>
                  <TableCell>{movement.assetName || movement.vehicleName}</TableCell>
                  <TableCell>
                    {movement.movementType === 'ENTRY' ? (
                      <Chip label="Check In" color="success" size="small" />
                    ) : movement.movementType === 'EXIT' ? (
                      <Chip label="Check Out" color="primary" size="small" />
                    ) : (
                      <Chip label="Presence" color="default" size="small" />
                    )}
                  </TableCell>
                  <TableCell>{movement.readerName}</TableCell>
                  <TableCell>{movement.locationName}</TableCell>
                  <TableCell>{formatDateTime(movement.timestamp)}</TableCell>
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={5} align="center">
                  No movement records found
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  );
};

export default MovementHistoryTable;