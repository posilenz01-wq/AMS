import React, { useEffect, useMemo } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate, useLocation } from 'react-router-dom';
import { Alert, Button, Chip } from '@mui/material';
import { Add as AddIcon, FilterList as FilterListIcon } from '@mui/icons-material';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import {
  fetchDisposalRequests,
  selectDisposalRequests,
} from '@/store/slices/assetDisposalSlice';
import type { DisposalRequestListItem } from '@/store/slices/assetDisposalSlice';
import { AppDispatch } from '@/store/store';
import { DISPOSAL_STATUS, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import type { TableHeader } from '@/components/common/Table/table.types';

interface ErrorResponse {
  status?: number;
  code?: string;
  message?: string;
}

// ── Component ─────────────────────────────────────────────────────────────────

const AssetDisposalListPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const dispatch = useDispatch<AppDispatch>();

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
    toNew,
  } = useCompletePaginationNavigation(navigate, '/asset-disposal');

  const {
    data: disposalRequests,
    loading,
    error,
    pagination,
  } = useSelector(selectDisposalRequests);

  // Handle filter presets from dashboard links (e.g. ?filter=this_month)
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const filterType = params.get('filter');
    const now = new Date();
    const today = now.toISOString().split('T')[0];

    if (!filterType) return;

    switch (filterType) {
      case 'this_month': {
        const from = new Date(now.getFullYear(), now.getMonth(), 1)
          .toISOString().split('T')[0];
        if (filters['disposal_date_after'] !== from || filters['disposal_date_before'] !== today) {
          handleFilterChange({ disposal_date_after: from, disposal_date_before: today });
        }
        break;
      }
      case 'today':
        if (filters['disposal_date_after'] !== today || filters['disposal_date_before'] !== today) {
          handleFilterChange({ disposal_date_after: today, disposal_date_before: today });
        }
        break;
      case 'this_week': {
        const firstDay = new Date(now);
        firstDay.setDate(now.getDate() - now.getDay());
        const weekStart = firstDay.toISOString().split('T')[0];
        if (filters['disposal_date_after'] !== weekStart || filters['disposal_date_before'] !== today) {
          handleFilterChange({ disposal_date_after: weekStart, disposal_date_before: today });
        }
        break;
      }
      case 'this_year': {
        const from = new Date(now.getFullYear(), 0, 1).toISOString().split('T')[0];
        if (filters['disposal_date_after'] !== from || filters['disposal_date_before'] !== today) {
          handleFilterChange({ disposal_date_after: from, disposal_date_before: today });
        }
        break;
      }
    }
  }, [location.search, filters, handleFilterChange]);

  // ── queryParams — same pattern as AssetList ───────────────────────────────
  // Filter keys from schema pass through directly — no remapping needed.
  // Schema filter_key values must match FilterSet param names exactly.

  const queryParams = useMemo(() => {
    const apiParams: Record<string, any> = {
      page: page + 1,
      limit: rowsPerPage,
      cf: true,
    };

    if (searchTerm) apiParams.search = searchTerm;

    // Pass filter keys directly — same as AssetList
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
  // console.log(page, rowsPerPage, searchTerm, filters, sortKey, sortDirection, queryParams);

  useEffect(() => {
    dispatch(fetchDisposalRequests(queryParams));
  }, [dispatch, queryParams]);

  // Deduplicate by composite key
  const uniqueData = useMemo(() => {
    const map = new Map();
    (disposalRequests ?? []).forEach((item: any) => {
      const key = `${item.asset_disposal_request}-${item.asset}`;
      if (!map.has(key)) map.set(key, item);
    });
    return Array.from(map.values());
  }, [disposalRequests]);


  const totalCount = pagination?.count || 0;

  const handleViewDisposal = (id: string | number) => {
    const requestId = String(id).split('_')[0];
    toDetail(requestId);
  };


  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Asset Disposal List</h3>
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
              module="asset_disposal"
              permissionAction="add"
              onClick={() => toNew()}
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              sx={{ mr: 2 }}
            >
              Add Disposal
            </PermissionButton>
            <PermissionButton
              module="asset_disposal"
              permissionAction="add"
              onClick={() => navigate('/asset-disposal/bulk')}
              variant="outlined"
              color="primary"
              sx={{ mr: 1 }}
            >
              Bulk Disposal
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
              data={uniqueData}
              rowKey={(row: any) => `${row.asset_disposal_request}_${row.asset}`}
              sortKey={sortKey}
              sortDirection={sortDirection}
              onSortChange={handleSortChange}
              page={page}
              rowsPerPage={rowsPerPage}
              totalCount={totalCount}
              rowsPerPageOptions={PAGE_SIZE_OPTIONS}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
              handleView={(id: string | number) => handleViewDisposal(String(id))}
              loading={loading}
              permissionModule="asset_disposal"
              entity="asset_disposal"
              enableAPIConfig={true}
              onFilterChange={
                ((keyOrUpdates: string | Record<string, any>, value?: any) => {
                  if (typeof keyOrUpdates === 'string') {
                    handleFilterChange(keyOrUpdates, value);
                  } else {
                    handleFilterChange(keyOrUpdates);
                  }
                }) as {
                  (key: string, value: any): void;
                  (updates: Record<string, any>): void;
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

export default AssetDisposalListPage;