import React, { useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button } from '@mui/material';
import { Add as AddIcon, FilterList as FilterListIcon } from '@mui/icons-material';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { hasActiveFilters } from '@/utils/helpers';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import auditService from '../../services/auditService';
import type { AuditRequest } from '../../types/audit.types';

interface ErrorResponse {
  status?: number;
  code?: string;
  message?: string;
}

const AuditRequestListPage: React.FC = () => {
  const navigate = useNavigate();
  const [auditRequests, setAuditRequests] = React.useState<AuditRequest[]>([]);
  const [loading, setLoading] = React.useState<boolean>(false);
  const [error, setError] = React.useState<string | null>(null);
  const [totalCount, setTotalCount] = React.useState<number>(0);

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
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/audit/requests');

  // Build query params for API call
  const queryParams = useMemo(() => {
    const apiParams: Record<string, unknown> = {
      page: page + 1,
      limit: rowsPerPage,
      cf: 'true', // Enable runtime filtering
    };

    if (searchTerm) apiParams.search = searchTerm;

    // Pass filter keys directly - the schema system will handle the conversion
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        apiParams[key] = value;
      }
    });

    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }

    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  // Fetch audit requests
  const fetchAuditRequests = React.useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await auditService.getAuditRequests(queryParams);
      setAuditRequests(response.results);
      setTotalCount(response.count || 0);
    } catch (error) {
      console.error('Error fetching audit requests:', error);
      setError('Failed to fetch audit requests. Please try again.');
    } finally {
      setLoading(false);
    }
  }, [queryParams]);

  useEffect(() => {
    fetchAuditRequests();
  }, [fetchAuditRequests]);

  const handleCreateAudit = () => {
    toCreate();
  };

  const handleViewAudit = (id: string | number) => {
    toDetail(String(id));
  };

  const handleEditAudit = (id: string | number) => {
    navigate(`/audit/requests/${id}/edit`);
  };

  const handleDeleteAudit = async (id: string | number) => {
    try {
      await auditService.deleteAuditRequest(String(id));
      // Refresh the list after deletion
      fetchAuditRequests();
    } catch (error) {
      console.error('Error deleting audit request:', error);
      setError('Failed to delete audit request. Please try again.');
    }
  };

    // Disable edit for completed audits only
  const isEditDisabled = (audit: AuditRequest) => {
    return audit.status === 'completed';
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Audit Requests</h3>
      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            <div className="inlineFormContainer">
              <Button
                variant="outlined"
                color="primary"
                onClick={clearFilters}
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
              module="audit"
              permissionAction="add"
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={handleCreateAudit}
            >
              Add Audit Request
            </PermissionButton>
          </div>
        </div>

        <div className="gridWrapper">
          {error ? (
            <Alert severity="error">
              {typeof error === 'object' && error !== null
                ? (error as ErrorResponse).message || JSON.stringify(error)
                : String(error)}
            </Alert>
          ) : (
            <TanStackTableViewWithSchema
              data={auditRequests}
              rowKey={(row: AuditRequest) => row.id}
              sortKey={sortKey}
              sortDirection={sortDirection}
              onSortChange={handleSortChange}
              page={page}
              rowsPerPage={rowsPerPage}
              totalCount={totalCount}
              rowsPerPageOptions={PAGE_SIZE_OPTIONS}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
              handleView={handleViewAudit}
              handleEdit={handleEditAudit}
              handleDelete={handleDeleteAudit}
              isEditDisabled={isEditDisabled}
              loading={loading}
              permissionModule="audit"
              entity="audit_request"
              enableAPIConfig={true}
              onFilterChange={
                ((keyOrUpdates: string | Record<string, unknown>, value?: unknown) => {
                  if (typeof keyOrUpdates === 'string') {
                    handleFilterChange(keyOrUpdates, value);
                  } else {
                    handleFilterChange(keyOrUpdates);
                  }
                }) as {
                  (key: string, value: unknown): void;
                  (updates: Record<string, unknown>): void;
                }
              }
              filterValues={filters}
              fallbackHeaders={[]}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default AuditRequestListPage;
