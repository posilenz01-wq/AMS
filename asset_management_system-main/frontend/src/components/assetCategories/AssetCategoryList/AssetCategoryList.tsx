import React, { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button } from '@mui/material';
import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import {
  useDeleteAssetCategoryMutation,
  useGetAssetCategoriesQuery,
} from '@/store/api/assetApi';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { getErrorMessage } from '@/utils/errorUtils';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { PermissionButton } from '@/components/common/PermissionButton';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { TanStackTableViewWithSchema } from '@/components/common/Table';

const AssetCategoryList: React.FC = () => {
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
  } = useCompletePaginationNavigation(navigate, '/asset-categories');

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
      if (value !== null && value !== undefined && value !== '') apiParams[key] = value;
    });

    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }
    
    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  const { data, error, isLoading, isFetching, refetch } =
    useGetAssetCategoriesQuery(queryParams);

  const [deleteAssetCategory] = useDeleteAssetCategoryMutation();

  const categories = data?.results || [];
  const totalCount = data?.count || 0;

  const handleViewCategory = (id: string | number) => toDetail(id);
  const handleEditCategory = (id: string | number) => toEdit(id);
  const handleAddCategory = () => toCreate();

  const handleConfirmDelete = async (id: string | number) => {
    try {
      await deleteAssetCategory(String(id)).unwrap();
      showToast('Asset category deleted successfully', 'success');
      refetch();
    } catch (err) {
      console.error('Failed to delete asset category:', err);
      showToast(getErrorMessage(err, 'Failed to delete asset category'), 'error');
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Asset Categories</h3>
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
              module="asset_category"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddCategory}
              className="button button__solid--primary"
            >
              Add Category
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              Error loading asset categories. Please try again later.
            </Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={categories}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={(id: string | number) => handleViewCategory(String(id))}
                handleEdit={(id: string | number) => handleEditCategory(String(id))}
                handleDelete={handleConfirmDelete}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this asset category? This action cannot be undone.',
                }}
                loading={isFetching || isLoading}
                permissionModule="asset_category"
                entity="asset_category"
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

export default AssetCategoryList;
