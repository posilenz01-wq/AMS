import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Container,
  Typography,
  Box,
  Paper,
  Divider,
  CircularProgress,
  Alert,
  IconButton,
  Button,
  Menu,
  MenuItem,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  FilterList as FilterListIcon,
  FileDownload as FileDownloadIcon,
  MoreVert as MoreVertIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';

import {
  TanStackTableViewWithSchema,
  type TanStackTableViewWithSchemaRef,
} from '@/components/common/Table';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { hasActiveFilters } from '@/utils/helpers';
import { useToast } from '@/components/common/Toast/ToastProvider';
import reportService from '@/services/reportService';

interface ReportData {
  data: Record<string, unknown>[];
  // Drives the table's `loading` prop (overlay + disabled filters).
  isLoading: boolean;
  // True while any request is in flight, including background filter fetches
  // that leave `isLoading` false so the open column filter stays usable.
  isFetching: boolean;
  error: string | null;
  totalCount: number;
}

interface Props {
  title: string;
  reportKey: string;
  route: string;
}

const GenericReportPage: React.FC<Props> = ({
  title,
  reportKey,
  route,
}) => {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [reportData, setReportData] = useState<ReportData>({
    data: [],
    isLoading: true,
    isFetching: true,
    error: null,
    totalCount: 0,
  });
  const [exportMenuAnchor, setExportMenuAnchor] = useState<null | HTMLElement>(
    null
  );
  const [isExporting, setIsExporting] = useState(false);
  const tableRef = useRef<TanStackTableViewWithSchemaRef>(null);
  const isMountedRef = useRef(true);

  useEffect(() => {
    // Reset on setup (not just rely on the useRef initial value) so
    // React 18 StrictMode's dev-only mount->cleanup->mount cycle doesn't
    // leave this permanently false after the simulated unmount.
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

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
  } = useCompletePaginationNavigation(navigate, route);

  // Fetch report data. A background fetch keeps the current rows and table
  // controls in place (no loading overlay), so an open column filter stays
  // usable while its results load.
  const latestRequestRef = useRef(0);
  const fetchReport = useCallback(
    async (
      pageNum: number,
      pageSize: number,
      background = false
    ) => {
      const requestId = ++latestRequestRef.current;
      try {
        setReportData((prev) => ({
          ...prev,
          // After an error the table was unmounted, so there is no open filter
          // to preserve: use the normal loading state rather than showing the
          // pre-error rows with no indicator.
          isLoading: !background || prev.error !== null,
          isFetching: true,
          // Clear any previous failure so the table (and its loading state)
          // comes back for this request instead of a stale error Alert.
          error: null,
        }));

        const res = await reportService.getReportData(reportKey, {
          ...filters,
          page: pageNum,
          limit: pageSize,
          cf: "true",
        });

        // Drop responses superseded by a newer request (fast typing/paging)
        if (requestId !== latestRequestRef.current) return;

        setReportData({
          data: res.results || [],
          totalCount: res.count || 0,
          isLoading: false,
          isFetching: false,
          error: null,
        });
      } catch {
        if (requestId !== latestRequestRef.current) return;

        setReportData((prev) => ({
          ...prev,
          isLoading: false,
          isFetching: false,
          error: 'Failed to load data',
        }));
      }
    },
    [reportKey, filters]
  );

  // Initial load, pagination and filter changes. fetchReport changes identity
  // when filters change, and filter changes already reset the URL to page 1,
  // so a single effect covers all three without duplicate requests.
  // Filter changes fetch in the background so the column filter stays open.
  // A reportKey change is never a background fetch: the previous report's
  // rows must not stay visible without a loading state.
  const lastFetchKeyRef = useRef<{ reportKey: string; filtersKey: string } | null>(
    null
  );
  useEffect(() => {
    const filtersKey = JSON.stringify(filters);
    const last = lastFetchKeyRef.current;
    const isFilterChange =
      last !== null &&
      last.reportKey === reportKey &&
      last.filtersKey !== filtersKey;
    lastFetchKeyRef.current = { reportKey, filtersKey };
    fetchReport(page + 1, rowsPerPage, isFilterChange);
  }, [page, rowsPerPage, filters, reportKey, fetchReport]);

  // Export tasks can take a while for large reports (e.g. Live Asset) — poll
  // the task-status endpoint instead of assuming it finished once dispatched.
  const EXPORT_POLL_INTERVAL_MS = 4000;
  const EXPORT_POLL_MAX_ATTEMPTS = 75; // ~5 minutes

  const pollExportStatus = useCallback(
    async (taskId: string, attempt = 0) => {
      if (!isMountedRef.current) return;

      try {
        const statusRes = await reportService.getExportStatus(taskId);

        if (statusRes.status === 'COMPLETED') {
          setIsExporting(false);
          // Don't auto-download here — a notification with the download
          // link is created server-side once the export finishes, and the
          // file should only be fetched when the user clicks that link.
          showToast('Report is ready — download it from Notifications', 'success');
          return;
        }

        if (statusRes.status === 'FAILED') {
          setIsExporting(false);
          showToast(statusRes.error || 'Report generation failed', 'error');
          return;
        }

        // Still PROCESSING.
        if (attempt >= EXPORT_POLL_MAX_ATTEMPTS) {
          setIsExporting(false);
          showToast(
            'Report is taking longer than expected — check Notifications shortly',
            'info'
          );
          return;
        }

        setTimeout(
          () => pollExportStatus(taskId, attempt + 1),
          EXPORT_POLL_INTERVAL_MS
        );
      } catch {
        if (!isMountedRef.current) return;
        setIsExporting(false);
        showToast('Unable to check export status', 'error');
      }
    },
    [showToast]
  );

  const handleExport = async (format: string) => {
    try {
      setIsExporting(true);

      // Get current view name from table ref
      const gridView = tableRef.current?.getGridView?.();
      const currentViewName = gridView?.current_view;

      const exportParams = {
        ...filters,
        ...(currentViewName && { view_name: currentViewName }),
      };

      const { task_id } = await reportService.exportReport(
        reportKey,
        format,
        exportParams
      );
      showToast(`${format.toUpperCase()} export started`, 'success');
      pollExportStatus(task_id);
    } catch {
      setIsExporting(false);
      showToast('Export failed', 'error');
    } finally {
      setExportMenuAnchor(null);
    }
  };

  const handleRefresh = () => {
    fetchReport(page + 1, rowsPerPage);
  };

  return (
    <Container maxWidth="lg" sx={{ mt: 4 }}>
      <Paper sx={{ px: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', py: 2 }}>
          <IconButton component={Link} to="/reports">
            <ArrowBackIcon color="primary" />
          </IconButton>
          <Typography variant="h4">{title}</Typography>
        </Box>

        <Divider sx={{ my: 2 }} />

        {/* Actions */}
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            mb: 2,
            px: 1,
          }}
        >
          <Button
            startIcon={<FilterListIcon />}
            variant="outlined"
            onClick={clearFilters}
            disabled={!hasActiveFilters(filters)}
          >
            Clear Filters
          </Button>

          <IconButton
            onClick={(e) => setExportMenuAnchor(e.currentTarget)}
            disabled={isExporting}
          >
            {isExporting ? <CircularProgress size={24} /> : <MoreVertIcon />}
          </IconButton>

          <Menu
            anchorEl={exportMenuAnchor}
            open={Boolean(exportMenuAnchor)}
            onClose={() => setExportMenuAnchor(null)}
          >
            <MenuItem onClick={handleRefresh}>
              <RefreshIcon sx={{ mr: 1 }} /> Refresh
            </MenuItem>
            <MenuItem
              onClick={() => handleExport('excel')}
              disabled={isExporting}
            >
              <FileDownloadIcon sx={{ mr: 1 }} />
              {isExporting ? 'Exporting...' : 'Export as Excel'}
            </MenuItem>
            <MenuItem
              onClick={() => handleExport('pdf')}
              disabled={isExporting}
            >
              <FileDownloadIcon sx={{ mr: 1 }} />
              {isExporting ? 'Exporting...' : 'Export as PDF'}
            </MenuItem>
          </Menu>
        </Box>

        {/* Table — kept mounted while loading (it shows its own overlay) so
            the open column search filter and its focus survive a search */}
        {reportData.error ? (
          <Alert severity="error">{reportData.error}</Alert>
        ) : (
          <TanStackTableViewWithSchema
            ref={tableRef}
            data={reportData.data}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSortChange={handleSortChange}
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={reportData.totalCount}
            rowsPerPageOptions={PAGE_SIZE_OPTIONS}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            loading={reportData.isLoading}
            entity={reportKey}
            enableAPIConfig
            onFilterChange={handleFilterChange as any}
            filterValues={filters}
            emptyMessage={
              // A background filter fetch from an empty result keeps
              // loading=false (so the filter stays usable); say it's loading
              // instead of flashing "no data" while the request runs.
              reportData.isFetching
                ? 'Loading...'
                : hasActiveFilters(filters)
                ? "No data available for this report for the applied filters"
                : "No available data found with configured headers"
            }
          />
        )}
      </Paper>
    </Container>
  );
};

export default GenericReportPage;
