import { useAuth0 } from '@auth0/auth0-react';
import { useEffect, useState, useRef } from 'react';
import { getUsersRoles, Role, isSuperAdmin } from '../utils/getUsersRoles';

/**
 * Custom hook to determine user role based on Auth0 roles
 */
const useAuth0Role = () => {
  const { isAuthenticated, user, isLoading: auth0Loading } = useAuth0();
  const [role, setRole] = useState<string>('user');
  const [roles, setRoles] = useState<Role[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  
  // Use a ref to track if we've already fetched roles for this user
  const userIdRef = useRef<string | null>(null);

  useEffect(() => {
    const fetchRoles = async () => {
      // Skip if Auth0 is still loading
      if (auth0Loading) return;
      
      // If not authenticated or no user, default to user role
      if (!isAuthenticated || !user) {
        setRole('user');
        setIsLoading(false);
        return;
      }
      
      // Skip if we've already fetched roles for this user
      if (userIdRef.current === user.sub) {
        setIsLoading(false);
        return;
      }
      
      try {
        // Fetch roles from Auth0 (will use cache if available)
        const userRoles = await getUsersRoles(user);
        
        // Store the user ID to avoid redundant fetches
        if (user.sub) {
          userIdRef.current = user.sub;
        }
        
        setRoles(userRoles);
        
        // Check if user is SuperAdmin (case-insensitive)
        if (isSuperAdmin(userRoles)) {
          // Always use consistent casing for the role in our app
          setRole('SuperAdmin');
        } else {
          setRole('user');
        }
      } catch (error) {
        console.error('Error fetching roles:', error);
        setRole('user');
      } finally {
        setIsLoading(false);
      }
    };

    fetchRoles();
  }, [isAuthenticated, user, auth0Loading]);

  return { role, roles, isLoading };
};

export default useAuth0Role;