import {
  Button,
  Alert,
} from '@mui/material';
import React, { useMemo } from 'react';
import { Add as AddIcon, FilterList as FilterListIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import {
  useDeleteLocationMutation,
  useGetLocationsQuery,
  LocationFilter,
} from '../../store/api/locationApi';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useToast } from '@/components/common/Toast/ToastProvider';

const LocationListPage: React.FC = () => {
  const navigate = useNavigate();
  const { showToast } = useToast();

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
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/locations');

  const handleClearAllFilters = () => {
    clearFilters();
  };

  const queryParams = useMemo(() => {
    const apiParams: LocationFilter = {
      siteId: 'all', // Using 'all' to fetch all locations regardless of site
      page: page + 1,
      limit: rowsPerPage,
      cf: true, // Use the runtime filter backend so column-level filters (e.g. name__icontains) are honored
    };

    if (searchTerm) apiParams.search = searchTerm;

    // Add filters to searchParams for column-level filtering
    const searchParams: Record<string, string> = {};
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        searchParams[key] = String(value);
      }
    });

    if (Object.keys(searchParams).length > 0) {
      apiParams.searchParams = searchParams;
    }

    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }
    
    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  const { data, error, isLoading, isFetching, refetch } =
    useGetLocationsQuery(queryParams);

  const [deleteLocation] = useDeleteLocationMutation();

  const locations = data?.results || [];
  const totalCount = data?.count || 0;

  const handleViewLocation = (id: string | number) => toDetail(id);
  const handleEditLocation = (id: string | number) => toEdit(id);
  const handleAddLocation = () => toCreate();

  const handleConfirmDelete = async (id: string | number) => {
    try {
      const { pendingApproval } = await deleteLocation(String(id)).unwrap();
      showToast(
        pendingApproval ? 'Delete request sent for approval' : 'Location deleted successfully',
        'success'
      );
      refetch();
    } catch (err) {
      console.error('Failed to delete location:', err);
      showToast('Failed to delete location', 'error');
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Locations</h3>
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
          <div className="gridHeadRight">
            <div className="d_flex gap_10">
              <PermissionButton
                module="location"
                permissionAction="add"
                variant="contained"
                color="primary"
                startIcon={<AddIcon />}
                onClick={handleAddLocation}
                className="button button__solid--primary"
              >
                Add Location
              </PermissionButton>
            </div>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              Error loading locations. Please try again later.
            </Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={locations}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={(id: string | number) => handleViewLocation(String(id))}
                handleEdit={(id: string | number) => handleEditLocation(String(id))}
                handleDelete={handleConfirmDelete}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this location? This action cannot be undone.',
                }}
                loading={isFetching || isLoading}
                permissionModule="location"
                entity="location"
                enableAPIConfig={true}
                onFilterChange={((keyOrUpdates: string | Record<string, any>, value?: any) => {
                  if (typeof keyOrUpdates === 'string') {
                    // Single filter change: (key: string, value: any) => void
                    handleFilterChange(keyOrUpdates, value);
                  } else {
                    // Bulk filter updates: (updates: Record<string, any>) => void
                    // This is used by date filters and other range filters
                    handleFilterChange(keyOrUpdates);
                  }
                }) as {
                  (key: string, value: any): void;
                  (updates: Record<string, any>): void;
                }}
                filterValues={filters}
                fallbackHeaders={[]} // No fallback headers - rely entirely on schema
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default LocationListPage;
