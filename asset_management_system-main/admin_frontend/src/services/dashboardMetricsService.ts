import { AxiosResponse } from 'axios';
import api from './api';
import { ApiEndpoints } from './ApiUrls';

// Custom response type to mimic AxiosResponse
interface ApiResponse<T> {
  data: T;
  status: number;
  statusText: string;
  headers: Record<string, string>;
  config: any;
}

// Types
export interface DashboardSummaryData {
  total_organizations: number;
  active_organizations: number;
  pending_provisioning_organizations: number;
  provisioning_organizations: number;
  inactive_organizations: number;
  organizations_by_status: {
    pending: number;
    in_progress: number;
    completed: number;
    failed: number;
    archived: number;
  };
  total_admin_users: number;
}


export interface DashboardFilters {
  company_id?: string;
  department_id?: string;
}

// Static dashboard summary data
const staticDashboardSummary: DashboardSummaryData = {
  chartType: 'dashboardSummary',
  lastUpdated: new Date().toISOString(),
  data: {
    assetSummary: {
      totalAssets: 190,
      assetsCreatedThisMonth: 25
    },
    transferSummary: {
      totalTransfersThisMonth: 35,
      pendingTransfers: 12
    },
    disposalSummary: {
      totalDisposalsThisMonth: 15,
      pendingDisposals: 5
    },
    workflowSummary: {
      approvedThisMonth: 45,
      pendingApprovals: 18
    },
    auditSummary: {
      totalAuditsThisMonth: 20,
      pendingAudits: 8
    },
    activitySummary: {
      pendingActivities: 22
    }
  }
};

// Dashboard Metrics Service with static data
class DashboardMetricsService {
  // Get dashboard summary metrics
  async getDashboardSummary(filters?: DashboardFilters): Promise<AxiosResponse<DashboardSummaryData>> {
    try {
      const response = await api.get<DashboardSummaryData>('dashboard/metrics/', { params: filters });
      console.log('Dashboard metrics response:', response);
      return response;
    } catch (error) {
      console.error('Error fetching dashboard summary:', error);
      throw error;
    }
  }
}

export default new DashboardMetricsService();