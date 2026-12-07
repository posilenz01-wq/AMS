import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  CircularProgress,
  Chip,
  FormControlLabel,
  Switch,
} from '@mui/material';
import { TableView } from '../../common/Table';
import {
  useGetSystemFieldsQuery,
  useUpdateSystemFieldMutation,
  useGetEntityContentTypesQuery,
} from '../../../store/api/customFormsApi';
import { SystemFieldVisibility, EntityOption } from '../../../types/customForms.types';
import { TableHeader } from '../../common/Table/table.types';
import toast from '../../../utils/toast';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';

interface DisplaySystemFieldData {
  id: string;
  slug: string;
  label: string;
  is_hidden: string;
  is_mandatory: string;
  content_type: string;
}

const SystemFieldsSettings: React.FC = () => {
  const [selectedEntity, setSelectedEntity] = useState<string>('');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);

  // API hooks
  const { data: entityOptions = [], isLoading: isLoadingEntities } = useGetEntityContentTypesQuery();
  const {
    data: systemFields = [],
    isLoading: isLoadingFields,
    error: fieldsError,
    refetch: refetchFields,
  } = useGetSystemFieldsQuery(
    { content_type: selectedEntity },
    { skip: !selectedEntity }
  );
  const [updateSystemField] = useUpdateSystemFieldMutation();

  // Set default entity when options are loaded
  useEffect(() => {
    if (entityOptions.length > 0 && !selectedEntity) {
      setSelectedEntity(entityOptions[0].content_type_id);
    }
  }, [entityOptions, selectedEntity]);

  // Handlers
  const handleEntityChange = (entityValue: string) => {
    setSelectedEntity(entityValue);
    setPage(0);
  };

  const handlePageChange = (newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (newRowsPerPage: number) => {
    setRowsPerPage(newRowsPerPage);
    setPage(0);
  };

  const handleToggleHidden = async (field: SystemFieldVisibility) => {
    // Prevent hiding mandatory fields
    if (field.is_mandatory && !field.is_hidden) {
      toast.error('Cannot hide mandatory fields. Please make the field optional first.');
      return;
    }

    try {
      await updateSystemField({
        slug: field.slug,
        content_type_id: selectedEntity,
        field: { is_hidden: !field.is_hidden },
      }).unwrap();
      toast.success(`Field ${field.is_hidden ? 'shown' : 'hidden'} successfully`);
      refetchFields();
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to update field visibility');
    }
  };



  // Format field data for table display
  const formatFieldData = (field: SystemFieldVisibility): DisplaySystemFieldData => ({
    id: field.slug,
    slug: field.slug,
    label: field.slug.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
    is_hidden: field.is_hidden ? 'Yes' : 'No',
    is_mandatory: field.is_mandatory ? 'Yes' : 'No',
    content_type: field.content_type || selectedEntity,
  });

  const formattedFields = systemFields.map(formatFieldData);

  // Paginate the data manually since this endpoint doesn't support pagination
  const startIndex = page * rowsPerPage;
  const endIndex = startIndex + rowsPerPage;
  const paginatedFields = formattedFields.slice(startIndex, endIndex);

  // Table headers with custom render functions
  const tableHeaders: TableHeader<DisplaySystemFieldData>[] = [
    { key: 'label', label: 'Field Name', sortable: true },
    { key: 'slug', label: 'Field Slug', sortable: true },
    {
      key: 'visibility',
      label: 'Visibility',
      sortable: false,
      render: (field: DisplaySystemFieldData) => {
        const originalField = systemFields.find(f => f.slug === field.slug);
        if (!originalField) return null;

        const isDisabled = originalField.is_mandatory && !originalField.is_hidden;
        const switchComponent = (
          <FormControlLabel
            control={
              <Switch
                checked={!originalField.is_hidden}
                onChange={() => handleToggleHidden(originalField)}
                size="small"
                color="primary"
                disabled={isDisabled}
              />
            }
            label={originalField.is_hidden ? 'Hidden' : 'Visible'}
            labelPlacement="end"
            sx={{
              margin: 0,
              opacity: isDisabled ? 0.6 : 1
            }}
          />
        );

        return switchComponent;
      }
    },
    {
      key: 'is_mandatory',
      label: 'Requirement',
      sortable: false,
      render: (field: DisplaySystemFieldData) => (
        <Chip
          label={field.is_mandatory === 'Yes' ? 'Required' : 'Optional'}
          size="small"
          color={field.is_mandatory === 'Yes' ? 'error' : 'default'}
          variant="outlined"
        />
      ),
    },
  ];

  const selectedEntityOption = entityOptions.find((option: EntityOption) => option.content_type_id === selectedEntity);

  return (
    <Box sx={{ mt: 3 }}>
      {/* Header */}
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" gutterBottom>
          System Fields Settings
        </Typography>
        <Typography variant="subtitle1" color="text.secondary">
          Configure visibility and requirements for system fields across different entities
        </Typography>
      </Box>

      {/* Entity Selection */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <FormControl fullWidth sx={{ mb: 2 }}>
          <InputLabel id="entity-select-label">Select Entity</InputLabel>
          <Select
            labelId="entity-select-label"
            label="Select Entity"
            value={selectedEntity}
            onChange={(e) => handleEntityChange(e.target.value)}
            disabled={isLoadingEntities}
          >
            {entityOptions.map((option: EntityOption) => (
              <MenuItem key={option.content_type_id} value={option.content_type_id}>
                {option.label}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        {selectedEntityOption && (
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Typography variant="body2" color="text.secondary">
              Selected Entity:
            </Typography>
            <Chip
              label={selectedEntityOption.label}
              color="primary"
              variant="filled"
              size="small"
            />
          </Box>
        )}
      </Paper>

      {/* System Fields Table */}
      <Paper sx={{ p: 3 }}>
        <Typography variant="h6" gutterBottom>
          System Fields ({formattedFields.length})
        </Typography>

        {fieldsError && (
          <Alert severity="error" sx={{ mb: 2 }}>
            Failed to load system fields. Please try again.
          </Alert>
        )}

        {!selectedEntity ? (
          <Alert severity="info" sx={{ mb: 2 }}>
            Please select an entity to view its system fields.
          </Alert>
        ) : isLoadingFields ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : formattedFields.length === 0 ? (
          <Alert severity="info" sx={{ mb: 2 }}>
            No system fields found for the selected entity.
          </Alert>
        ) : (
          <TableView
            data={paginatedFields}
            headerDetails={tableHeaders}
            loading={isLoadingFields}
            emptyMessage={
              <Box sx={{ p: 4, textAlign: 'center' }}>
                <Typography variant="h6" gutterBottom>
                  No system fields available
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  No system fields are configured for this entity.
                </Typography>
              </Box>
            }
            rowKey={(field: any) => field.id}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={formattedFields.length}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
          />
        )}
      </Paper>

      {/* Help Text */}
      <Paper sx={{ p: 3, mt: 3 }}>
        <Typography variant="h6" gutterBottom>
          About System Fields Settings
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          System fields are predefined fields that are part of the core entity structure.
          You can control their visibility and requirement status for forms.
        </Typography>
        <Box component="ul" sx={{ pl: 2, m: 0 }}>
          <Typography component="li" variant="body2" color="text.secondary">
            <strong>Visible:</strong> Controls whether the field appears in forms
          </Typography>
          <Typography component="li" variant="body2" color="text.secondary">
            <strong>Required:</strong> Indicates whether the field is mandatory — enforced by the backend and cannot be changed.
          </Typography>
          <Typography component="li" variant="body2" color="text.secondary">
            <strong>Note:</strong> Mandatory fields cannot be hidden.
          </Typography>
        </Box>
      </Paper>
    </Box>
  );
};

export default SystemFieldsSettings;