import {
  Alert,
  Box,
  CircularProgress,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Typography
} from '@mui/material';
import React, { useCallback, useEffect, useState } from 'react';
import assetService from '../../../services/assetService';
import { SupplierHistoryResponse } from '../../../types/asset.types';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface SupplierHistoryProps {
  supplierId: string;
}

const SupplierHistory: React.FC<SupplierHistoryProps> = ({ supplierId }) => {
  const [historyData, setHistoryData] = useState<SupplierHistoryResponse>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  // Pagination state
  const [page, setPage] = useState<number>(0);
  const [rowsPerPage, setRowsPerPage] = useState<number>(DEFAULT_PAGE_SIZE);

  const loadSupplierHistory = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getSupplierHistory(supplierId);
      // Filter only history items with history_type='~' as per requirements
      const filteredData = data.filter(item => item.history_type === '~');
      setHistoryData(filteredData);
    } catch (err) {
      setError('Failed to load supplier history');
      console.error('Error loading supplier history:', err);
    } finally {
      setLoading(false);
    }
  }, [supplierId]);

  useEffect(() => {
    if (supplierId) {
      loadSupplierHistory();
    }
  }, [supplierId, loadSupplierHistory]);

  const formatDate = (dateString: string) => formatDateUtil(dateString, 'M/d/yyyy, h:mm:ss a', dateString);

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        {error}
      </Alert>
    );
  }

  if (historyData.length === 0) {
    return (
      <Box sx={{ p: 3, textAlign: 'center' }}>
        <Typography variant="body1" color="text.secondary">
          No history records found for this supplier.
        </Typography>
      </Box>
    );
  }

  // Flatten all field changes from all history items for the table view
  const allFieldChanges = historyData.flatMap(historyItem =>
    historyItem.field_changes.map(fieldChange => ({
      ...fieldChange,
      changed_by: historyItem.changed_by.username,
      change_reason: historyItem.change_reason,
      history_date: historyItem.history_date
    }))
  );

  // Pagination handlers
  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  // Calculate paginated data
  const paginatedFieldChanges = allFieldChanges.slice(
    page * rowsPerPage,
    page * rowsPerPage + rowsPerPage
  );

  return (
    <Box sx={{ mt: 2 }}>
      <Typography variant="h6" gutterBottom>
        Supplier History
      </Typography>
      
      {allFieldChanges.length === 0 ? (
        <Box sx={{ p: 3, textAlign: 'center' }}>
          <Typography variant="body1" color="text.secondary">
            No field changes found in the history records.
          </Typography>
        </Box>
      ) : (
        <>
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell><strong>Field Name</strong></TableCell>
                  <TableCell><strong>Old Value</strong></TableCell>
                  <TableCell><strong>New Value</strong></TableCell>
                  <TableCell><strong>Changed By</strong></TableCell>
                  <TableCell><strong>Change Reason</strong></TableCell>
                  <TableCell><strong>Date</strong></TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {paginatedFieldChanges.map((change, index) => (
                  <TableRow key={page * rowsPerPage + index}>
                    <TableCell>{change.field_label ?? change.field_name.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()).join(" ")}</TableCell>
                    <TableCell>{change.old_value || '-'}</TableCell>
                    <TableCell>{change.new_value || '-'}</TableCell>
                    <TableCell>{change.changed_by}</TableCell>
                    <TableCell>{change.change_reason || '-'}</TableCell>
                    <TableCell>{formatDate(change.history_date)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          
          {/* Pagination */}
          {allFieldChanges.length > 0 && (
            <TablePagination
              rowsPerPageOptions={PAGE_SIZE_OPTIONS}
              component="div"
              count={allFieldChanges.length}
              rowsPerPage={rowsPerPage}
              page={page}
              onPageChange={handleChangePage}
              onRowsPerPageChange={handleChangeRowsPerPage}
            />
          )}
        </>
      )}
    </Box>
  );
};

export default SupplierHistory;