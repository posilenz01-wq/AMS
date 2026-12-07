import React, { useState, useEffect } from 'react';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import {
  Box,
  Typography,
  Container,
  Card,
  CardContent,
  Button,
  Chip,
  Alert,
  CircularProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  FormControlLabel,
  Checkbox,
  IconButton,
  Collapse,
  Tooltip,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  FormHelperText,
  Switch,
  Accordion,
  AccordionSummary,
  AccordionDetails,
} from '@mui/material';
import {
  DynamicForm as DynamicFormIcon,
  Add as AddIcon,
  AddCircle as AddCircleIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Visibility as VisibilityIcon,
  SwapVert as SwapVertIcon,
  ArrowUpward as ArrowUpwardIcon,
  ArrowDownward as ArrowDownwardIcon,
  KeyboardArrowDown as KeyboardArrowDownIcon,
  KeyboardArrowUp as KeyboardArrowUpIcon,
  ExpandMore as ExpandMoreIcon,
} from '@mui/icons-material';
import {
  useGetCustomFormMenuQuery,
  useGetCustomSectionsQuery,
  useGetCustomFieldBySectionIdQuery,
  useGetSystemFieldsQuery,
  useUpdateCustomSectionMutation,
  useDeleteCustomSectionMutation,
  useCreateCustomSectionMutation,
  useUpdateSystemFieldMutation,
  useReorderCustomSectionsMutation,
  useDeleteCustomFieldMutation,
  useCreateCustomFieldMutation,
  useUpdateCustomFieldMutation,
  useGetFieldTypesQuery,
  useGetListMastersQuery,
  useGetFieldTypeValidationRulesQuery,
  useReorderCustomFieldsMutation,
} from '../../store/api/customFormsApi';
import { EntityOption, CustomSection, SystemFieldVisibility, CustomFieldDefinition, CFFieldType, RenderType, FieldTypeOption } from '../../types/customForms.types';
import toast from '../../utils/toast';
import ConfirmDialog from '../../components/common/ConfirmDialog/ConfirmDialog';
import EntitySummaryRow from '../../components/customForms/EntitySummaryRow/EntitySummaryRow';
import { PermissionButton } from '@/components/common/PermissionButton';
import { usePermissions } from '../../contexts/PermissionsContext';
import NumberRuleInput from './NumberRuleInput';
import {
  NEGATIVE_ALLOWED_RULES,
  formatRuleName,
  getNumberRuleDefault,
  getNumberRuleErrors,
  getNumberRuleMin,
  isNumberRuleType,
  toRuleNumber,
} from './validationRules';

interface ScreenSummary {
  screen: string;
  customSections: number;
  customFields: number;
  entityOption: EntityOption;
}

