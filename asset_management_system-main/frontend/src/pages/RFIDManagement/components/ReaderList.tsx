import React, { useState } from 'react';
import {
  Box,
  Button,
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
} from '@mui/material';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import LocationOnIcon from '@mui/icons-material/LocationOn';
import ConfirmDialog from '../../../components/ConfirmDialog';
import { RFIDReader } from '../../../types/rfid';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';

/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderList/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */

interface ReaderListProps {
  readers: RFIDReader[];
  onEdit: (id: string) => void;
  onDelete: (id: string) => void;
  onAssignLocation: (id: string) => void;
  readerType?: 'fixed' | 'handheld';
}

const ReaderList: React.FC<ReaderListProps> = ({
  readers,
  onEdit,
  onDelete,
  onAssignLocation,
  readerType,
}) => {
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedReaderId, setSelectedReaderId] = useState<string | null>(null);

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const handleDeleteClick = (id: string) => {
    setSelectedReaderId(id);
    setDeleteDialogOpen(true);
  };

  const handleDeleteConfirm = () => {
    if (selectedReaderId) {
      onDelete(selectedReaderId);
      setDeleteDialogOpen(false);
      setSelectedReaderId(null);
    }
  };

  const handleDeleteCancel = () => {
    setDeleteDialogOpen(false);
    setSelectedReaderId(null);
  };

  const getStatusChip = (isActive: boolean) => {
    // Use is_active to determine online/offline status
    const status = isActive ? 'online' : 'offline';
    const color = isActive ? 'success' : 'error';
    
    return <Chip label={status} color={color} size="small" />;
  };

  // Ensure readers is always an array
  const ensuredReaders = Array.isArray(readers) ? readers : [];

  return (
    <Box>
      {ensuredReaders.length === 0 ? (
        <Typography variant="body1" sx={{ textAlign: 'center', py: 4 }}>
          No readers found. Click "Add Reader" to create one.
        </Typography>
      ) : (
        <>
          <TableContainer component={Paper}>
            <Table sx={{ minWidth: 650 }} aria-label="readers table">
              <TableHead>
                <TableRow>
                  <TableCell>Device Name</TableCell>
                  <TableCell>Device ID</TableCell>
                  <TableCell>Reader Type</TableCell>
                  <TableCell>Location</TableCell>
                  <TableCell>Connection Status</TableCell>
                  <TableCell>Last Seen</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {ensuredReaders
                  .slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage)
                  .map((reader) => (
                    <TableRow key={reader.id}>
                      <TableCell component="th" scope="row">
                        {reader.device_name}
                      </TableCell>
                      <TableCell>{reader.device_id}</TableCell>
                      <TableCell>{reader.reader_type_display || reader.reader_type}</TableCell>
                      <TableCell>{reader.location_name || 'Not assigned'}</TableCell>
                      <TableCell>{getStatusChip(reader.is_active)}</TableCell>
                      <TableCell>
                        {reader.last_seen
                          ? new Date(reader.last_seen).toLocaleString()
                          : 'Never'}
                      </TableCell>
                      <TableCell align="right">
                        <Tooltip title="Edit Reader">
                          <IconButton
                            aria-label="edit"
                            color="primary"
                            onClick={() => onEdit(reader.id)}
                          >
                            <EditIcon />
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Assign Location">
                          <IconButton
                            aria-label="assign location"
                            color="secondary"
                            onClick={() => onAssignLocation(reader.id)}
                          >
                            <LocationOnIcon />
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Delete Reader">
                          <IconButton
                            aria-label="delete"
                            color="error"
                            onClick={() => handleDeleteClick(reader.id)}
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
            count={ensuredReaders.length}
            rowsPerPage={rowsPerPage}
            page={page}
            onPageChange={handleChangePage}
            onRowsPerPageChange={handleChangeRowsPerPage}
          />
        </>
      )}

      <ConfirmDialog
        open={deleteDialogOpen}
        title="Delete Reader"
        content="Are you sure you want to delete this reader? This action cannot be undone."
        onConfirm={handleDeleteConfirm}
        onCancel={handleDeleteCancel}
      />
    </Box>
  );
};

export default ReaderList;