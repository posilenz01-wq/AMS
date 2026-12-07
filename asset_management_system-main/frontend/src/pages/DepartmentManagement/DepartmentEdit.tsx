import { Alert, Box, Container, Typography } from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import DepartmentForm from '../../components/departments/DepartmentForm';
import assetService from '../../services/assetService';
import { Department } from '../../types/asset.types';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';

const DepartmentEditPage: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation
  const { backToListing } = useAutoPaginationNavigation(navigate, '/departments');
  
  const [department, setDepartment] = useState<Department | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<boolean>(false);
  
  useEffect(() => {
    if (id) {
      loadDepartment();
    }
  }, [id]);
  
  const loadDepartment = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await assetService.getDepartmentById(id!);
      setDepartment(data);
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      console.error('Error loading department:', err);
      setError('Failed to load department details');
    }
  };
  
  const handleSubmit = async (data: Partial<Department>, changeReason?: string) => {
    try {
      setError(null);
      await assetService.updateDepartment(id!, {...data, change_reason: changeReason});
      setSuccess(true);
      
      // The DepartmentForm will handle navigation after successful submission
      // No need to navigate here as well
    } catch (err) {
      console.error('Error updating department:', err);
      setError('Failed to update department. Please check your input and try again.');
      throw err;
    }
  };
  
  if (loading) {
    return (
      <Container maxWidth="lg">
        <Typography variant="h4" component="h1" gutterBottom>
          Edit Department
        </Typography>
        <Box sx={{ mt: 3 }}>
          <Typography>Loading department details...</Typography>
        </Box>
      </Container>
    );
  }
  
  if (error && !department) {
    return (
      <Container maxWidth="lg">
        <Typography variant="h4" component="h1" gutterBottom>
          Edit Department
        </Typography>
        <Alert severity="error" sx={{ mt: 3 }}>
          {error}
        </Alert>
      </Container>
    );
  }
  
  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Edit Department</h3>

      <div className="appGridContainer">
        <div className="gridWrapper">
          {error && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {error}
            </Alert>
          )}

          {success && (
            <Alert severity="success" sx={{ mb: 3 }}>
              Department updated successfully! Redirecting...
            </Alert>
          )}

          <Box sx={{ mt: 3 }}>
            {department && (
              <DepartmentForm
                initialData={department}
                isEdit
                onSubmit={handleSubmit}
              />
            )}
          </Box>
        </div>
      </div>
    </div>
  );

};

export default DepartmentEditPage;