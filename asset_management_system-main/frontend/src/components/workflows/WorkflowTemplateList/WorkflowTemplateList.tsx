import { Add as AddIcon, FilterList as FilterListIcon } from '@mui/icons-material';
import { Alert } from '@mui/material';
import {
  PermissionButton,
} from '@/components/common/PermissionButton/PermissionButton';
import React, { useCallback, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import {
  useGetWorkflowTemplatesQuery,
  useDeleteWorkflowTemplateMutation,
} from '../../../store/api/workflowTemplateApi';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { useToast } from '@/components/common/Toast/ToastProvider';
import ConfirmDeleteDialog from '@/components/common/Table/ConfirmDeleteDialog';
import Button from '@/components/common/Button';
import { hasActiveFilters } from '@/utils/helpers';

const WorkflowTemplateList: React.FC = () => {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [deleteWorkflowTemplate] = useDeleteWorkflowTemplateMutation();

  const {
    page,
    rowsPerPage,
    searchTerm,
    sortKey,
    sortDirection,
    filters,
    handlePageChange,
    handleRowsPerPageChange,
    handleSortChange,
    handleFilterChange,
    clearFilters,
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/workflow-templates');

  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [templateToDelete, setTemplateToDelete] = useState<string | null>(null);

  const queryParams = useMemo(() => {
    const apiParams: Record<string, unknown> = {
      page: page + 1,
      limit: rowsPerPage,
      cf: true,
    };
    if (searchTerm) apiParams.search = searchTerm;
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        apiParams[key] = value;
      }
    });
    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }
    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  const { data, error, isLoading, isFetching } = useGetWorkflowTemplatesQuery(queryParams as any);

  const handleDeleteTemplate = useCallback((id: string | number) => {
    setTemplateToDelete(String(id));
    setDeleteDialogOpen(true);
  }, []);

  const handleConfirmDelete = useCallback(async () => {
    if (!templateToDelete) return;
    try {
      await deleteWorkflowTemplate(templateToDelete).unwrap();
      showToast('Workflow template deleted successfully', 'success');
    } catch (err) {
      console.error('Failed to delete workflow template:', err);
      showToast('Failed to delete workflow template', 'error');
    } finally {
      setDeleteDialogOpen(false);
      setTemplateToDelete(null);
    }
  }, [templateToDelete, deleteWorkflowTemplate, showToast]);

  const handleCancelDelete = useCallback(() => {
    setDeleteDialogOpen(false);
    setTemplateToDelete(null);
  }, []);

  return (
    <div className="appWrapper">
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '16px',
          marginTop: '16px',
        }}
      >
        <h3 className="pageTitle" style={{ margin: 0 }}>
          Workflow Templates
        </h3>
      </div>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            <div className="inlineFormContainer">
              <Button
                variant="outlined"
                color="primary"
                size="small"
                sx={{ height: 40 }}
                startIcon={<FilterListIcon />}
                onClick={clearFilters}
                disabled={!hasActiveFilters(filters)}
              >
                Clear Filters
              </Button>
            </div>
          </div>
          <PermissionButton
          module="workflow_template"
          permissionAction="add"
          variant="contained"
          color="primary"
          startIcon={<AddIcon />}
          onClick={() => toCreate()}
          className="button button__solid--primary"
        >
          Add Template
        </PermissionButton>
        </div>

        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">Failed to load workflow templates. Please try again.</Alert>
          ) : (
            <TanStackTableViewWithSchema
              data={data?.results ?? []}
              rowKey={(row: any) => row.id}
              sortKey={sortKey}
              sortDirection={sortDirection}
              onSortChange={handleSortChange}
              page={page}
              rowsPerPage={rowsPerPage}
              totalCount={data?.count ?? 0}
              rowsPerPageOptions={PAGE_SIZE_OPTIONS}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
              handleView={(id) => toDetail(String(id))}
              handleEdit={(id) => toEdit(String(id))}
              handleApprovals={(id) => navigate(`/workflow-templates/${id}/approvals`)}
              handleDelete={handleDeleteTemplate}
              loading={isLoading || isFetching}
              permissionModule="workflow_template"
              entity="workflow_template"
              enableAPIConfig={true}
              onFilterChange={
                ((keyOrUpdates: string | Record<string, unknown>, value?: unknown) => {
                  if (typeof keyOrUpdates === 'string') {
                    handleFilterChange(keyOrUpdates, value);
                  } else {
                    handleFilterChange(keyOrUpdates);
                  }
                }) as {
                  (key: string, value: unknown): void;
                  (updates: Record<string, unknown>): void;
                }
              }
              filterValues={filters}
              fallbackHeaders={[]}
            />
          )}
        </div>
      </div>

      <ConfirmDeleteDialog
        open={deleteDialogOpen}
        title="Delete Workflow Template"
        message="Are you sure you want to delete this workflow template? This action cannot be undone."
        onConfirm={handleConfirmDelete}
        onCancel={handleCancelDelete}
      />
    </div>
  );
};

export default WorkflowTemplateList;
