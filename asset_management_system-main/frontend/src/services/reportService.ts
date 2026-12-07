import axios from '../config/axiosConfig';
import { ApiEndpoints } from './ApiUrls';

// Types
export interface ReportCategory {
  id: string;
  name: string;
  description: string;
  icon: string;
}

export interface ReportType {
  id: string;
  name: string;
  description: string;
  category: string;
  chart_type: string;
  fields: string[];
}

export interface ReportData {
  report_type: string;
  title: string;
  description: string;
  chart_type: string;
  data: Record<string, unknown>[];
  timestamp: string;
  filters?: {
    start_date: string;
    end_date: string;
    location_id?: string;
    department_id?: string;
    time_period?: string;
  };
}

export interface ReportFilter {
  start_date: string;
  end_date: string;
  locations?: string;
  departments?: string;
  time_period?: string;
}

export interface AuditReportFilter {
  audit_id?: string;
  audit_name?: string;
  audit_type?: string;
  audited_by?: string;
  audited_date_start?: string;
  audited_date_end?: string;
  asset_code?: string;
  asset_name?: string;
  asset_categories?: string;
  locations?: string;
  outcome?: string;
}

export interface AuditRequestReportFilter {
  audit_id?: string;
  audit_name?: string;
  audit_type?: string;
  audit_user?: string;
  reverifier?: string;
  outcome?: string;
  start_date?: string;
  end_date?: string;
}

export interface ActivityCostReportFilter {
  schedule_id?: string;
  schedule_name?: string;
  activity_id?: string;
  activity_type_id?: string;
  asset_id?: string;
  asset_name?: string;
  completion_date_start?: string;
  completion_date_end?: string;
}

export interface ActivitySLAReportFilter {
  schedule_id?: string;
  activity_id?: string;
  asset_id?: string;
  activity_type?: string;
  start_date?: string;
  end_date?: string;
}

