import api from './api';
import { ApiEndpoints } from './ApiUrls';
import { AxiosResponse } from 'axios';

export interface AllowedChart {
  chart: string;
  display_name: string;
}

// Types
export interface DashboardConfig {
  allowed_charts: AllowedChart[];
  refresh_interval: number;
  default_layout: string;
  allowed_metrics: string[];
  user_preferences?: {
    layout: string;
    visible_charts: string[];
  };
  // Keeping these for backward compatibility if needed during transition
  allowedCharts?: string[];
  refreshInterval?: number;
  defaultLayout?: string;
  userPreferences?: {
    layout: string;
    visibleCharts: string[];
  };
}

export interface ChartDataPoint {
  label: string;
  [key: string]: string | number;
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

// Dashboard Service
class DashboardService {
  // Get dashboard configuration
  getDashboardConfig(): Promise<AxiosResponse<DashboardConfig>> {
    return api.get(ApiEndpoints.dashboard.config);
  }

  // Get chart data
  getChartData(chart: string, chartType: string, filters?: Record<string, string | number | boolean>): Promise<AxiosResponse<ChartData>> {
    const url = ApiEndpoints.dashboard.chartType(chart, chartType);
    
    /*if (filters) {
      // Convert filters to query params if needed
      const params = new URLSearchParams();
      Object.entries(filters).forEach(([key, value]) => {
        params.append(key, String(value));
      });
      return api.get(`${url}?${params.toString()}`);
    }
    
    return api.get(url);*/

    const request = filters
    ? api.get(url, { params: filters })
    : api.get(url);

    return request.then(response => {
      const raw = response.data;

            let normalizedData = raw.chart_data;
      if (normalizedData == null) {
        if (raw.chart_data != null) {
          console.warn(
            '[DashboardService] Falling back to legacy "data" field for chart data. ' +
            'Backend should migrate to "chartDataResponse".',
            { chartType }
          );
          normalizedData = raw.chart_data;
        } else {
          console.warn(
            '[DashboardService] Missing "chartDataResponse" and legacy "data" field in chart response. ' +
            'Falling back to empty array.',
            { chartType }
          );
          normalizedData = [];
        }
      }
      return {
        ...response,
        data: {
          chartType: raw.chart_type ?? chartType,
          lastUpdated: raw.last_updated,
          // ✅ normalize backend field here
          data: normalizedData,
          refreshInterval: raw.refresh_interval
        }
      };
    });
  }

  // Export chart
  exportChart(chartType: string, export_format: string, chartImage: string): Promise<AxiosResponse<Blob>> {
    return api.post(ApiEndpoints.dashboard.export,
      {
        export_format: export_format,
        chartId: chartType,
        chart_image: chartImage
      },
      {
        responseType: 'blob', // ensures binary file download
        headers: {
          'Content-Type': 'application/json'
        }
      }
    );
  }

  // Export dashboard
  exportDashboard(format: string, image: string): Promise<AxiosResponse<Blob>> {
    return api.post(
      ApiEndpoints.dashboard.export,
      { 
        export_format: format, 
        dashboard_image: image 
      },
      { responseType: "blob" }
    );
  }

}

export default new DashboardService();