/**
 * Type guard to check if an error object contains a data.error message
 * @param error The error object to check
 * @returns Type predicate indicating if the error has a data.error message
 */
export const isErrorWithMessage = (error: unknown): error is { data: { error: string } } => {
  return (
    typeof error === 'object' &&
    error !== null &&
    'data' in error &&
    typeof error.data === 'object' &&
    error.data !== null &&
    'error' in error.data &&
    typeof error.data.error === 'string'
  );
};

/**
 * Extracts a human-readable error message from various error formats
 * @param error The error object
 * @returns A string error message
 */
export const getErrorMessage = (error: unknown): string => {
  if (isErrorWithMessage(error)) {
    return error.data.error;
  }
  
  if (error instanceof Error) {
    return error.message;
  }
  
  return 'An unknown error occurred';
};