// API Service
const reportService = {
  // Get all report categories
  getReportCategories: async () => {
    try {
      const response = await axios.get(ApiEndpoints.reports.categories);
      return response.data;
    } catch (error) {
      console.error('Error fetching report categories:', error);
      throw error;
    }
  },

  // Get asset transfer report types
  getAssetTransferReportTypes: async () => {
    try {
      const response = await axios.get(ApiEndpoints.reports.assetTransferTypes);
      return response.data;
    } catch (error) {
      console.error('Error fetching asset transfer report types:', error);
      throw error;
    }
  },

  // Get asset disposal report types
  getAssetDisposalReportTypes: async () => {
    try {
      const response = await axios.get(ApiEndpoints.reports.assetDisposalTypes);
      return response.data;
    } catch (error) {
      console.error('Error fetching asset disposal report types:', error);
      throw error;
    }
  },

  // Get report data for a specific asset transfer report type
  getReportData: async (reportType: string, filters?: Record<string, any>) => {
    try {
      const response = await axios.get(
        ApiEndpoints.reports.reportData(reportType),
        { params: filters }
      );
      return response.data;
    } catch (error) {
      console.error(`Error fetching report data for ${reportType}:`, error);
      throw error;
    }
  },

  // Get report data for a specific asset disposal report type
  getDisposalReportData: async (reportType: string, filters?: ReportFilter) => {
    try {
      const response = await axios.get(
        ApiEndpoints.reports.assetDisposalData(reportType),
        { params: filters }
      );
      return response.data;
    } catch (error) {
      console.error(`Error fetching disposal report data for ${reportType}:`, error);
      throw error;
    }
  },

  // =======================================
  // EXPORT REPORT (PDF + EXCEL + CSV)
  // =======================================
  exportReport: async (
    reportType: string,
    export_format: string,
    filters?: Record<string, any>
  ) => {
    try {
      const response = await axios.get(
        ApiEndpoints.reports.exportReport(reportType),
        { params: { ...filters, export_format } }
      );

      // backend returns { task_id, message }
      return response.data;
    } catch (error) {
      console.error(`Error export Report ${reportType}:`, error);
      throw error;
    }
  },

  // Poll the status of a previously dispatched export task via the generic
  // Celery task-status endpoint (apps.core.views.CeleryTaskStatusAPIView),
  // adapting its raw Celery state ('PENDING'/'STARTED'/'RETRY'/'SUCCESS'/'FAILURE')
  // into the shape the report-export UI polls on.
  // Returns { status: 'PROCESSING' | 'COMPLETED' | 'FAILED', document?, error? }
  getExportStatus: async (taskId: string) => {
    try {
      const response = await axios.get(ApiEndpoints.tasks.status(taskId));
      const { status: celeryStatus, result, error } = response.data;

      if (celeryStatus === 'FAILURE') {
        return { status: 'FAILED', error };
      }
      if (celeryStatus !== 'SUCCESS') {
        return { status: 'PROCESSING' };
      }
      // generic_report_export_task returns { status: 'SUCCESS', document } on success.
      return { status: 'COMPLETED', document: result?.document };
    } catch (error) {
      console.error(`Error fetching export status for task ${taskId}:`, error);
      throw error;
    }
  },

  // Get transfer status report data
  getTransferStatusReport: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_status', filters);
  },

  // Get transfer by location report data
  getTransferByLocationReport: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_by_location', filters);
  },

  // Get transfer by department report data
  getTransferByDepartmentReport: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_by_department', filters);
  },

  // Get transfer by reason report data
  getTransferByReasonReport: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_by_reason', filters);
  },

  // Get transfer cost report data
  getTransferCostReport: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_cost', filters);
  },

  // Get transfer timeline report data
  getTransferTimelineReport: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_timeline', filters);
  },

  // Get transfer KPIs
  getTransferKPIs: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_kpis', filters);
  },

  // Get transfer trends
  getTransferTrends: async (filters?: ReportFilter) => {
    return reportService.getReportData('transfer_trends', filters);
  },

  // Get disposal status report data
  getDisposalStatusReport: async (filters?: ReportFilter) => {
    return reportService.getDisposalReportData('disposal_status', filters);
  },

  // Get disposal by category report data
  getDisposalByCategoryReport: async (filters?: ReportFilter) => {
    return reportService.getDisposalReportData('disposal_by_category', filters);
  },

  // Get disposal by reason report data
  getDisposalByReasonReport: async (filters?: ReportFilter) => {
    return reportService.getDisposalReportData('disposal_by_reason', filters);
  },

  // Get disposal value comparison report data
  getDisposalValueComparisonReport: async (filters?: ReportFilter) => {
    return reportService.getDisposalReportData('disposal_value_comparison', filters);
  },

  // Get disposal timeline report data
  getDisposalTimelineReport: async (filters?: ReportFilter) => {
      return reportService.getDisposalReportData('disposal_timeline', filters);
  },

  // Get asset live report types
  getAssetLiveReportTypes: async () => {
      try {
          const response = await axios.get(ApiEndpoints.reports.assetLiveTypes);
          return response.data;
      } catch (error) {
          console.error('Error fetching asset live report types:', error);
          throw error;
      }
  },

  // Get report data for a specific asset live report type
  getLiveReportData: async (reportType: string, filters?: ReportFilter) => {
      try {
          const response = await axios.get(
              ApiEndpoints.reports.assetLiveData(reportType),
              { params: filters }
          );
          return response.data;
      } catch (error) {
          console.error(`Error fetching live report data for ${reportType}:`, error);
          throw error;
      }
  },

  // Get live assets report data
  getLiveAssetsReport: async (filters?: ReportFilter) => {
      return reportService.getLiveReportData('live_assets', filters);
  },

  
  // Get asset tagging report types
  getAssetTaggingReportTypes: async () => {
      try {
          const response = await axios.get(ApiEndpoints.reports.assetTaggingTypes);
          return response.data;
      } catch (error) {
          console.error('Error fetching asset tagging report types:', error);
          throw error;
      }
  },

  // Get report data for a specific asset tagging report type
  getTaggingReportData: async (reportType: string, filters?: ReportFilter) => {
    try {
        const response = await axios.get(
            ApiEndpoints.reports.assetTaggingData(reportType),
            { params: filters }
        );
        return response.data;
    } catch (error) {
        console.error(`Error fetching tagging report data for ${reportType}:`, error);
        throw error;
    }
  },

  // Get asset tagging report data
  getAssetTaggingReportData: async (filters?: ReportFilter) => {
    return reportService.getTaggingReportData('asset_tagging', filters);
  },


  // Get asset valuation report types
  getAssetValuationReportTypes: async () => {
      try {
          const response = await axios.get(ApiEndpoints.reports.assetValuationTypes);
          return response.data;
      } catch (error) {
          console.error('Error fetching asset valuation report types:', error);
          throw error;
      }
  },



  // Get report data for a specific asset valuation report type
  getValuationReportData: async (reportType: string, filters?: ReportFilter) => {
    try {
        const response = await axios.get(
            ApiEndpoints.reports.assetValuationData(reportType),
            { params: filters }
        );
        return response.data;
    } catch (error) {
        console.error(`Error fetching valuation report data for ${reportType}:`, error);
        throw error;
    }
  },

  // Get asset valuation report data
  getAssetValuationReportData: async (filters?: ReportFilter) => {
    return reportService.getValuationReportData('asset_valuation', filters);
  },


  // Get asset utilization report types
  getAssetUtilizationReportTypes: async () => {
      try {
          const response = await axios.get(ApiEndpoints.reports.assetUtilizationTypes);
          return response.data;
      } catch (error) {
          console.error('Error fetching asset utilization report types:', error);
          throw error;
      }
  },


  // Get report data for a specific asset utilization report type
  getUtilizationReportData: async (reportType: string, filters?: ReportFilter) => {
      try {
          const response = await axios.get(
              ApiEndpoints.reports.assetUtilizationData(reportType),
              { params: filters }
          );
          return response.data;
      } catch (error) {
          console.error(`Error fetching utilization report data for ${reportType}:`, error);
          throw error;
      }
  },

  // Get asset utilization report data
  getAssetUtilizationReport: async (filters?: ReportFilter) => {
    return reportService.getUtilizationReportData('asset_utilization', filters);
  },

  

  // Get audit report data
  getAuditReportData: async (reportType: string, filters?: AuditReportFilter) => {
    try {
      const response = await axios.get(
        ApiEndpoints.reports.auditData(reportType),
        { params: filters }
      );
      return response.data;
    } catch (error) {
      console.error(`Error fetching audit report data for ${reportType}:`, error);
      throw error;
    }
  },


  // Get audit asset report data
  getAuditAssetReport: async (filters?: AuditReportFilter) => {
    return reportService.getAuditReportData('audit_asset_report', filters);
  },

  // Get audit request report data
  getAuditRequestReport: async (filters?: AuditRequestReportFilter) => {
    return reportService.getAuditReportData('audit_request_report', filters);
  },

  // Get activity cost report data
  getActivityCostReport: async (filters?: ActivityCostReportFilter) => {
    try {
      const response = await axios.get(
        ApiEndpoints.reports.activityCostData,
        { params: filters }
      );
      return response.data;
    } catch (error) {
      console.error('Error fetching activity cost report data:', error);
      throw error;
    }
  },

  // Get activity SLA compliance report data
  getActivitySLAReport: async (filters?: ActivitySLAReportFilter) => {
    try {
      const response = await axios.get(
        ApiEndpoints.reports.activitySLAData,
        { params: filters }
      );
      return response.data;
    } catch (error) {
      console.error('Error fetching activity SLA compliance report data:', error);
      throw error;
    }
  },

};

export default reportService;
