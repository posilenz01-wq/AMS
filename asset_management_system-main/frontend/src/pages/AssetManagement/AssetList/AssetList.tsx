import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Alert,
  Button,
} from '@mui/material';
import {
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';
import {
  useDeleteAssetMutation,
  useGetAssetsQuery,
} from '@/store/api/assetApi';
import PrintStickerDialog from '@/components/common/PrintStickerDialog';
import { hasActiveFilters } from '@/utils/helpers';
import { parseApiError } from '@/utils/apiFieldErrors';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import Checkbox from "@mui/material/Checkbox";

const AssetList: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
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
  } = useCompletePaginationNavigation(navigate, '/assets');

  // Handle special filter for "new" assets
  useEffect(() => {
    const queryParams = new URLSearchParams(location.search);
    const filterType = queryParams.get('filter');

    if (filterType === 'new') {
      const today = new Date();

      const startOfMonth = format(
        new Date(today.getFullYear(), today.getMonth(), 1),
        'yyyy-MM-dd'
      );

      const endOfMonth = format(
        new Date(today.getFullYear(), today.getMonth() + 1, 0),
        'yyyy-MM-dd'
      );

      // Only set filters if they're not already set to avoid infinite loops
      if (filters['created_at__gte'] !== startOfMonth || filters['created_at__lte'] !== endOfMonth) {
        // Use bulk update to set both filters at once
        handleFilterChange({
          'created_at__gte': startOfMonth,
          'created_at__lte': endOfMonth
        });
      }
    }
  }, [location.search, filters, handleFilterChange]); // Run when search params or filters change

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

  const [selectedAssetIds, setSelectedAssetIds] = useState<string[]>([]);

  const { data, error, isLoading, isFetching, refetch } =
    useGetAssetsQuery(queryParams);

  const [deleteAsset] = useDeleteAssetMutation();

  const assets = data?.results || [];
  const totalCount = data?.count || 0;

  const handleViewAsset = (id: string | number) => toDetail(id);
  const handleEditAsset = (id: string | number) => toEdit(id);
  const handleAddAsset = () => toCreate();

  const handleConfirmDelete = async (id: string | number) => {
    try {
      const { pendingApproval } = await deleteAsset(String(id)).unwrap();
      showToast(
        pendingApproval ? 'Delete request sent for approval' : 'Asset deleted successfully',
        'success'
      );
      refetch();
    } catch (err) {
      console.error('Failed to delete asset:', err);
      showToast(parseApiError(err).message || 'Failed to delete asset', 'error');
    }
  };

  const handleSelectAsset = (assetId: string, checked: boolean) => {
    if (checked) {
      setSelectedAssetIds(prev => [...prev, assetId]);
    } else {
      setSelectedAssetIds(prev => prev.filter(id => id !== assetId));
    }
  };

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
        setSelectedAssetIds(assets.map(asset => asset.id));
    } else {
        setSelectedAssetIds([]);
    }
  };

  const allSelected =
    assets.length > 0 &&
    selectedAssetIds.length === assets.length;

  const someSelected =
    selectedAssetIds.length > 0 &&
    selectedAssetIds.length < assets.length;

  const [printDialogOpen, setPrintDialogOpen] = useState(false);

  const handleBulkPrint = () => {
    if (selectedAssetIds.length === 0) return;
    setPrintDialogOpen(true);
  };
  

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Assets Listing</h3>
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
              <Button
                variant="contained"
                sx={{ ml: 2 }}
                disabled={selectedAssetIds.length === 0}
                onClick={() => handleBulkPrint()}
              >
                Generate Sticker
              </Button>
            </div>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              Error loading assets. Please try again later.
            </Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={assets}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={(id: string | number) => handleViewAsset(String(id))}
                handleEdit={(id: string | number) => handleEditAsset(String(id))}
                handleDelete={handleConfirmDelete}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this asset? This action cannot be undone.',
                }}
                loading={isFetching || isLoading}
                permissionModule="asset"
                entity="asset"
                enableAPIConfig={true}
                onFilterChange={handleFilterChange}
                filterValues={filters}
                fallbackHeaders={[]} // No fallback headers - rely entirely on schema
                selectColumn={{
                  width: 60,

                  headerCell: (
                    <Checkbox
                        checked={allSelected}
                        indeterminate={someSelected}
                        onChange={(e) =>
                            handleSelectAll(e.target.checked)
                        }
                    />
                  ),

                  renderCell: (row) => (
                    <Checkbox
                        checked={selectedAssetIds.includes(row.id)}
                        onChange={(e) =>
                            handleSelectAsset(
                                row.id,
                                e.target.checked
                            )
                        }
                    />
                  )
                }}
              />
            </>
          )}
        </div>
      </div>
      <PrintStickerDialog
        open={printDialogOpen}
        assetIds={selectedAssetIds}
        onClose={() => setPrintDialogOpen(false)}
      />
    </div>
  );
};

export default AssetList;
