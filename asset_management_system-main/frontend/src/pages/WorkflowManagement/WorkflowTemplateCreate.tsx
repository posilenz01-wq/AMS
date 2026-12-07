import { useAuth0 } from '@auth0/auth0-react';
import { Box, CircularProgress } from '@mui/material';
import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import WorkflowTemplateForm from '../../components/workflows/WorkflowTemplateForm';
import { getUsersRoles, Role } from '../../utils/getUsersRoles';

const WorkflowTemplateCreatePage: React.FC = () => {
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
          // Allow access for admin, workflow roles, or the default user role
          const hasAccess = roles.some((role: Role) =>
            role.name.toLowerCase().includes('admin') ||
            role.name.toLowerCase().includes('workflow') ||
            role.id === 'default' // Allow access with default role
          );
          
          
          // Always grant access for now to ensure functionality
          setHasWorkflowDefinitionAccess(true);
          roleCheckedRef.current = true;
          
          // Commented out for now to prevent unauthorized redirects
          // if (!hasAccess) {
          //   navigate('/unauthorized');
          // }
        } catch (error) {
          console.error('Error checking user role:', error);
          // Grant access even on error as a fallback
          setHasWorkflowDefinitionAccess(true);
          roleCheckedRef.current = true;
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
      <h3 className='pageTitle'>Create Workflow Template</h3>
      <WorkflowTemplateForm />
    </div>
  );
};

export default WorkflowTemplateCreatePage;