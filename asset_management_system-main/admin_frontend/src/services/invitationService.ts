import { ApiEndpoints } from "./ApiUrls";

// Response types
export interface ValidateInvitationResponse {
  success: boolean;
  tempToken: string;
  userEmail: string;
  orgName: string;
  expiresIn: number;
}

export interface SetupPasswordResponse {
  success: boolean;
  message: string;
  accessToken?: string;
  user?: {
    id: string;
    email: string;
    firstName: string;
    lastName: string;
  };
  redirect?: string;
}

// Validation result type for password strength
export interface ValidationResult {
  length: boolean;
  uppercase: boolean;
  lowercase: boolean;
  number: boolean;
  special: boolean;
  isValid: boolean;
}

/**
 * Validates an invitation token and organization ID
 * @param data Object containing invitation token and organization ID
 * @returns Promise with validation response
 */
export const validateInvitation = async (data: {
  invitation: string;
  organization: string;
}): Promise<ValidateInvitationResponse> => {
  const response = await fetch(ApiEndpoints.auth.validateInvitation, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(data)
  });
  
  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.message || 'Failed to validate invitation');
  }
  
  return response.json();
};

/**
 * Sets up a password for an invited user
 * @param data Object containing password and temporary token
 * @returns Promise with setup response
 */
export const setupPassword = async (data: {
  password: string;
  tempToken: string;
}): Promise<SetupPasswordResponse> => {
  const response = await fetch(ApiEndpoints.auth.setupPassword, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${data.tempToken}`
    },
    body: JSON.stringify({
      password: data.password
    })
  });
  
  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.message || 'Failed to setup password');
  }
  
  return response.json();
};

/**
 * Validates password strength
 * @param password Password to validate
 * @returns Validation result with individual checks and overall validity
 */
export const validatePassword = (password: string): ValidationResult => {
  const results = {
    length: password.length >= 8,
    uppercase: /[A-Z]/.test(password),
    lowercase: /[a-z]/.test(password),
    number: /[0-9]/.test(password),
    special: /[^A-Za-z0-9]/.test(password),
    isValid: false
  };
  
  // Check if all individual validations pass
  results.isValid = 
    results.length && 
    results.uppercase && 
    results.lowercase && 
    results.number && 
    results.special;
    
  return results;
};

/**
 * Gets error message from error object
 * @param error Error object
 * @returns Formatted error message
 */
export const getErrorMessage = (error: unknown): string => {
  if (error instanceof Error) {
    return error.message;
  }
  return String(error);
};