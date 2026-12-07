import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { Button } from '@mui/material';
import React, { useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton';
import { ActivityType } from '../../../types/asset.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import {useGetActivityTypesQuery } from '@/store/api/scheduleApi';
import scheduleService from '../../../services/scheduleService';

const ActivityTypeList: React.FC = () => {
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
  } = useCompletePaginationNavigation(navigate, '/activity-types');

  const queryParams = useMemo(() => {
    const apiParams: Record<string, any> = {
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
  const { data, isLoading, isFetching, refetch } = useGetActivityTypesQuery(queryParams, {
    refetchOnMountOrArgChange: true,
  });
  const activityTypes = (data?.results ?? []) as ActivityType[] || [];
  const totalCount = data?.count ?? 0;

  const handleDeleteActivityType = useCallback(async (id: string | number) => {
    try {
      await scheduleService.deleteActivityType(String(id));
      showToast('Activity type deleted successfully', 'success');
      refetch();
    } catch (err) {
      showToast('Failed to delete activity type', 'error');
      console.error('Error deleting activity type:', err);
    }
  }, [refetch, showToast]);

  const handleViewActivityType = (id: string | number) => toDetail(String(id));
  const handleEditActivityType = (id: string | number) => toEdit(String(id));
  const handleAddActivityType = () => toCreate();

  const hasFilters = useMemo(() => hasActiveFilters(filters), [filters]);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Activity Types</h3>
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
              module="activity_type"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddActivityType}
              className="button button__solid--primary"
            >
              Add Activity Type
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          <TanStackTableViewWithSchema
            data={activityTypes}
            entity="activity_type"
            enableAPIConfig={true}
            onFilterChange={handleFilterChange}
            filterValues={filters}
            loading={isLoading || isFetching}
            emptyMessage="No activity types found"
            rowKey={(row) => (row as ActivityType).id}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            handleView={handleViewActivityType}
            handleEdit={handleEditActivityType}
            handleDelete={handleDeleteActivityType}
            confirmDelete={{
              title: 'Delete Activity Type',
              message: 'Are you sure you want to delete this activity type? This action cannot be undone.',
            }}
            permissionModule="activity_type"
            fallbackHeaders={[]}
          />
        </div>
      </div>
    </div>
  );
};

export default ActivityTypeList;
