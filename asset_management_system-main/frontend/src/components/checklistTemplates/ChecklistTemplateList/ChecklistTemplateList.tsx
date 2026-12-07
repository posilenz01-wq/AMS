import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { Button } from '@mui/material';
import React, { useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import { ChecklistTemplate } from '../../../types/schedule.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useGetChecklistTemplatesQuery } from '@/store/api/scheduleApi';
import scheduleService from '../../../services/scheduleService';

const ChecklistTemplateList: React.FC = () => {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const {
    page,
    rowsPerPage,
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
  } = useCompletePaginationNavigation(navigate, '/checklist-templates');

  const queryParams = useMemo(() => {
    const apiParams: Record<string, string | number | boolean> = {
      page: page + 1,
      page_size: rowsPerPage,
      cf: true,
    };

    // Add all filter parameters
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        apiParams[key] = value;
      }
    });

    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }

    return apiParams;
  }, [page, rowsPerPage, filters, sortKey, sortDirection]);

  // Create/edit save via scheduleService (axios), so the RTK cache is never invalidated; refetch on every mount.
  const { data, isLoading, isFetching, refetch } = useGetChecklistTemplatesQuery(queryParams, {
    refetchOnMountOrArgChange: true,
  });
  const checklistTemplates = (data?.results ?? []) as ChecklistTemplate[];
  const totalCount = data?.count ?? 0;

  const handleDeleteChecklistTemplate = useCallback(async (id: string | number) => {
    try {
      await scheduleService.deleteChecklistTemplate(String(id));
      showToast('Checklist template deleted successfully', 'success');
      refetch();
    } catch (err) {
      console.error('Error deleting checklist template:', err);
    }
  }, [refetch, showToast]);

  const handleViewChecklistTemplate = (id: string | number) => toDetail(String(id));
  const handleEditChecklistTemplate = (id: string | number) => toEdit(String(id));
  const handleAddChecklistTemplate = () => toCreate();

  const hasFilters = useMemo(() => hasActiveFilters(filters), [filters]);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Checklist Templates</h3>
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
                disabled={!hasFilters}
              >
                Clear Filters
              </Button>
            </div>
          </div>
          <div className="gridHeadRight">
            <PermissionButton
              module="checklist_template"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddChecklistTemplate}
              className="button button__solid--primary"
            >
              Add Checklist Template
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          <TanStackTableViewWithSchema
            data={checklistTemplates}
            entity="checklist_template"
            enableAPIConfig={true}
            onFilterChange={handleFilterChange}
            filterValues={filters}
            loading={isLoading || isFetching}
            emptyMessage="No checklist templates found"
            rowKey={(row) => (row as ChecklistTemplate).id ?? ''}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            handleView={handleViewChecklistTemplate}
            handleEdit={handleEditChecklistTemplate}
            handleDelete={handleDeleteChecklistTemplate}
            confirmDelete={{
              title: 'Delete Checklist Template',
              message: 'Are you sure you want to delete this checklist template? This action cannot be undone.',
              confirmLabel: 'Delete',
              cancelLabel: 'Cancel',
            }}
            permissionModule="checklist_template"
            fallbackHeaders={[]}
          />
        </div>
      </div>
    </div>
  );
};

export default ChecklistTemplateList;
