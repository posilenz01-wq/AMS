/**
 * API utilities for Bulk Upload functionality
 */
import axios from 'axios';
import { BulkUploadFile, BulkAction } from './types';
import { API_URL } from '@/config/api.config';
import { downloadBlob } from '@/utils/helpers';

// Base API URL - should be configured from environment or config
const API_BASE_URL = API_URL;

/**
 * Fetch bulk upload files for a specific page.
 *
 * The grid-customisation schema (entity "bulk_upload") keys columns off raw
 * backend field names (file_name, status, created_by_detail.name, ...). We
 * spread the raw row first so those keys are preserved, and only add a few
 * aliases on top for back-compat with the error-page consumer.
 *
 * @param entity_type - Entity type for filtering
 * @param page - Page number (1-indexed)
 * @param page_size - Number of items per page
 * @param extraParams - Runtime table-config filter/ordering params (cf=true path)
 */
export const fetchBulkUploadFiles = async (
  entity_type: string,
  page: number = 1,
  page_size: number = 10,
  extraParams: Record<string, unknown> = {}
): Promise<{ results: BulkUploadFile[]; count: number }> => {
  try {
    const response = await axios.get(
      `${API_BASE_URL}/bulk-uploads/uploads/`,
      {
        params: {
          entity_type,
          page,
          limit: page_size,
          cf: 'true',
          ...extraParams,
        }
      }
    );

    const files = (response.data.results ?? []).map((item: Record<string, unknown> & { file_name?: string; status?: string; data?: { errors?: unknown } }) => ({
      // Raw backend fields first — required by the schema-driven grid:
      ...item,
      // status normalised to the internal union for the status badge / chip:
      status: mapStatusFromApi(item.status ?? ''),
      // Back-compat aliases for the error page and any legacy consumer:
      name: item.file_name || '',
      errorData: item?.data?.errors || [],
    }));

    return {
      results: files,
      count: response.data.count || 0
    };
  } catch (error) {
    console.error('Error fetching bulk upload files:', error);
    throw error;
  }
};

/**
 * Map API status to our internal status format
 */
const mapStatusFromApi = (apiStatus: string): 'success' | 'partial_success' | 'error' | 'processing' | 'pending' => {
  switch (apiStatus?.toLowerCase()) {
    case 'success':
    case 'completed':
      return 'success';
    case 'partial_success':
      return 'partial_success';
    case 'error':
    case 'failed':
      return 'error';
    case 'processing':
    case 'in_progress':
      return 'processing';
    default:
      return 'pending';
  }
};

/**
 * Upload a file for bulk processing.
 * For asset_images: `file` is the ZIP and `secondFile` is the Excel mapping file.
 * For all other types: `file` is the single Excel/CSV; `secondFile` is ignored.
 */
