import { useMemo, useEffect } from 'react';
import {
  Typography,
  Button,
  Alert,
} from '@mui/material';
import {
  PermissionButton,
} from '@/components/common/PermissionButton/PermissionButton';
import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  useManageRoles,
} from '../../store/api/roleApi';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { hasActiveFilters } from '@/utils/helpers';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

type SortKey = 'name' | 'description';

const RoleManagement = () => {
  const navigate = useNavigate();
  const location = useLocation();

  // Complete pagination navigation hook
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
    updateParams,
    toCreate,
    toEditCustom,
    toDetailCustom,
  } = useCompletePaginationNavigation(navigate, '/role-management', {
    defaultPage: 0,
    defaultRowsPerPage: 10,
    defaultSortDirection: 'asc',
    defaultSortKey: undefined
  });

  // Initialize URL parameters if they don't exist
  useEffect(() => {
    const currentParams = new URLSearchParams(window.location.search);
    if (!currentParams.has('page') && !currentParams.has('limit')) {
      updateParams({
        page: 1,
        limit: 10
      });
    }
  }, [updateParams]);

  const handleClearAllFilters = () => {
    // Clear URL filters - this will automatically update the UI
    clearFilters();
  };

  const queryParams = useMemo(() => {
    const apiParams: Record<string, any> = {
      page: page + 1,
      limit: rowsPerPage,
      cf: true,
    };

    if (searchTerm) apiParams.search = searchTerm;

    Object.entries(filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        // Handle special filter mappings for role API
        if (key === 'type') {
          if (value === 'System') {
            apiParams.is_system_role = true;
          } else if (value === 'Custom') {
            apiParams.is_system_role = false;
          }
        } else {
          apiParams[key] = value;
        }
      }
    });

    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }
    
    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  const { data: rolesData, isLoading, isFetching, error } = useManageRoles(queryParams);

  const roles = rolesData?.results ?? [];
  const totalCount = rolesData?.count ?? 0;

  const handleCreateRole = () => {
    toCreate();
  };

  const handleEditRole = (id: string) => {
    // Use custom edit navigation for role management URL structure: /edit/{id}
    toEditCustom(id, `/role-management/edit/${id}`);
  };

  const handleViewRoleUsers = (id: string) => {
    // Use custom detail navigation for role management URL structure: /details/{id}/users
    const currentSearch = location.search;
    toDetailCustom(id, `/role-management/details/${id}/users${currentSearch}`);
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Role Management</h3>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            <div className="inlineFormContainer">
              <Button
                variant="outlined"
                color="primary"
                onClick={handleClearAllFilters}
                size="small"
                sx={{ ml: 2, height: 40 }}
                startIcon={<FilterListIcon />}
                disabled={!hasActiveFilters(filters)}
              >
                Clear Filters
              </Button>
            </div>
          </div>
          <PermissionButton
            module="role"
            permissionAction="add"
            variant="contained"
            startIcon={<AddIcon />}
            onClick={handleCreateRole}
          >
            Add Role
          </PermissionButton>
        </div>

        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              Error loading roles. Please try again later.
            </Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={roles}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={(id: string | number) => handleViewRoleUsers(String(id))}
                handleEdit={(id: string | number) => handleEditRole(String(id))}
                loading={isFetching || isLoading}
                permissionModule="role"
                entity="role"
                enableAPIConfig={true}
                onFilterChange={handleFilterChange}
                filterValues={filters}
                fallbackHeaders={[]} // No fallback headers - rely entirely on schema
                emptyMessage={
                  <Typography sx={{ py: 2 }}>No roles found</Typography>
                }
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default RoleManagement;