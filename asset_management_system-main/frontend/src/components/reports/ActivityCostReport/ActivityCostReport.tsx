import React, { useState, useEffect } from 'react';
import {
  Container,
  Typography,
  Box,
  Paper,
  Divider,
  CircularProgress,
  Alert,
  IconButton,
  Breadcrumbs,
  Link as MuiLink,
} from '@mui/material';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
import { Link } from 'react-router-dom';

import ReportCard from '@/components/reports/ReportCard';
import ActivityCostReportFilters from '../ActivityCostReportFilters';
import { ActivityCostReportFilter } from '@/services/reportService';
import reportService from '@/services/reportService';
import DataTable from '@/components/reports/DataVisualization/DataTable';
import { Column } from '@/components/reports/DataVisualization/DataTable';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';

/** API response shape (DRF pagination) */
interface PaginatedResponse {
  count: number;
  results: Record<string, any>[];
}

const ActivityCostReport: React.FC = () => {
  const [filters, setFilters] = useState<ActivityCostReportFilter>({});

  /** Pagination state (SERVER-SIDE) */
  const [page, setPage] = useState(1);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);

  /** Data state */
  const [data, setData] = useState<Record<string, any>[]>([]);
  const [totalCount, setTotalCount] = useState(0);

  /** UI state */
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  /** Fetch report data */
  const fetchReportData = async () => {
    try {
      setLoading(true);
      setError(null);

      const response: PaginatedResponse =
        await reportService.getActivityCostReport({
          ...filters,
          page,
          limit: rowsPerPage,
        });

      setData(response.results || []);
      setTotalCount(response.count || 0);
    } catch (err) {
      console.error('Error fetching activity cost report:', err);
      setError('Failed to load report data. Please try again later.');
    } finally {
      setLoading(false);
    }
  };

  /** Fetch on dependency change */
  useEffect(() => {
    fetchReportData();
  }, [filters, page, rowsPerPage]);

  /** Filter change */
  const handleFilterChange = (newFilters: ActivityCostReportFilter) => {
    setPage(1); // reset page on filter change
    setFilters(newFilters);
  };

  /** Pagination handlers */
  const handlePageChange = (newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (newSize: number) => {
    setRowsPerPage(newSize);
    setPage(1);
  };

  /** Build columns dynamically */
  const columns: Column[] =
    data.length > 0
      ? Object.keys(data[0]).map((key) => ({
          id: key,
          label: key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
          align: 'left',
        }))
      : [];

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 8 }}>
      {/* Breadcrumbs */}
      <Box sx={{ mb: 3 }}>
        <Breadcrumbs>
          <MuiLink component={Link} to="/reports" color="inherit">
            Reports
          </MuiLink>
          <Typography color="text.primary">Activity Cost Report</Typography>
        </Breadcrumbs>
      </Box>

      {/* Header */}
      <Paper elevation={0} sx={{ p: 3, borderRadius: 2, mb: 3 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
          <IconButton component={Link} to="/reports" sx={{ mr: 1 }}>
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h4">Activity Cost Report</Typography>
        </Box>
        <Typography variant="body1" color="text.secondary">
          Analyze activity-wise asset cost details with pagination support.
        </Typography>
        <Divider sx={{ my: 2 }} />
        {/* Filters */}
        <ActivityCostReportFilters onFilterChange={handleFilterChange} />
      </Paper>

      {/* Report Content */}
      <Box sx={{ mt: 2 }}>
        <ReportCard
          reportType="activity_cost_report"
          title="Activity Cost Report"
          description="Report showing activity-wise asset cost details"
          data={data}
          chartType="table"
          timestamp={new Date().toISOString()}
          filters={filters}
          onRefresh={fetchReportData}
        >
          {loading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
              <CircularProgress />
            </Box>
          ) : error ? (
            <Alert severity="error">{error}</Alert>
          ) : (
            <DataTable
              title="Activity Cost Report"
              columns={columns}
              data={data}
              height={500}
              showPagination
              page={page}
              rowsPerPage={rowsPerPage}
              totalCount={totalCount}
              onPageChange={handlePageChange}
              onRowsPerPageChange={handleRowsPerPageChange}
            />
          )}
        </ReportCard>
      </Box>
    </Container>
  );
};

export default ActivityCostReport;