import { useAuth0 } from '@auth0/auth0-react';
import { Box, Button, CircularProgress, Typography } from '@mui/material';
import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import ConditionBuilder from '../../components/workflows/ConditionBuilder/ConditionBuilder';
import { useGetWorkflowTemplateByIdQuery } from '../../store/api/workflowTemplateApi';
import { getUsersRoles } from '../../utils/getUsersRoles';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';

const WorkflowConditionBuilderPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user, isAuthenticated } = useAuth0();
  const navigate = useNavigate();
  const [isCheckingRole, setIsCheckingRole] = useState(true);
  const [hasWorkflowDefinitionAccess, setHasWorkflowDefinitionAccess] = useState(false);
  
  // Use a ref to avoid unnecessary re-checks
  const roleCheckedRef = useRef(false);
  
  // Get workflow template
  const { data: template, isLoading: isLoadingTemplate, error } = useGetWorkflowTemplateByIdQuery(
    id || '',
    { skip: !id }
  );

  useEffect(() => {
    const checkUserRole = async () => {
      // Skip if we've already checked the role
      if (roleCheckedRef.current) {
        setIsCheckingRole(false);
        return;
      }
      
      if (isAuthenticated && user) {
        try {
          // This will use the cache if available
          const roles = await getUsersRoles(user);
          // Check if user has workflow definition access
          const hasAccess = roles.some(role =>
            role.name.toLowerCase().includes('admin') ||
            role.name.toLowerCase().includes('workflow')
          );
          
          setHasWorkflowDefinitionAccess(hasAccess);
          roleCheckedRef.current = true;
          
          if (!hasAccess) {
            navigate('/unauthorized');
          }
        } catch (error) {
          console.error('Error checking user role:', error);
          // Redirect on error as a safety measure
          navigate('/unauthorized');
        } finally {
          setIsCheckingRole(false);
        }
      } else {
        setIsCheckingRole(false);
      }
    };

    checkUserRole();
  }, [user, isAuthenticated, navigate]);

  // Show minimal loading indicator while checking role
  if (isCheckingRole) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', p: 2 }}>
        <CircularProgress size={20} />
      </Box>
    );
  }

  // If user doesn't have required role, don't render anything while redirecting
  if (!hasWorkflowDefinitionAccess) {
    return null;
  }
  
  // Show loading indicator while fetching template
  if (isLoadingTemplate) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', p: 2 }}>
        <CircularProgress size={20} />
      </Box>
    );
  }

  const handleBack = () => {
    navigate(`/workflow-templates/${id}`);
  }
  
  // Show error message if template not found
  if (error || !template) {
    return (
      <Box sx={{ p: 2 }}>
        <Typography color="error">
          Error loading workflow template. Please try again.
        </Typography>
        <Button
          variant="outlined"
          startIcon={<ArrowBackIcon />}
          onClick={handleBack}
          sx={{ mb: 2 }}
        >
          Back to Template
        </Button>
      </Box>
    );
  }

  return (
    <div className='appWrapper'>
      <Button
        variant="outlined"
        startIcon={<ArrowBackIcon />}
        onClick={handleBack}
        sx={{ mb: 2 }}
      >
        Back to Template
      </Button>
      <h3 className='pageTitle'>Workflow Conditions: {template.name}</h3>
      
      <ConditionBuilder
        workflowTemplateId={template.id}
        entityType={template.entity_type}
        eventType={template.event_type}
      />
    </div>
  );
};

export default WorkflowConditionBuilderPage;