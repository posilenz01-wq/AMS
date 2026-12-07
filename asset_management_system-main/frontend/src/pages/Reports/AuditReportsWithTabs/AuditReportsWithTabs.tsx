import React, { useEffect, useState } from 'react';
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
  Tabs,
  Tab,
} from '@mui/material';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
import { Link } from 'react-router-dom';

import ReportCard from '@/components/reports/ReportCard';
import AuditReportFilters from '@/components/reports/AuditReportFilters';
import AuditRequestReportFilters from '@/components/reports/AuditRequestReportFilters/AuditRequestReportFilters';
import reportService, {
  AuditReportFilter,
  AuditRequestReportFilter,
} from '@/services/reportService';
import { DataTable } from '@/components/reports/DataVisualization';
import { Column } from '@/components/reports/DataVisualization/DataTable';

const DEFAULT_PAGE_SIZE = 10;

/* =========================
   TYPES
========================= */

interface ReportData {
  reportType: string;
  title: string;
  description: string;
  chartType: string;

  data: Record<string, any>[];

  page: number;
  rowsPerPage: number;
  totalCount: number;

  isLoading: boolean;
  error: string | null;
}

/* =========================
   TAB PANEL
========================= */

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel = ({ children, value, index }: TabPanelProps) => {
  if (value !== index) return null;
  return <Box sx={{ pt: 3 }}>{children}</Box>;
};

/* =========================
   COMPONENT
========================= */

