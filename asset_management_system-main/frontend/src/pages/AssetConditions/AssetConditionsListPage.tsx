import React, { useEffect, useState, useMemo } from 'react';
import { Alert, Button } from '@mui/material';
import {
  Add,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import assetConditionService, {
  AssetCondition,
} from '../../services/assetConditionService';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const AssetConditionsListPage: React.FC = () => {
  const navigate = useNavigate();
  const [assetConditions, setAssetConditions] = useState<AssetCondition[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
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
    getApiParams,
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/asset-conditions');

  const queryParams = useMemo(() => {
    return { ...getApiParams(), cf: true };
  }, [getApiParams]);

  const loadAssetConditions = async () => {
    try {
      setLoading(true);
      
      const data = await assetConditionService.getAssetConditions(queryParams);
      const nextResults = Array.isArray(data?.results)
        ? data.results
        : Array.isArray(data)
          ? data
          : [];
      setAssetConditions(nextResults);
      setTotalCount(
        typeof data?.count === 'number' ? data.count : nextResults.length
      );
      setError(null);
    } catch (err) {
      setError('Failed to load asset conditions');
      console.error('Error loading asset conditions:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAssetConditions();
  }, [queryParams]);

  const handleClearAllFilters = () => {
    // Clear URL filters - this will automatically update the UI
    clearFilters();
  };

  const handleViewCondition = (id: string | number) => toDetail(id);
  const handleEditCondition = (id: string | number) => toEdit(id);
  const handleAddCondition = () => toCreate();

  const handleDeleteCondition = async (id: string | number) => {
    try {
      await assetConditionService.deleteAssetCondition(String(id));
      showToast('Asset condition deleted successfully', 'success');
      loadAssetConditions();
    } catch (err) {
      showToast('Failed to delete asset condition', 'error');
      console.error('Failed to delete asset condition', err);
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Asset Conditions</h3>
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
              module="asset_condition"
              permissionAction="add"
              color="primary"
              variant="contained"
              startIcon={<Add />}
              onClick={handleAddCondition}
              className="button button__solid--primary"
            >
              Add Asset Condition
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
                data={assetConditions}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                handleView={handleViewCondition}
                handleEdit={handleEditCondition}
                handleDelete={handleDeleteCondition}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this asset condition? This action cannot be undone.',
                }}
                loading={loading}
                permissionModule="asset_condition"
                entity="asset_condition"
                enableAPIConfig={true}
                onFilterChange={handleFilterChange}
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

export default AssetConditionsListPage;