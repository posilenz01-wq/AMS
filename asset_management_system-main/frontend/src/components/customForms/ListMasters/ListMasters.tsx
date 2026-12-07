import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
  List as ListIcon,
} from '@mui/icons-material';

import {
  useGetListMastersQuery,
  useCreateListMasterMutation,
  useUpdateListMasterMutation,
  useDeleteListMasterMutation,
} from '../../../store/api/customFormsApi';
import { ListMaster } from '../../../types/customForms.types';
import { TableView } from '../../common/Table';
import { TableHeader } from '../../common/Table/table.types';
import toast from '../../../utils/toast';
import ConfirmDialog from '../../common/ConfirmDialog/ConfirmDialog';
import { PermissionButton } from '@/components/common/PermissionButton';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';

const ListMasters: React.FC = () => {
  const navigate = useNavigate();
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [showDialog, setShowDialog] = useState(false);
  const [editingListMaster, setEditingListMaster] = useState<ListMaster | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [listMasterToDelete, setListMasterToDelete] = useState<string>('');
  const [isDeleting, setIsDeleting] = useState(false);

  // Fetch list masters
  const {
    data: listMastersResponse,
    isLoading: isLoadingListMasters,
    error: listMastersError,
    refetch: refetchListMasters
  } = useGetListMastersQuery({
    page: page + 1, // API expects 1-based pagination
    limit: rowsPerPage
  });

  const listMasters = listMastersResponse?.results || [];
  const totalListMasters = listMastersResponse?.count || 0;

  // API Mutations
  const [createListMaster] = useCreateListMasterMutation();
  const [updateListMaster] = useUpdateListMasterMutation();
  const [deleteListMaster] = useDeleteListMasterMutation();

  // Table headers
  const tableHeaders: TableHeader<ListMaster>[] = [
    {
      key: 'name',
      label: 'Name',
      sortable: true,
      sortKey: 'name',
    },
    {
      key: 'description',
      label: 'Description',
      render: (listMaster) => listMaster.description || '-',
    },
    {
      key: 'options',
      label: 'Options Count',
      align: 'center',
      width: 120,
      render: (listMaster) => listMaster.options?.length || 0,
    },
    {
      key: 'created_at',
      label: 'Created',
      width: 150,
      render: (listMaster) => {
        return new Date(listMaster.created_at).toLocaleDateString();
      },
    },
  ];

  const handlePageChange = (newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (newRowsPerPage: number) => {
    setRowsPerPage(newRowsPerPage);
    setPage(0); // Reset to first page when changing page size
  };

  const handleAddListMaster = () => {
    setEditingListMaster(null);
    setShowDialog(true);
  };

  const handleEditListMaster = (listMasterId: string | number) => {
    const listMaster = listMasters.find(lm => lm.id === listMasterId);
    if (listMaster) {
      setEditingListMaster(listMaster);
      setShowDialog(true);
    }
  };

  const handleDeleteListMaster = (listMasterId: string) => {
    setListMasterToDelete(listMasterId);
    setShowDeleteConfirm(true);
  };

  const handleViewOptions = (listMasterId: string | number) => {
    navigate(`/custom-forms/list-masters/${listMasterId}/options`);
  };

  const handleSaveListMaster = async (listMasterData: { name: string; description: string }) => {
    try {
      if (editingListMaster) {
        // Update existing list master
        await updateListMaster({
          id: editingListMaster.id,
          listMaster: {
            name: listMasterData.name,
            description: listMasterData.description,
          },
        }).unwrap();
        toast.success('List Master updated successfully');
      } else {
        // Create new list master
        await createListMaster({
          name: listMasterData.name,
          description: listMasterData.description,
        }).unwrap();
        toast.success('List Master created successfully');
      }
      
      setShowDialog(false);
      setEditingListMaster(null);
      refetchListMasters();
    } catch (error: any) {
      toast.error(error?.data?.message || `Failed to ${editingListMaster ? 'update' : 'create'} list master`);
    }
  };

  const confirmDeleteListMaster = async () => {
    if (!listMasterToDelete) return;
    
    setIsDeleting(true);
    try {
      await deleteListMaster(listMasterToDelete).unwrap();
      toast.success('List Master deleted successfully');
      refetchListMasters();
      setShowDeleteConfirm(false);
      setListMasterToDelete('');
    } catch {
      // No toast here: the global errorMiddleware already shows the backend's
      // message (e.g. "Cannot delete 'Test-LM': it is used by field(s): ..."),
      // and toasting again would show it twice.
    } finally {
      setIsDeleting(false);
    }
  };

  const cancelDeleteListMaster = () => {
    setShowDeleteConfirm(false);
    setListMasterToDelete('');
    setIsDeleting(false);
  };

  if (listMastersError) {
    return (
      <Box p={3}>
        <Alert severity="error">
          Failed to load list masters. Please try again later.
        </Alert>
      </Box>
    );
  }

  return (
    <Box p={3}>
      {/* Header */}
      <Box mb={3}>
        <Typography variant="h4" gutterBottom>
          List Masters
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Manage dropdown lists and their options for custom form fields.
        </Typography>
      </Box>

      {/* Add Button */}
      <Box mb={3}>
        <PermissionButton
          permissionAction="add"
          module="custom_form"
          variant="contained"
          startIcon={<AddIcon />}
          onClick={handleAddListMaster}
        >
          Add List Master
        </PermissionButton>
      </Box>

      {/* List Masters Table */}
      <Card>
        <CardContent>
          <Box sx={{ overflowX: 'auto', width: '100%' }}>
            <TableView
              data={listMasters}
              headerDetails={tableHeaders}
              loading={isLoadingListMasters}
              emptyMessage={
                <Box sx={{ p: 4, textAlign: 'center' }}>
                  <ListIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
                  <Typography variant="h6" gutterBottom>
                    No List Masters Found
                  </Typography>
                  <Typography variant="body2" color="text.secondary" paragraph>
                    Create your first list master to manage dropdown options for custom fields.
                  </Typography>
                  <PermissionButton
                    permissionAction="add"
                    module="custom_form"
                    variant="contained"
                    startIcon={<AddIcon />}
                    onClick={handleAddListMaster}
                  >
                    Add List Master
                  </PermissionButton>
                </Box>
              }
              rowKey={(listMaster) => listMaster.id}
              page={page}
              rowsPerPage={rowsPerPage}
              totalCount={totalListMasters}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
              handleView={handleViewOptions}
              handleEdit={handleEditListMaster}
              handleDelete={(listMasterId) => handleDeleteListMaster(listMasterId as string)}
              permissionModule='custom_form'
            />
          </Box>
        </CardContent>
      </Card>

      {/* List Master Create/Edit Dialog */}
      <Dialog 
        open={showDialog} 
        onClose={() => setShowDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <ListMasterBuilder
          listMaster={editingListMaster}
          onSave={handleSaveListMaster}
          onCancel={() => {
            setShowDialog(false);
            setEditingListMaster(null);
          }}
        />
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        open={showDeleteConfirm}
        title="Delete List Master"
        content="Are you sure you want to delete this list master? This action cannot be undone. A list master that is used by a custom field cannot be deleted."
        confirmText="Delete"
        cancelText="Cancel"
        onConfirm={confirmDeleteListMaster}
        onCancel={cancelDeleteListMaster}
        isLoading={isDeleting}
      />
    </Box>
  );
};

// List Master Builder Component
const ListMasterBuilder: React.FC<{
  listMaster?: ListMaster | null;
  onSave: (listMasterData: { name: string; description: string }) => void;
  onCancel: () => void;
}> = ({ listMaster, onSave, onCancel }) => {
  const [formData, setFormData] = useState({
    name: listMaster?.name || '',
    description: listMaster?.description || '',
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <>
      <DialogTitle>
        {listMaster ? 'Edit List Master' : 'Create New List Master'}
      </DialogTitle>
      
      <form onSubmit={handleSubmit}>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            <TextField
              label="Name"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              fullWidth
              required
              autoFocus
              helperText="Enter a unique name for this list master"
            />

            <TextField
              label="Description"
              value={formData.description}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              fullWidth
              multiline
              rows={3}
              helperText="Optional description to explain the purpose of this list"
            />
          </Box>
        </DialogContent>

        <DialogActions>
          <Button onClick={onCancel} variant="outlined" startIcon={<CancelIcon />}>
            Cancel
          </Button>
          <Button type="submit" variant="contained" startIcon={<SaveIcon />}>
            {listMaster ? 'Update List Master' : 'Create List Master'}
          </Button>
        </DialogActions>
      </form>
    </>
  );
};

export default ListMasters;