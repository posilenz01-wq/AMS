/**
 * Interface representing a site in the system
 */
export interface Site {
  id: string;
  name: string;
  code: string;
  address?: string;
  city?: string;
  state?: {
    id: string;
    name: string;
  };
  country?: {
    id: string;
    name: string;
  };
  postal_code?: string;
  created_at?: string;
  updated_at?: string;
}