import api from './api';
import { ApiEndpoints } from './ApiUrls';
import { AxiosResponse } from 'axios';
import dashboardService from './dashboardService';

// Types
export interface ChartDataPoint {
  label: string;
  value: number;
  color?: string;
}

export interface AssetStatusChartData {
  chartType: string;
  lastUpdated: string;
  data: ChartDataPoint[];
}

export interface AssetLocationChartData extends AssetStatusChartData {
  totalLocations?: number;
  totalAssetsIncluded?: number;
  totalAssetsExcluded?: number;
}

export interface AssetCategoryChartData extends AssetStatusChartData {
  totalCategories?: number;
  totalAssetsIncluded?: number;
  totalAssetsExcluded?: number;
}

export interface StatusTrendDataPoint {
  label: string;
  value: number;
}

export interface TrendPeriodData {
  date: string;
  statuses: StatusTrendDataPoint[];
}

export interface Milestone {
  date: string;
  description: string;
}

export interface AssetStatusTrendChartData {
  chartType: string;
  lastUpdated: string;
  period: string;
  data: TrendPeriodData[];
  milestones: Milestone[];
}

export interface AssetFilters {
  department_id?: string;
  acquisition_date_from?: string;
  acquisition_date_to?: string;
  value_from?: number;
  value_to?: number;
}

// Asset Status Service
class AssetStatusService {
  // Get asset status distribution
  getAssetStatusDistribution(filters?: AssetFilters): Promise<AxiosResponse<AssetStatusChartData>> {
    const url = ApiEndpoints.dashboard.charts('asset-status');
    
    if (filters) {
      // Convert filters to query params
      const params = new URLSearchParams();
      params.append('filters', JSON.stringify(filters));
      return api.get(`${url}?${params.toString()}`);
    }
    
    return api.get(url);
  }

  // Get asset condition distribution
  getAssetConditionDistribution(filters?: AssetFilters): Promise<AxiosResponse<AssetStatusChartData>> {
    const url = ApiEndpoints.dashboard.charts('asset-condition');
    
    if (filters) {
      // Convert filters to query params
      const params = new URLSearchParams();
      params.append('filters', JSON.stringify(filters));
      return api.get(`${url}?${params.toString()}`);
    }
    
    return api.get(url);
  }

  // Get asset location distribution
  getAssetLocationDistribution(filters?: AssetFilters, limit?: number): Promise<AxiosResponse<AssetLocationChartData>> {
    const url = ApiEndpoints.dashboard.charts('asset-location');
    
    // Convert filters and limit to query params
    const params = new URLSearchParams();
    
    if (filters) {
      params.append('filters', JSON.stringify(filters));
    }
    
    if (limit) {
      params.append('limit', limit.toString());
    }
    
    return api.get(`${url}?${params.toString()}`);
  }

  // Get asset category distribution
  getAssetCategoryDistribution(filters?: AssetFilters, limit?: number): Promise<AxiosResponse<AssetCategoryChartData>> {
    const url = ApiEndpoints.dashboard.charts('asset-category');
    
    // Convert filters and limit to query params
    const params = new URLSearchParams();
    
    if (filters) {
      params.append('filters', JSON.stringify(filters));
    }
    
    if (limit) {
      params.append('limit', limit.toString());
    }
    
    return api.get(`${url}?${params.toString()}`);
  }

  // Get asset status trend
  getAssetStatusTrend(period: string, timeRange?: number, filters?: AssetFilters): Promise<AxiosResponse<AssetStatusTrendChartData>> {
    const url = ApiEndpoints.dashboard.charts('asset-status-trend');
    
    // Convert parameters to query params
    const params = new URLSearchParams();
    params.append('period', period);
    
    if (timeRange) {
      params.append('timeRange', timeRange.toString());
    }
    
    if (filters) {
      params.append('filters', JSON.stringify(filters));
    }
    
    return api.get(`${url}?${params.toString()}`);
  }
  
  // Export chart
  exportChart(chartType: string, format: string): Promise<AxiosResponse<Blob>> {
    return dashboardService.exportChart(chartType, format);
  }
}

export default new AssetStatusService();