const AuditReportsWithTabs: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);

  /* ---------- STATE ---------- */

  const [assetReport, setAssetReport] = useState<ReportData>({
    reportType: 'report_audit_asset_v1',
    title: 'Audit Asset Report',
    description:
      'Report showing all assets under audit requests including extra assets captured during audit',
    chartType: 'table',
    data: [],
    page: 1,
    rowsPerPage: DEFAULT_PAGE_SIZE,
    totalCount: 0,
    isLoading: false,
    error: null,
  });

  const [requestReport, setRequestReport] = useState<ReportData>({
    reportType: 'report_audit_request',
    title: 'Audit Request Report',
    description: 'Report showing the outcome of audit requests as a whole',
    chartType: 'table',
    data: [],
    page: 1,
    rowsPerPage: DEFAULT_PAGE_SIZE,
    totalCount: 0,
    isLoading: false,
    error: null,
  });

  const [assetFilters, setAssetFilters] = useState<AuditReportFilter>({});
  const [requestFilters, setRequestFilters] =
    useState<AuditRequestReportFilter>({});

  /* =========================
     FETCH FUNCTIONS
  ========================= */

  const fetchAssetReport = async (
    page = 1,
    rowsPerPage = DEFAULT_PAGE_SIZE
  ) => {
    try {
      setAssetReport((p) => ({ ...p, isLoading: true }));

      const response = await reportService.getAuditAssetReport({
        ...assetFilters,
        page,
        limit: rowsPerPage,
      });

      setAssetReport((p) => ({
        ...p,
        data: response.results || [],
        totalCount: response.count || 0,
        page,
        rowsPerPage,
        isLoading: false,
        error: null,
      }));
    } catch (err) {
      setAssetReport((p) => ({
        ...p,
        isLoading: false,
        error: 'Failed to load asset audit report',
      }));
    }
  };

  const fetchRequestReport = async (
    page = 1,
    rowsPerPage = DEFAULT_PAGE_SIZE
  ) => {
    try {
      setRequestReport((p) => ({ ...p, isLoading: true }));

      const response = await reportService.getAuditRequestReport({
        ...requestFilters,
        page,
        limit: rowsPerPage,
      });

      setRequestReport((p) => ({
        ...p,
        data: response.results || [],
        totalCount: response.count || 0,
        page,
        rowsPerPage,
        isLoading: false,
        error: null,
      }));
    } catch (err) {
      setRequestReport((p) => ({
        ...p,
        isLoading: false,
        error: 'Failed to load request audit report',
      }));
    }
  };

  /* =========================
     EFFECTS
  ========================= */

  useEffect(() => {
    if (tabValue === 0) {
      fetchAssetReport(1);
    }
  }, [assetFilters, tabValue]);

  useEffect(() => {
    if (tabValue === 1) {
      fetchRequestReport(1);
    }
  }, [requestFilters, tabValue]);

  /* =========================
     TABLE RENDER
  ========================= */

  const renderTable = (
    report: ReportData,
    onPageChange: (page: number) => void,
    onRowsPerPageChange: (size: number) => void
  ) => {
    if (!report.data.length) {
      return (
        <Alert severity="info" sx={{ my: 2 }}>
          No data available for the selected filters.
        </Alert>
      );
    }

    const columns: Column[] = Object.keys(report.data[0]).map((key) => ({
      id: key,
      label: key.replace(/_/g, ' ').toUpperCase(),
      align: 'left',
    }));

    return (
      <DataTable
        title={report.title}
        columns={columns}
        data={report.data}
        height={500}
        page={report.page}
        rowsPerPage={report.rowsPerPage}
        totalCount={report.totalCount}
        onPageChange={onPageChange}
        onRowsPerPageChange={onRowsPerPageChange}
      />
    );
  };

  /* =========================
     UI
  ========================= */

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 8 }}>
      <Breadcrumbs sx={{ mb: 3 }}>
        <MuiLink component={Link} to="/reports" color="inherit">
          Reports
        </MuiLink>
        <Typography color="text.primary">Audit Reports</Typography>
      </Breadcrumbs>

      <Paper sx={{ p: 3, mb: 3 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
          <IconButton component={Link} to="/reports">
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h4" sx={{ ml: 1 }}>
            Audit Reports
          </Typography>
        </Box>
        <Divider />
      </Paper>

      <Tabs value={tabValue} onChange={(_, v) => setTabValue(v)}>
        <Tab label="Asset Level" />
        <Tab label="Request Level" />
      </Tabs>

      {/* ASSET LEVEL */}
      <TabPanel value={tabValue} index={0}>
        <AuditReportFilters onFilterChange={setAssetFilters} />

        <ReportCard
          reportType={assetReport.reportType}
          title={assetReport.title}
          description={assetReport.description}
          data={assetReport.data}
          chartType="table"
          timestamp={new Date().toISOString()}
          filters={assetFilters}
          onRefresh={() =>
            fetchAssetReport(assetReport.page, assetReport.rowsPerPage)
          }
        >
          {assetReport.isLoading ? (
            <CircularProgress />
          ) : assetReport.error ? (
            <Alert severity="error">{assetReport.error}</Alert>
          ) : (
            renderTable(
              assetReport,
              (p) => fetchAssetReport(p, assetReport.rowsPerPage),
              (s) => fetchAssetReport(1, s)
            )
          )}
        </ReportCard>
      </TabPanel>

      {/* REQUEST LEVEL */}
      <TabPanel value={tabValue} index={1}>
        <AuditRequestReportFilters onFilterChange={setRequestFilters} />

        <ReportCard
          reportType={requestReport.reportType}
          title={requestReport.title}
          description={requestReport.description}
          data={requestReport.data}
          chartType="table"
          timestamp={new Date().toISOString()}
          filters={requestFilters}
          onRefresh={() =>
            fetchRequestReport(requestReport.page, requestReport.rowsPerPage)
          }
        >
          {requestReport.isLoading ? (
            <CircularProgress />
          ) : requestReport.error ? (
            <Alert severity="error">{requestReport.error}</Alert>
          ) : (
            renderTable(
              requestReport,
              (p) => fetchRequestReport(p, requestReport.rowsPerPage),
              (s) => fetchRequestReport(1, s)
            )
          )}
        </ReportCard>
      </TabPanel>
    </Container>
  );
};

export default AuditReportsWithTabs;