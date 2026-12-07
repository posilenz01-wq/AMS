import { Alert, AlertTitle, Box, Button, Typography } from '@mui/material';
import React from 'react';
import { useCompany } from '../../../contexts/CompanyContext';
import CompanySwitcher from '../CompanySwitcher';

// Define a more specific error type
interface ApiError {
  message?: string;
  detail?: string;
  status?: number;
  [key: string]: unknown;
}

interface CompanyErrorHandlerProps {
  error: ApiError | null | undefined;
  resetError?: () => void;
  children: React.ReactNode;
}

const CompanyErrorHandler: React.FC<CompanyErrorHandlerProps> = ({
  error,
  resetError,
  children,
}) => {
  const { availableCompanies } = useCompany();
  
  // If there's no error, render children
  if (!error) {
    return <>{children}</>;
  }
  
  // Check if this is a company-related error
  const isCompanyError = 
    (error.message && typeof error.message === 'string' && error.message.toLowerCase().includes('company')) ||
    (error.detail && typeof error.detail === 'string' && error.detail.toLowerCase().includes('company')) ||
    error.status === 403;
  
  // If it's not a company error, just render a generic error
  if (!isCompanyError) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        <AlertTitle>Error</AlertTitle>
        {error.message || 'An error occurred'}
        {resetError && (
          <Button 
            variant="outlined" 
            size="small" 
            onClick={resetError}
            sx={{ mt: 1 }}
          >
            Try Again
          </Button>
        )}
      </Alert>
    );
  }
  
  // Handle company-specific errors
  return (
    <Alert severity="error" sx={{ mb: 2 }}>
      <AlertTitle>Company Access Error</AlertTitle>
      <Typography variant="body2" gutterBottom>
        {error.message || error.detail || 'You do not have access to this resource in the current company context.'}
      </Typography>
      
      {availableCompanies && availableCompanies.length > 1 && (
        <Box mt={2}>
          <Typography variant="body2" gutterBottom>
            Try switching to a different company:
          </Typography>
          <CompanySwitcher />
        </Box>
      )}
      
      {resetError && (
        <Button 
          variant="outlined" 
          size="small" 
          onClick={resetError}
          sx={{ mt: 1 }}
        >
          Try Again
        </Button>
      )}
    </Alert>
  );
};

export default CompanyErrorHandler;