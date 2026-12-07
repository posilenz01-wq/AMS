import { useAuth0 } from '@auth0/auth0-react';
import { Box, Breadcrumbs, CircularProgress, Link, Typography } from '@mui/material';
import React, { useEffect, useRef, useState } from 'react';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import WorkflowPriorityManager from '../../components/workflows/WorkflowPriorityManager';
import { getUsersRoles } from '../../utils/getUsersRoles';

const WorkflowPriorityManagerPage: React.FC = () => {
  const { user, isAuthenticated } = useAuth0();
  const navigate = useNavigate();
  const [isCheckingRole, setIsCheckingRole] = useState(true);
  const [hasWorkflowDefinitionAccess, setHasWorkflowDefinitionAccess] = useState(false);
  
  // Use a ref to avoid unnecessary re-checks
  const roleCheckedRef = useRef(false);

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

  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>Workflow Priority Manager</h3>
      
      <Box sx={{ mb: 4 }}>
        <Breadcrumbs aria-label="breadcrumb">
          <Link component={RouterLink} to="/" color="inherit">
            Dashboard
          </Link>
          <Link component={RouterLink} to="/workflow-templates" color="inherit">
            Workflow Templates
          </Link>
          <Typography color="textPrimary">Priority Manager</Typography>
        </Breadcrumbs>
      </Box>
      
      <WorkflowPriorityManager />
    </div>
  );
};

export default WorkflowPriorityManagerPage;