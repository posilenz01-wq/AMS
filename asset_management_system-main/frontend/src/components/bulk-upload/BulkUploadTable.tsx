import React from 'react';
import {
  Box,
  Button,
  IconButton,
  Typography,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
} from '@mui/material';
import {
  CloudUpload as UploadIcon,
  CloudDownload as DownloadIcon,
  Visibility as ViewIcon,
  Error as ErrorIcon,
  FileUpload as FileUploadIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import { BulkUploadTableProps, BulkUploadFile, BulkAction } from './types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import styles from './bulk-upload.module.scss';

const BulkUploadTable: React.FC<BulkUploadTableProps> = ({
  files,
  onUpload,
  onDownload,
  onViewErrorFiles,
  isLoading = false,
  className = '',
  hideDownloadTemplate = false,
  hideActionDropdown = false,
  showMultiValueOption = false,
  action = 'add',
  onActionChange,
  page = 0,
  rowsPerPage = 10,
  totalCount = 0,
  onPageChange,
  onRowsPerPageChange,
  sortKey,
  sortDirection,
  onSortChange,
  onFilterChange,
  filterValues = {},
}) => {
  // Dedicated "Errors" column (separate from the Actions column), appended
  // after the schema-driven columns via extraColumns.
  const errorColumn = {
    id: 'view_error',
    header: () => (
      <Box sx={{ textAlign: 'center', width: '100%' }}>View Error</Box>
    ),
    maxSize: 140,
    align: 'center',
    enableResizing: false,
    cell: ({ row }: { row: { original: BulkUploadFile } }) => {
      const file = row.original;
      const disabled =
        file.status === 'success' ||
        file.status === 'pending' ||
        file.status === 'processing';
      return (
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <IconButton
            size="small"
            onClick={(e) => { e.stopPropagation(); onViewErrorFiles(file); }}
            color="error"
            title="View Errors"
            disabled={disabled}
          >
            <ErrorIcon fontSize="small" />
          </IconButton>
        </Box>
      );
    },
  };

  // Actions column — View File icon button only (Errors lives in its own column).
  const renderRowActions = (row: BulkUploadFile) => (
    <Box sx={{ display: 'flex', gap: 0.5, justifyContent: 'center' }}>
      <IconButton
        size="small"
        {...(row.file_sas_url ? { href: row.file_sas_url } : {})}
        onClick={(e) => e.stopPropagation()}
        color="primary"
        title="View File"
        disabled={!row.file_sas_url}
      >
        <ViewIcon fontSize="small" />
      </IconButton>
    </Box>
  );

  // Check if there are any active filters
  const hasActiveFilters = Object.values(filterValues).some(value =>
    value !== null && value !== undefined && value !== ''
  );

  // Handle clearing all filters
  const handleClearAllFilters = () => {
    if (onFilterChange) {
      // Clear all filter values by setting them to null
      const clearedFilters: Record<string, null> = {};
      Object.keys(filterValues).forEach(key => {
        clearedFilters[key] = null;
      });
      onFilterChange(clearedFilters);
    }
  };

  const toolbar = (
    <Box className={styles.tableToolbar}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Typography variant="h6" component="h2">Files</Typography>
        <Button
          variant="outlined"
          color="primary"
          startIcon={<FilterListIcon />}
          onClick={handleClearAllFilters}
          size="small"
          disabled={!hasActiveFilters}
          sx={{ height: 40 }}
        >
          Clear Filters
        </Button>
      </Box>
      <Box className={styles.toolbarActions}>
        {!hideDownloadTemplate && !hideActionDropdown && (
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel id="bulk-action-label">Action</InputLabel>
            <Select
              labelId="bulk-action-label"
              value={action}
              label="Action"
              onChange={(e) => onActionChange?.(e.target.value as BulkAction)}
            >
              <MenuItem value="add">Add (Create)</MenuItem>
              <MenuItem value="edit">Edit (Update)</MenuItem>
              {showMultiValueOption && (
                <MenuItem value="multi_value">Multi-Value Update</MenuItem>
              )}
            </Select>
          </FormControl>
        )}
        {!hideDownloadTemplate && (
          <Button
            variant="contained"
            startIcon={<DownloadIcon />}
            onClick={onDownload}
            size="small"
            sx={{ backgroundColor: 'primary.main', '&:hover': { backgroundColor: 'primary.dark' } }}
          >
            {action === 'multi_value'
              ? 'Download Multi-Value Template'
              : action === 'edit'
              ? 'Download Update Template'
              : 'Download Create Template'}
          </Button>
        )}
        <PermissionButton
          module="bulk_upload"
          permissionAction="add"
          variant="contained"
          startIcon={<FileUploadIcon />}
          onClick={onUpload}
          size="small"
          sx={{ backgroundColor: 'primary.main', '&:hover': { backgroundColor: 'primary.dark' } }}
        >
          Upload
        </PermissionButton>
      </Box>
    </Box>
  );

  const emptyState = (
    <Box className={styles.emptyState}>
      <UploadIcon fontSize="large" />
      <Typography variant="h6">No files uploaded yet</Typography>
      <Typography variant="body2">Upload a file to start the bulk upload process</Typography>
      <PermissionButton
        module="bulk_upload"
        permissionAction="add"
        variant="contained"
        startIcon={<FileUploadIcon />}
        onClick={onUpload}
        sx={{ backgroundColor: 'primary.main', '&:hover': { backgroundColor: 'primary.dark' } }}
      >
        Upload File
      </PermissionButton>
    </Box>
  );

  // Keep the table mounted when filters are active so the filter row stays
  // reachable even with zero matching rows — only show the empty-state on a
  // genuinely empty, unfiltered listing.
  const hasFiltersApplied = Object.keys(filterValues).length > 0;

  return (
    <Box className={`${styles.tableContainer} ${className}`}>
      {toolbar}
      {!isLoading && files.length === 0 && !hasFiltersApplied ? (
        emptyState
      ) : (
        <TanStackTableViewWithSchema
          data={files}
          rowKey={(row: BulkUploadFile) => row.id}
          entity="bulk_upload"
          enableAPIConfig={true}
          permissionModule="bulk_upload"
          loading={isLoading}
          emptyMessage="No files found"
          page={page}
          rowsPerPage={rowsPerPage}
          totalCount={totalCount}
          rowsPerPageOptions={PAGE_SIZE_OPTIONS}
          onPageChange={onPageChange}
          onRowsPerPageChange={onRowsPerPageChange}
          sortKey={sortKey}
          sortDirection={sortDirection}
          onSortChange={onSortChange}
          onFilterChange={onFilterChange}
          filterValues={filterValues}
          extraColumns={[errorColumn]}
          renderActions={renderRowActions}
          fallbackHeaders={[]}
        />
      )}
    </Box>
  );
};

export default BulkUploadTable;
