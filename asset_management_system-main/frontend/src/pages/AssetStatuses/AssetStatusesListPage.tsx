import React, { useEffect, useState, useCallback } from 'react';
import { Alert, Button } from '@mui/material';
import {
  Add,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import assetStatusesService, {
  AssetStatuses,
} from '../../services/assetStatusesService';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const AssetStatusesListPage: React.FC = () => {
  const navigate = useNavigate();
  
  // Complete pagination navigation with all state management
  const pagination = useCompletePaginationNavigation(navigate, '/asset-statuses');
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
    clearFilters: clearAllFilters,
    getApiParams,
    toDetail,
    toEdit,
    toCreate,
  } = pagination;

  const [assetStatuses, setAssetStatuses] = useState<AssetStatuses[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { showToast } = useToast();

  const loadAssetStatuses = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Get base API parameters from pagination hook (includes page, limit, filters, and ordering)
      const apiParams = getApiParams();
      apiParams.cf = true;

      const data = await assetStatusesService.getAssetStatuses(apiParams);
      setAssetStatuses(data.results);
      setTotalCount(data.count);
    } catch (err) {
      setError('Failed to load asset statuses');
      console.error('Error loading asset statuses:', err);
    } finally {
      setLoading(false);
    }
  }, [getApiParams, sortKey, sortDirection]);

  useEffect(() => {
    loadAssetStatuses();
  }, [loadAssetStatuses]);

  const handleClearAllFilters = () => {
    // Clear URL filters - this will automatically update the UI
    clearAllFilters();
  };

  const handleViewStatus = (id: string | number) => {
    toDetail(String(id));
  };

  const handleEditStatus = (id: string | number) => {
    toEdit(String(id));
  };

  const handleDeleteStatus = async (id: string | number) => {
    try {
      await assetStatusesService.deleteAssetStatuses(String(id));
      showToast('Asset status deleted successfully', 'success');
      await loadAssetStatuses();
    } catch (err) {
      showToast('Failed to delete asset status', 'error');
      console.error('Failed to delete asset status', err);
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Asset Statuses</h3>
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
            <PermissionButton
              module="asset_status"
              permissionAction="add"
              startIcon={<Add />}
              color="primary"
              onClick={() => toCreate()}
              className="button button__solid--primary"
            >
              Add Asset Status
            </PermissionButton>
          </div>
        </div>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <div className="gridWrapper">
          {error ? (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={assetStatuses}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={handleViewStatus}
                handleEdit={handleEditStatus}
                handleDelete={handleDeleteStatus}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this asset status? This action cannot be undone.',
                }}
                loading={loading}
                permissionModule="asset_status"
                entity="asset_status"
                enableAPIConfig={true}
                onFilterChange={handleFilterChange}
                filterValues={filters}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default AssetStatusesListPage;