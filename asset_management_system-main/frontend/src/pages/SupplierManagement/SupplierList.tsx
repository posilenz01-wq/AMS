import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import {
  Alert,
  Button,
} from '@mui/material';
import React, { useCallback, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import assetService from '../../services/assetService';
import { Supplier } from '../../types/asset.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const SupplierListPage: React.FC = () => {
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
  } = useCompletePaginationNavigation(navigate, '/suppliers');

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

  const [suppliers, setSuppliers] = React.useState<Supplier[]>([]);
  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [totalCount, setTotalCount] = React.useState<number>(0);

  const loadSuppliers = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const data = await assetService.getSuppliers(queryParams);
      setSuppliers(data.results);
      setTotalCount(data.count);
    } catch (err) {
      console.error('Error loading suppliers:', err);
      setError('Failed to load suppliers');
    } finally {
      setLoading(false);
    }
  }, [queryParams]);

  useEffect(() => {
    loadSuppliers();
  }, [loadSuppliers]);

  const handleClearAllFilters = () => {
    // Clear URL filters - this will automatically update the UI
    clearFilters();
  };

  const handleViewSupplier = (id: string | number) => toDetail(id);
  const handleEditSupplier = (id: string | number) => toEdit(id);
  const handleAddSupplier = () => toCreate();

  const handleConfirmDelete = async (id: string | number) => {
    try {
      await assetService.deleteSupplier(String(id));
      showToast('Supplier deleted successfully', 'success');
      loadSuppliers();
    } catch (err) {
      console.error('Failed to delete supplier:', err);
      showToast('Failed to delete supplier', 'error');
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Suppliers</h3>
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
              module="supplier"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddSupplier}
              className="button button__solid--primary"
            >
              Add Supplier
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              Error loading suppliers. Please try again later.
            </Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={suppliers}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={(id: string | number) => handleViewSupplier(String(id))}
                handleEdit={(id: string | number) => handleEditSupplier(String(id))}
                handleDelete={handleConfirmDelete}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this supplier? This action cannot be undone.',
                }}
                loading={loading}
                permissionModule="supplier"
                entity="supplier"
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

export default SupplierListPage;