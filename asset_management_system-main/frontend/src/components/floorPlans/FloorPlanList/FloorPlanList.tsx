import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Button,
  Alert,
} from '@mui/material';
import {
  FilterList as FilterListIcon,
  Upload as UploadIcon,
} from '@mui/icons-material';
import {
  useGetFloorPlansQuery,
  useDeleteFloorPlanMutation,
} from '@/store/api/floorPlanApi';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { useToast } from '@/components/common/Toast/ToastProvider';
import FloorPlanUpload from '../FloorPlanUpload';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';


interface FloorPlanListProps {
  locationId?: string;
}

const FloorPlanList: React.FC<FloorPlanListProps> = ({
  locationId,
}) => {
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
  } = useCompletePaginationNavigation(navigate, '/floor-plans', {
    defaultSortKey: 'created_at',
    defaultSortDirection: 'desc',
  });

  const [uploadDialogOpen, setUploadDialogOpen] = useState(false);

  // Build query parameters for floor plans API - simplified for schema-based table
  const queryParams = useMemo(() => {
    const apiParams: Record<string, any> = {
      page: page + 1,
      limit: rowsPerPage,
      cf: true,
    };

    if (searchTerm) apiParams.search = searchTerm;

    Object.entries(filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') apiParams[key] = value;
    });

    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }
    
    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  // Floor plans query
  const { data, error, isLoading, isFetching, refetch } = useGetFloorPlansQuery(queryParams);
  const [deleteFloorPlan] = useDeleteFloorPlanMutation();

  const floorPlans = data?.results || [];
  const totalCount = data?.count || 0;

  // Clear filters handler - simplified for schema-based table
  const handleClearAllFilters = () => {
    // Clear URL filters - this will automatically update the UI
    clearFilters();
  };

  const handleViewFloorPlan = (id: string | number) => {
    toDetail(String(id));
  };

  const handleEditFloorPlan = (id: string | number) => {
    toEdit(String(id));
  };

  const handleConfirmDelete = async (id: string | number) => {
    try {
      await deleteFloorPlan(String(id)).unwrap();
      showToast('Floor plan deleted successfully', 'success');
      refetch();
    } catch (err) {
      console.error('Failed to delete floor plan:', err);
      showToast('Failed to delete floor plan', 'error');
    }
  };

  const handleUploadFloorPlan = () => setUploadDialogOpen(true);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Floor Plans Listing</h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            <div className="inlineFormContainer">
              <Button
                variant="outlined"
                color="primary"
                onClick={handleClearAllFilters}
                size="small"
                sx={{ height: 40 }}
                startIcon={<FilterListIcon />}
                disabled={!hasActiveFilters(filters)}
              >
                Clear Filters
              </Button>
            </div>
          </div>
          <div className="gridHeadRight">
            <PermissionButton
                module="floor_plan"
                variant="contained"
                permissionAction="add"
                startIcon={<UploadIcon />}
                onClick={handleUploadFloorPlan}
                sx={{
                  ml: 2,
                  height: 40,
                  minWidth: 180,
                  whiteSpace: 'nowrap',
                  textTransform: 'none',
                  fontWeight: 600
                }}
              >
                Upload Floor Plan
              </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              Error loading floor plans. Please try again later.
            </Alert>
          ) : (
            <TanStackTableViewWithSchema
              data={floorPlans}
              sortKey={sortKey}
              sortDirection={sortDirection}
              onSortChange={handleSortChange}
              page={page}
              rowsPerPage={rowsPerPage}
              totalCount={totalCount}
              rowsPerPageOptions={PAGE_SIZE_OPTIONS}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
              handleView={(id: string | number) => handleViewFloorPlan(String(id))}
              handleEdit={(id: string | number) => handleEditFloorPlan(String(id))}
              handleDelete={handleConfirmDelete}
              confirmDelete={{
                title: 'Confirm Deletion',
                message:
                  'Are you sure you want to delete this floor plan? This action cannot be undone.',
              }}
              loading={isFetching || isLoading}
              permissionModule="floor_plan"
              entity="floor_plan"
              enableAPIConfig={true}
              onFilterChange={handleFilterChange}
              filterValues={filters}
              fallbackHeaders={[]} // No fallback headers - rely entirely on schema
            />
          )}
        </div>
      </div>

      {/* Upload Dialog */}
      <FloorPlanUpload
        open={uploadDialogOpen}
        onClose={() => setUploadDialogOpen(false)}
        onSuccess={() => {
          refetch();
          setUploadDialogOpen(false);
        }}
        preselectedLocation={locationId}
      />
    </div>
  );
};

export default FloorPlanList;