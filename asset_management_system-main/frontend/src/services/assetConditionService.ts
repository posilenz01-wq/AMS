import api from './api';
import { ApiEndpoints } from './ApiUrls';

export interface AssetConditionInput {
  name: string;
  description?: string;
}

export interface AssetCondition {
  id: string;
  name: string;
  description?: string;
  created_at: string;
  updated_at: string;
}

class AssetConditionService {
  async getAssetConditions(
    params: Record<string, string | number | boolean> = {},
    ordering?: string
  ) {
    const queryParams: Record<string, string | number | boolean> = { ...params };
    if (ordering) queryParams.ordering = ordering;
    const response = await api.get(ApiEndpoints.assetConditions.list, {
      params: queryParams,
    });
    return response.data;
  }

  async getAssetConditionById(id: string): Promise<AssetCondition> {
    const response = await api.get(ApiEndpoints.assetConditions.detail(id));
    return response.data;
  }

  async createAssetCondition(data: AssetConditionInput): Promise<AssetCondition> {
    const response = await api.post(ApiEndpoints.assetConditions.list, data);
    return response.data;
  }

  async updateAssetCondition(id: string, data: AssetConditionInput, changeReason?: string): Promise<AssetCondition> {
    const response = await api.put(ApiEndpoints.assetConditions.detail(id), {...data, change_reason: changeReason});
    return response.data;
  }

  async deleteAssetCondition(id: string): Promise<void> {
    await api.delete(ApiEndpoints.assetConditions.detail(id));
  }
}

export default new AssetConditionService();