import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  Alert,
  CircularProgress,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
} from '@mui/material';
import {
  DynamicForm as DynamicFormIcon,
  ViewList as ViewListIcon,
  Add as AddIcon,
  Settings as SettingsIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
  DragIndicator as DragIndicatorIcon,
  SwapVert as SwapVertIcon,
} from '@mui/icons-material';

import {
  useGetCustomFormMenuQuery,
  useGetCustomSectionsQuery,
  useUpdateCustomSectionMutation,
  useDeleteCustomSectionMutation,
  useCreateCustomSectionMutation,
  useReorderCustomSectionsMutation,
} from '../../../store/api/customFormsApi';
import { EntityOption, CustomSection } from '../../../types/customForms.types';
import { TableView } from '../../common/Table';
import { TableHeader } from '../../common/Table/table.types';
import toast from '../../../utils/toast';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';
import ConfirmDialog from '../../common/ConfirmDialog/ConfirmDialog';

export const CustomFormMenu: React.FC = () => {
  const navigate = useNavigate();
  const [selectedEntity, setSelectedEntity] = useState<EntityOption | null>(null);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [showSectionDialog, setShowSectionDialog] = useState(false);
  const [editingSection, setEditingSection] = useState<CustomSection | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [sectionToDelete, setSectionToDelete] = useState<string>('');
  const [isDeleting, setIsDeleting] = useState(false);
  const [isReorderMode, setIsReorderMode] = useState(false);
  const [reorderedSections, setReorderedSections] = useState<CustomSection[]>([]);

  // Fetch custom form menu items
  const {
    data: menuItems = [],
    isLoading: isLoadingMenu,
    error: menuError
  } = useGetCustomFormMenuQuery();

  // Fetch sections for selected entity
  const {
    data: sectionsResponse,
    isLoading: isLoadingSections,
    error: sectionsError,
    refetch: refetchSections
  } = useGetCustomSectionsQuery(
    {
      content_type: selectedEntity?.content_type_id || '',
      page: page + 1, // API expects 1-based pagination
      limit: rowsPerPage
    },
    { skip: !selectedEntity }
  );

  const sections = sectionsResponse?.results || [];
  const totalSections = sectionsResponse?.count || 0;

  // API Mutations
  const [createSection] = useCreateCustomSectionMutation();
  const [updateSection] = useUpdateCustomSectionMutation();
  const [deleteSection] = useDeleteCustomSectionMutation();
  const [reorderSections] = useReorderCustomSectionsMutation();

  // Table headers for sections (same as CustomFormBuilder)
  const sectionTableHeaders: TableHeader<CustomSection>[] = [
    {
      key: 'name',
      label: 'Section Name',
      sortable: true,
      sortKey: 'name',
    },
    {
      key: 'order',
      label: 'Display Order',
      align: 'center',
      width: 120,
      sortable: true,
      sortKey: 'order',
    },
    {
      key: 'created_at',
      label: 'Created',
      width: 150,
      render: (section) => {
        return new Date(section.created_at).toLocaleDateString();
      },
    },
  ];

  const handleEntitySelect = (entity: EntityOption) => {
    setSelectedEntity(entity);
    setPage(0); // Reset pagination when selecting new entity
  };

  const handlePageChange = (newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (newRowsPerPage: number) => {
    setRowsPerPage(newRowsPerPage);
    setPage(0); // Reset to first page when changing page size
  };

  const handleViewFields = (sectionId: string | number) => {
    // Navigate to fields management page
    navigate(`/custom-forms/sections/${sectionId}/fields`);
  };

  const handleAddSection = () => {
    setEditingSection(null);
    setShowSectionDialog(true);
  };

  const handleEditSection = (sectionId: string | number) => {
    const section = sections.find(s => s.id === sectionId);
    if (section) {
      setEditingSection(section);
      setShowSectionDialog(true);
    }
  };

  const handleDeleteSection = (sectionId: string) => {
    setSectionToDelete(sectionId);
    setShowDeleteConfirm(true);
  };

  const handleSaveSection = async (sectionData: Partial<CustomSection>) => {
    if (!selectedEntity) return;
    
    try {
      if (editingSection) {
        // Update existing section
        await updateSection({
          id: editingSection.id,
          section: {
            name: sectionData.name || '',
            order: sectionData.order || 0,
          },
        }).unwrap();
        toast.success('Section updated successfully');
      } else {
        // Create new section
        await createSection({
          name: sectionData.name || '',
          order: sectionData.order || 0,
          content_type: parseInt(selectedEntity.content_type_id),
        }).unwrap();
        toast.success('Section created successfully');
      }
      
      setShowSectionDialog(false);
      setEditingSection(null);
      refetchSections();
    } catch (error: any) {
      toast.error(error?.data?.message || `Failed to ${editingSection ? 'update' : 'create'} section`);
    }
  };

  const confirmDeleteSection = async () => {
    if (!sectionToDelete) return;
    
    setIsDeleting(true);
    try {
      await deleteSection(sectionToDelete).unwrap();
      toast.success('Section deleted successfully');
      refetchSections();
      setShowDeleteConfirm(false);
      setSectionToDelete('');
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to delete section');
    } finally {
      setIsDeleting(false);
    }
  };

  const cancelDeleteSection = () => {
    setShowDeleteConfirm(false);
    setSectionToDelete('');
    setIsDeleting(false);
  };

  const handleToggleReorderMode = () => {
    if (isReorderMode) {
      // Exit reorder mode without saving
      setIsReorderMode(false);
      setReorderedSections([]);
    } else {
      // Enter reorder mode - create deep copy of sections
      setIsReorderMode(true);
      const sectionsWithOrder = sections.map((section, index) => ({
        ...section,
        order: section.order || index + 1
      }));
      console.log('Entering reorder mode with sections:', sectionsWithOrder);
      setReorderedSections(sectionsWithOrder);
    }
  };

  const handleMoveSection = (sectionId: string, direction: 'up' | 'down') => {
    const currentIndex = reorderedSections.findIndex(s => s.id === sectionId);
    if (currentIndex === -1) return;

    const targetIndex = direction === 'up' ? currentIndex - 1 : currentIndex + 1;

    if (targetIndex < 0 || targetIndex >= reorderedSections.length) return;

    // Create a new array with swapped sections
    const newSections = [...reorderedSections];
    const sectionToMove = newSections[currentIndex];
    const sectionToReplace = newSections[targetIndex];

    // Swap the sections
    newSections[currentIndex] = sectionToReplace;
    newSections[targetIndex] = sectionToMove;
    
    // Update order values to match new positions
    newSections.forEach((section, index) => {
      section.order = index + 1;
    });

    setReorderedSections(newSections);
  };

  const handleSaveReorder = async () => {
    try {
      const order = reorderedSections.map(section => section.id);
      await reorderSections({ order }).unwrap();
      toast.success('Section order updated successfully');
      setIsReorderMode(false);
      setReorderedSections([]);
      refetchSections();
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to update section order');
    }
  };

  const handleCancelReorder = () => {
    setIsReorderMode(false);
    setReorderedSections([]);
  };

  // Custom reorder table component
  const ReorderTable: React.FC<{ sections: CustomSection[] }> = ({ sections }) => (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: 1 }}>
      {sections.map((section, index) => (
        <Box
          key={section.id}
          sx={{
            display: 'flex',
            alignItems: 'center',
            p: 2,
            borderBottom: index < sections.length - 1 ? 1 : 0,
            borderColor: 'divider',
            backgroundColor: 'background.paper',
            '&:hover': {
              backgroundColor: 'grey.50',
            },
          }}
        >
          <DragIndicatorIcon sx={{ color: 'grey.400', mr: 2 }} />
          
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 2 }}>
            <Typography variant="body1" sx={{ fontWeight: 500 }}>
              {section.name}
            </Typography>
            <Chip
              label={`Order: ${section.order}`}
              size="small"
              variant="filled"
              color="primary"
            />
          </Box>

          <Box sx={{ display: 'flex', gap: 1 }}>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleMoveSection(section.id, 'up')}
              disabled={index === 0}
              sx={{ minWidth: 'auto', px: 1 }}
            >
              ↑
            </Button>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleMoveSection(section.id, 'down')}
              disabled={index === sections.length - 1}
              sx={{ minWidth: 'auto', px: 1 }}
            >
              ↓
            </Button>
          </Box>
        </Box>
      ))}
    </Box>
  );

  if (isLoadingMenu) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
        <Typography variant="body1" sx={{ ml: 2 }}>
          Loading custom forms menu...
        </Typography>
      </Box>
    );
  }

  if (menuError) {
    return (
      <Box p={3}>
        <Alert severity="error">
          Failed to load custom forms menu. Please try again later.
        </Alert>
      </Box>
    );
  }

  if (menuItems.length === 0) {
    return (
      <Box p={3}>
        <Alert severity="info">
          No custom forms are available. Create custom forms for entities to see them here.
        </Alert>
      </Box>
    );
  }

  return (
    <Box p={3} sx={{ overflowX: 'hidden' }}>
      {/* Header */}
      <Box mb={3}>
        <Typography variant="h4" gutterBottom>
          Custom Forms Menu
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Access and manage custom forms for different entities. These forms have been created and are available for use.
        </Typography>
      </Box>

      <Box display="flex" gap={3} flexDirection={{ xs: 'column', md: 'row' }}>
        {/* Left Panel - Entity List */}
        <Box flex={{ xs: '1', md: '0 0 33%' }}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Available Custom Forms
              </Typography>
              <Typography variant="body2" color="text.secondary" paragraph>
                Select an entity to view its custom sections and fields.
              </Typography>

              <List>
                {menuItems.map((entity, index) => [
                  <ListItem
                    key={entity.value}
                    component="div"
                    onClick={() => handleEntitySelect(entity)}
                    sx={{
                      borderRadius: 1,
                      mb: 1,
                      cursor: 'pointer',
                      backgroundColor: selectedEntity?.value === entity.value ? 'primary.light' : 'transparent',
                      color: selectedEntity?.value === entity.value ? 'primary.contrastText' : 'inherit',
                      '&:hover': {
                        backgroundColor: selectedEntity?.value === entity.value ? 'primary.main' : 'grey.100',
                      },
                    }}
                  >
                    <ListItemIcon>
                      <DynamicFormIcon color={selectedEntity?.value === entity.value ? 'inherit' : 'primary'} />
                    </ListItemIcon>
                    <ListItemText
                      primary={entity.label}
                      secondary={`Content Type: ${entity.value}`}
                    />
                  </ListItem>,
                  ...(index < menuItems.length - 1 ? [<Divider key={`divider-${entity.value}`} />] : [])
                ])}
              </List>
            </CardContent>
          </Card>
        </Box>

        {/* Right Panel - Entity Details */}
        <Box flex={{ xs: '1', md: '0 0 67%' }} sx={{ minWidth: 0 }}>
          {selectedEntity ? (
            <Card>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
                  <Box>
                    <Typography variant="h5" gutterBottom>
                      {selectedEntity.label} Custom Form
                    </Typography>
                    <Chip
                      label={selectedEntity.label}
                      color="primary"
                      variant="filled"
                      size="small"
                    />
                  </Box>
                  <Box sx={{ display: 'flex', gap: 2 }}>
                    {!isReorderMode ? (
                      <>
                        <Button
                          variant="outlined"
                          startIcon={<SwapVertIcon />}
                          onClick={handleToggleReorderMode}
                          disabled={sections.length < 2}
                        >
                          Reorder Sections
                        </Button>
                        <Button
                          variant="contained"
                          startIcon={<AddIcon />}
                          onClick={handleAddSection}
                        >
                          Add Section
                        </Button>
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
                </Box>

                <Divider sx={{ mb: 3 }} />

                {/* Sections Table */}
                <Typography variant="h5" gutterBottom>
                  Custom Sections
                </Typography>

                <Box sx={{ width: '100%', maxWidth: '100%', overflowX: 'auto' }}>
                  {isReorderMode ? (
                    <ReorderTable sections={reorderedSections} />
                  ) : (
                    <TableView
                      data={sections}
                      headerDetails={sectionTableHeaders}
                      loading={isLoadingSections}
                      emptyMessage={
                        <Box sx={{ p: 4, textAlign: 'center' }}>
                          <Typography variant="h6" gutterBottom>
                            No sections found
                          </Typography>
                          <Typography variant="body2" color="text.secondary" paragraph>
                            This entity doesn't have any custom sections yet.
                          </Typography>
                          <Button
                            variant="contained"
                            startIcon={<AddIcon />}
                            onClick={handleAddSection}
                          >
                            Add Section
                          </Button>
                        </Box>
                      }
                      rowKey={(section) => section.id}
                      page={page}
                      rowsPerPage={rowsPerPage}
                      totalCount={totalSections}
                      onPageChange={handlePageChange}
                      onRowsPerPageChange={handleRowsPerPageChange}
                      handleView={handleViewFields}
                      handleEdit={handleEditSection}
                      handleDelete={(sectionId) => handleDeleteSection(sectionId as string)}
                    />
                  )}
                </Box>

                <Box mt={3}>
                  <Typography variant="body2" color="text.secondary">
                    Use the "Add Section" button to create new sections. You can edit, delete sections, and manage fields using the table actions.
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardContent>
                <Box
                  display="flex"
                  flexDirection="column"
                  alignItems="center"
                  justifyContent="center"
                  minHeight="300px"
                  textAlign="center"
                >
                  <DynamicFormIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
                  <Typography variant="h6" color="text.secondary" gutterBottom>
                    Select an Entity
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Choose an entity from the left panel to view its custom sections and fields.
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          )}
        </Box>
      </Box>

      {/* Section Edit Dialog */}
      <Dialog
        open={showSectionDialog}
        onClose={() => setShowSectionDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <SectionBuilder
          section={editingSection}
          onSave={handleSaveSection}
          onCancel={() => {
            setShowSectionDialog(false);
            setEditingSection(null);
          }}
        />
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        open={showDeleteConfirm}
        title="Delete Section"
        content="Are you sure you want to delete this section? This action cannot be undone and will also delete all fields within this section."
        confirmText="Delete"
        cancelText="Cancel"
        onConfirm={confirmDeleteSection}
        onCancel={cancelDeleteSection}
        isLoading={isDeleting}
      />
    </Box>
  );
};

// Section Builder Component (same as CustomFormBuilder)
const SectionBuilder: React.FC<{
  section?: CustomSection | null;
  onSave: (sectionData: Partial<CustomSection>) => void;
  onCancel: () => void;
}> = ({ section, onSave, onCancel }) => {
  const [formData, setFormData] = useState({
    name: section?.name || '',
    order: section?.order || 0,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <>
      <DialogTitle>
        {section ? 'Edit Section' : 'Create New Section'}
      </DialogTitle>
      
      <form onSubmit={handleSubmit}>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            <TextField
              label="Section Name"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              fullWidth
              required
              autoFocus
            />

            <TextField
              label="Display Order"
              type="number"
              value={formData.order}
              onChange={(e) => setFormData(prev => ({ ...prev, order: parseInt(e.target.value) || 0 }))}
              fullWidth
              inputProps={{ min: 0 }}
            />
          </Box>
        </DialogContent>

        <DialogActions>
          <Button onClick={onCancel} variant="outlined" startIcon={<CancelIcon />}>
            Cancel
          </Button>
          <Button type="submit" variant="contained" startIcon={<SaveIcon />}>
            {section ? 'Update Section' : 'Create Section'}
          </Button>
        </DialogActions>
      </form>
    </>
  );
};

export default CustomFormMenu;