export const uploadBulkFile = async (
  endpoint: string,
  file: File,
  action: BulkAction = 'add',
  secondFile?: File,
): Promise<any> => {
  try {
    const formData = new FormData();
    const uploadType = mapEndpointToUploadType(endpoint);
    const companyId = localStorage.getItem('companyId');

    formData.append('upload_type', uploadType);

    if (uploadType === 'asset_images') {
      // Two-file upload: zip_file (images) + mapping_file (Excel mapping)
      formData.append('zip_file', file);
      if (secondFile) {
        formData.append('mapping_file', secondFile);
      }
      // No company ID for asset_images (uses tenant context)
    } else {
      formData.append('file', file);
      if (companyId) {
        formData.append('company', companyId);
      }
    }

    let apiEndpoint: string;
    if (uploadType === 'asset_images') {
      apiEndpoint = `${API_BASE_URL}/bulk-uploads/generic-entity-file-upload/`;
    } else if (action === 'multi_value') {
      apiEndpoint = `${API_BASE_URL}/bulk-uploads/bulk-multi-value-update-parse/`;
    } else if (action === 'edit') {
      apiEndpoint = `${API_BASE_URL}/bulk-uploads/bulk-update-parse/`;
    } else {
      apiEndpoint = `${API_BASE_URL}/bulk-uploads/bulk-upload-parse/`;
    }

    const response = await axios.post(apiEndpoint, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  } catch (error) {
    console.error('Error uploading bulk file:', error);
    throw error;
  }
};

/**
 * Map endpoint to upload_type for the API
 */
const mapEndpointToUploadType = (endpoint: string): string => {
  // Extract the entity type from the endpoint (e.g., "bulk-upload/assets" -> "assets")
  const parts = endpoint.split('/');
  const entityType = parts[parts.length - 1] || '';
  
  // Map entity type to upload_type
  switch (entityType.toLowerCase()) {
    case 'assets':
      return 'asset';
    case 'asset_images':
      return 'asset_images';
    case 'users':
      return 'user';
    case 'departments':
      return 'department';
    case 'locations':
      return 'location';
    case 'categories':
      return 'asset_category';
    case 'sites':
      return 'site';
    case 'supplier':
      return 'supplier';
    case 'manufacturer':
      return 'manufacturer';
    case 'model':
      return 'model';
    case 'asset_status':
      return 'asset_status';
    case 'asset_condition':
      return 'asset_condition';
    default:
      return `${entityType}`;
  }
};

/**
 * Download a template file for bulk upload
 * @param endpoint - API endpoint for the specific bulk upload page
 * @returns Promise that resolves when download is initiated
 */
export const downloadTemplate = async (endpoint: string, action: BulkAction = 'add'): Promise<void> => {
  try {
    // Extract the entity type from the endpoint
    const parts = endpoint.split('/');
    const entityType = parts[parts.length - 1] || '';

    // Map to the expected entitytype format for the query parameter
    const mappedEntityType = mapEndpointToEntityType(entityType);

    // Get the appropriate flag for the URL path
    const urlFlag = mapEndpointToUploadType(endpoint);

    // asset_images uses a dedicated mapping template endpoint
    let templateUrl: string;
    if (urlFlag === 'asset_images') {
      templateUrl = `${API_BASE_URL}/templates/asset_images/mapping/download/`;
    } else if (action === 'multi_value') {
      templateUrl = `${API_BASE_URL}/templates/${urlFlag}/multi-value/download/`;
    } else {
      templateUrl = action === 'edit'
        ? `${API_BASE_URL}/templates/${urlFlag}/update/download/`
        : `${API_BASE_URL}/templates/${urlFlag}/download/`;
    }

    const response = await axios.get(templateUrl, {
      params: { entity_type: mappedEntityType },
      responseType: 'blob',
    });

    const suffix = urlFlag === 'asset_images'
      ? '-mapping-template'
      : action === 'multi_value'
      ? '-multi-value-update-template'
      : action === 'edit'
      ? '-update-template'
      : '-template';
    downloadBlob(new Blob([response.data]), `${entityType}${suffix}.xlsx`);
  } catch (error) {
    console.error('Error downloading template:', error);
    throw error;
  }
};

/**
 * Map endpoint entity to entitytype for template download
 */
const mapEndpointToEntityType = (entityType: string): string => {
  // Map entity type to the expected format for the API
  switch (entityType.toLowerCase()) {
    case 'assets':
      return 'asset';
    case 'asset_images':
      return 'asset_images';
    case 'users':
      return 'user';
    case 'departments':
      return 'department';
    case 'locations':
      return 'location';
    case 'categories':
      return 'asset_category';
    case 'sites':
      return 'site';
    case 'supplier':
      return 'supplier';
    case 'manufacturer':
      return 'manufacturer';
    case 'model':
      return 'model';
    case 'asset_status':
      return 'asset_status';
    case 'asset_condition':
      return 'asset_condition';
    case 'reader':
      return 'reader';
    case 'vehicle':
      return 'vehicle';
    default:
      return entityType.slice(0, -1); // Remove trailing 's' if present
  }
};

/**
 * View uploaded file details
 * @param endpoint - API endpoint for the specific bulk upload page
 * @param fileId - ID of the file to view
 * @returns Promise with file details
 */
export const viewFile = async (endpoint: string, fileId: string): Promise<any> => {
  try {
    const response = await axios.get(`${API_BASE_URL}/${endpoint}/files/${fileId}/`);
    return response.data;
  } catch (error) {
    console.error('Error viewing file:', error);
    throw error;
  }
};

/**
 * Fetch detailed upload data including errors
 * @param fileId - ID of the file to fetch details for
 * @returns Promise with detailed upload data
 */
export const fetchUploadDetails = async (fileId: string): Promise<any> => {
  try {
    const response = await axios.get(`${API_BASE_URL}/bulk-uploads/uploads/${fileId}/`);
    return response.data;
  } catch (error) {
    console.error('Error fetching upload details:', error);
    throw error;
  }
};