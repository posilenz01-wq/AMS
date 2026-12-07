// src/services/userGroupService.ts

import api from './api';
import { UserGroup } from '../types/asset.types';
import { ApiEndpoints } from './ApiUrls';

export type UserGroupListParams = {
  search?: string;
  description?: string;
  page?: number;
  limit?: number;
  ordering?: string;
  created_by?: string;
};

const userGroupService = {
  // User Group methods
  getUserGroups: async (
    searchOrParams: string | UserGroupListParams = '',
    page = 1,
    limit = 20
  ): Promise<{
    total: number;
    page: number;
    limit: number;
    data: UserGroup[];
  }> => {
    const params: Record<string, string | number | boolean> = {
      page,
      limit,
    };

    if (typeof searchOrParams === 'object') {
      if (searchOrParams.search) params.search = searchOrParams.search;
      if (searchOrParams.description) params.description = searchOrParams.description;
      if (searchOrParams.page != null) params.page = searchOrParams.page;
      if (searchOrParams.limit != null) params.limit = searchOrParams.limit;
      if (searchOrParams.ordering) params.ordering = searchOrParams.ordering;
      if (searchOrParams.created_by) params.created_by = searchOrParams.created_by;
    } else {
      if (searchOrParams) params.search = searchOrParams;
    }

    const response = await api.get(
      ApiEndpoints.schedule.userGroups.list(),
      { params }
    );

    if (response.data.results) {
      return {
        total: response.data.count || 0,
        page: params.page as number,
        limit: params.limit as number,
        data: response.data.results || [],
      };
    }
    return response.data;
  },

  getUserGroupById: async (
    userGroupId: string
  ): Promise<UserGroup> => {
    const response = await api.get(
      ApiEndpoints.schedule.userGroups.detail(userGroupId)
    );
    return response.data;
  },

  createUserGroup: async (
    userGroup: Partial<UserGroup>
  ): Promise<UserGroup> => {
    const response = await api.post(
      ApiEndpoints.schedule.userGroups.list(),
      userGroup
    );
    return response.data;
  },

  updateUserGroup: async (
    userGroupId: string,
    userGroup: Partial<UserGroup>
  ): Promise<UserGroup> => {
    const response = await api.put(
      ApiEndpoints.schedule.userGroups.detail(userGroupId),
      userGroup
    );
    return response.data;
  },

  deleteUserGroup: async (
    userGroupId: string
  ): Promise<{ success: boolean; message: string }> => {
    const response = await api.delete(
      ApiEndpoints.schedule.userGroups.detail(userGroupId)
    );
    return response.data;
  },
};

export default userGroupService;