const CustomFormsAdmin: React.FC = () => {
  const [selectedEntity, setSelectedEntity] = useState<EntityOption | null>(null);
  const [showSectionDialog, setShowSectionDialog] = useState(false);
  const [editingSection, setEditingSection] = useState<CustomSection | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [sectionToDelete, setSectionToDelete] = useState<string>('');
  const [isDeleting, setIsDeleting] = useState(false);
  const [showReorderDialog, setShowReorderDialog] = useState(false);
  const [showDeleteFieldConfirm, setShowDeleteFieldConfirm] = useState(false);
  const [fieldToDelete, setFieldToDelete] = useState<{ id: string; sectionId: string } | null>(null);
  const [isDeletingField, setIsDeletingField] = useState(false);
  const [showFieldDialog, setShowFieldDialog] = useState(false);
  const [editingField, setEditingField] = useState<CustomFieldDefinition | null>(null);
  const [editingFieldSectionId, setEditingFieldSectionId] = useState<string>('');
  const [showReorderFieldsDialog, setShowReorderFieldsDialog] = useState(false);
  const [reorderFieldsSectionId, setReorderFieldsSectionId] = useState<string>('');
  const [viewingField, setViewingField] = useState<CustomFieldDefinition | null>(null);
  const [standardFieldsExpanded, setStandardFieldsExpanded] = useState(true);
  const [customFieldsExpanded, setCustomFieldsExpanded] = useState(true);
  const [pendingFieldChanges, setPendingFieldChanges] = useState<Record<string, boolean>>({});
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);

  const { hasViewPermission } = usePermissions();

  // API Queries
  const {
    data: menuItems = [],
    isLoading: isLoadingMenu,
    error: menuError
  } = useGetCustomFormMenuQuery();

  const visibleMenuItems = menuItems.filter((entity) => hasViewPermission(entity.value));

  // Fetch system fields for selected entity
  const {
    data: systemFields = [],
    isLoading: isLoadingSystemFields,
    refetch: refetchSystemFields
  } = useGetSystemFieldsQuery(
    { content_type: selectedEntity?.content_type_id || '' },
    { skip: !selectedEntity }
  );

  // Fetch sections for selected entity
  const {
    data: sectionsResponse,
    isLoading: isLoadingSections,
    refetch: refetchSections
  } = useGetCustomSectionsQuery(
    {
      content_type: selectedEntity?.content_type_id || '',
      page: 1,
      limit: 100
    },
    { skip: !selectedEntity }
  );

  const sections = sectionsResponse?.results || [];

  // API Mutations
  const [createSection] = useCreateCustomSectionMutation();
  const [updateSection] = useUpdateCustomSectionMutation();
  const [deleteSection] = useDeleteCustomSectionMutation();
  const [deleteField] = useDeleteCustomFieldMutation();
  const [updateSystemField] = useUpdateSystemFieldMutation();
  const [reorderSections] = useReorderCustomSectionsMutation();


  const handleEntitySelect = (entity: EntityOption) => {
    setSelectedEntity(entity);
  };

  const handleAddSection = () => {
    setEditingSection(null);
    setShowSectionDialog(true);
  };

  const handleReorderSave = async (orderedIds: string[]) => {
    try {
      await reorderSections({ order: orderedIds }).unwrap();
      toast.success('Sections reordered successfully');
      refetchSections();
      setShowReorderDialog(false);
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to reorder sections');
    }
  };

  const handleAddField = (section: CustomSection) => {
    setEditingField(null);
    setEditingFieldSectionId(section.id);
    setShowFieldDialog(true);
  };

  const handleReorderFields = (section: CustomSection) => {
    setReorderFieldsSectionId(section.id);
    setShowReorderFieldsDialog(true);
  };

  const handleViewField = (field: CustomFieldDefinition) => {
    setViewingField(field);
  };

  const handleEditField = (field: CustomFieldDefinition) => {
    setEditingField(field);
    setEditingFieldSectionId(field.section);
    setShowFieldDialog(true);
  };

  const handleDeleteField = (field: CustomFieldDefinition) => {
    setFieldToDelete({ id: field.id, sectionId: field.section });
    setShowDeleteFieldConfirm(true);
  };

  const confirmDeleteField = async () => {
    if (!fieldToDelete) return;
    setIsDeletingField(true);
    try {
      await deleteField({ sectionId: fieldToDelete.sectionId, fieldId: fieldToDelete.id }).unwrap();
      toast.success('Field deleted successfully');
      setShowDeleteFieldConfirm(false);
      setFieldToDelete(null);
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to delete field');
    } finally {
      setIsDeletingField(false);
    }
  };

  const handleEditSection = (section: CustomSection) => {
    setEditingSection(section);
    setShowSectionDialog(true);
  };

  const handleDeleteSection = (sectionId: string) => {
    setSectionToDelete(sectionId);
    setShowDeleteConfirm(true);
  };

  const handleSaveSection = async (sectionData: Partial<CustomSection>) => {
    if (!selectedEntity) return;
    
    try {
      if (editingSection) {
        await updateSection({
          id: editingSection.id,
          section: {
            name: sectionData.name || '',
            order: sectionData.order || 0,
          },
        }).unwrap();
        toast.success('Section updated successfully');
      } else {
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

  const handleSystemFieldToggle = (field: SystemFieldVisibility) => {
    if (!selectedEntity || field.is_mandatory) return;

    const fieldKey = `${selectedEntity.content_type_id}_${field.slug}`;
    const currentIsHidden = pendingFieldChanges[fieldKey] !== undefined
      ? pendingFieldChanges[fieldKey]
      : field.is_hidden;
    
    setPendingFieldChanges(prev => ({
      ...prev,
      [fieldKey]: !currentIsHidden
    }));
    
    setHasUnsavedChanges(true);
  };

  const handleSaveFieldChanges = async () => {
    if (!selectedEntity || Object.keys(pendingFieldChanges).length === 0) return;

    const contentTypeId = selectedEntity.content_type_id;
    const prefix = `${contentTypeId}_`;

    try {
      const promises = Object.entries(pendingFieldChanges).map(([fieldKey, isHidden]) => {
        const slug = fieldKey.startsWith(prefix) ? fieldKey.slice(prefix.length) : fieldKey;
        return updateSystemField({
          slug,
          content_type_id: contentTypeId,
          field: { is_hidden: isHidden },
        }).unwrap();
      });

      await Promise.all(promises);
      
      toast.success('Field visibility updated successfully');
      setPendingFieldChanges({});
      setHasUnsavedChanges(false);
      refetchSystemFields();
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to update field visibility');
    }
  };

  const handleCancelFieldChanges = () => {
    setPendingFieldChanges({});
    setHasUnsavedChanges(false);
  };

  const getFieldCheckedState = (field: SystemFieldVisibility) => {
    if (!selectedEntity) return !field.is_hidden;
    
    const fieldKey = `${selectedEntity.content_type_id}_${field.slug}`;
    const currentIsHidden = pendingFieldChanges[fieldKey] !== undefined
      ? pendingFieldChanges[fieldKey]
      : field.is_hidden;
    
    return !currentIsHidden; // Checkbox is checked when field is NOT hidden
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

  return (
    <Container maxWidth="xl">
      <Box py={3}>
        {/* Header */}
        <Box mb={3}>
          <Typography variant="h4" gutterBottom>
            Custom Forms Administration
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Manage custom forms, sections, and fields for different entity types.
          </Typography>
        </Box>

        {/* Screen Summary Table */}
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="h5" gutterBottom>
              Forms Overview
            </Typography>
            
            {isLoadingMenu ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
                <CircularProgress />
              </Box>
            ) : menuError ? (
              <Alert severity="error">
                Failed to load entity options from API.
              </Alert>
            ) : (
              <TableContainer component={Paper} variant="outlined">
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell><strong>Screen</strong></TableCell>
                      <TableCell align="center"><strong>Custom Sections</strong></TableCell>
                      <TableCell align="center"><strong>Custom Fields</strong></TableCell>
                      <TableCell align="center"><strong>Action</strong></TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {visibleMenuItems.map((entity) => (
                      <EntitySummaryRow
                        key={entity.value}
                        entity={entity}
                        onEdit={handleEntitySelect}
                        isSelected={selectedEntity?.value === entity.value}
                      />
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </CardContent>
        </Card>

        {/* Selected Entity Details */}
        {selectedEntity && (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {/* Entity Header */}
            <Card>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center">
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
                </Box>
              </CardContent>
            </Card>

            {/* Standard Fields Section */}
            <Card>
              <CardContent>
                <Box
                  display="flex"
                  justifyContent="space-between"
                  alignItems="center"
                  sx={{ cursor: 'pointer' }}
                  onClick={() => setStandardFieldsExpanded(!standardFieldsExpanded)}
                >
                  <Typography variant="h5">
                    Standard Fields
                  </Typography>
                  <Box display="flex" alignItems="center">
                    {standardFieldsExpanded ? <KeyboardArrowUpIcon /> : <KeyboardArrowDownIcon />}
                  </Box>
                </Box>

                <Collapse in={standardFieldsExpanded}>
                  <Box sx={{ mt: 2 }}>
                    {isLoadingSystemFields ? (
                      <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                        <CircularProgress size={24} />
                      </Box>
                    ) : systemFields.length > 0 ? (
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                        {systemFields.map((field) => (
                          <FormControlLabel
                            key={field.slug}
                            control={
                              <Checkbox
                                checked={getFieldCheckedState(field)}
                                onChange={() => handleSystemFieldToggle(field)}
                                disabled={field.is_mandatory}
                              />
                            }
                            label={field.slug.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                            sx={{
                              opacity: field.is_mandatory ? 0.6 : 1,
                              '& .MuiFormControlLabel-label': {
                                color: field.is_mandatory ? 'text.disabled' : 'text.primary'
                              }
                            }}
                          />
                        ))}
                      </Box>
                    ) : (
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                        <FormControlLabel
                          control={<Checkbox checked disabled />}
                          label="Field 1"
                          sx={{
                            opacity: 0.6,
                            '& .MuiFormControlLabel-label': {
                              color: 'text.disabled'
                            }
                          }}
                        />
                        <FormControlLabel
                          control={<Checkbox checked />}
                          label="Field 2"
                        />
                        <FormControlLabel
                          control={<Checkbox checked />}
                          label="Field 3"
                        />
                      </Box>
                    )}
                    
                    {/* Save and Cancel buttons at the bottom */}
                    <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 1, mt: 2, pt: 2, borderTop: '1px solid', borderColor: 'divider' }}>
                      <PermissionButton
                        permissionAction='edit'
                        module='custom_form'
                        variant="text"
                        size="small"
                        onClick={handleCancelFieldChanges}
                        disabled={!hasUnsavedChanges}
                        sx={{ minWidth: 'auto' }}
                      >
                        Cancel
                      </PermissionButton>
                      <PermissionButton
                        permissionAction='edit'
                        module='custom_form'
                        variant="contained"
                        size="small"
                        onClick={handleSaveFieldChanges}
                        disabled={!hasUnsavedChanges}
                        sx={{ minWidth: 'auto' }}
                      >
                        Save
                      </PermissionButton>
                    </Box>
                  </Box>
                </Collapse>
              </CardContent>
            </Card>

            {/* Custom Fields Section */}
            <Card>
              <CardContent>
                <Box
                  display="flex"
                  justifyContent="space-between"
                  alignItems="center"
                  sx={{ cursor: 'pointer' }}
                  onClick={() => setCustomFieldsExpanded(!customFieldsExpanded)}
                >
                  <Typography variant="h5">
                    Custom Fields
                  </Typography>
                  <Box display="flex" alignItems="center" gap={1}>
                    <PermissionButton 
                      permissionAction="add"
                      module="custom_form"
                      variant="outlined"
                      size="small"
                      startIcon={<AddIcon />}
                      onClick={(e) => {
                        e.stopPropagation();
                        handleAddSection();
                      }}
                    >
                      Add Section
                    </PermissionButton>
                    <PermissionButton
                      permissionAction="edit"
                      module="custom_form"
                      variant="outlined"
                      size="small"
                      startIcon={<SwapVertIcon />}
                      disabled={sections.length < 2}
                      onClick={(e) => {
                        e.stopPropagation();
                        setShowReorderDialog(true);
                      }}
                    >
                      Reorder
                    </PermissionButton>
                    {customFieldsExpanded ? <KeyboardArrowUpIcon /> : <KeyboardArrowDownIcon />}
                  </Box>
                </Box>

                <Collapse in={customFieldsExpanded}>
                  <Box sx={{ mt: 2 }}>
                    {isLoadingSections ? (
                      <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                        <CircularProgress size={24} />
                      </Box>
                    ) : sections.length > 0 ? (
                      <TableContainer component={Paper} variant="outlined">
                        <Table size="small">
                          <TableHead>
                            <TableRow>
                              <TableCell><strong>Category</strong></TableCell>
                              <TableCell><strong>Name</strong></TableCell>
                              <TableCell><strong>Type</strong></TableCell>
                              <TableCell align="center"><strong>Actions</strong></TableCell>
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {sections.map((section) => (
                              <SectionWithFieldsRows
                                key={section.id}
                                section={section}
                                onEditSection={handleEditSection}
                                onDeleteSection={handleDeleteSection}
                                onEditField={handleEditField}
                                onDeleteField={handleDeleteField}
                                onViewField={handleViewField}
                                onAddField={handleAddField}
                                onReorderFields={handleReorderFields}
                              />
                            ))}
                          </TableBody>
                        </Table>
                      </TableContainer>
                    ) : (
                      <Alert severity="info">
                        No sections configured for this entity.
                      </Alert>
                    )}
                  </Box>
                </Collapse>
              </CardContent>
            </Card>
          </Box>
        )}

        {!selectedEntity && (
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
                  Select a Screen
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Choose a screen from the overview table above to manage its custom forms.
                </Typography>
              </Box>
            </CardContent>
          </Card>
        )}

        {/* Field Viewer Dialog */}
        <FieldViewer
          field={viewingField}
          onClose={() => setViewingField(null)}
        />

        {/* Field Edit Dialog */}
        {showFieldDialog && editingFieldSectionId && (
          <FieldBuilder
            open={showFieldDialog}
            onClose={() => { setShowFieldDialog(false); setEditingField(null); }}
            onSave={() => { setShowFieldDialog(false); setEditingField(null); }}
            field={editingField}
            sectionId={editingFieldSectionId}
            contentType={selectedEntity?.content_type_id || ''}
          />
        )}

        {/* Reorder Fields Dialog */}
        {showReorderFieldsDialog && (
          <ReorderFieldsDialog
            open={showReorderFieldsDialog}
            sectionId={reorderFieldsSectionId}
            onClose={() => setShowReorderFieldsDialog(false)}
          />
        )}

        {/* Delete Field Confirmation Dialog */}
        <ConfirmDialog
          open={showDeleteFieldConfirm}
          title="Delete Field"
          content="Are you sure you want to delete this field? This action cannot be undone."
          confirmText="Delete"
          cancelText="Cancel"
          onConfirm={confirmDeleteField}
          onCancel={() => { setShowDeleteFieldConfirm(false); setFieldToDelete(null); }}
          isLoading={isDeletingField}
        />

        {/* Reorder Sections Dialog */}
        <ReorderSectionsDialog
          open={showReorderDialog}
          sections={sections}
          onSave={handleReorderSave}
          onCancel={() => setShowReorderDialog(false)}
        />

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
    </Container>
  );
};

// Section Builder Component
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

// Section + Fields rows rendered inline
const SectionWithFieldsRows: React.FC<{
  section: CustomSection;
  onEditSection: (section: CustomSection) => void;
  onDeleteSection: (id: string) => void;
  onEditField: (field: CustomFieldDefinition) => void;
  onDeleteField: (field: CustomFieldDefinition) => void;
  onViewField: (field: CustomFieldDefinition) => void;
  onAddField: (section: CustomSection) => void;
  onReorderFields: (section: CustomSection) => void;
}> = ({ section, onEditSection, onDeleteSection, onEditField, onDeleteField, onViewField, onAddField, onReorderFields }) => {
  const { data: fields = [], isLoading } = useGetCustomFieldBySectionIdQuery({ sectionId: section.id });

  return (
    <>
      <TableRow
        sx={{
          background: 'linear-gradient(135deg, rgba(25, 118, 210, 0.12) 0%, rgba(25, 118, 210, 0.08) 50%, rgba(25, 118, 210, 0.04) 100%)',
          borderLeft: '4px solid',
          borderLeftColor: 'primary.main',
          '&:hover': {
            background: 'linear-gradient(135deg, rgba(25, 118, 210, 0.16) 0%, rgba(25, 118, 210, 0.12) 50%, rgba(25, 118, 210, 0.08) 100%)',
          }
        }}
      >
        <TableCell><strong>Section</strong></TableCell>
        <TableCell><strong>{section.name}</strong></TableCell>
        <TableCell />
        <TableCell align="center">
          <Tooltip title="Add Field">
            <PermissionButton permissionAction='add' module='custom_form' size="small" color="success" onClick={() => onAddField(section)}>
              <AddCircleIcon fontSize="small" color="primary" />
            </PermissionButton>
          </Tooltip>
          <Tooltip title="Reorder Fields">
            <span>
              <PermissionButton permissionAction='edit' module='custom_form' size="small" onClick={() => onReorderFields(section)} disabled={fields.length < 2}>
                <SwapVertIcon fontSize="small" color={fields.length < 2 ? 'disabled' : 'primary' } />
              </PermissionButton>
            </span>
          </Tooltip>
          <Tooltip title="Edit Section">
            <PermissionButton permissionAction='edit' module='custom_form' size="small" color="primary" onClick={() => onEditSection(section)}>
              <EditIcon fontSize="small" />
            </PermissionButton>
          </Tooltip>
          <Tooltip title="Delete Section">
            <PermissionButton permissionAction='delete' module='custom_form' size="small" color="error" onClick={() => onDeleteSection(section.id)}>
              <DeleteIcon fontSize="small" color="error" />
            </PermissionButton>
          </Tooltip>
        </TableCell>
      </TableRow>
      {isLoading ? (
        <TableRow>
          <TableCell colSpan={4} align="center"><CircularProgress size={16} /></TableCell>
        </TableRow>
      ) : fields.length === 0 ? (
        <TableRow>
          <TableCell colSpan={4} sx={{ color: 'text.secondary', pl: 4 }}>No fields in this section</TableCell>
        </TableRow>
      ) : (
        fields.map((field) => (
          <TableRow
            key={field.id}
            hover
            sx={{
              background: 'linear-gradient(135deg, rgba(158, 158, 158, 0.06) 0%, rgba(158, 158, 158, 0.04) 50%, rgba(158, 158, 158, 0.02) 100%)',
              '&:hover': {
                background: 'linear-gradient(135deg, rgba(158, 158, 158, 0.10) 0%, rgba(158, 158, 158, 0.08) 50%, rgba(158, 158, 158, 0.04) 100%)',
              }
            }}
          >
            <TableCell sx={{ pl: 4 }}>Field</TableCell>
            <TableCell>{field.label}</TableCell>
            <TableCell>{field.field_type}</TableCell>
            <TableCell align="center">
              <Tooltip title="View Field">
                <IconButton size="small" onClick={() => onViewField(field)}>
                  <VisibilityIcon fontSize="small" color="primary" />
                </IconButton>
              </Tooltip>
              <Tooltip title="Edit Field">
                <PermissionButton permissionAction='edit' module='custom_form' size="small" color="primary" onClick={() => onEditField(field)}>
                  <EditIcon fontSize="small" />
                </PermissionButton>
              </Tooltip>
              <Tooltip title="Delete Field">
                <PermissionButton permissionAction='delete' module='custom_form' size="small" color="error" onClick={() => onDeleteField(field)}>
                  <DeleteIcon fontSize="small" color="error" />
                </PermissionButton>
              </Tooltip>
            </TableCell>
          </TableRow>
        ))
      )}
    </>
  );
};

// Validation Rules Builder
const ValidationRulesBuilder: React.FC<{
  fieldType: CFFieldType;
  validationRules: Record<string, any>;
  onChange: (rules: Record<string, any>) => void;
  readonly?: boolean;
}> = ({ fieldType, validationRules, onChange, readonly = false }) => {
  const { data: validationSchema } = useGetFieldTypeValidationRulesQuery(fieldType, { skip: !fieldType });
  const numberRuleErrors = getNumberRuleErrors(validationRules, validationSchema);

  const handleToggleRule = (ruleKey: string, ruleConfig: any, enabled: boolean) => {
    if (enabled) {
      const defaultValue = ruleConfig.default !== undefined ? ruleConfig.default
        : isNumberRuleType(ruleConfig.type) ? getNumberRuleDefault(ruleKey)
        : (ruleConfig.type === 'bool' || ruleConfig.type === 'boolean') ? false
        : (ruleConfig.type === 'date') ? ''
        : '';
      onChange({ ...validationRules, [ruleKey]: defaultValue });
    } else {
      const next = { ...validationRules };
      delete next[ruleKey];
      onChange(next);
    }
  };

  if (!validationSchema || Object.keys(validationSchema).length === 0) {
    return <Typography variant="body2" color="text.secondary">No validation rules available for this field type.</Typography>;
  }

  if (readonly) {
    if (Object.keys(validationRules).length === 0)
      return <Typography variant="body2" color="text.secondary">No validation rules configured.</Typography>;
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
        {Object.entries(validationRules).map(([key, val]) => (
          <Box key={key} sx={{ display: 'flex', gap: 2, p: 1, bgcolor: 'grey.50', borderRadius: 1 }}>
            <Typography variant="body2" fontWeight={500}>{key.replace(/_/g, ' ')}:</Typography>
            <Typography variant="body2" color="text.secondary">{typeof val === 'boolean' ? (val ? 'Enabled' : 'Disabled') : String(val)}</Typography>
          </Box>
        ))}
      </Box>
    );
  }

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      {Object.entries(validationSchema).map(([ruleKey, ruleConfig]) => {
        const hasValue = Object.prototype.hasOwnProperty.call(validationRules, ruleKey);
        const currentValue = validationRules[ruleKey];
        return (
          <Box key={ruleKey}>
            <FormControlLabel
              control={<Switch checked={hasValue} size="small" onChange={(e) => handleToggleRule(ruleKey, ruleConfig, e.target.checked)} />}
              label={ruleKey.replace(/_/g, ' ').toUpperCase()}
            />
            {hasValue && (
              <Box sx={{ ml: 4, mt: 1 }}>
                {isNumberRuleType(ruleConfig.type) ? (
                  <NumberRuleInput
                    value={currentValue}
                    integer={ruleConfig.type !== 'float'}
                    allowNegative={NEGATIVE_ALLOWED_RULES.has(ruleKey)}
                    min={getNumberRuleMin(ruleKey)}
                    error={numberRuleErrors[ruleKey]}
                    helperText={ruleConfig.default !== undefined ? `Default: ${ruleConfig.default}` : undefined}
                    onChange={(value) => onChange({ ...validationRules, [ruleKey]: value })}
                  />
                ) : (ruleConfig.type === 'bool' || ruleConfig.type === 'boolean') ? (
                  <FormControlLabel
                    control={<Switch checked={!!currentValue} size="small" onChange={(e) => onChange({ ...validationRules, [ruleKey]: e.target.checked })} />}
                    label={currentValue ? 'Enabled' : 'Disabled'}
                  />
                ) : ruleConfig.type === 'date' ? (
                  <LocalizationProvider dateAdapter={AdapterDateFns}>
                    <DatePicker
                      label={ruleKey.replace(/_/g, ' ').toUpperCase()}
                      value={currentValue ? new Date(currentValue) : null}
                      onChange={(newValue) => {
                        if (newValue) {
                          const dateString = (newValue as Date).toISOString().split('T')[0];
                          // Cross-validate min_date / max_date
                          const updated = { ...validationRules, [ruleKey]: dateString };
                          if (ruleKey === 'max_date' && updated.min_date) {
                            if (new Date(dateString) < new Date(updated.min_date)) return;
                          }
                          if (ruleKey === 'min_date' && updated.max_date) {
                            if (new Date(dateString) > new Date(updated.max_date)) {
                              delete updated.max_date;
                            }
                          }
                          onChange(updated);
                        } else {
                          onChange({ ...validationRules, [ruleKey]: '' });
                        }
                      }}
                      minDate={ruleKey === 'max_date' && validationRules.min_date ? new Date(validationRules.min_date) : undefined}
                      maxDate={ruleKey === 'min_date' && validationRules.max_date ? new Date(validationRules.max_date) : undefined}
                      slotProps={{
                        textField: {
                          size: 'small',
                          fullWidth: true,
                          helperText: ruleKey === 'max_date' && validationRules.min_date
                            ? `Must be after ${validationRules.min_date}`
                            : ruleKey === 'min_date' && validationRules.max_date
                            ? `Must be before ${validationRules.max_date}`
                            : ruleConfig.default ? `Default: ${ruleConfig.default}` : 'Select a date',
                        },
                        actionBar: {
                          actions: ['clear'],
                        },
                      }}
                    />
                  </LocalizationProvider>
                ) : (
                  <TextField size="small" fullWidth value={currentValue ?? ''}
                    onChange={(e) => onChange({ ...validationRules, [ruleKey]: e.target.value })}
                    helperText={ruleConfig.default ? `Default: ${ruleConfig.default}` : undefined}
                  />
                )}
              </Box>
            )}
          </Box>
        );
      })}
    </Box>
  );
};

// Field Viewer Dialog
const FieldViewer: React.FC<{
  field: CustomFieldDefinition | null;
  onClose: () => void;
}> = ({ field, onClose }) => {
  if (!field) return null;
  return (
    <Dialog open={!!field} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Field Details: {field.label}</DialogTitle>
      <DialogContent>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
            <Box>
              <Typography variant="caption" color="text.secondary">Label</Typography>
              <Typography variant="body1" fontWeight={500}>{field.label}</Typography>
            </Box>
            <Box>
              <Typography variant="caption" color="text.secondary">Field Type</Typography>
              <Typography variant="body1">{field.field_type.replace(/_/g, ' ').toUpperCase()}</Typography>
            </Box>
            <Box>
              <Typography variant="caption" color="text.secondary">Order</Typography>
              <Typography variant="body1">{field.order}</Typography>
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography variant="caption" color="text.secondary">Required</Typography>
              <Chip label={field.is_mandatory ? 'Yes' : 'No'} color={field.is_mandatory ? 'error' : 'default'} size="small" />
            </Box>
              <Box sx={{ gridColumn: '1 / -1' }}>
                <Typography variant="caption" color="text.secondary">Hint Text</Typography>
                <Typography variant="body2" sx={{ fontStyle: 'italic' }}>{field?.hint_text ? field.hint_text : 'No hint text available'}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">Render Type</Typography>
                <Typography variant="body1">{field?.render_type ? field?.render_type.replace(/_/g, ' ').toUpperCase() : 'No render type available'}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">List Master</Typography>
                <Typography variant="body1">{field?.list_master_detail ? field?.list_master_detail.name : 'No list master available'}</Typography>
              </Box>
          </Box>
          <Box>
            <Typography variant="subtitle2" gutterBottom>Validation Rules</Typography>
            <ValidationRulesBuilder fieldType={field.field_type} validationRules={field.validation_rules || {}} onChange={() => {}} readonly />
          </Box>
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} variant="outlined">Close</Button>
      </DialogActions>
    </Dialog>
  );
};

// Field Builder Dialog
const FieldBuilder: React.FC<{
  open: boolean;
  onClose: () => void;
  onSave: () => void;
  field?: CustomFieldDefinition | null;
  sectionId: string;
  contentType: string;
}> = ({ open, onClose, onSave, field, sectionId, contentType }) => {
  const [formData, setFormData] = useState({
    field_type: field?.field_type || CFFieldType.TEXTBOX,
    label: field?.label || '',
    hint_text: field?.hint_text || '',
    is_mandatory: field?.is_mandatory || false,
    order: field?.order || 0,
    validation_rules: field?.validation_rules || {},
    render_type: field?.render_type || null,
    list_master: field?.list_master || null,
  });

  const { data: fieldTypes = [], isLoading: isLoadingFieldTypes } = useGetFieldTypesQuery();
  const { data: listMastersResponse } = useGetListMastersQuery({});
  const [createField] = useCreateCustomFieldMutation();
  const [updateField] = useUpdateCustomFieldMutation();
  const {
    data: validationSchema, isFetching: isFetchingValidationSchema, isError: isValidationSchemaError,
  } = useGetFieldTypeValidationRulesQuery(formData.field_type, { skip: !formData.field_type });
  // The numeric rule checks need the schema, so saving waits for it rather than send unchecked rules.
  // If it fails to load, saving is allowed: the empty-rule check below doesn't need it and the backend
  // still validates everything.
  const isValidationSchemaPending = !!formData.field_type && !isValidationSchemaError
    && (!validationSchema || isFetchingValidationSchema);
  const listMasters = listMastersResponse?.results || [];

  useEffect(() => {
    if (field) {
      setFormData({
        field_type: field.field_type || CFFieldType.TEXTBOX,
        label: field.label || '',
        hint_text: field.hint_text || '',
        is_mandatory: field.is_mandatory || false,
        order: field.order || 0,
        validation_rules: field.validation_rules || {},
        render_type: field.render_type || null,
        list_master: field.list_master || null,
      });
    } else if (open && !field) {
      setFormData({ field_type: CFFieldType.TEXTBOX, label: '', hint_text: '', is_mandatory: false, order: 0, validation_rules: {}, render_type: null, list_master: null });
    }
  }, [field, open]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isValidationSchemaPending) return; // Save is disabled meanwhile; guard against Enter-to-submit.
    const rules: Record<string, unknown> = formData.validation_rules || {};
    // Any enabled rule left empty (number, date or text) is rejected by the backend, whatever its type.
    const emptyRule = Object.keys(rules).find((key) => rules[key] === '' || rules[key] === null || rules[key] === undefined);
    if (emptyRule) {
      toast.error(`Enter a valid value for ${formatRuleName(emptyRule)} or turn the rule off`);
      return;
    }
    const [invalidRule, invalidMessage] = Object.entries(getNumberRuleErrors(rules, validationSchema))[0] ?? [];
    if (invalidRule) {
      toast.error(`${formatRuleName(invalidRule)}: ${invalidMessage}`);
      return;
    }
    // Send numeric rules as numbers (legacy data may hold numeric strings, which the backend rejects).
    const validation_rules = Object.fromEntries(Object.entries(rules).map(([key, value]) => [
      key, isNumberRuleType(validationSchema?.[key]?.type) ? toRuleNumber(value) : value,
    ]));
    const payload = { ...formData, validation_rules };
    try {
      if (field) {
        await updateField({ sectionId, fieldId: field.id, field: payload }).unwrap();
        toast.success('Field updated successfully');
      } else {
        await createField({ sectionId, field: { section: sectionId, content_type: contentType, ...payload } }).unwrap();
        toast.success('Field created successfully');
      }
      onSave();
    } catch (error: any) {
      // Backend `validation_rules` error shapes (services/validation.py):
      //   - ["msg"]              DRF wraps ValidationError({"validation_rules": "msg"}) in a list, e.g.
      //                          "min_value must be less than max_value." The global errorMiddleware
      //                          already toasts list-shaped field errors, so don't repeat it here.
      //   - { rule_key: "msg" }  per-rule type errors from _validate_rule_value_types. The middleware
      //                          can't read this shape (it shows a generic "Bad request"), so show it.
      //   - "msg"                a plain string, in case a view returns the message unwrapped.
      const rulesError = error?.data?.validation_rules;
      if (Array.isArray(rulesError)) return;
      const rulesMessage = typeof rulesError === 'string' ? rulesError
        : rulesError && typeof rulesError === 'object' ? Object.values(rulesError).flat().join(' ')
        : '';
      toast.error(error?.data?.message || rulesMessage || 'Failed to save field');
    }
  };

  const isChoiceType = (type: CFFieldType) => type === CFFieldType.CHOICES || type === CFFieldType.MULTI_CHOICES;
  const isChoiceField = isChoiceType(formData.field_type);

  // Rules and render types are specific to a field type, so drop them when the type changes
  // (otherwise hidden rules from the old type are sent and the backend rejects them as
  // "Unexpected keys"). A list master applies to both choice types, so keep it between those.
  // Field type is read-only once created, so this only runs while creating a field.
  const handleFieldTypeChange = (fieldType: CFFieldType) => {
    setFormData((prev) => (prev.field_type === fieldType ? prev : {
      ...prev,
      field_type: fieldType,
      validation_rules: {},
      render_type: null,
      list_master: isChoiceType(fieldType) && isChoiceType(prev.field_type) ? prev.list_master : null,
    }));
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>{field ? 'Edit Field' : 'Create New Field'}</DialogTitle>
      <form onSubmit={handleSubmit}>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            <TextField
              label="Field Label"
              value={formData.label}
              onChange={(e) => setFormData(prev => ({ ...prev, label: e.target.value }))}
              fullWidth required autoFocus
            />
            <FormControl fullWidth required>
              <InputLabel>Field Type</InputLabel>
              <Select
                label="Field Type"
                value={formData.field_type}
                readOnly={!!field}
                onChange={(e) => handleFieldTypeChange(e.target.value as CFFieldType)}
                disabled={isLoadingFieldTypes}
              >
                {fieldTypes.map((type: FieldTypeOption) => (
                  <MenuItem key={type.value} value={type.value}>{type.label}</MenuItem>
                ))}
              </Select>
              {field && <FormHelperText>Field type cannot be changed after creation</FormHelperText>}
            </FormControl>
            {isChoiceField && (
              <FormControl fullWidth>
                <InputLabel>Render Type</InputLabel>
                <Select
                  label="Render Type"
                  value={formData.render_type || ''}
                  onChange={(e) => setFormData(prev => ({ ...prev, render_type: e.target.value as RenderType || null }))}
                >
                  <MenuItem value=""><em>Select Render Type</em></MenuItem>
                  {formData.field_type === CFFieldType.CHOICES && [
                    <MenuItem key="single_select" value={RenderType.SINGLE_SELECT}>Single Select</MenuItem>,
                    <MenuItem key="radio_button" value={RenderType.RADIO_BUTTON}>Radio Buttons</MenuItem>,
                  ]}
                  {formData.field_type === CFFieldType.MULTI_CHOICES && [
                    <MenuItem key="multi_select" value={RenderType.MULTI_SELECT}>Multi Select</MenuItem>,
                    <MenuItem key="checkboxes" value={RenderType.CHECKBOXES}>Checkboxes</MenuItem>,
                  ]}
                </Select>
              </FormControl>
            )}
            {isChoiceField && (
              <FormControl fullWidth>
                <InputLabel>List Master</InputLabel>
                <Select
                  label="List Master"
                  value={formData.list_master || ''}
                  onChange={(e) => setFormData(prev => ({ ...prev, list_master: e.target.value || null }))}
                >
                  <MenuItem value=""><em>Select List Master</em></MenuItem>
                  {listMasters.map((lm) => (
                    <MenuItem key={lm.id} value={lm.id}>{lm.name}</MenuItem>
                  ))}
                </Select>
              </FormControl>
            )}
            <TextField
              label="Hint Text"
              value={formData.hint_text}
              onChange={(e) => setFormData(prev => ({ ...prev, hint_text: e.target.value }))}
              fullWidth multiline rows={2}
            />
            <TextField
              label="Display Order"
              type="number"
              value={formData.order}
              onChange={(e) => setFormData(prev => ({ ...prev, order: parseInt(e.target.value) || 0 }))}
              fullWidth inputProps={{ min: 0 }}
            />
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              <Tooltip
                title={
                  formData.field_type === CFFieldType.MULTI_CHOICES
                    ? 'Multi-choice fields cannot be set as mandatory (not supported in bulk uploads)'
                    : 'When enabled, users must provide a value for this field. The behavior may vary based on your organization settings - some organizations may have this enabled by default for better data quality.'
                }
                placement="top-start"
                arrow
              >
                <span style={{ width: 'fit-content' }}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={formData.is_mandatory}
                        onChange={(e) => setFormData(prev => ({ ...prev, is_mandatory: e.target.checked }))}
                        disabled={formData.field_type === CFFieldType.MULTI_CHOICES}
                        color="primary"
                      />
                    }
                    label={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="body2">Required Field</Typography>
                        {formData.field_type === CFFieldType.MULTI_CHOICES && (
                          <Chip
                            label="Not Available"
                            size="small"
                            color="warning"
                            variant="outlined"
                          />
                        )}
                      </Box>
                    }
                    labelPlacement="end"
                    sx={{
                      ml: 0,
                      mr: 'auto',
                      width: 'fit-content'
                    }}
                  />
                </span>
              </Tooltip>
              <Typography variant="caption" color="text.secondary" sx={{ ml: 0, maxWidth: '400px' }}>
                {formData.field_type === CFFieldType.MULTI_CHOICES
                  ? 'Multi-choice fields cannot be mandatory due to bulk upload limitations.'
                  : 'Toggle to make this field mandatory. Organization settings may affect default behavior.'
                }
              </Typography>
            </Box>
            <Accordion>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Typography variant="subtitle1">Validation Rules</Typography>
              </AccordionSummary>
              <AccordionDetails>
                <ValidationRulesBuilder
                  fieldType={formData.field_type}
                  validationRules={formData.validation_rules}
                  onChange={(rules) => setFormData(prev => ({ ...prev, validation_rules: rules }))}
                />
              </AccordionDetails>
            </Accordion>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose} variant="outlined" startIcon={<CancelIcon />}>Cancel</Button>
          <Button type="submit" variant="contained" startIcon={<SaveIcon />} disabled={isValidationSchemaPending}>
            {field ? 'Update Field' : 'Create Field'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
};

// Reorder Sections Dialog
const ReorderSectionsDialog: React.FC<{
  open: boolean;
  sections: CustomSection[];
  onSave: (orderedIds: string[]) => void;
  onCancel: () => void;
}> = ({ open, sections, onSave, onCancel }) => {
  const [ordered, setOrdered] = useState<CustomSection[]>([]);

  useEffect(() => {
    setOrdered([...sections]);
  }, [sections, open]);

  const move = (index: number, direction: -1 | 1) => {
    const next = [...ordered];
    const target = index + direction;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    setOrdered(next);
  };

  return (
    <Dialog open={open} onClose={onCancel} maxWidth="sm" fullWidth>
      <DialogTitle>Reorder Sections</DialogTitle>
      <DialogContent>
        <TableContainer component={Paper} variant="outlined">
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell><strong>Section Name</strong></TableCell>
                <TableCell align="center"><strong>Order</strong></TableCell>
                <TableCell align="center" width={100}><strong>Reorder</strong></TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {ordered.map((section, index) => (
                <TableRow key={section.id}>
                  <TableCell>{section.name}</TableCell>
                  <TableCell align="center">{section.order}</TableCell>
                  <TableCell align="center">
                    <Tooltip title="Move Up">
                      <span>
                        <IconButton size="small" onClick={() => move(index, -1)} disabled={index === 0}>
                          <ArrowUpwardIcon fontSize="small" />
                        </IconButton>
                      </span>
                    </Tooltip>
                    <Tooltip title="Move Down">
                      <span>
                        <IconButton size="small" onClick={() => move(index, 1)} disabled={index === ordered.length - 1}>
                          <ArrowDownwardIcon fontSize="small" />
                        </IconButton>
                      </span>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </DialogContent>
      <DialogActions>
        <Button onClick={onCancel} variant="outlined" startIcon={<CancelIcon />}>Cancel</Button>
        <Button onClick={() => onSave(ordered.map(s => s.id))} variant="contained" startIcon={<SaveIcon />}>Save Order</Button>
      </DialogActions>
    </Dialog>
  );
};

// Reorder Fields Dialog
const ReorderFieldsDialog: React.FC<{
  open: boolean;
  sectionId: string;
  onClose: () => void;
}> = ({ open, sectionId, onClose }) => {
  const { data: fields = [] } = useGetCustomFieldBySectionIdQuery({ sectionId });
  const [reorderFields] = useReorderCustomFieldsMutation();
  const [ordered, setOrdered] = useState<CustomFieldDefinition[]>([]);

  useEffect(() => {
    setOrdered([...fields]);
  }, [fields, open]);

  const move = (index: number, direction: -1 | 1) => {
    const next = [...ordered];
    const target = index + direction;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    setOrdered(next);
  };

  const handleSave = async () => {
    try {
      await reorderFields({ order: ordered.map(f => f.id) }).unwrap();
      toast.success('Fields reordered successfully');
      onClose();
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to reorder fields');
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Reorder Fields</DialogTitle>
      <DialogContent>
        <TableContainer component={Paper} variant="outlined">
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell><strong>Field Name</strong></TableCell>
                <TableCell align="center"><strong>Order</strong></TableCell>
                <TableCell align="center" width={100}><strong>Reorder</strong></TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {ordered.map((field, index) => (
                <TableRow key={field.id}>
                  <TableCell>{field.label}</TableCell>
                  <TableCell align="center">{field.order}</TableCell>
                  <TableCell align="center">
                    <Tooltip title="Move Up">
                      <span>
                        <IconButton size="small" onClick={() => move(index, -1)} disabled={index === 0}>
                          <ArrowUpwardIcon fontSize="small" />
                        </IconButton>
                      </span>
                    </Tooltip>
                    <Tooltip title="Move Down">
                      <span>
                        <IconButton size="small" onClick={() => move(index, 1)} disabled={index === ordered.length - 1}>
                          <ArrowDownwardIcon fontSize="small" />
                        </IconButton>
                      </span>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} variant="outlined" startIcon={<CancelIcon />}>Cancel</Button>
        <Button onClick={handleSave} variant="contained" startIcon={<SaveIcon />}>Save Order</Button>
      </DialogActions>
    </Dialog>
  );
};

export default CustomFormsAdmin;