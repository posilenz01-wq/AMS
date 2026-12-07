import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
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
  Breadcrumbs,
  Link,
  Chip,
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
  ArrowBack as ArrowBackIcon,
  List as ListIcon,
  Reorder as ReorderIcon,
} from '@mui/icons-material';

import {
  useGetListMasterByIdQuery,
  useGetListMasterOptionsByIdQuery,
  useCreateListMasterOptionMutation,
  useUpdateListMasterOptionMutation,
  useDeleteListMasterOptionMutation,
  useReorderListMasterOptionsMutation,
} from '../../../store/api/customFormsApi';
import { ListMasterOption } from '../../../types/customForms.types';
import { TableView } from '../../common/Table';
import { TableHeader } from '../../common/Table/table.types';
import toast from '../../../utils/toast';
import ConfirmDialog from '../../common/ConfirmDialog/ConfirmDialog';
import { PermissionButton } from '@/components/common/PermissionButton';

const ListMasterOptions: React.FC = () => {
  const [isReorderMode, setIsReorderMode] = useState(false);
  const [reorderedOptions, setReorderedOptions] = useState<ListMasterOption[]>([]);
  const { listMasterId } = useParams<{ listMasterId: string }>();
  const navigate = useNavigate();
  const [showDialog, setShowDialog] = useState(false);
  const [showViewDialog, setShowViewDialog] = useState(false);
  const [editingOption, setEditingOption] = useState<ListMasterOption | null>(null);
  const [viewingOption, setViewingOption] = useState<ListMasterOption | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [optionToDelete, setOptionToDelete] = useState<string>('');
  const [isDeleting, setIsDeleting] = useState(false);

  // Fetch list master details
  const {
    data: listMaster,
    isLoading: isLoadingListMaster,
    error: listMasterError,
  } = useGetListMasterByIdQuery(listMasterId!, {
    skip: !listMasterId,
  });

  // Fetch list master options
  const {
    data: optionsData,
    isLoading: isLoadingOptions,
    error: optionsError,
    refetch: refetchOptions
  } = useGetListMasterOptionsByIdQuery(listMasterId!, {
    skip: !listMasterId,
  });

  // Since the API returns a simple array without pagination, show all options
  const options: ListMasterOption[] = optionsData || [];
  const totalOptions = options.length;

  // API Mutations
  const [createOption] = useCreateListMasterOptionMutation();
  const [updateOption] = useUpdateListMasterOptionMutation();
  const [deleteOption] = useDeleteListMasterOptionMutation();
  const [reorderOptions] = useReorderListMasterOptionsMutation();

  // Table headers
  const tableHeaders: TableHeader<ListMasterOption>[] = [
    {
      key: 'order',
      label: 'Order',
      align: 'center',
      width: 80,
      render: (option) => option.order,
    },
    {
      key: 'label',
      label: 'Label',
      sortable: true,
      sortKey: 'label',
    },
    {
      key: 'created_at',
      label: 'Created',
      width: 150,
      render: (option) => {
        return new Date(option.created_at).toLocaleDateString();
      },
    },
  ];


  const handleAddOption = () => {
    setEditingOption(null);
    setShowDialog(true);
  };

  // Reorder handlers
  const handleToggleReorderMode = () => {
    if (isReorderMode) {
      setIsReorderMode(false);
      setReorderedOptions([]);
    } else {
      setIsReorderMode(true);
      setReorderedOptions([...options]);
    }
  };

  const handleMoveOption = (optionId: string, direction: 'up' | 'down') => {
    const currentIndex = reorderedOptions.findIndex(opt => opt.id === optionId);
    if (currentIndex === -1) return;
    const newOptions = [...reorderedOptions];
    const targetIndex = direction === 'up' ? currentIndex - 1 : currentIndex + 1;
    if (targetIndex >= 0 && targetIndex < newOptions.length) {
      [newOptions[currentIndex], newOptions[targetIndex]] = [newOptions[targetIndex], newOptions[currentIndex]];
      setReorderedOptions(newOptions);
    }
  };

  const handleSaveReorder = async () => {
    if (!listMasterId) return;
    try {
      const optionIds = reorderedOptions.map(opt => opt.id);
      await reorderOptions({ listMasterId, order: optionIds }).unwrap();
      toast.success('Options reordered successfully');
      setIsReorderMode(false);
      setReorderedOptions([]);
      refetchOptions();
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to reorder options');
    }
  };

  const handleCancelReorder = () => {
    setIsReorderMode(false);
    setReorderedOptions([]);
  };

  const handleEditOption = (optionId: string | number) => {
    const option = options.find(opt => opt.id === optionId);
    if (option) {
      setEditingOption(option);
      setShowDialog(true);
    }
  };

  const handleDeleteOption = (optionId: string) => {
    setOptionToDelete(optionId);
    setShowDeleteConfirm(true);
  };

  const handleViewOption = (optionId: string | number) => {
    const option = options.find(opt => opt.id === optionId);
    if (option) {
      setViewingOption(option);
      setShowViewDialog(true);
    }
  };

  const handleSaveOption = async (optionData: {
    label: string;
    order?: number;
  }) => {
    if (!listMasterId) return;

    try {
      if (editingOption) {
        // Update existing option
        await updateOption({
          listMasterId,
          optionId: editingOption.id,
          option: optionData,
        }).unwrap();
        toast.success('Option updated successfully');
      } else {
        // Create new option
        await createOption({
          listMasterId,
          option: {
            ...optionData,
            list_master: listMasterId,
            order: optionData.order || (options.length + 1),
          },
        }).unwrap();
        toast.success('Option created successfully');
      }
      
      setShowDialog(false);
      setEditingOption(null);
      refetchOptions();
    } catch (error: any) {
      toast.error(error?.data?.message || `Failed to ${editingOption ? 'update' : 'create'} option`);
    }
  };

  const confirmDeleteOption = async () => {
    if (!optionToDelete || !listMasterId) return;
    
    setIsDeleting(true);
    try {
      await deleteOption({
        listMasterId,
        optionId: optionToDelete,
      }).unwrap();
      toast.success('Option deleted successfully');
      refetchOptions();
      setShowDeleteConfirm(false);
      setOptionToDelete('');
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to delete option');
    } finally {
      setIsDeleting(false);
    }
  };

  const cancelDeleteOption = () => {
    setShowDeleteConfirm(false);
    setOptionToDelete('');
    setIsDeleting(false);
  };

  const handleBackToListMasters = () => {
    navigate('/custom-forms/list-masters');
  };

  if (listMasterError || optionsError) {
    return (
      <Box p={3}>
        <Alert severity="error">
          Failed to load list master options. Please try again later.
        </Alert>
      </Box>
    );
  }

  if (isLoadingListMaster) {
    return (
      <Box p={3} display="flex" justifyContent="center">
        <CircularProgress />
      </Box>
    );
  }

  // Reorder Table UI
  const ReorderTable: React.FC<{ options: ListMasterOption[] }> = ({ options }) => (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: 1 }}>
      {options.map((option, index) => (
        <Box
          key={option.id}
          sx={{
            display: 'flex',
            alignItems: 'center',
            p: 2,
            borderBottom: index < options.length - 1 ? 1 : 0,
            borderColor: 'divider',
            backgroundColor: 'background.paper',
            '&:hover': { backgroundColor: 'grey.50' },
          }}
        >
          <ReorderIcon sx={{ color: 'grey.400', mr: 2 }} />
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 2 }}>
            <Typography variant="body1" sx={{ fontWeight: 500 }}>{option.label}</Typography>
            <Chip label={`Order: ${option.order}`} size="small" color="secondary" />
          </Box>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleMoveOption(option.id, 'up')}
              disabled={index === 0}
              sx={{ minWidth: 'auto', px: 1 }}
            >↑</Button>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleMoveOption(option.id, 'down')}
              disabled={index === options.length - 1}
              sx={{ minWidth: 'auto', px: 1 }}
            >↓</Button>
          </Box>
        </Box>
      ))}
    </Box>
  );

  return (
    <Box p={3}>
      {/* Breadcrumbs */}
      <Box mb={2}>
        <Breadcrumbs>
          <Link
            component="button"
            variant="body1"
            onClick={handleBackToListMasters}
            sx={{ textDecoration: 'none' }}
          >
            List Masters
          </Link>
          <Typography color="text.primary">
            {listMaster?.name || 'Options'}
          </Typography>
        </Breadcrumbs>
      </Box>

      {/* Header */}
      <Box mb={3} display="flex" alignItems="center" justifyContent="space-between">
        <Box>
          <Typography variant="h4" gutterBottom>
            {listMaster?.name || 'Options'}
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Manage options for this list master. Options will be available for selection in custom form fields.
          </Typography>
          {listMaster?.description && (
            <Typography variant="body1" color="text.secondary" sx={{ mt: 1, fontStyle: 'italic' }}>
              {listMaster.description}
            </Typography>
          )}
        </Box>
        <Button
          variant="outlined"
          startIcon={<ArrowBackIcon />}
          onClick={handleBackToListMasters}
        >
          Back to List Masters
        </Button>
      </Box>


      {/* Action Buttons */}
      <Box mb={3} sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', justifyContent: 'flex-end'}}>
        {!isReorderMode ? (
          <>
            <PermissionButton
              permissionAction="edit"
              module="custom_form"
              variant="outlined"
              startIcon={<ReorderIcon />}
              onClick={handleToggleReorderMode}
              disabled={options.length < 2}
            >
              Reorder Options
            </PermissionButton>
            <PermissionButton
              permissionAction="add"
              module="custom_form"
              variant="contained"
              startIcon={<AddIcon />}
              onClick={handleAddOption}
            >
              Add Option
            </PermissionButton>
          </>
        ) : (
          <>
            <Button
              variant="outlined"
              onClick={handleCancelReorder}
            >
              Cancel
            </Button>
            <Button
              variant="contained"
              startIcon={<SaveIcon />}
              onClick={handleSaveReorder}
            >
              Save Order
            </Button>
          </>
        )}
      </Box>

      {/* Options Table or Reorder Table */}
      {!isReorderMode ? (
        <Card>
          <CardContent>
            <Box sx={{ overflowX: 'auto', width: '100%' }}>
              <TableView
                data={options}
                headerDetails={tableHeaders}
                loading={isLoadingOptions}
                emptyMessage={
                  <Box sx={{ p: 4, textAlign: 'center' }}>
                    <ListIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
                    <Typography variant="h6" gutterBottom>
                      No Options Found
                    </Typography>
                    <Typography variant="body2" color="text.secondary" paragraph>
                      Add your first option to this list master.
                    </Typography>
                    <Button
                      variant="contained"
                      startIcon={<AddIcon />}
                      onClick={handleAddOption}
                    >
                      Add Option
                    </Button>
                  </Box>
                }
                rowKey={(option) => option.id}
                handleView={handleViewOption}
                handleEdit={handleEditOption}
                handleDelete={(optionId) => handleDeleteOption(optionId as string)}
                permissionModule='custom_form'
              />
            </Box>
          </CardContent>
        </Card>
      ) : (
        <Box mb={3}>
          <ReorderTable options={reorderedOptions} />
        </Box>
      )}

      {/* Option Create/Edit Dialog */}
      <Dialog 
        open={showDialog} 
        onClose={() => setShowDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <OptionBuilder
          option={editingOption}
          onSave={handleSaveOption}
          onCancel={() => {
            setShowDialog(false);
            setEditingOption(null);
          }}
        />
      </Dialog>

      {/* Option View Dialog */}
      <Dialog
        open={showViewDialog}
        onClose={() => setShowViewDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <OptionViewer
          option={viewingOption}
          onClose={() => {
            setShowViewDialog(false);
            setViewingOption(null);
          }}
        />
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        open={showDeleteConfirm}
        title="Delete Option"
        content="Are you sure you want to delete this option? This action cannot be undone and may affect custom fields using this list."
        confirmText="Delete"
        cancelText="Cancel"
        onConfirm={confirmDeleteOption}
        onCancel={cancelDeleteOption}
        isLoading={isDeleting}
      />
    </Box>
  );
};

// Option Builder Component
const OptionBuilder: React.FC<{
  option?: ListMasterOption | null;
  onSave: (optionData: {
    label: string;
    order?: number;
  }) => void;
  onCancel: () => void;
}> = ({ option, onSave, onCancel }) => {
  const [formData, setFormData] = useState({
    label: option?.label || '',
    order: option?.order || 1,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <>
      <DialogTitle>
        {option ? 'Edit Option' : 'Create New Option'}
      </DialogTitle>
      
      <form onSubmit={handleSubmit}>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            <TextField
              label="Label"
              value={formData.label}
              onChange={(e) => setFormData(prev => ({ ...prev, label: e.target.value }))}
              fullWidth
              required
              autoFocus
              helperText="The display label for this option (e.g., 'High Priority', 'Medium Priority')"
            />

            <TextField
              label="Order"
              type="number"
              value={formData.order}
              onChange={(e) => setFormData(prev => ({ ...prev, order: parseInt(e.target.value) || 1 }))}
              fullWidth
              inputProps={{ min: 1 }}
              helperText="Display order (lower numbers appear first)"
            />
          </Box>
        </DialogContent>

        <DialogActions>
          <Button onClick={onCancel} variant="outlined" startIcon={<CancelIcon />}>
            Cancel
          </Button>
          <Button type="submit" variant="contained" startIcon={<SaveIcon />}>
            {option ? 'Update Option' : 'Create Option'}
          </Button>
        </DialogActions>
      </form>
    </>
  );
};

// Option Viewer Component
const OptionViewer: React.FC<{
  option?: ListMasterOption | null;
  onClose: () => void;
}> = ({ option, onClose }) => {
  if (!option) return null;

  return (
    <>
      <DialogTitle>
        View Option Details
      </DialogTitle>
      
      <DialogContent>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Label
            </Typography>
            <Typography variant="body1">
              {option.label}
            </Typography>
          </Box>

          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Order
            </Typography>
            <Typography variant="body1">
              {option.order}
            </Typography>
          </Box>

          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Created
            </Typography>
            <Typography variant="body1">
              {new Date(option.created_at).toLocaleString()}
            </Typography>
          </Box>

          {option.updated_at && (
            <Box>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Last Updated
              </Typography>
              <Typography variant="body1">
                {new Date(option.updated_at).toLocaleString()}
              </Typography>
            </Box>
          )}
        </Box>
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose} variant="outlined">
          Close
        </Button>
      </DialogActions>
    </>
  );
};

export default ListMasterOptions;