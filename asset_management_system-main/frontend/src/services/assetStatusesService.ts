import api from './api';
import { ApiEndpoints } from './ApiUrls';

export interface AssetStatuses {
  id: string;
  name: string;
  description?: string;
  include_in_utilization: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface AssetStatusesInput {
  name: string;
  description?: string;
  include_in_utilization: boolean;
}

export interface AssetStatusesListResponse {
  results: AssetStatuses[];
  count: number;
}

class AssetStatusesService {
  async getAssetStatuses(
    params: Record<string, string | number | boolean> = {},
    ordering?: string
  ): Promise<AssetStatusesListResponse> {
    const queryParams: Record<string, string | number | boolean> = { ...params };
    if (ordering) queryParams.ordering = ordering;
    const response = await api.get(ApiEndpoints.assetStatuses.list, { params: queryParams });
    return response.data;
  }

  async getAssetStatusesById(id: string): Promise<AssetStatuses> {
    const response = await api.get(ApiEndpoints.assetStatuses.detail(id));
    return response.data;
  }

  async createAssetStatuses(data: AssetStatusesInput): Promise<AssetStatuses> {
    const response = await api.post(ApiEndpoints.assetStatuses.list, data);
    return response.data;
  }

  async updateAssetStatuses(id: string, data: AssetStatusesInput, changeReason: string): Promise<AssetStatuses> {
    const response = await api.put(ApiEndpoints.assetStatuses.detail(id), {...data, change_reason: changeReason});
    return response.data;
  }

  async deleteAssetStatuses(id: string): Promise<void> {
    await api.delete(ApiEndpoints.assetStatuses.detail(id));
  }
}

const assetStatusesService = new AssetStatusesService();
export default assetStatusesService;