// src/services/scheduleService.ts

import api from './api';
import { ActivityType, ActivityTypeList } from '../types/asset.types';
import { CostTemplate, ChecklistTemplate, CanDeleteResponse } from '../types/schedule.types';
import { ApiEndpoints } from './ApiUrls';

export type ActivityTypeListParams = {
  search?: string;
  description?: string;
  page?: number;
  limit?: number;
  ordering?: string;
  created_by?: string;
  payment_required?: boolean;
  checklist_required?: boolean;
  file_upload_required?: boolean;
};

export type CostTemplateListParams = {
  search?: string;
  page?: number;
  limit?: number;
  ordering?: string;
  created_by?: string;
};

export type ChecklistTemplateListParams = {
  search?: string;
  sortBy?: string;
  sortOrder?: string;
  page?: number;
  pageSize?: number;
  ordering?: string;
  created_by?: string;
};

const scheduleService = {
  // Activity Type methods
  getActivityTypes: async (
    listParams: ActivityTypeListParams = {}
  ): Promise<ActivityTypeList> => {
    const {
      search = '',
      description = '',
      page = 1,
      limit = 20,
      ordering,
      created_by,
      payment_required,
      checklist_required,
      file_upload_required,
    } = listParams;

    const params: Record<string, string | number | boolean> = {
      page,
      limit,
    };

    if (search) params.search = search;
    if (description) params.description = description;
    if (ordering) params.ordering = ordering;
    if (created_by) params.created_by = created_by;
    if (payment_required !== undefined) params.payment_required = payment_required;
    if (checklist_required !== undefined) params.checklist_required = checklist_required;
    if (file_upload_required !== undefined) params.file_upload_required = file_upload_required;

    const response = await api.get(
      ApiEndpoints.schedule.activityTypes.list(),
      { params }
    );
    return response.data;
  },

  getActivityTypeById: async (
    activityTypeId: string
  ): Promise<ActivityType> => {
    const response = await api.get(
      ApiEndpoints.schedule.activityTypes.detail(activityTypeId)
    );
    return response.data;
  },

  createActivityType: async (
    activityType: Partial<ActivityType>
  ): Promise<ActivityType> => {
    const response = await api.post(
      ApiEndpoints.schedule.activityTypes.list(),
      activityType
    );
    return response.data;
  },

  updateActivityType: async (
    activityTypeId: string,
    activityType: Partial<ActivityType>
  ): Promise<ActivityType> => {
    const response = await api.patch(
      ApiEndpoints.schedule.activityTypes.detail(activityTypeId),
      activityType
    );
    return response.data;
  },

  deleteActivityType: async (
    activityTypeId: string
  ): Promise<{ success: boolean; message: string }> => {
    const response = await api.delete(
      ApiEndpoints.schedule.activityTypes.detail(activityTypeId)
    );
    return response.data;
  },

  // Cost Template methods
  getCostTemplates: async (
    listParams: CostTemplateListParams = {}
  ): Promise<{
    total: number;
    page: number;
    limit: number;
    data: CostTemplate[];
  }> => {
    const { search = '', page = 1, limit = 20, ordering, created_by } = listParams;

    const params: Record<string, string | number | boolean> = {
      page,
      limit,
    };

    if (search) params.search = search;
    if (ordering) params.ordering = ordering;
    if (created_by) params.created_by = created_by;

    const response = await api.get(
      ApiEndpoints.schedule.costTemplates.list(),
      { params }
    );
    
    // Transform the API response to match the expected format
    const apiResponse = response.data;
    
    // Check if the response has the new format (with count, next, previous, results)
    if ('count' in apiResponse && 'results' in apiResponse) {
      return {
        total: apiResponse.count,
        page: page,
        limit: limit,
        data: apiResponse.results.map((item: any) => ({
          ...item,
          items: item.items || [] // Ensure items array exists
        }))
      };
    }
    
    // Return the original response if it's already in the expected format
    return response.data;
  },

  getCostTemplateById: async (
    costTemplateId: string
  ): Promise<CostTemplate> => {
    const response = await api.get(
      ApiEndpoints.schedule.costTemplates.detail(costTemplateId)
    );
    return response.data;
  },

  createCostTemplate: async (
    costTemplate: Partial<CostTemplate>
  ): Promise<CostTemplate> => {
    const response = await api.post(
      ApiEndpoints.schedule.costTemplates.list(),
      costTemplate
    );
    return response.data;
  },

  updateCostTemplate: async (
    costTemplateId: string,
    costTemplate: Partial<CostTemplate>
  ): Promise<CostTemplate> => {
    const response = await api.put(
      ApiEndpoints.schedule.costTemplates.detail(costTemplateId),
      costTemplate
    );
    return response.data;
  },

  deleteCostTemplate: async (
    costTemplateId: string
  ): Promise<{ success: boolean; message: string }> => {
    const response = await api.delete(
      ApiEndpoints.schedule.costTemplates.detail(costTemplateId)
    );
    return response.data;
  },

  // Checklist Template methods
  getChecklistTemplates: async (
    listParams: ChecklistTemplateListParams = {}
  ): Promise<{
    totalCount: number;
    page: number;
    pageSize: number;
    checklistTemplates: ChecklistTemplate[];
  }> => {
    const {
      search = '',
      sortBy,
      sortOrder,
      page = 1,
      pageSize = 10,
      ordering: orderingParam,
      created_by,
    } = listParams;

    const params: Record<string, string | number> = {
      page,
      limit: pageSize,
    };
    if (search) params.search = search;
    if (created_by) params.created_by = created_by;
    const ordering =
      orderingParam ?? (sortBy && sortOrder ? (sortOrder === 'desc' ? `-${sortBy}` : sortBy) : undefined);
    if (ordering) params.ordering = ordering;

    const response = await api.get(
      ApiEndpoints.schedule.checklistTemplates.list(),
      { params }
    );
    
    // Transform the API response to match the expected format
    const apiResponse = response.data;
    
    // Check if the response has the new format (with count, next, previous, results)
    if ('count' in apiResponse && 'results' in apiResponse) {
      return {
        totalCount: apiResponse.count,
        page: page,
        pageSize: pageSize,
        checklistTemplates: apiResponse.results.map((item: any) => ({
          ...item,
          items: item.items || [] // Ensure items array exists
        }))
      };
    }
    
    // Check if the response has totalCount and results format
    if ('totalCount' in apiResponse && 'results' in apiResponse) {
      return {
        totalCount: apiResponse.totalCount,
        page: apiResponse.page ?? page,
        pageSize: apiResponse.pageSize ?? pageSize,
        checklistTemplates: apiResponse.results.map((item: any) => ({
          ...item,
          items: item.items || [] // Ensure items array exists
        }))
      };
    }
    
    // Return the original response if it's already in the expected format
    return response.data;
  },

  getChecklistTemplateById: async (
    checklistTemplateId: string
  ): Promise<ChecklistTemplate> => {
    const response = await api.get(
      ApiEndpoints.schedule.checklistTemplates.detail(checklistTemplateId)
    );
    return response.data;
  },

  createChecklistTemplate: async (
    checklistTemplate: Partial<ChecklistTemplate>
  ): Promise<ChecklistTemplate> => {
    
    // Format the template with items_data instead of items
    const formattedTemplate = {
      ...checklistTemplate,
      items_data: checklistTemplate.items?.map(item => ({
        question: item.question,
        display_order: item.display_order
      }))
    };
    
    // Remove the items field as it's read-only
    delete formattedTemplate.items;
    
    const response = await api.post(
      ApiEndpoints.schedule.checklistTemplates.list(),
      formattedTemplate
    );
    return response.data;
  },

  updateChecklistTemplate: async (
    checklistTemplateId: string,
    checklistTemplate: Partial<ChecklistTemplate>
  ): Promise<ChecklistTemplate> => {
    
    // Format the template with items_data instead of items
    const formattedTemplate = {
      ...checklistTemplate,
      items_data: checklistTemplate.items?.map(item => ({
        question: item.question,
        display_order: item.display_order
      }))
    };
    
    // Remove the items field as it's read-only
    delete formattedTemplate.items;
    
    const response = await api.put(
      ApiEndpoints.schedule.checklistTemplates.detail(checklistTemplateId),
      formattedTemplate
    );
    return response.data;
  },

  deleteChecklistTemplate: async (
    checklistTemplateId: string
  ): Promise<{ success: boolean; message: string }> => {
    const response = await api.delete(
      ApiEndpoints.schedule.checklistTemplates.detail(checklistTemplateId)
    );
    return response.data;
  },

  canDeleteChecklistTemplate: async (
    checklistTemplateId: string
  ): Promise<CanDeleteResponse> => {
    const response = await api.get(
      ApiEndpoints.schedule.checklistTemplates.canDelete(checklistTemplateId)
    );
    return response.data;
  },
};

export default scheduleService;