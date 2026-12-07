import api from './api';
import { ApiEndpoints } from './ApiUrls';
import { AxiosResponse } from 'axios';
import { DashboardConfig } from './dashboardService';

// Types
export interface DashboardSummaryData {
  last_updated: string;
  chart_data: Partial<ChartData>;
}

export interface ChartData {
  asset_summary: AssetSummary;
  transfer_summary: TransferSummary;
  disposal_summary: DisposalSummary;
  workflow_summary: WorkflowSummary;
  audit_summary: AuditSummary;
  activity_summary: ActivitySummary;
}

export interface AssetSummary {
  total_assets: number;
  assets_created_this_month: number;
}

export interface TransferSummary {
  total_transfers_this_month: number;
  pending_transfers: number;
}

export interface DisposalSummary {
  total_disposals_this_month: number;
  pending_disposals: number;
}

export interface WorkflowSummary {
  approved_this_month: number;
  pending_approvals: number;
}

export interface AuditSummary {
  total_audits_this_month: number;
  pending_audits: number;
}

export interface ActivitySummary {
  pending_activities: number;
}


export interface DashboardFilters {
  company_id?: string;
  department_id?: string;
}

// Dashboard Metrics Service
class DashboardMetricsService {
  // Get dashboard configuration
  getDashboardConfig(): Promise<AxiosResponse<DashboardConfig>> {
    return api.get(ApiEndpoints.dashboard.config);
  }

  // Get dashboard summary metrics
  getDashboardSummary(filters?: DashboardFilters): Promise<AxiosResponse<DashboardSummaryData>> {
    const url = ApiEndpoints.dashboard.summary;

    const request = filters
      ? api.get(`${url}?${new URLSearchParams(filters as any).toString()}`)
      : api.get(url);

    return request.then((response) => {
      return {
        ...response,
        data: {
          last_updated: response.data.last_updated,
          chart_data: response.data.chart_data
        }
      };
    });
  }
}

export default new DashboardMetricsService();