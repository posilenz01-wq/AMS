import React from 'react';
import { 
  Box, 
  Typography, 
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Link
} from '@mui/material';
import { 
  Error as ErrorIcon
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import styles from './bulk-upload.module.scss';
import Images from '@/assets/Images';

interface BulkUploadErrorPageProps {
  errorData: any;
  onBack?: () => void;
}

export interface BulkUploadError {
  row: number;
  data: {
    role: string;
    company: string;
    location: string;
    role_name: string;
    role_type: string;
    role_description: string;
  };
  errors?: {
    [field: string]: string[];
  };
}

/**
 * Error display page component for Bulk Upload functionality
 * Shows error messages from bulk upload operations
 */
const BulkUploadErrorPage: React.FC<BulkUploadErrorPageProps> = ({
  errorData,
  onBack
}) => {
  const navigate = useNavigate();
  
  // Extract error messages from the data
  const getErrorMessages = () => {
    if (!errorData) return [];

    if (Array.isArray(errorData.errorData)) {
      const flattenErrors = (obj: any, prefix = ''): string[] => {
        const results: string[] = [];
        Object.entries(obj).forEach(([key, value]) => {
          const fieldName = prefix ? `${prefix}.${key}` : key;
          if (Array.isArray(value)) {
            results.push(...value.map((msg) => `${fieldName}: ${msg}`));
          } else if (typeof value === 'object' && value !== null) {
            results.push(...flattenErrors(value, fieldName));
          } else {
            results.push(`${fieldName}: ${value}`);
          }
        });
        return results;
      };

      const allErrors = errorData.errorData.flatMap((item: BulkUploadError) => {
        if (item.errors && typeof item.errors === 'object') {
          return flattenErrors(item.errors).map(error => `Row ${item.row} - ${error}`);
        }
        return [];
      });

      return allErrors;
    }

    // Fallback: if there’s a direct `errors` array or object
    if (errorData.errors && typeof errorData.errors === 'object') {
      const flattenErrors = (obj: any, prefix = ''): string[] => {
        const results: string[] = [];
        Object.entries(obj).forEach(([key, value]) => {
          const fieldName = prefix ? `${prefix}.${key}` : key;
          if (Array.isArray(value)) {
            results.push(...value.map((msg) => `${fieldName}: ${msg}`));
          } else if (typeof value === 'object' && value !== null) {
            results.push(...flattenErrors(value, fieldName));
          } else {
            results.push(`${fieldName}: ${value}`);
          }
        });
        return results;
      };
      return flattenErrors(errorData.errors);
    }

    if (Array.isArray(errorData.errors)) {
      return errorData.errors;
    }

    return [];
  };
  
  const errorMessages = getErrorMessages();
  const fileName = errorData.name || errorData.file_name || 'File';
  
  // Handle back button click
  const handleBack = () => {
    if (onBack) {
      onBack();
    } else {
      navigate(-1); // Go back to previous page
    }
  };
  
  return (
    <Box className={styles.errorPageContainer}>
      <Box className={styles.errorPageHeader}>
        <Link onClick={handleBack} className={styles.errorPageBack}>
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        <Typography variant="h4" component="h1">
          Errors ({errorMessages.length})
        </Typography>
      </Box>
      
      <TableContainer component={Paper} elevation={0} sx={{ mt: 3 }}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>File Name</TableCell>
              <TableCell>Errors</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {errorMessages.length > 0 ? (
              errorMessages.map((error, index) => (
                <TableRow key={index}>
                  {index === 0 && (
                    <TableCell 
                      rowSpan={errorMessages.length}
                      sx={{ verticalAlign: 'top', width: '30%' }}
                    >
                      {fileName}
                    </TableCell>
                  )}
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'flex-start' }}>
                      <ErrorIcon 
                        color="error" 
                        fontSize="small" 
                        sx={{ mr: 1, mt: 0.5 }} 
                      />
                      <Typography>{error}</Typography>
                    </Box>
                  </TableCell>
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell>{fileName}</TableCell>
                <TableCell>
                  <Typography color="textSecondary">
                    No error details available
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  );
};

export default BulkUploadErrorPage;