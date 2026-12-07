import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Box } from '@mui/material';
import DepartmentForm from '../../components/departments/DepartmentForm';
import assetService from '../../services/assetService';
import { Department } from '@/types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';

const DepartmentCreatePage: React.FC = () => {
  const navigate = useNavigate();
  
  // Auto pagination navigation
  const { toListing } = useAutoPaginationNavigation(navigate, '/departments');

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<boolean>(false);

  const handleSubmit = async (departmentData: Partial<Department>) => {
    try {
      setError(null);
      await assetService.createDepartment(departmentData);
      setSuccess(true);

      // The DepartmentForm will handle navigation after successful submission
      // No need to navigate here as well
    } catch (err) {
      console.error('Department creation failed:', err);
      setError('Failed to create department. Please try again.');
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Create New Department</h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          {error && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {error}
            </Alert>
          )}

          {success && (
            <Alert severity="success" sx={{ mb: 3 }}>
              Department creation initiated successfully! Redirecting...
            </Alert>
          )}

          <Box sx={{ mt: 3 }}>
            <DepartmentForm
              onSubmit={handleSubmit}
            />
          </Box>
        </div>
      </div>
    </div>
  );
};

export default DepartmentCreatePage;
