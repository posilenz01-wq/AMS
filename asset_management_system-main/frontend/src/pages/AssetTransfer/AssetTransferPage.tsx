import { Alert, Button, Tooltip } from '@mui/material';
import {
  Add as AddIcon,
  FilterList as FilterListIcon,
} from '@mui/icons-material';
import React, { useEffect, useMemo } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate, useLocation } from 'react-router-dom';
import { PermissionButton } from '@/components/common/PermissionButton/PermissionButton';
import SimpleTransferList from '../../components/assetTransfer/SimpleTransferList';
import {
  fetchTransferRequests,
  selectError,
  selectLoading,
  selectTransferRequests,
  selectPagination,
} from '../../store/slices/assetTransferSlice';
import { AppDispatch } from '../../store/store';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { hasActiveFilters } from '@/utils/helpers';

interface ErrorResponse {
  status?: number;
  code?: string;
  message?: string;
}

const AssetTransferPage: React.FC = () => {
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
  } = useCompletePaginationNavigation(navigate, '/asset-transfer');

  const transferRequests = useSelector(selectTransferRequests);
  const loading = useSelector(selectLoading);
  const error = useSelector(selectError);
  const pagination = useSelector(selectPagination);
  const totalCount = pagination?.totalCount ?? 0;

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
        if (
          filters['transfer_request__created_at__gte'] !== from ||
          filters['transfer_request__created_at__lte'] !== today
        ) {
          handleFilterChange({
            'transfer_request__created_at__gte': from,
            'transfer_request__created_at__lte': today,
          });
        }
        break;
      }
      case 'today':
        if (
          filters['transfer_request__created_at__gte'] !== today ||
          filters['transfer_request__created_at__lte'] !== today
        ) {
          handleFilterChange({
            'transfer_request__created_at__gte': today,
            'transfer_request__created_at__lte': today,
          });
        }
        break;
      case 'this_week': {
        const firstDay = new Date(now);
        firstDay.setDate(now.getDate() - now.getDay());
        const weekStart = firstDay.toISOString().split('T')[0];
        if (
          filters['transfer_request__created_at__gte'] !== weekStart ||
          filters['transfer_request__created_at__lte'] !== today
        ) {
          handleFilterChange({
            'transfer_request__created_at__gte': weekStart,
            'transfer_request__created_at__lte': today,
          });
        }
        break;
      }
      case 'this_year': {
        const from = new Date(now.getFullYear(), 0, 1).toISOString().split('T')[0];
        if (
          filters['transfer_request__created_at__gte'] !== from ||
          filters['transfer_request__created_at__lte'] !== today
        ) {
          handleFilterChange({
            'transfer_request__created_at__gte': from,
            'transfer_request__created_at__lte': today,
          });
        }
        break;
      }
    }
  }, [location.search, filters, handleFilterChange]);

  // ── queryParams — same pattern as AssetDisposalListPage ───────────────────
  // useMemo ensures stable object reference — only changes when values change.
  // Sorting is fully dynamic via sortKey from schema (no hardcoded orderingMap).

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

    // Sorting is driven by schema sort_key — passed directly as ordering
    if (sortKey) {
      apiParams.ordering = sortDirection === 'desc' ? `-${sortKey}` : sortKey;
    }

    return apiParams;
  }, [page, rowsPerPage, searchTerm, filters, sortKey, sortDirection]);

  useEffect(() => {
    dispatch(fetchTransferRequests(queryParams));
  }, [dispatch, queryParams]);

  // Refetch when returning from create/edit with ?refresh=true
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (params.get('refresh') === 'true') {
      const newUrl = new URL(window.location.href);
      newUrl.searchParams.delete('refresh');
      window.history.replaceState({}, '', newUrl.toString());
      dispatch(fetchTransferRequests(queryParams));
    }
  }, [location.search, dispatch, queryParams]);

  const handleViewDetails = (id: string) => {
    toDetail(id);
  };

  /* ===================== UI ===================== */

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Asset Transfer</h3>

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
            <div className="inlineFormContainer">
              <PermissionButton
                module="asset_transfer"
                permissionAction="add"
                variant="contained"
                color="primary"
                startIcon={<AddIcon />}
                onClick={() => toNew()}
                sx={{ mr: 2 }}
              >
                Add Transfer
              </PermissionButton>

              <Tooltip title="Under RFID development">
                <span>
                  <PermissionButton
                    module="asset_transfer"
                    permissionAction="add"
                    variant="outlined"
                    color="primary"
                    disabled
                  >
                    Bulk Transfer
                  </PermissionButton>
                </span>
              </Tooltip>
            </div>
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
            <SimpleTransferList
              transfers={transferRequests || []}
              pagination={{ totalCount }}
              onViewDetails={handleViewDetails}
              loading={loading}
              page={page}
              rowsPerPage={rowsPerPage}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
              sortKey={sortKey}
              sortDirection={sortDirection}
              onSortChange={handleSortChange}
              filterValues={filters}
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
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default AssetTransferPage;