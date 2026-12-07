/**
 * Validate email format
 * @param email - Email to validate
 * @returns Boolean indicating if email is valid
 */
export const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

/**
 * Validate password strength
 * @param password - Password to validate
 * @returns Boolean indicating if password is strong enough
 */
export const isStrongPassword = (password: string): boolean => {
  // At least 8 characters, 1 uppercase, 1 lowercase, 1 number, 1 special character
  const passwordRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$/;
  return passwordRegex.test(password);
};

/**
 * Get password strength feedback
 * @param password - Password to check
 * @returns Object with score and feedback
 */
export const getPasswordStrength = (password: string): { score: number; feedback: string } => {
  if (!password) {
    return { score: 0, feedback: 'Password is required' };
  }
  
  let score = 0;
  const feedback = [];
  
  // Length check
  if (password.length < 8) {
    feedback.push('Password should be at least 8 characters');
  } else {
    score += 1;
  }
  
  // Uppercase check
  if (!/[A-Z]/.test(password)) {
    feedback.push('Add an uppercase letter');
  } else {
    score += 1;
  }
  
  // Lowercase check
  if (!/[a-z]/.test(password)) {
    feedback.push('Add a lowercase letter');
  } else {
    score += 1;
  }
  
  // Number check
  if (!/\d/.test(password)) {
    feedback.push('Add a number');
  } else {
    score += 1;
  }
  
  // Special character check
  if (!/[@$!%*?&]/.test(password)) {
    feedback.push('Add a special character (@$!%*?&)');
  } else {
    score += 1;
  }
  
  return {
    score,
    feedback: feedback.join(', ') || 'Strong password',
  };
};

/**
 * Validate URL format
 * @param url - URL to validate
 * @returns Boolean indicating if URL is valid
 */
export const isValidUrl = (url: string): boolean => {
  try {
    new URL(url);
    return true;
  } catch (error) {
    return false;
  }
};

/**
 * Validate phone number format
 * @param phoneNumber - Phone number to validate
 * @returns Boolean indicating if phone number is valid
 */
export const isValidPhoneNumber = (phoneNumber: string): boolean => {
  // Basic phone validation (at least 10 digits)
  const phoneRegex = /^\+?[\d\s()-]{10,}$/;
  return phoneRegex.test(phoneNumber);
};

/**
 * Validate date format (YYYY-MM-DD)
 * @param dateString - Date string to validate
 * @returns Boolean indicating if date is valid
 */
export const isValidDate = (dateString: string): boolean => {
  // Check format
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateString)) {
    return false;
  }
  
  // Check if date is valid
  const date = new Date(dateString);
  return !isNaN(date.getTime());
};

/**
 * Check if a date is in the future
 * @param dateString - Date string to check
 * @returns Boolean indicating if date is in the future
 */
export const isFutureDate = (dateString: string): boolean => {
  if (!isValidDate(dateString)) {
    return false;
  }
  
  const date = new Date(dateString);
  const today = new Date();
  date.setHours(0, 0, 0, 0);
  today.setHours(0, 0, 0, 0);
  
  return date > today;
};

export const isServerDocument = (doc: any): boolean => {
  return doc && typeof doc === 'object' && 'id' in doc && !(doc instanceof File);
};

export const isEmptyNumber = (value: any) =>
  value === null || value === undefined || Number.isNaN(value);

/**
 * Check if a date is in the past
 * @param dateString - Date string to check
 * @returns Boolean indicating if date is in the past
 */
export const isPastDate = (dateString: string): boolean => {
  if (!isValidDate(dateString)) {
    return false;
  }
  
  const date = new Date(dateString);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  
  return date < today;
};