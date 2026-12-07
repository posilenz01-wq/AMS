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
export interface DashboardConfig {
  allowedCharts: string[];
  refreshInterval: number;
  defaultLayout: string;
  userPreferences: {
    layout: string;
    visibleCharts: string[];
  };
}

export interface ChartDataPoint {
  label: string;
  value: number;
}

export interface DisposalMetricsSummary {
  totalCount: number;
  totalValue: number;
}

export interface DisposalMetricsReason {
  reason: string;
  count: number;
}

export interface TransferMetricsSummary {
  totalCount: number;
}

export interface TransferMetricsType {
  type: string;
  count: number;
}

export interface ChartData {
  chartType: string;
  lastUpdated: string;
  data: ChartDataPoint[] | {
    summary: DisposalMetricsSummary | TransferMetricsSummary;
    byReason?: DisposalMetricsReason[];
    byType?: TransferMetricsType[];
  };
}

// Static data for dashboard
const staticDashboardConfig: DashboardConfig = {
  allowedCharts: ['assetStatus', 'activitySLA', 'disposalMetrics', 'transferMetrics'],
  refreshInterval: 300,
  defaultLayout: 'grid',
  userPreferences: {
    layout: 'grid',
    visibleCharts: ['assetStatus', 'activitySLA', 'disposalMetrics', 'transferMetrics']
  }
};

// Static chart data
const staticChartData: Record<string, ChartData> = {
  assetStatus: {
    chartType: 'assetStatus',
    lastUpdated: new Date().toISOString(),
    data: [
      { label: 'Active', value: 120 },
      { label: 'In Maintenance', value: 30 },
      { label: 'Disposed', value: 15 },
      { label: 'In Transit', value: 25 }
    ]
  },
  assetCondition: {
    chartType: 'assetCondition',
    lastUpdated: new Date().toISOString(),
    data: [
      { label: 'Excellent', value: 85 },
      { label: 'Good', value: 65 },
      { label: 'Fair', value: 35 },
      { label: 'Poor', value: 10 }
    ]
  },
  assetLocation: {
    chartType: 'assetLocation',
    lastUpdated: new Date().toISOString(),
    data: [
      { label: 'Headquarters', value: 75 },
      { label: 'Branch Office A', value: 45 },
      { label: 'Branch Office B', value: 35 },
      { label: 'Warehouse', value: 35 }
    ]
  },
  assetCategory: {
    chartType: 'assetCategory',
    lastUpdated: new Date().toISOString(),
    data: [
      { label: 'IT Equipment', value: 95 },
      { label: 'Furniture', value: 65 },
      { label: 'Vehicles', value: 15 },
      { label: 'Machinery', value: 25 }
    ]
  },
  activitySLA: {
    chartType: 'activitySLA',
    lastUpdated: new Date().toISOString(),
    data: [
      { label: 'On Time', value: 85 },
      { label: 'Delayed', value: 15 },
      { label: 'Critical', value: 5 }
    ]
  },
  disposalMetrics: {
    chartType: 'disposalMetrics',
    lastUpdated: new Date().toISOString(),
    data: {
      summary: {
        totalCount: 45,
        totalValue: 25000
      },
      byReason: [
        { reason: 'End of Life', count: 20 },
        { reason: 'Damaged', count: 15 },
        { reason: 'Obsolete', count: 10 }
      ]
    }
  },
  transferMetrics: {
    chartType: 'transferMetrics',
    lastUpdated: new Date().toISOString(),
    data: {
      summary: {
        totalCount: 75
      },
      byType: [
        { type: 'Department Transfer', count: 35 },
        { type: 'Location Transfer', count: 25 },
        { type: 'User Transfer', count: 15 }
      ]
    }
  }
};

// Dashboard Service with static data
class DashboardService {
  // Get dashboard configuration
  getDashboardConfig(): Promise<ApiResponse<DashboardConfig>> {
    // Return static data with a Promise to mimic API response
    return new Promise((resolve) => {
      setTimeout(() => {
        resolve({
          data: staticDashboardConfig,
          status: 200,
          statusText: 'OK',
          headers: {},
          config: {} as any
        });
      }, 500); // Simulate network delay
    });
  }

  // Get chart data
  getChartData(chartType: string, filters?: Record<string, string | number | boolean>): Promise<ApiResponse<ChartData>> {
    // Return static data with a Promise to mimic API response
    return new Promise((resolve, reject) => {
      setTimeout(() => {
        const chartData = staticChartData[chartType];
        if (chartData) {
          resolve({
            data: chartData,
            status: 200,
            statusText: 'OK',
            headers: {},
            config: {} as any
          });
        } else {
          reject({
            response: {
              status: 404,
              data: { message: `Chart type ${chartType} not found` }
            }
          });
        }
      }, 500); // Simulate network delay
    });
  }

  // Export chart (mock implementation)
  exportChart(chartType: string, format: string): Promise<ApiResponse<Blob>> {
    // Return a mock blob
    return new Promise((resolve) => {
      setTimeout(() => {
        const mockBlob = new Blob(['Mock chart export data'], { type: 'text/plain' });
        resolve({
          data: mockBlob,
          status: 200,
          statusText: 'OK',
          headers: {},
          config: {} as any
        });
      }, 500);
    });
  }

  // Export dashboard (mock implementation)
  exportDashboard(format: string): Promise<ApiResponse<Blob>> {
    // Return a mock blob
    return new Promise((resolve) => {
      setTimeout(() => {
        const mockBlob = new Blob(['Mock dashboard export data'], { type: 'text/plain' });
        resolve({
          data: mockBlob,
          status: 200,
          statusText: 'OK',
          headers: {},
          config: {} as any
        });
      }, 500);
    });
  }

  // Update user preferences (mock implementation)
  updateUserPreferences(preferences: Partial<DashboardConfig['userPreferences']>): Promise<ApiResponse<DashboardConfig>> {
    return new Promise((resolve) => {
      setTimeout(() => {
        // Update the static config with the new preferences
        staticDashboardConfig.userPreferences = {
          ...staticDashboardConfig.userPreferences,
          ...preferences
        };
        
        resolve({
          data: staticDashboardConfig,
          status: 200,
          statusText: 'OK',
          headers: {},
          config: {} as any
        });
      }, 500);
    });
  }
}

export default new DashboardService();