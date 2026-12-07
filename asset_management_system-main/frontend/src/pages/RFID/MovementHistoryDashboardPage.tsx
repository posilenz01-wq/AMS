import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Box,
  Typography,
  Paper,
  Grid,
  Card,
  CardContent,
  Divider,
  Button,
  CircularProgress,
  Alert,
  Chip,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Tooltip,
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  FilterList as FilterIcon,
  Clear as ClearIcon,
  Search as SearchIcon,
  Download as DownloadIcon,
  Info as InfoIcon,
  CheckCircle as AuthorizedIcon,
  Cancel as UnauthorizedIcon,
  ArrowForward as ArrowForwardIcon,
} from '@mui/icons-material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { format } from 'date-fns';
import {
  useGetMovementHistoryQuery,
  useLazyExportMovementHistoryQuery,
  MovementHistoryFilters,
  AssetMovement,
  VehicleMovement,
} from '../../store/api/movementHistoryApi';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { formatDate as formatDateUtil } from '@/utils/formatters';
import { downloadBlob } from '@/utils/helpers';

const MovementHistoryDashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  // Parse query parameters
  const queryParams = new URLSearchParams(location.search);

  // State for filters
  const [filters, setFilters] = useState<MovementHistoryFilters>({
    start_date: queryParams.get('start_date') || undefined,
    end_date: queryParams.get('end_date') || undefined,
    location_id: queryParams.get('location_id') || undefined,
    asset_id: queryParams.get('asset_id') || undefined,
    vehicle_id: queryParams.get('vehicle_id') || undefined,
    transfer_id: queryParams.get('transfer_id') || undefined,
    movement_type: queryParams.get('movement_type') || undefined,
    is_authorized:
      queryParams.get('is_authorized') === 'true'
        ? true
        : queryParams.get('is_authorized') === 'false'
          ? false
          : undefined,
    page: queryParams.get('page')
      ? parseInt(queryParams.get('page') as string, 10)
      : 1,
    page_size: queryParams.get('page_size')
      ? parseInt(queryParams.get('page_size') as string, 10)
      : DEFAULT_PAGE_SIZE,
  });

  // State for UI
  const [showFilters, setShowFilters] = useState(false);
  const [exportFormat, setExportFormat] = useState<'csv' | 'excel' | 'pdf'>(
    'csv'
  );
  const [exportLoading, setExportLoading] = useState(false);

  // Fetch movement history data
  const { data, error, isLoading, refetch } =
    useGetMovementHistoryQuery(filters);

  // Export functionality
  const [triggerExport] = useLazyExportMovementHistoryQuery();

  // Update URL with filters
  useEffect(() => {
    const params = new URLSearchParams();

    if (filters.start_date) {
      params.append('start_date', filters.start_date);
    }

    if (filters.end_date) {
      params.append('end_date', filters.end_date);
    }

    if (filters.location_id) {
      params.append('location_id', filters.location_id);
    }

    if (filters.asset_id) {
      params.append('asset_id', filters.asset_id);
    }

    if (filters.vehicle_id) {
      params.append('vehicle_id', filters.vehicle_id);
    }

    if (filters.transfer_id) {
      params.append('transfer_id', filters.transfer_id);
    }

    if (filters.movement_type) {
      params.append('movement_type', filters.movement_type);
    }

    if (filters.is_authorized !== undefined) {
      params.append('is_authorized', filters.is_authorized.toString());
    }

    if (filters.page && filters.page > 1) {
      params.append('page', filters.page.toString());
    }

    if (filters.page_size && filters.page_size !== 10) {
      params.append('page_size', filters.page_size.toString());
    }

    const queryString = params.toString();
    navigate(
      {
        pathname: location.pathname,
        search: queryString ? `?${queryString}` : '',
      },
      { replace: true }
    );
  }, [filters, navigate, location.pathname]);

  // Handle filter changes
  const handleFilterChange = (
    name: keyof MovementHistoryFilters,
    value: any
  ) => {
    setFilters({
      ...filters,
      [name]: value,
      // Reset page when filters change
      ...(name !== 'page' && name !== 'page_size' ? { page: 1 } : {}),
    });
  };

  // Handle date changes
  const handleDateChange = (
    name: 'start_date' | 'end_date',
    date: Date | null
  ) => {
    if (date && !isNaN(date.getTime())) {
      handleFilterChange(name, format(date, 'yyyy-MM-dd'));
    } else {
      handleFilterChange(name, undefined);
    }
  };

  // Handle apply filters
  const handleApplyFilters = () => {
    refetch();
  };

  // Handle clear filters
  const handleClearFilters = () => {
    setFilters({
      page: 1,
      page_size: DEFAULT_PAGE_SIZE,
    });
  };

  // Handle refresh
  const handleRefresh = () => {
    refetch();
  };

  // Handle toggle filters
  const handleToggleFilters = () => {
    setShowFilters(!showFilters);
  };

  // Handle page change
  const handlePageChange = (event: unknown, newPage: number) => {
    handleFilterChange('page', newPage + 1);
  };

  // Handle rows per page change
  const handleRowsPerPageChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    handleFilterChange('page_size', parseInt(event.target.value, 10));
    handleFilterChange('page', 1);
  };

  // Handle export
  const handleExport = async () => {
    try {
      setExportLoading(true);
      const result = await triggerExport({ filters, format: exportFormat });

      if (result.data) {
        downloadBlob(result.data, `movement-history-export.${exportFormat}`);
      }
    } catch (error) {
      console.error('Export error:', error);
    } finally {
      setExportLoading(false);
    }
  };

  // Format date
  const formatDate = (dateString?: string) => {
    if (!dateString) return 'N/A';
    return formatDateUtil(dateString, 'MMM d, yyyy h:mm a', 'Invalid date');
  };

  // Determine if a movement is an asset or vehicle movement
  const isAssetMovement = (
    movement: AssetMovement | VehicleMovement
  ): movement is AssetMovement => {
    return 'asset' in movement;
  };

  // Get movement entity name
  const getMovementEntityName = (movement: AssetMovement | VehicleMovement) => {
    if (isAssetMovement(movement)) {
      return movement.asset_detail?.asset_name || 'Unknown Asset';
    } else {
      return movement.vehicle_detail?.name || 'Unknown Vehicle';
    }
  };

  // Get movement entity identifier
  const getMovementEntityIdentifier = (
    movement: AssetMovement | VehicleMovement
  ) => {
    if (isAssetMovement(movement)) {
      return (
        movement.asset_detail?.asset_tag ||
        movement.asset_detail?.serial_number ||
        'N/A'
      );
    } else {
      return movement.vehicle_detail?.registration_number || 'N/A';
    }
  };

  // Get movement type display
  const getMovementTypeDisplay = (type: string) => {
    switch (type) {
      case 'ENTRY':
        return <Chip label="Entry" color="success" size="small" />;
      case 'EXIT':
        return <Chip label="Exit" color="warning" size="small" />;
      case 'PRESENCE':
        return <Chip label="Presence" color="info" size="small" />;
      default:
        return <Chip label={type} color="default" size="small" />;
    }
  };

  // Calculate current page for pagination
  const currentPage = filters.page ? filters.page - 1 : 0;
  const rowsPerPage = filters.page_size || DEFAULT_PAGE_SIZE;

  return (
    <Box>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 3,
        }}
      >
        <Typography variant="h5">Movement History Dashboard</Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Button
            variant="outlined"
            startIcon={<FilterIcon />}
            onClick={handleToggleFilters}
          >
            {showFilters ? 'Hide Filters' : 'Show Filters'}
          </Button>
          <Button
            variant="outlined"
            startIcon={<RefreshIcon />}
            onClick={handleRefresh}
            disabled={isLoading}
          >
            Refresh
          </Button>
        </Box>
      </Box>

      {/* Filters */}
      {showFilters && (
        <Paper sx={{ p: 2, mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Filters
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={12} sm={6} md={3}>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  label="Start Date"
                  value={
                    filters.start_date ? new Date(filters.start_date) : null
                  }
                  onChange={(date) => handleDateChange('start_date', date)}
                  slotProps={{ 
                    textField: { size: 'small', fullWidth: true },
                    actionBar: {
                      actions: ['clear'],
                    },
                 }}
                />
              </LocalizationProvider>
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  label="End Date"
                  value={filters.end_date ? new Date(filters.end_date) : null}
                  onChange={(date) => handleDateChange('end_date', date)}
                  slotProps={{ 
                    textField: { size: 'small', fullWidth: true},
                    actionBar: {
                      actions: ['clear'],
                    },
                    }}
                />
              </LocalizationProvider>
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                size="small"
                label="Location ID"
                value={filters.location_id || ''}
                onChange={(e) =>
                  handleFilterChange('location_id', e.target.value)
                }
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                size="small"
                label="Asset Tag"
                value={filters.asset_id || ''}
                onChange={(e) => handleFilterChange('asset_id', e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                size="small"
                label="Vehicle ID"
                value={filters.vehicle_id || ''}
                onChange={(e) =>
                  handleFilterChange('vehicle_id', e.target.value)
                }
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <TextField
                fullWidth
                size="small"
                label="Transfer ID"
                value={filters.transfer_id || ''}
                onChange={(e) =>
                  handleFilterChange('transfer_id', e.target.value)
                }
              />
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel id="movement-type-label">Movement Type</InputLabel>
                <Select
                  labelId="movement-type-label"
                  id="movement-type"
                  value={filters.movement_type || ''}
                  onChange={(e) =>
                    handleFilterChange('movement_type', e.target.value)
                  }
                  label="Movement Type"
                >
                  <MenuItem value="">All</MenuItem>
                  <MenuItem value="ENTRY">Entry</MenuItem>
                  <MenuItem value="EXIT">Exit</MenuItem>
                  <MenuItem value="PRESENCE">Presence</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel id="is-authorized-label">Authorization</InputLabel>
                <Select
                  labelId="is-authorized-label"
                  id="is-authorized"
                  value={
                    filters.is_authorized === undefined
                      ? ''
                      : filters.is_authorized.toString()
                  }
                  onChange={(e) => {
                    const value = e.target.value;
                    if (value === 'true') {
                      handleFilterChange('is_authorized', true);
                    } else if (value === 'false') {
                      handleFilterChange('is_authorized', false);
                    } else {
                      handleFilterChange('is_authorized', undefined);
                    }
                  }}
                  label="Authorization"
                >
                  <MenuItem value="">All</MenuItem>
                  <MenuItem value="true">Authorized</MenuItem>
                  <MenuItem value="false">Unauthorized</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6} md={3}>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleApplyFilters}
                  startIcon={<SearchIcon />}
                >
                  Apply Filters
                </Button>
                <Button
                  variant="outlined"
                  color="secondary"
                  onClick={handleClearFilters}
                  startIcon={<ClearIcon />}
                >
                  Clear
                </Button>
              </Box>
            </Grid>
          </Grid>
        </Paper>
      )}

      {/* Export Controls */}
      <Paper sx={{ p: 2, mb: 3 }}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <Typography variant="subtitle1">Export Movement History</Typography>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <FormControl size="small" sx={{ minWidth: 120 }}>
              <InputLabel id="export-format-label">Format</InputLabel>
              <Select
                labelId="export-format-label"
                id="export-format"
                value={exportFormat}
                onChange={(e) =>
                  setExportFormat(e.target.value as 'csv' | 'excel' | 'pdf')
                }
                label="Format"
              >
                <MenuItem value="csv">CSV</MenuItem>
                <MenuItem value="excel">Excel</MenuItem>
                <MenuItem value="pdf">PDF</MenuItem>
              </Select>
            </FormControl>
            <Button
              variant="contained"
              color="primary"
              startIcon={<DownloadIcon />}
              onClick={handleExport}
              disabled={
                exportLoading || isLoading || !data || data.results.length === 0
              }
            >
              {exportLoading ? 'Exporting...' : 'Export'}
            </Button>
          </Box>
        </Box>
      </Paper>

      {/* Movement History Table */}
      <Paper sx={{ width: '100%', mb: 3 }}>
        {isLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : error ? (
          <Alert severity="error" sx={{ mb: 3 }}>
            {typeof error === 'string'
              ? error
              : 'An error occurred while fetching movement history'}
          </Alert>
        ) : !data || data.results.length === 0 ? (
          <Alert severity="info" sx={{ mb: 3 }}>
            No movement history found matching the current filters
          </Alert>
        ) : (
          <>
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Type</TableCell>
                    <TableCell>Entity</TableCell>
                    <TableCell>Identifier</TableCell>
                    <TableCell>Location</TableCell>
                    <TableCell>Reader</TableCell>
                    <TableCell>Movement</TableCell>
                    <TableCell>Timestamp</TableCell>
                    <TableCell>Authorization</TableCell>
                    <TableCell>Transfer</TableCell>
                    <TableCell>Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.results.map((movement) => (
                    <TableRow key={movement.id}>
                      <TableCell>
                        {isAssetMovement(movement) ? 'Asset' : 'Vehicle'}
                      </TableCell>
                      <TableCell>{getMovementEntityName(movement)}</TableCell>
                      <TableCell>
                        {getMovementEntityIdentifier(movement)}
                      </TableCell>
                      <TableCell>
                        {movement.location_detail?.name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {movement.reader_detail?.name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {getMovementTypeDisplay(movement.movement_type)}
                      </TableCell>
                      <TableCell>{formatDate(movement.timestamp)}</TableCell>
                      <TableCell>
                        {movement.is_authorized ? (
                          <Tooltip title="Authorized Movement">
                            <AuthorizedIcon color="success" />
                          </Tooltip>
                        ) : (
                          <Tooltip title="Unauthorized Movement">
                            <UnauthorizedIcon color="error" />
                          </Tooltip>
                        )}
                      </TableCell>
                      <TableCell>
                        {movement.transfer_request_detail ? (
                          <Chip
                            label={
                              movement.transfer_request_detail.transfer_number
                            }
                            size="small"
                            color="primary"
                            onClick={() =>
                              navigate(
                                `/asset-transfer/${movement.transfer_request}`
                              )
                            }
                          />
                        ) : (
                          'N/A'
                        )}
                      </TableCell>
                      <TableCell>
                        <Tooltip title="View Details">
                          <IconButton
                            size="small"
                            onClick={() => {
                              if (isAssetMovement(movement)) {
                                navigate(`/assets/${movement.asset}`);
                              } else {
                                navigate(`/rfid/vehicles/${movement.vehicle}`);
                              }
                            }}
                          >
                            <ArrowForwardIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
            <TablePagination
              rowsPerPageOptions={PAGE_SIZE_OPTIONS}
              component="div"
              count={data.count}
              rowsPerPage={rowsPerPage}
              page={currentPage}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
            />
          </>
        )}
      </Paper>

      {/* Movement Statistics */}
      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography
                variant="subtitle2"
                color="text.secondary"
                gutterBottom
              >
                Total Movements
              </Typography>
              <Typography variant="h4">{data?.count || 0}</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography
                variant="subtitle2"
                color="text.secondary"
                gutterBottom
              >
                Authorized Movements
              </Typography>
              <Typography variant="h4">
                {data?.results.filter((m) => m.is_authorized).length || 0}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography
                variant="subtitle2"
                color="text.secondary"
                gutterBottom
              >
                Unauthorized Movements
              </Typography>
              <Typography variant="h4" color="error.main">
                {data?.results.filter((m) => !m.is_authorized).length || 0}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography
                variant="subtitle2"
                color="text.secondary"
                gutterBottom
              >
                Transfer-Related Movements
              </Typography>
              <Typography variant="h4">
                {data?.results.filter((m) => m.transfer_request).length || 0}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Help Information */}
      <Paper sx={{ p: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
          <InfoIcon color="info" sx={{ mr: 1 }} />
          <Typography variant="subtitle1">About Movement History</Typography>
        </Box>
        <Divider sx={{ mb: 2 }} />
        <Typography variant="body2" paragraph>
          This dashboard displays the history of asset and vehicle movements
          detected by RFID readers across your organization. Use the filters
          above to narrow down the results by date, location, asset, vehicle, or
          movement type.
        </Typography>
        <Typography variant="body2" paragraph>
          <strong>Authorized movements</strong> are those associated with
          approved transfer requests, while
          <strong> unauthorized movements</strong> are those that occurred
          without an associated transfer request.
        </Typography>
        <Typography variant="body2">
          You can export the movement history data in various formats for
          reporting and compliance purposes.
        </Typography>
      </Paper>
    </Box>
  );
};

export default MovementHistoryDashboardPage;
