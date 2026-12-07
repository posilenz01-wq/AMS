import React, { useState, useEffect } from 'react';
import {
  Box,
  Chip,
  IconButton,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Tooltip,
  Typography,
  CircularProgress,
} from '@mui/material';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import { useNavigate } from 'react-router-dom';
import { useSnackbar } from 'notistack';
import ConfirmDialog from '../../../components/ConfirmDialog';
import rfidService from '../../../services/rfidService';
import { ReaderType } from '../../../types/rfid';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';

/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderTypeList/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */

const ReaderTypeList: React.FC = () => {
  const [readerTypes, setReaderTypes] = useState<ReaderType[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedReaderTypeId, setSelectedReaderTypeId] = useState<string | null>(null);
  const { enqueueSnackbar } = useSnackbar();
  const navigate = useNavigate();

  useEffect(() => {
    fetchReaderTypes();
  }, []);

  const fetchReaderTypes = async () => {
    setLoading(true);
    try {
      const response = await rfidService.getReaderTypes();
      setReaderTypes(response.data);
    } catch (error) {
      console.error('Error fetching reader types:', error);
      enqueueSnackbar('Failed to load reader types', { variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const handleEditReaderType = (id: string) => {
    navigate(`/rfid-management/edit-reader-type/${id}`);
  };

  const handleDeleteClick = (id: string) => {
    setSelectedReaderTypeId(id);
    setDeleteDialogOpen(true);
  };

  const handleDeleteConfirm = async () => {
    if (selectedReaderTypeId) {
      try {
        await rfidService.deleteReaderType(selectedReaderTypeId);
        enqueueSnackbar('Reader type deleted successfully', { variant: 'success' });
        fetchReaderTypes();
      } catch (error) {
        console.error('Error deleting reader type:', error);
        enqueueSnackbar('Failed to delete reader type', { variant: 'error' });
      } finally {
        setDeleteDialogOpen(false);
        setSelectedReaderTypeId(null);
      }
    }
  };

  const handleDeleteCancel = () => {
    setDeleteDialogOpen(false);
    setSelectedReaderTypeId(null);
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (readerTypes.length === 0) {
    return (
      <Typography variant="body1" sx={{ textAlign: 'center', py: 4 }}>
        No reader types found. Click "Add Reader Type" to create one.
      </Typography>
    );
  }

  return (
    <Box>
      <TableContainer component={Paper}>
        <Table sx={{ minWidth: 650 }} aria-label="reader types table">
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Code</TableCell>
              <TableCell>Description</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {readerTypes
              .slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage)
              .map((readerType) => (
                <TableRow key={readerType.id}>
                  <TableCell component="th" scope="row">
                    {readerType.name}
                  </TableCell>
                  <TableCell>{readerType.code}</TableCell>
                  <TableCell>{readerType.description || 'No description'}</TableCell>
                  <TableCell>
                    <Chip
                      label={readerType.is_active ? 'Active' : 'Inactive'}
                      color={readerType.is_active ? 'success' : 'default'}
                      size="small"
                    />
                  </TableCell>
                  <TableCell align="right">
                    <Tooltip title="Edit Reader Type">
                      <IconButton
                        aria-label="edit"
                        color="primary"
                        onClick={() => handleEditReaderType(readerType.id)}
                      >
                        <EditIcon />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete Reader Type">
                      <IconButton
                        aria-label="delete"
                        color="error"
                        onClick={() => handleDeleteClick(readerType.id)}
                      >
                        <DeleteIcon />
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
        count={readerTypes.length}
        rowsPerPage={rowsPerPage}
        page={page}
        onPageChange={handleChangePage}
        onRowsPerPageChange={handleChangeRowsPerPage}
      />

      <ConfirmDialog
        open={deleteDialogOpen}
        title="Delete Reader Type"
        content="Are you sure you want to delete this reader type? This action cannot be undone."
        onConfirm={handleDeleteConfirm}
        onCancel={handleDeleteCancel}
      />
    </Box>
  );
};

export default ReaderTypeList;