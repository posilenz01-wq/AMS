import {
  AccountTree as AccountTreeIcon,
  ArrowBack as ArrowBackIcon,
  Business as BusinessIcon,
  Edit as EditIcon
} from '@mui/icons-material';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Container,
  Divider,
  Grid,
  IconButton,
  Paper,
  Tooltip,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { Department } from '../../../types/asset.types';

interface DepartmentDetailProps {
  departmentId?: string;
}

const DepartmentDetail: React.FC<DepartmentDetailProps> = ({ departmentId: propDepartmentId }) => {
  const navigate = useNavigate();
  const { id: urlDepartmentId } = useParams<{ id: string }>();
  
  const departmentId = propDepartmentId || urlDepartmentId;
  
  const [department, setDepartment] = useState<Department | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    if (departmentId) {
      loadDepartment();
    }
  }, [departmentId]);
  
  const loadDepartment = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const data = await assetService.getDepartmentById(departmentId!);
      setDepartment(data);
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      console.error('Error loading department:', err);
      setError('Failed to load department details');
    }
  };
  
  const handleBack = () => {
    navigate('/departments');
  };
  
  const handleEdit = () => {
    navigate(`/departments/${departmentId}/edit`);
  };
  
  const handleViewHierarchy = () => {
    navigate(`/departments/hierarchy?companyId=${department?.company}&rootDepartmentId=${departmentId}`);
  };
  
  const handleViewCompany = () => {
    if (department?.company) {
      navigate(`/companies/${department.company}`);
    }
  };
  
  if (loading) {
    return (
      <Container maxWidth="lg">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );
  }
  
  if (error || !department) {
    return (
      <Container maxWidth="lg">
        <Box sx={{ mt: 4, mb: 4 }}>
          <Button
            variant="outlined"
            startIcon={<ArrowBackIcon />}
            onClick={handleBack}
          >
            Back to Departments
          </Button>
        </Box>
        
        <Paper sx={{ p: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error || 'Department not found'}</Typography>
        </Paper>
      </Container>
    );
  }
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mt: 4, mb: 4 }}>
        <Grid container spacing={3} alignItems="center">
          <Grid item>
            <Button
              variant="outlined"
              startIcon={<ArrowBackIcon />}
              onClick={handleBack}
            >
              Back to Departments
            </Button>
          </Grid>
          <Grid item xs>
            <Typography variant="h4" component="h1" gutterBottom>
              {department.department_code && `[${department.department_code}] `}{department.name}
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
              {department.company_name && (
                <Chip 
                  icon={<BusinessIcon />} 
                  label={department.company_name} 
                  color="primary" 
                  variant="outlined" 
                  onClick={handleViewCompany}
                  clickable
                />
              )}
            </Box>
          </Grid>
          <Grid item>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Tooltip title="Edit Department">
                <Button
                  variant="contained"
                  color="primary"
                  startIcon={<EditIcon />}
                  onClick={handleEdit}
                >
                  Edit
                </Button>
              </Tooltip>
              <Tooltip title="View in Hierarchy">
                <IconButton color="primary" onClick={handleViewHierarchy}>
                  <AccountTreeIcon />
                </IconButton>
              </Tooltip>
            </Box>
          </Grid>
        </Grid>
      </Box>
      
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Department Details
              </Typography>
              <Divider sx={{ mb: 2 }} />
              
              <Grid container spacing={2}>
                <Grid item xs={4}>
                  <Typography variant="subtitle2" color="text.secondary">
                    Code
                  </Typography>
                </Grid>
                <Grid item xs={8}>
                  <Typography>{department.department_code || '-'}</Typography>
                </Grid>
                
                <Grid item xs={4}>
                  <Typography variant="subtitle2" color="text.secondary">
                    Name
                  </Typography>
                </Grid>
                <Grid item xs={8}>
                  <Typography>{department.name}</Typography>
                </Grid>
                
                <Grid item xs={4}>
                  <Typography variant="subtitle2" color="text.secondary">
                    Company
                  </Typography>
                </Grid>
                <Grid item xs={8}>
                  <Typography>
                    {department.company_name ? (
                      <Button
                        color="primary"
                        size="small"
                        onClick={handleViewCompany}
                        sx={{ p: 0, minWidth: 'auto', textTransform: 'none' }}
                      >
                        {department.company_name}
                      </Button>
                    ) : '-'}
                  </Typography>
                </Grid>
                
                <Grid item xs={4}>
                  <Typography variant="subtitle2" color="text.secondary">
                    Description
                  </Typography>
                </Grid>
                <Grid item xs={8}>
                  <Typography>
                    {department.description || 'No description provided'}
                  </Typography>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Container>
  );
};

export default DepartmentDetail;
