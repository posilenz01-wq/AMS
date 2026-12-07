import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { Button } from '@mui/material';
import React, { useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton';
import { UserGroup } from '../../../types/schedule.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useGetUserGroupsQuery } from '@/store/api/scheduleApi';
import userGroupService from '../../../services/userGroupService';

const UserGroupListSimple: React.FC = () => {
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
  } = useCompletePaginationNavigation(navigate, '/user-groups');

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

  // Create/edit save via userGroupService (axios), so the RTK cache is never invalidated; refetch on every mount.
  const { data, isLoading, isFetching, refetch } = useGetUserGroupsQuery(queryParams, {
    refetchOnMountOrArgChange: true,
  });
  const userGroups = (Array.isArray(data) ? data : data?.results ?? []) as UserGroup[];
  const totalCount = Array.isArray(data) ? data.length : (data as { count?: number })?.count ?? 0;

  const handleDeleteUserGroup = useCallback(async (id: string | number) => {
    try {
      await userGroupService.deleteUserGroup(String(id));
      showToast('User group deleted successfully', 'success');
      refetch();
    } catch (err) {
      showToast('Failed to delete user group', 'error');
      console.error('Error deleting user group:', err);
    }
  }, [refetch, showToast]);

  const handleViewUserGroup = (id: string | number) => toDetail(String(id));
  const handleEditUserGroup = (id: string | number) => toEdit(String(id));
  const handleAddUserGroup = () => toCreate();

  const hasFilters = useMemo(() => hasActiveFilters(filters), [filters]);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">User Groups</h3>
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
              module="user_group"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddUserGroup}
              className="button button__solid--primary"
            >
              Add User Group
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          <TanStackTableViewWithSchema
            data={userGroups}
            entity="user_group"
            enableAPIConfig={true}
            onFilterChange={handleFilterChange}
            filterValues={filters}
            loading={isLoading || isFetching}
            emptyMessage="No user groups found"
            rowKey={(row) => (row as UserGroup).id ?? ''}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            handleView={handleViewUserGroup}
            handleEdit={handleEditUserGroup}
            handleDelete={handleDeleteUserGroup}
            confirmDelete={{
              title: 'Delete User Group',
              message: 'Are you sure you want to delete this user group? This action cannot be undone.',
              confirmLabel: 'Delete',
              cancelLabel: 'Cancel',
            }}
            permissionModule="user_group"
            fallbackHeaders={[]}
          />
        </div>
      </div>
    </div>
  );
};

export default UserGroupListSimple;