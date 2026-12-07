import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
  CircularProgress,
  Alert,
  Tooltip,
  IconButton
} from '@mui/material';
import { Info as InfoIcon } from '@mui/icons-material';
import { format, isValid } from 'date-fns';
import { useGetVehicleMovementHistoryQuery, MovementSession } from '@/store/api/movementHistoryApi';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';

interface VehicleMovementHistoryProps {
  vehicleId: number | string;
}

// A half-typed date in the picker is an Invalid Date - don't format or send it
const toApiDate = (date: Date | null) =>
  date && isValid(date) ? format(date, 'yyyy-MM-dd') : undefined;

const formatReaderLocation = (movement: MovementSession) => {
  if (!movement.reader_detail) {
    return movement.movement_status?.startsWith('force_')
      ? 'Force-closed (no RFID scan)'
      : 'Unknown Location';
  }
  const locationName = movement.reader_detail.location_detail?.name;
  return locationName
    ? `${movement.reader_detail.name} (${locationName})`
    : movement.reader_detail.name;
};

const VehicleMovementHistory: React.FC<VehicleMovementHistoryProps> = ({ vehicleId }) => {
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [filterStatus, setFilterStatus] = useState('all');
  const [dateRange, setDateRange] = useState<[Date | null, Date | null]>([null, null]);

  // Fetch the vehicle's movement sessions; paging and filters are applied server-side
  const { data, isLoading, error } = useGetVehicleMovementHistoryQuery({
    vehicleId: vehicleId.toString(),
    is_authorized: filterStatus === 'all' ? undefined : filterStatus === 'authorized',
    start_date: toApiDate(dateRange[0]),
    end_date: toApiDate(dateRange[1]),
    page: page + 1,
    limit: rowsPerPage,
  });

  // Calculate pagination
  const movements = data?.results || [];
  const totalCount = data?.count || 0;
  
  // Get current page of data
  const displayedRows = movements;

  const handleChangePage = (_event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">
          Failed to load movement history. Please try again later.
        </Alert>
      </Box>
    );
  }

  return (
    <Box>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          Vehicle Movement History
        </Typography>
        <Typography variant="body2" color="textSecondary">
          Track all movements of this vehicle across different locations.
        </Typography>
      </Box>

      <Paper sx={{ mb: 3, p: 2 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid size={{ xs: 12, sm: 4 }}>
            <FormControl fullWidth size="small">
              <InputLabel id="movement-status-label">Movement Status</InputLabel>
              <Select
                labelId="movement-status-label"
                value={filterStatus}
                label="Movement Status"
                onChange={(e) => {
                  setFilterStatus(e.target.value);
                  setPage(0);
                }}
              >
                <MenuItem value="all">All Movements</MenuItem>
                <MenuItem value="authorized">Authorized Only</MenuItem>
                <MenuItem value="unauthorized">Unauthorized Only</MenuItem>
              </Select>
            </FormControl>
          </Grid>
          <Grid size={{ xs: 12, sm: 4 }}>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                label="Start Date"
                value={dateRange[0]}
                onChange={(date) => {
                  setDateRange([date, dateRange[1]]);
                  setPage(0);
                }}
                slotProps={{ 
                  textField: { size: 'small', fullWidth: true},
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
              />
            </LocalizationProvider>
          </Grid>
          <Grid size={{ xs: 12, sm: 4 }}>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                label="End Date"
                value={dateRange[1]}
                onChange={(date) => {
                  setDateRange([dateRange[0], date]);
                  setPage(0);
                }}
                slotProps={{ 
                  textField: { size: 'small', fullWidth: true },
                  actionBar: {
                    actions: ['clear'],
                  },
               }}
              />
            </LocalizationProvider>
          </Grid>
        </Grid>
      </Paper>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Date & Time</TableCell>
              <TableCell>Event</TableCell>
              <TableCell>Reader / Location</TableCell>
              <TableCell>Asset</TableCell>
              <TableCell>Status</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {displayedRows.map((movement) => (
              <TableRow key={movement.id}>
                <TableCell>
                  {format(new Date(movement.scanned_at ?? movement.created_at), 'MMM dd, yyyy HH:mm')}
                </TableCell>
                <TableCell>
                  {movement.movement_status_display || movement.movement_status || '-'}
                </TableCell>
                <TableCell>
                  {formatReaderLocation(movement)}
                </TableCell>
                <TableCell>
                  {movement.asset_detail
                    ? `${movement.asset_detail.asset_tag} - ${movement.asset_detail.asset_name}`
                    : '-'}
                </TableCell>
                <TableCell>
                  {movement.is_authorized ? (
                    <Typography
                      component="span"
                      sx={{
                        color: 'success.main',
                        backgroundColor: 'success.light',
                        px: 1,
                        py: 0.5,
                        borderRadius: 1,
                        fontSize: '0.75rem',
                        fontWeight: 'bold',
                      }}
                    >
                      Authorized
                    </Typography>
                  ) : (
                    <Typography
                      component="span"
                      sx={{
                        color: 'warning.main',
                        backgroundColor: 'warning.light',
                        px: 1,
                        py: 0.5,
                        borderRadius: 1,
                        fontSize: '0.75rem',
                        fontWeight: 'bold',
                      }}
                    >
                      Unauthorized
                    </Typography>
                  )}
                </TableCell>
              </TableRow>
            ))}
            {displayedRows.length === 0 && (
              <TableRow>
                <TableCell colSpan={5} align="center">
                  <Typography variant="body2" color="textSecondary" sx={{ py: 2 }}>
                    No movement history found for this vehicle.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', p: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center' }}>
            <Tooltip title="Movement history information">
              <IconButton size="small" sx={{ mr: 1 }}>
                <InfoIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Typography variant="body2" color="textSecondary">
              <strong>Authorized movements</strong> are gate scans matched to an open transfer request or scheduled activity, while
              <strong> unauthorized movements</strong> are scans that did not match one.
            </Typography>
          </Box>
        </Box>
        <TablePagination
          rowsPerPageOptions={PAGE_SIZE_OPTIONS}
          component="div"
          count={totalCount}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={handleChangePage}
          onRowsPerPageChange={handleChangeRowsPerPage}
        />
      </TableContainer>
    </Box>
  );
};

export default VehicleMovementHistory;