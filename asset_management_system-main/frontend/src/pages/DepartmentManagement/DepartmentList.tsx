import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';

import {
  Alert,
  Button,
} from '@mui/material';

import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import assetService from '../../services/assetService';
import { Department } from '../../types/asset.types';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

interface DepartmentListProps {
  showActions?: boolean;
  onSelect?: (department: Department) => void;
}

const DepartmentList: React.FC<DepartmentListProps> = ({
  showActions = true,
  onSelect,
}) => {
  const navigate = useNavigate();
  const { showToast } = useToast();
  
  // Complete pagination navigation for state preservation
  const pagination = useCompletePaginationNavigation(navigate, '/departments');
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
  } = pagination;

  const [departments, setDepartments] = useState<Department[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadDepartments = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const apiParams: Record<string, any> = {
        page: page + 1,
        limit: rowsPerPage,
      };

      if (searchTerm) apiParams.search = searchTerm;

      Object.entries(filters).forEach(([key, value]) => {
        if (value !== null && value !== undefined && value !== '') apiParams[key] = value;
      });

      const ordering = sortKey
        ? sortDirection === 'desc'
          ? `-${sortKey}`
          : sortKey
        : undefined;
      
      const data = await assetService.getDepartmentsPaginated(apiParams, ordering);
      setDepartments(data.results);
      setTotalCount(data.count);
    } catch (err) {
      console.error('Error loading departments:', err);
      setError('Failed to load departments');
    } finally {
      setLoading(false);
    }
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  useEffect(() => {
    loadDepartments();
  }, [loadDepartments]);

  const handleClearAllFilters = () => {
    clearFilters();
  };

  const handleViewDepartment = (departmentId: string | number) =>
    toDetail(String(departmentId));

  const handleEditDepartment = (departmentId: string | number) =>
    toEdit(String(departmentId));

  const handleAddDepartment = () => toCreate();

  const handleSelectDepartment = (department: Department) => {
    if (onSelect) onSelect(department);
  };

  const handleDeleteDepartment = async (departmentId: string | number) => {
    try {
      await assetService.deleteDepartment(String(departmentId));
      showToast('Department deleted successfully', 'success');
      await loadDepartments();
    } catch (err) {
      // Error toast (with the backend reason) is shown by the api interceptor
      console.error('Failed to delete department', err);
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Department Management</h3>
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
            {showActions && (
              <PermissionButton
                module="department"
                permissionAction="add"
                variant="contained"
                color="primary"
                startIcon={<AddIcon />}
                onClick={handleAddDepartment}
                className="button button__solid--primary"
              >
                Add Department
              </PermissionButton>
            )}
          </div>
        </div>
        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">{error}</Alert>
          ) : (
            <>
              <TanStackTableViewWithSchema
                data={departments}
                sortKey={sortKey}
                sortDirection={sortDirection}
                onSortChange={handleSortChange}
                page={page}
                rowsPerPage={rowsPerPage}
                totalCount={totalCount}
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                onPageChange={handlePageChange}
                onRowsPerPageChange={handleRowsPerPageChange}
                onRowClick={onSelect ? handleSelectDepartment : undefined}
                handleView={showActions ? handleViewDepartment : undefined}
                handleEdit={showActions ? handleEditDepartment : undefined}
                handleDelete={showActions ? handleDeleteDepartment : undefined}
                confirmDelete={
                  showActions
                    ? {
                        title: 'Confirm Deletion',
                        message:
                          'Are you sure you want to delete this department? This action cannot be undone.',
                      }
                    : undefined
                }
                loading={loading}
                permissionModule="department"
                entity="department"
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

const DepartmentListPage: React.FC = () => {
  return <DepartmentList showActions={true} />;
};

export default DepartmentListPage;
