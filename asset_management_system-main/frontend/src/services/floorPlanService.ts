/**
 * Floor Plan Service
 * API service for floor plan management operations
 */

import api, { apiFormData } from './api';
import { ApiEndpoints } from './ApiUrls';
import {
  FloorPlan,
  FloorPlanListResponse,
  FloorPlanUploadInput,
  FloorPlanUpdateInput,
  FloorPlanFilters,
  LocationHierarchy,
  FloorPlanStats,
} from '../types/floorPlan.types';

export interface GetFloorPlansParams extends FloorPlanFilters {
  search?: string;
  location?: string;
  file_type?: 'PDF' | 'JPG' | 'PNG';
  processing_status?: 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  page?: number;
  limit?: number;
  ordering?: string;
}

const floorPlanService = {
  /**
   * Get list of floor plans with optional filters
   */
  getFloorPlans: async (params?: GetFloorPlansParams): Promise<FloorPlanListResponse> => {
    const queryParams = new URLSearchParams();
    
    if (params?.search) {
      queryParams.append('search', params.search);
    }
    
    if (params?.location) {
      queryParams.append('location', params.location);
    }
    
    if (params?.file_type) {
      queryParams.append('file_type', params.file_type);
    }
    
    if (params?.processing_status) {
      queryParams.append('processing_status', params.processing_status);
    }
    
    if (params?.page) {
      queryParams.append('page', params.page.toString());
    }
    
    if (params?.limit) {
      queryParams.append('limit', params.limit.toString());
    }
    
    if (params?.ordering) {
      queryParams.append('ordering', params.ordering);
    }
    
    const url = params ? `${ApiEndpoints.floorPlans.list}?${queryParams.toString()}` : ApiEndpoints.floorPlans.list;
    const response = await api.get(url);
    return response.data;
  },

  /**
   * Get a specific floor plan by ID
   */
  getFloorPlanById: async (id: string): Promise<FloorPlan> => {
    const response = await api.get(ApiEndpoints.floorPlans.detail(id));
    return response.data;
  },

  /**
   * Upload a new floor plan
   */
  uploadFloorPlan: async (floorPlan: FloorPlanUploadInput): Promise<FloorPlan> => {
    const formData = new FormData();
    formData.append('name', floorPlan.name);
    
    if (floorPlan.description) {
      formData.append('description', floorPlan.description);
    }
    
    // Location is now mandatory
    if (!floorPlan.location) {
      throw new Error('Location is required for floor plan upload');
    }
    formData.append('location_id', floorPlan.location);
    
    formData.append('file', floorPlan.file);
    
    console.log('Uploading floor plan with data:', {
      name: floorPlan.name,
      description: floorPlan.description,
      location_id: floorPlan.location,
      file: {
        name: floorPlan.file.name,
        size: floorPlan.file.size,
        type: floorPlan.file.type,
        lastModified: floorPlan.file.lastModified
      }
    });
    
    try {
      const response = await apiFormData.post(ApiEndpoints.floorPlans.upload, formData);
      return response.data;
    } catch (error: any) {
      console.error('Floor plan upload failed:', error);
      
      // Simplified error handling - let the component handle validation errors
      // Just re-throw the original error so the component can handle it properly
      throw error;
    }
  },



  /**
   * Update an existing floor plan
   */
  updateFloorPlan: async (id: string, floorPlan: FloorPlanUpdateInput): Promise<FloorPlan> => {
    const response = await api.patch(ApiEndpoints.floorPlans.detail(id), floorPlan);
    return response.data;
  },

  /**
   * Update floor plan image
   */
  updateFloorPlanImage: async (id: string, formData: FormData): Promise<FloorPlan> => {
    const response = await apiFormData.patch(`${ApiEndpoints.floorPlans.detail(id)}update-image/`, formData);
    return response.data;
  },

  /**
   * Delete a floor plan
   */
  deleteFloorPlan: async (id: string): Promise<void> => {
    await api.delete(ApiEndpoints.floorPlans.detail(id));
  },


  /**
   * Get floor plan tile URL for interactive viewing
   */
  getFloorPlanTileUrl: (id: string, zoom: number, x: number, y: number): string => {
    return ApiEndpoints.floorPlans.tile(id, zoom, x, y);
  },

  /**
   * Get floor plans for a specific location
   */
  getLocationFloorPlans: async (locationId: string): Promise<FloorPlan[]> => {
    const response = await api.get(ApiEndpoints.floorPlans.locationFloorPlans(locationId));
    return response.data;
  },

  /**
   * Get location hierarchy with floor plan counts
   */
  getLocationHierarchy: async (): Promise<LocationHierarchy[]> => {
    const response = await api.get(ApiEndpoints.LocationrtkQuery.locations.hierarchy);
    // Handle both direct array and paginated response formats
    return Array.isArray(response.data) ? response.data : (response.data.results || []);
  },

  /**
   * Get locations suitable for floor plan upload
   * Returns a simplified list of locations formatted for dropdown selection
   */
  getLocationsForUpload: async (): Promise<{ id: string; name: string; location_type: string }[]> => {
    try {
      const response = await api.get(ApiEndpoints.LocationrtkQuery.locations.hierarchy);
      console.log('getLocationsForUpload response:', response.data);
      
      // Handle both direct array and paginated response formats
      const locations = Array.isArray(response.data) ? response.data : (response.data.results || []);
      
      // Transform the response to match our expected format
      const transformedLocations = locations.map((location: any) => ({
        id: location.id,
        name: location.name,
        location_type: location.location_type || 'Location',
        parent_location: location.parent_location,
        site_name: location.site_name,
        has_floor_plans: location.has_floor_plans,
        floor_plan_count: location.floor_plan_count
      }));
      
      console.log('Transformed locations:', transformedLocations);
      return transformedLocations;
    } catch (error) {
      console.error('Failed to fetch locations for floor plan upload:', error);
      // Return empty array on error to prevent component crashes
      return [];
    }
  },

  /**
   * Get floor plan statistics
   */
  getFloorPlanStats: async (): Promise<FloorPlanStats> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/stats/`);
    return response.data;
  },

  /**
   * Download floor plan file
   */
  downloadFloorPlan: async (id: string): Promise<Blob> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/${id}/download/`, {
      responseType: 'blob',
    //   uncomment for no explicit cache control 
    // headers: {
    //   'Cache-Control': 'no-cache',
    //   'Pragma': 'no-cache'
    // }
    });
    return response.data;
  },

  /**
   * Retry processing for a failed floor plan
   */
  retryProcessing: async (id: string): Promise<FloorPlan> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.detail(id)}retry-processing/`);
    return response.data;
  },

  /**
   * Associate floor plan with a location
   */
  associateWithLocation: async (id: string, locationId: string): Promise<FloorPlan> => {
    const response = await api.patch(ApiEndpoints.floorPlans.detail(id), {
      location: locationId,
    });
    return response.data;
  },

  /**
   * Remove location association from floor plan
   */
  removeLocationAssociation: async (id: string): Promise<FloorPlan> => {
    const response = await api.patch(ApiEndpoints.floorPlans.detail(id), {
      location: null,
    });
    return response.data;
  },

  /**
   * Search floor plans by name or description
   */
  searchFloorPlans: async (query: string, limit = 10): Promise<FloorPlan[]> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.list}?search=${encodeURIComponent(query)}&limit=${limit}`);
    return response.data.results || [];
  },


  //  below two are not active so time beign commented
  // /**
  //  * Get floor plans by file type
  //  */
  // getFloorPlansByType: async (fileType: 'PDF' | 'JPG' | 'PNG'): Promise<FloorPlan[]> => {
  //   const response = await api.get(`${ApiEndpoints.floorPlans.list}?file_type=${fileType}`);
  //   return response.data.results || [];
  // },

  // /**
  //  * Get floor plans by processing status
  //  */
  // getFloorPlansByStatus: async (status: 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED'): Promise<FloorPlan[]> => {
  //   const response = await api.get(`${ApiEndpoints.floorPlans.list}?processing_status=${status}`);
  //   return response.data.results || [];
  // },
};

export default floorPlanService;