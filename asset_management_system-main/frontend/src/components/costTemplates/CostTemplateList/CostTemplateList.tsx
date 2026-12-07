import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { Button } from '@mui/material';
import React, { useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import { CostTemplate } from '../../../types/schedule.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useGetCostTemplatesQuery } from '@/store/api/scheduleApi';
import scheduleService from '../../../services/scheduleService';

const CostTemplateList: React.FC = () => {
  const navigate = useNavigate();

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
  } = useCompletePaginationNavigation(navigate, '/cost-templates');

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
  const { data, isLoading, isFetching, refetch } = useGetCostTemplatesQuery(queryParams, {
    refetchOnMountOrArgChange: true,
  });
  const costTemplates = (data?.results ?? []) as CostTemplate[];
  const totalCount = data?.count ?? 0;

  const handleDeleteCostTemplate = useCallback(async (id: string | number) => {
    try {
      await scheduleService.deleteCostTemplate(String(id));
      refetch();
    } catch (err) {
      console.error('Error deleting cost template:', err);
    }
  }, [refetch]);

  const handleViewCostTemplate = (id: string | number) => toDetail(String(id));
  const handleEditCostTemplate = (id: string | number) => toEdit(String(id));
  const handleAddCostTemplate = () => toCreate();

  const hasFilters = useMemo(() => hasActiveFilters(filters), [filters]);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Cost Templates</h3>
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
              module="cost_template"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddCostTemplate}
              className="button button__solid--primary"
            >
              Add Cost Template
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          <TanStackTableViewWithSchema
            data={costTemplates}
            entity="cost_template"
            enableAPIConfig={true}
            onFilterChange={handleFilterChange}
            filterValues={filters}
            loading={isLoading || isFetching}
            emptyMessage="No cost templates found"
            rowKey={(row) => (row as CostTemplate).id ?? ''}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            handleView={handleViewCostTemplate}
            handleEdit={handleEditCostTemplate}
            handleDelete={handleDeleteCostTemplate}
            confirmDelete={{
              title: 'Delete Cost Template',
              message: 'Are you sure you want to delete this cost template? This action cannot be undone.',
              confirmLabel: 'Delete',
              cancelLabel: 'Cancel',
            }}
            permissionModule="cost_template"
            fallbackHeaders={[]}
          />
        </div>
      </div>
    </div>
  );
};

export default CostTemplateList;
