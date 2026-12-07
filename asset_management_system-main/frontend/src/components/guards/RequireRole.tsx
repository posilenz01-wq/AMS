import React, { useEffect, useState, useRef } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth0 } from '@auth0/auth0-react';
import { CircularProgress, Box } from '@mui/material';
import { getUsersRoles } from '../../utils/getUsersRoles';
import { getStoredAccessToken, decodeJwt } from '../../utils/auth0Utils';

interface RequireRoleProps {
  children: React.ReactElement;
  allowedRoles: string[];
  redirectTo?: string;
}

/**
 * RequireRole component that restricts access to routes based on user roles
 * If the user doesn't have the required role, they are redirected to the specified path
 * Also checks for is_superuser flag which grants access to all roles
 */
const RequireRole: React.FC<RequireRoleProps> = ({
  children,
  allowedRoles,
  redirectTo = '/unauthorized',
}) => {
  const { isAuthenticated, user } = useAuth0();
  const [isCheckingRole, setIsCheckingRole] = useState(true);
  const [hasAllowedRole, setHasAllowedRole] = useState(false);
  const [isSuperUser, setIsSuperUser] = useState(false);

  // Use a ref to avoid unnecessary re-checks
  const checkedRolesRef = useRef<string[]>([]);

  useEffect(() => {
    const checkUserRole = async () => {
      console.log('🔍 Starting role check...');

      if (isAuthenticated && user) {
        try {
          const sortedAllowedRoles = [...allowedRoles].sort();
          const rolesKey = sortedAllowedRoles.join(',');

          // Skip check if already checked
          if (checkedRolesRef.current.includes(rolesKey)) {
            console.log(
              '⚡ Skipping role check, already verified for:',
              rolesKey
            );
            return;
          }

          // ✅ Step 1: Check superuser flag
          let superUserFound = false;
          const accessToken = getStoredAccessToken();
          if (accessToken) {
            const decodedToken = decodeJwt(accessToken);
            console.log('🪪 Decoded token payload:', decodedToken);

            if (decodedToken?.is_superuser) {
              console.log('✅ User is SUPERADMIN (is_superuser=true)');
              setIsSuperUser(true);
              setHasAllowedRole(true);
              superUserFound = true;
            } else {
              console.log('❌ User is NOT superadmin → will check roles next');
            }
          } else {
            console.log('⚠️ No access token found → will check roles next');
          }

          // 🔑 Step 2: If not superuser, check normal roles
          if (!superUserFound) {
            const roles = await getUsersRoles(user);
            console.log('👤 User roles from API:', roles);

            const hasRole = roles.some((role) =>
              allowedRoles.some(
                (allowedRole) =>
                  allowedRole.toLowerCase() === role.name.toLowerCase()
              )
            );

            console.log(`🔑 Has allowed role: ${hasRole}`);
            setHasAllowedRole(hasRole);
            setIsSuperUser(false);
          }

          checkedRolesRef.current.push(rolesKey);
        } catch (error) {
          console.error('❌ Error checking user roles:', error);
          setHasAllowedRole(false);
          setIsSuperUser(false);
        } finally {
          setIsCheckingRole(false);
          console.log('✅ Role check completed');
        }
      } else {
        console.log('⚠️ Not authenticated, skipping role check');
        setIsCheckingRole(false);
      }
    };

    checkUserRole();
  }, [isAuthenticated, user, allowedRoles, redirectTo]);

  // If still loading, show a minimal loading indicator
  if (isCheckingRole) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 1 }}>
        <CircularProgress size={16} />
      </Box>
    );
  }

  // If not authenticated, redirect to home
  if (!isAuthenticated) {
    return <Navigate to="/" />;
  }

  // If user doesn't have the required role and is not superuser, redirect
  if (!hasAllowedRole && !isSuperUser) {
    return <Navigate to={redirectTo} />;
  }

  return children;
};

export default RequireRole;
