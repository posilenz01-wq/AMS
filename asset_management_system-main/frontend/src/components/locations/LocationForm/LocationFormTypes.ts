import { Site } from '../../../types/site';

/**
 * Interface representing a location in the form
 */
export interface LocationOption {
  id: string;
  name: string;
  location_type: string;
}

/**
 * Interface for the location form data
 */
export interface LocationFormData {
  name: string;
  site: Site;
  locationType: string;
  description?: string;
  parentLocation?: LocationOption | null;
}

/**
 * Interface for the location form props
 */
export interface LocationFormProps {
  isEdit?: boolean;
  locationId?: string;
  initialData?: Partial<LocationFormData>;
  onSubmitSuccess?: () => void;
}

/**
 * Interface for the workflow transaction response
 */
export interface WorkflowTransactionResponse {
  success: boolean;
  transaction?: {
    id: string;
    transaction_id: string;
    workflow_template: {
      id: string;
      name: string;
    };
    status: string;
    current_approval_level: number;
    submission_date: string;
    estimated_completion_date: string;
    entity_creation_status: 'pending' | 'completed';
  };
  message?: string;
}

/**
 * Interface for the location creation response
 */
export interface LocationCreationResponse {
  id?: string;
  name?: string;
  site?: string;
  location_type?: string;
  description?: string;
  parent_location?: string | null;
  entity_creation_status?: 'pending' | 'completed';
}