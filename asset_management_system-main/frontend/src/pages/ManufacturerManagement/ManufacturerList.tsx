import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import {
  Alert,
  Button,
} from '@mui/material';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import assetService from '../../services/assetService';
import { Manufacturer } from '../../types/asset.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const ManufacturerList: React.FC = () => {
  const navigate = useNavigate();
  const [manufacturers, setManufacturers] = useState<Manufacturer[]>([]);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const { showToast } = useToast();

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
    clearFilters: clearAllFilters,
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/manufacturers');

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

  const loadManufacturers = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const data = await assetService.getManufacturersPaginated(queryParams);
      setManufacturers(data.results);
      setTotalCount(data.count);
    } catch (err) {
      console.error('Error loading manufacturers:', err);
      setError('Failed to load manufacturers');
    } finally {
      setLoading(false);
    }
  }, [queryParams]);

  useEffect(() => {
    loadManufacturers();
  }, [loadManufacturers]);

  const handleClearAllFilters = () => {
    // Clear URL filters - this will automatically update the UI
    clearAllFilters();
  };

  const handleAddManufacturer = () => toCreate();
  const handleEditManufacturer = (id: string | number) => toEdit(String(id));
  const handleViewManufacturer = (id: string | number) => toDetail(String(id));

  const handleDeleteManufacturer = async (id: string | number) => {
    try {
      await assetService.deleteManufacturer(String(id));
      showToast('Manufacturer deleted successfully', 'success');
      loadManufacturers();
    } catch (err) {
      showToast('Failed to delete manufacturer', 'error');
      console.error('Failed to delete manufacturer', err);
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Manufacturers</h3>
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
              module="manufacturer"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddManufacturer}
              className="button button__solid--primary"
            >
              Add Manufacturer
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">{error}</Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={manufacturers}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={(id: string | number) => handleViewManufacturer(String(id))}
                handleEdit={(id: string | number) => handleEditManufacturer(String(id))}
                handleDelete={handleDeleteManufacturer}
                confirmDelete={{
                  title: 'Confirm Deletion',
                  message:
                    'Are you sure you want to delete this manufacturer? The model associated with this manufacturer is also deleted. This action cannot be undone.',
                }}
                loading={loading}
                permissionModule="manufacturer"
                entity="manufacturer"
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

export default ManufacturerList;