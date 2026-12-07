// src/types/user.types.ts

export interface User {
  id: string;
  username?: string;
  email?: string;
  first_name?: string;
  last_name?: string;
  name?: string;
  position?: string,
  employee_id?: string,
  phone_number?: string,
  reporting_manager?: string,
  is_active: boolean,
  department?: string,
  additional_info?: {
    profile_picture: string | null,
    bio: string,
    date_of_birth: null | string,
    address: string,
  },
}
