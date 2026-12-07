import {
  AuditRequest,
  AuditRequestFormData,
  AuditRequestQueryParams,
  PaginatedResponse,
  DetailedAuditConfig,
  DetailedAuditConfigFormData,
  SpecificAssetConfig,
  SpecificAssetConfigFormData,
  AuditAsset,
  AuditAssetQueryParams,
  AuditSummary,
  NotificationPreferences,
  NotificationPreferencesData,
  DetailedAuditConfigList
} from '../types/audit.types';
import api from './api';

const auditService = {
  // Audit Request APIs
  getAuditRequests: async (params?: AuditRequestQueryParams): Promise<PaginatedResponse<AuditRequest>> => {
    const response = await api.get(`audits/audit-requests/`, { params });
    return response.data;
  },

  getAuditRequestById: async (id: string | number): Promise<AuditRequest> => {
    // Validate the ID before making the API call
    if (!id || id === 'NaN' || String(id) === 'NaN') {
      throw new Error('Invalid audit request ID');
    }
    
    try {
      const response = await api.get(`audits/audit-requests/${id}/`);
      return response.data;
    } catch (error) {
      console.error('Error fetching audit request:', error);
      throw error;
    }
  },

  createAuditRequest: async (data: AuditRequestFormData): Promise<AuditRequest> => {
    // Map frontend form data to backend expected fields
    const requestData: any = {
      name: data.name,
      audit_type: data.type,
      audit_scope: data.is_specific_asset ? 'specific' : 'detailed',
      start_date: data.start_date,
      end_date: data.end_date,
      visible_fields: data.visible_fields,
      assigned_auditor: data.assigned_to || null,
      re_verifier: data.re_verifier ?? null
    };

    // Include custom fields if they exist
    if (data.custom_fields && Object.keys(data.custom_fields).length > 0) {
      requestData.custom_fields = data.custom_fields;
    }

    if (requestData.audit_scope === 'specific') {
      requestData.assets = data.assets || [];
    }

    if (requestData.audit_scope === 'detailed') {
      requestData.categories = data.categories || [];
      requestData.locations = data.locations || [];
      requestData.departments = data.departments || [];
      requestData.statuses = data.statuses || [];
      requestData.conditions = data.conditions || [];
    }
    
    const response = await api.post(`audits/audit-requests/`, requestData);
    
    // Add a code property based on the ID if it doesn't exist
    if (!response.data.code) {
      response.data.code = `${response.data.id}`;
    }
    
    return response.data;
  },

  updateAuditRequest: async (id: string, data: AuditRequestFormData): Promise<AuditRequest> => {
    // Map frontend form data to backend expected fields
    const requestData: any = {
      name: data.name,
      audit_type: data.type,
      audit_scope: data.is_specific_asset ? 'specific' : 'detailed',
      start_date: data.start_date,
      end_date: data.end_date,
      visible_fields: data.visible_fields,
      assigned_auditor: data.assigned_to || null,
      re_verifier: data.re_verifier ?? null
    };

    // Include custom fields if they exist
    if (data.custom_fields && Object.keys(data.custom_fields).length > 0) {
      requestData.custom_fields = data.custom_fields;
    }

    if (requestData.audit_scope === 'specific') {
      requestData.assets = data.assets || [];
    }

    if (requestData.audit_scope === 'detailed') {
      requestData.categories = data.categories || [];
      requestData.locations = data.locations || [];
      requestData.departments = data.departments || [];
      requestData.statuses = data.statuses || [];
      requestData.conditions = data.conditions || [];
    }
    
    const response = await api.put(`audits/audit-requests/${id}/`, requestData);

    // Add a code property based on the ID if it doesn't exist
    if (!response.data.code) {
      response.data.code = `${response.data.id}`;
    }
    return response.data;
  },

  deleteAuditRequest: async (id: string): Promise<void> => {
    await api.delete(`audits/audit-requests/${id}/`);
  },

  // Detailed Audit Configuration APIs

  getDetailedAuditConfigList: async () : Promise<DetailedAuditConfigList> => {
    const response = await api.get(`audits/detailed-audit-configs/`);
    return response.data;
  },

  getDetailedAuditConfig: async (auditRequestId: string): Promise<DetailedAuditConfig> => {
    const response = await api.get(`audits/detailed-audit-configs/${auditRequestId}/`);
    return response.data;
  },

  createDetailedAuditConfig: async (auditRequestId: string, data: DetailedAuditConfigFormData): Promise<DetailedAuditConfig> => {
    const response = await api.post(`audits/detailed-audit-configs/`, {
      audit_request: auditRequestId,
      ...data
    });
    return response.data;
  },

  updateDetailedAuditConfig: async (auditRequestId: string, data: DetailedAuditConfigFormData): Promise<DetailedAuditConfig> => {
    // First get the config ID
    const config = await auditService.getDetailedAuditConfig(auditRequestId);
    const response = await api.put(`audits/detailed-audit-configs/${config.id}/`, {
      audit_request: auditRequestId,
      ...data
    });
    return response.data;
  },

  // Specific Asset Audit Configuration APIs

  getSpecificAssetConfigList: async (): Promise<any> => {
    const response = await api.get(`audits/specific-audit-configs/`);
    return response.data;
  },
  getSpecificAssetConfig: async (auditRequestId: string): Promise<SpecificAssetConfig> => {
    const response = await api.get(`audits/specific-audit-configs/${auditRequestId}/`);
    return response.data;
  },

  createSpecificAssetConfig: async (auditRequestId: string, data: SpecificAssetConfigFormData): Promise<SpecificAssetConfig> => {
    const response = await api.post(`audits/specific-audit-configs/`, {
      audit_request: auditRequestId,
      ...data
    });
    return response.data;
  },

  updateSpecificAssetConfig: async (auditRequestId: string, data: SpecificAssetConfigFormData): Promise<SpecificAssetConfig> => {
    // First get the config ID
    const config = await auditService.getSpecificAssetConfig(auditRequestId);
    const response = await api.put(`audits/specific-audit-configs/${config.id}/`, {
      audit_request: auditRequestId,
      ...data
    });
    return response.data;
  },

  // Audit Asset APIs
  getAuditAssets: async (auditRequestId: string, params?: AuditAssetQueryParams): Promise<PaginatedResponse<AuditAsset>> => {
    // Create a simplified params object with only the parameters the backend expects
    const apiParams: Record<string, string | number | boolean | undefined> = {};
    
    // Only add audit_request if it's a valid value (not undefined, null, or NaN)
    if (auditRequestId !== undefined && auditRequestId !== null && auditRequestId !== 'NaN' && String(auditRequestId) !== 'NaN') {
      apiParams.audit_request = auditRequestId;
    }
    
    // Add pagination parameters if provided
    if (params?.page) {
      apiParams.page = params.page;
    }
    
    if (params?.limit) {
      apiParams.limit = params.limit;
    }
    
    // Map verification_status to status if provided
    if (params?.verification_status) {
      // Map 'pending' to 'no_action' for the backend
      if (params.verification_status === 'pending') {
        apiParams.status = 'no_action';
      } else {
        apiParams.status = params.verification_status;
      }
    }
    
    // Add asset filter if provided
    if (params?.asset_name) {
      apiParams.asset_name = params.asset_name;
    }
    
    try {
      const response = await api.get(`audits/audit-assets/`, {
        params: apiParams
      });

      return response.data;
    } catch (error) {
      console.error('Error fetching audit assets:', error);
      // Return an empty response to prevent further errors
      return { count: 0, next: null, previous: null, results: [] };
    }
  },

  // Direct methods that work with audit asset IDs
  markAuditAssetPresent: async (auditAssetId: string, remarks?: string): Promise<AuditAsset> => {
    const response = await api.post(`audits/audit-assets/${auditAssetId}/present/`, { remarks });
    return response.data;
  },

  markAuditAssetNotPresent: async (auditAssetId: string, remarks?: string): Promise<AuditAsset> => {
    const response = await api.post(`audits/audit-assets/${auditAssetId}/not-present/`, { remarks });
    return response.data;
  },

  

  // Audit Re-verification APIs
  approveAudit: async (auditRequestId: string | number, comments?: string): Promise<void> => {
    await api.post(`audits/audit-requests/${auditRequestId}/approve/`, { comments });
  },

  declineAudit: async (auditRequestId: string | number, revisedEndDate: string, comments?: string): Promise<void> => {
    await api.post(`audits/audit-requests/${auditRequestId}/decline/`, { revised_end_date: revisedEndDate, comments });
  },

  // Audit Summary APIs
  getAuditSummary: async (auditRequestId: string | number): Promise<AuditSummary> => {
    const response = await api.get(`audits/audit-requests/${auditRequestId}/summary/`);
    return response.data;
  },

  // Pending Audits API
  getPendingAudits: async (): Promise<AuditRequest[]> => {
    const response = await api.get(`audits/audit-requests/`, {
      params: {
        status: 'pending',
        assigned_to: 'current'
      }
    });
    return response.data.results;
  },

  // Get audits pending reverification for the current user
  getPendingReverificationAudits: async (params?: {
    limit?: number;
    offset?: number;
    page?: number;
    name?: string;
    audit_type?: string;
    start_date_after?: string;
    start_date_before?: string;
    end_date_after?: string;
    end_date_before?: string;
    ordering?: string;
  }): Promise<PaginatedResponse<AuditRequest>> => {
    try {
      // Use the pending_audits endpoint which should filter for audits assigned to the current user
      const apiParams: Record<string, string | number | undefined> = {};

      if (params?.limit) {
        apiParams.limit = params.limit;
      }

      if (params?.offset) {
        apiParams.offset = params.offset;
      }

      if (params?.page) {
        apiParams.page = params.page;
      }

      if (params?.name) apiParams.name = params.name;
      if (params?.audit_type) apiParams.audit_type = params.audit_type;
      if (params?.start_date_after) apiParams.start_date_after = params.start_date_after;
      if (params?.start_date_before) apiParams.start_date_before = params.start_date_before;
      if (params?.end_date_after) apiParams.end_date_after = params.end_date_after;
      if (params?.end_date_before) apiParams.end_date_before = params.end_date_before;
      if (params?.ordering) apiParams.ordering = params.ordering;
      
      const response = await api.get(`audits/audit-requests/pending_audits/`, { params: apiParams });
      
      
      // Filter for audits with status pending_reverifier
      const pendingReverifierAudits = response.data.results.filter(
        (audit: AuditRequest) => audit.status === 'pending_reverifier'
      );
      
      
      // Return paginated response structure
      return {
        count: pendingReverifierAudits.length,
        next: response.data.next,
        previous: response.data.previous,
        results: pendingReverifierAudits
      };
    } catch (error) {
      console.error('Error in getPendingReverificationAudits:', error);
      return {
        count: 0,
        next: null,
        previous: null,
        results: []
      };
    }
  },

  // Notification Preferences APIs
  getNotificationPreferences: async (): Promise<NotificationPreferences> => {
    const response = await api.get("notifications/api/preferences/");
    return response.data;
  },

  updateNotificationPreferences: async (preferences: NotificationPreferencesData): Promise<NotificationPreferences> => {
    const response = await api.put("notifications/api/preferences/", preferences);
    return response.data;
  },

  // Fetch categories for edit mode to ensure selected categories are available
  getCategoriesForEdit: async (categoryIds: string[]): Promise<any[]> => {
    try {
      // Fetch all categories without search filter to get selected ones
      const response = await api.get('assets/asset-categories/dropdown/', {
        params: {
          paginate: false
        }
      });
      
      // Filter to return only the selected categories
      const allCategories = response.data.results || [];
      return allCategories.filter((cat: any) => categoryIds.includes(cat.id));
    } catch (error) {
      console.error('Error fetching categories for edit mode:', error);
      return [];
    }
  },

  // Fetch locations for edit mode to ensure selected locations are available
  getLocationsForEdit: async (locationIds: string[]): Promise<any[]> => {
    try {
      // Fetch all locations without search filter to get selected ones
      const response = await api.get('/master/locations/dropdown/', {
        params: {
          is_active: true,
          include_tree: true,
          // limit: 1000 // Get a large number to ensure we get the selected ones
        }
      });
      
      // Filter to return only the selected locations
      const allLocations = response.data.results || [];
      return allLocations.filter((loc: any) => locationIds.includes(loc.id));
    } catch (error) {
      console.error('Error fetching locations for edit mode:', error);
      return [];
    }
  },

  // Batch process multiple assets for RFID scanning - optimized to avoid N+1 pattern
  batchProcessScannedAssets: async (auditRequestId: string, assetIds: string[]): Promise<{ processed: number; errors: string[] }> => {
    if (assetIds.length === 0) {
      return { processed: 0, errors: [] };
    }

    try {
      // First, get all audit assets for this audit request in one call
      const auditAssetsResponse = await auditService.getAuditAssets(auditRequestId, {
        page: 1,
        page_size: 1000 // Get all assets to avoid pagination issues
      });

      // Create a map of asset ID to audit asset ID for quick lookup
      const assetToAuditAssetMap = new Map<string, string>();
      auditAssetsResponse.results.forEach(auditAsset => {
        if (auditAsset.asset) {
          // Handle both string and object types for asset
          const assetId = typeof auditAsset.asset === 'string'
            ? auditAsset.asset
            : auditAsset.asset.id || auditAsset.asset.asset_id;
          
          if (assetId) {
            assetToAuditAssetMap.set(assetId, auditAsset.id);
          }
        }
      });

      // Process all assets in parallel instead of sequentially
      const results = await Promise.allSettled(
        assetIds.map(async (assetId) => {
          const auditAssetId = assetToAuditAssetMap.get(assetId);
          if (!auditAssetId) {
            throw new Error(`Asset ${assetId} not found in audit ${auditRequestId}`);
          }
          
          return auditService.markAuditAssetPresent(auditAssetId, 'Verified via RFID scanner (batch)');
        })
      );

      // Collect results and errors
      const errors: string[] = [];
      let processed = 0;

      results.forEach((result, index) => {
        if (result.status === 'fulfilled') {
          processed++;
        } else {
          errors.push(`Failed to process asset ${assetIds[index]}: ${result.reason.message || 'Unknown error'}`);
        }
      });

      return { processed, errors };
    } catch (error) {
      console.error('Error in batch processing scanned assets:', error);
      return {
        processed: 0,
        errors: [`Batch processing failed: ${error instanceof Error ? error.message : 'Unknown error'}`]
      };
    }
  },

  // Backward-compatible wrapper methods for legacy code
  // These methods internally resolve the auditAssetId then call the new markAuditAsset... methods
  markAssetPresent: async (auditRequestId: string, assetId: string, remarks?: string): Promise<AuditAsset> => {
    try {
      // First, find the audit asset by asset ID
      const auditAssetsResponse = await auditService.getAuditAssets(auditRequestId, { asset: assetId });
      
      if (auditAssetsResponse.results.length === 0) {
        throw new Error(`Asset ${assetId} not found in audit ${auditRequestId}`);
      }
      
      const auditAssetId = auditAssetsResponse.results[0].id;
      return await auditService.markAuditAssetPresent(auditAssetId, remarks);
    } catch (error) {
      console.error('Error in markAssetPresent wrapper:', error);
      throw error;
    }
  },

  markAssetNotPresent: async (auditRequestId: string, assetId: string, remarks?: string): Promise<AuditAsset> => {
    try {
      // First, find the audit asset by asset ID
      const auditAssetsResponse = await auditService.getAuditAssets(auditRequestId, { asset: assetId });

      if (auditAssetsResponse.results.length === 0) {
        throw new Error(`Asset ${assetId} not found in audit ${auditRequestId}`);
      }

      const auditAssetId = auditAssetsResponse.results[0].id;
      return await auditService.markAuditAssetNotPresent(auditAssetId, remarks);
    } catch (error) {
      console.error('Error in markAssetNotPresent wrapper:', error);
      throw error;
    }
  },

  downloadReport: async (auditRequestId: string): Promise<{ message: string }> => {
    const response = await api.get(
      `audits/audit-requests/${auditRequestId}/download_report/`
    );
    return response.data;
  },

  closeAudit: async (auditRequestId: string): Promise<{ detail: string; not_present_count: number }> => {
    const response = await api.post(`audits/audit-requests/${auditRequestId}/close_audit/`);
    return response.data;
  },
};

export default auditService;