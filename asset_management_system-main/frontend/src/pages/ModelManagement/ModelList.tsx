import React, { useEffect, useState } from 'react';
import {
  Alert,
  Button,
} from '@mui/material';
import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import assetService from '../../services/assetService';
import { Model } from '../../types/asset.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const ModelList: React.FC = () => {
  const navigate = useNavigate();
  const [models, setModels] = useState<Model[]>([]);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const { showToast } = useToast();

  // Complete pagination navigation hook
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
    getApiParams,
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/models');

  const loadModels = async () => {
    try {
      setLoading(true);
      setError(null);
      const apiParams = getApiParams();
      apiParams.cf = true;

      // Add sorting
      if (sortKey) {
        apiParams.ordering = sortDirection === 'asc' ? sortKey : `-${sortKey}`;
      }

      const data = await assetService.getModelsPaginated(apiParams);
      setModels(data.results);
      setTotalCount(data.count);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load models');
      console.error('Error loading models:', err);
    }
  };

  useEffect(() => {
    loadModels();
  }, [page, rowsPerPage, filters, sortKey, sortDirection, getApiParams]);

  const handleDeleteModel = async (id: string | number) => {
    try {
      await assetService.deleteModel(String(id));
      showToast('Model deleted successfully', 'success');
      loadModels();
    } catch (err) {
      showToast('Failed to delete model', 'error');
      console.error('Failed to delete model', err);
    }
  };

  const handleClearAllFilters = () => {
    // Clear URL filters
    clearFilters();
  };

  const handleAddModel = () => toCreate();
  const handleEditModel = (id: string | number) => toEdit(id);
  const handleViewModel = (id: string | number) => toDetail(id);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Models</h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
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
          <div className="gridHeadRight">
            <PermissionButton
              module="model"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleAddModel}
              className="button button__solid--primary"
            >
              Add Model
            </PermissionButton>
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">{error}</Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={models}
                entity="equipment_model"
                enableAPIConfig={true}
                onFilterChange={handleFilterChange}
                filterValues={filters}
                fallbackHeaders={[]} // No fallback headers - rely entirely on schema
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                handleView={handleViewModel}
                handleEdit={handleEditModel}
                handleDelete={handleDeleteModel}
                confirmDelete={{
                  title: 'Confirm Model Deletion',
                  message:
                    'Are you sure you want to delete this model? This action cannot be undone.',
                }}
                loading={loading}
                emptyMessage="No models found"
                permissionModule="model"
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default ModelList;