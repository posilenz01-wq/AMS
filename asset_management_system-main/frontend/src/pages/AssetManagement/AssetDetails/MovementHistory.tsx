import React, { useState } from 'react';
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Chip,
  Button,
  CircularProgress,
  Alert,
  Tooltip,
  IconButton,
} from '@mui/material';
import {
  CheckCircle as AuthorizedIcon,
  Cancel as UnauthorizedIcon,
  Download as DownloadIcon,
  Info as InfoIcon,
} from '@mui/icons-material';
import { formatDate as formatDateUtil } from '@/utils/formatters';
import { downloadBlob } from '@/utils/helpers';
import { useGetAssetMovementHistoryQuery, useLazyExportMovementHistoryQuery } from '@/store/api/movementHistoryApi';
import { useNavigate } from 'react-router-dom';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';

interface MovementHistoryProps {
  assetId: string;
}

const MovementHistory: React.FC<MovementHistoryProps> = ({ assetId }) => {
  const navigate = useNavigate();
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [exportFormat, setExportFormat] = useState<'csv' | 'excel' | 'pdf'>('csv');
  const [exportLoading, setExportLoading] = useState(false);

  // Fetch movement history data
  const { data, error, isLoading, refetch } = useGetAssetMovementHistoryQuery(assetId);
  
  // Export functionality
  const [triggerExport] = useLazyExportMovementHistoryQuery();

  // Handle page change
  const handlePageChange = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  // Handle rows per page change
  const handleRowsPerPageChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  // Format date
  const formatDate = (dateString?: string) => {
    if (!dateString) return 'N/A';
    return formatDateUtil(dateString, 'MMM d, yyyy h:mm a', 'Invalid date');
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

  // Handle export
  const handleExport = async () => {
    try {
      setExportLoading(true);
      const result = await triggerExport({ 
        filters: { asset_id: assetId }, 
        format: exportFormat 
      });
      
      if (result.data) {
        downloadBlob(result.data, `asset-movement-history-export.${exportFormat}`);
      }
    } catch (error) {
      console.error('Export error:', error);
    } finally {
      setExportLoading(false);
    }
  };

  // Calculate displayed rows
  const displayedRows = data?.results
    ? data.results.slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage)
    : [];

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Typography variant="h6">Movement History</Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Button
            variant="outlined"
            color="primary"
            startIcon={<DownloadIcon />}
            onClick={handleExport}
            disabled={exportLoading || isLoading || !data || data.results.length === 0}
            size="small"
          >
            {exportLoading ? 'Exporting...' : 'Export'}
          </Button>
          <Button
            variant="outlined"
            color="primary"
            onClick={() => navigate('/rfid/movements')}
            size="small"
          >
            View All Movements
          </Button>
        </Box>
      </Box>

      {isLoading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
          <CircularProgress />
        </Box>
      ) : error ? (
        <Alert severity="error" sx={{ mb: 3 }}>
          {typeof error === 'string' ? error : 'An error occurred while fetching movement history'}
        </Alert>
      ) : !data || data.results.length === 0 ? (
        <Alert severity="info" sx={{ mb: 3 }}>
          No movement history found for this asset
        </Alert>
      ) : (
        <>
          <TableContainer component={Paper}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Location</TableCell>
                  <TableCell>Reader</TableCell>
                  <TableCell>Movement</TableCell>
                  <TableCell>Timestamp</TableCell>
                  <TableCell>Authorization</TableCell>
                  <TableCell>Transfer</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {displayedRows.map((movement) => (
                  <TableRow key={movement.id}>
                    <TableCell>{movement.location_detail?.name || 'N/A'}</TableCell>
                    <TableCell>{movement.reader_detail?.name || 'N/A'}</TableCell>
                    <TableCell>{getMovementTypeDisplay(movement.movement_type)}</TableCell>
                    <TableCell>{formatDate(movement.timestamp)}</TableCell>
                    <TableCell>
                      {movement.is_authorized ? (
                        <Tooltip title="Authorized Movement">
                          <AuthorizedIcon color="success" fontSize="small" />
                        </Tooltip>
                      ) : (
                        <Tooltip title="Unauthorized Movement">
                          <UnauthorizedIcon color="error" fontSize="small" />
                        </Tooltip>
                      )}
                    </TableCell>
                    <TableCell>
                      {movement.transfer_request_detail ? (
                        <Chip 
                          label={movement.transfer_request_detail.transfer_number} 
                          size="small" 
                          color="primary"
                          onClick={() => navigate(`/asset-transfer/${movement.transfer_request}`)}
                        />
                      ) : (
                        'N/A'
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            component="div"
            count={data.results.length}
            rowsPerPage={rowsPerPage}
            page={page}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
          />
        </>
      )}

      <Box sx={{ mt: 2 }}>
        <Paper sx={{ p: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
            <InfoIcon color="info" sx={{ mr: 1 }} />
            <Typography variant="subtitle2">About Movement History</Typography>
          </Box>
          <Typography variant="body2" paragraph>
            This section displays the RFID movement history for this asset. Movements are recorded when the asset passes through RFID readers at different locations.
          </Typography>
          <Typography variant="body2">
            <strong>Authorized movements</strong> are those associated with approved transfer requests, while 
            <strong> unauthorized movements</strong> are those that occurred without an associated transfer request.
          </Typography>
        </Paper>
      </Box>
    </Box>
  );
};

export default MovementHistory;