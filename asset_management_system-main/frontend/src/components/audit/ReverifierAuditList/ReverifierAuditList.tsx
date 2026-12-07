import React, { useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Alert,
  Box,
  Button,
  LinearProgress,
  Tooltip,
  Typography,
} from '@mui/material';
import {
  FilterList as FilterListIcon,
  RateReview as ReviewIcon,
} from '@mui/icons-material';
import { ColumnDef } from '@tanstack/react-table';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { hasActiveFilters } from '@/utils/helpers';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import auditService from '../../../services/auditService';
import type { AuditRequest } from '../../../types/audit.types';

interface AuditRequestWithProgress extends AuditRequest {
  verified_assets?: number;
  pending_assets?: number;
  total_assets?: number;
}

const ReverifierAuditList: React.FC = () => {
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
    toDetailCustom,
  } = useCompletePaginationNavigation(navigate, '/audit/reverifier');

  const queryParams = useMemo(() => {
    const apiParams: Record<string, unknown> = {
      page: page + 1,
      limit: rowsPerPage,
      cf: 'true',
      audit_type: 'aided',
      statuses: 'pending_reverifier',
    };

    if (searchTerm) apiParams.search = searchTerm;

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

  const fetchAuditRequests = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await auditService.getAuditRequests(queryParams);
      setAuditRequests(response.results);
      setTotalCount(response.count || 0);
    } catch (err) {
      console.error('Error fetching reverifier audit requests:', err);
      setError('Failed to fetch reverifier audit requests. Please try again.');
    } finally {
      setLoading(false);
    }
  }, [queryParams]);

  useEffect(() => {
    fetchAuditRequests();
  }, [fetchAuditRequests]);

  const hasFilters = useMemo(() => hasActiveFilters(filters), [filters]);

  // ── Navigate to reverify detail page ────────────────────────────────────────
  const handleReviewAudit = (auditId: string) => {
    toDetailCustom(auditId, `/audit/${auditId}/reverify`);
  };

  // ── Progress column ──────────────────────────────────────────────────────────
  const extraColumns = useMemo<ColumnDef<AuditRequest>[]>(() => [
    {
      id: 'progress',
      header: 'Progress',
      size: 220,
      minSize: 160,
      enableResizing: true,
      cell: ({ row }: { row: { original: AuditRequest } }) => {
        const a = row.original as AuditRequestWithProgress;
        const verified = a.verified_assets ?? 0;
        const pending  = a.pending_assets  ?? 0;
        const total    = a.total_assets    ?? (verified + pending);
        const percent  = total > 0 ? Math.round((verified / total) * 100) : 0;
        return (
          <Box sx={{ minWidth: 160 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
              <LinearProgress
                variant="determinate"
                value={percent}
                sx={{
                  flex: 1, height: 6, borderRadius: 3,
                  backgroundColor: '#e0f2f1',
                  '& .MuiLinearProgress-bar': { backgroundColor: 'primary.main', borderRadius: 3 },
                }}
              />
              <Typography variant="caption" sx={{ whiteSpace: 'nowrap', fontWeight: 600, minWidth: 32 }}>
                {percent}%
              </Typography>
            </Box>
            <Typography variant="caption" color="text.secondary">
              {verified} verified, {pending} pending (out of {total})
            </Typography>
          </Box>
        );
      },
    },
  ], []);

  // ── Row actions — single Review button ──────────────────────────────────────
  const renderRowActions = React.useCallback((row: AuditRequest) => (
    <Tooltip title="Review Audit">
      <Button
        variant="contained"
        size="small"
        color="primary"
        startIcon={<ReviewIcon />}
        onClick={(e) => {
          e.stopPropagation();
          handleReviewAudit(row.id);
        }}
      >
        Review
      </Button>
    </Tooltip>
  ), [toDetailCustom]);

  return (
    <div className="appGridContainer">
      <div className="gridHeader">
        <div className="gridHeadLeft">
          <div className="inlineFormContainer">
            <Button
              variant="outlined"
              color="primary"
              size="small"
              sx={{ height: 40 }}
              startIcon={<FilterListIcon />}
              onClick={clearFilters}
              disabled={!hasFilters}
            >
              Clear Filters
            </Button>
          </div>
        </div>
        <div className="gridHeadRight" />
      </div>
      <div className="gridWrapper">
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}
        <TanStackTableViewWithSchema
          data={auditRequests}
          entity="reverifier_audit"
          enableAPIConfig={true}
          onFilterChange={handleFilterChange}
          filterValues={filters}
          loading={loading}
          emptyMessage="No reverifier audits found"
          rowKey={(row) => (row as AuditRequest).id}
          sortKey={sortKey}
          sortDirection={sortDirection}
          onSortChange={handleSortChange}
          page={page}
          rowsPerPage={rowsPerPage}
          totalCount={totalCount}
          rowsPerPageOptions={PAGE_SIZE_OPTIONS}
          onPageChange={handlePageChange}
          onRowsPerPageChange={handleRowsPerPageChange}
          permissionModule="audit"
          fallbackHeaders={[]}
          extraColumns={extraColumns}
          renderRowActions={renderRowActions}
        />
      </div>
    </div>
  );
};

export default ReverifierAuditList;