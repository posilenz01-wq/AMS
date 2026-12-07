import React, { useEffect } from 'react';
import {
  CircularProgress,
  Link,
} from '@mui/material';
import { useParams, useNavigate } from 'react-router-dom';
import {
  useGetRoleDetailQuery,
  useUpdateManageRoleMutation,
  Role,
} from '../../store/api/roleApi';
import RoleForm from '../../components/roles/RoleForm/RoleForm';
import { useToast } from '@/components/common/Toast/ToastProvider';
import Images from '@/assets/Images';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
 // Make sure this path is correct
 
interface ErrorResponse {
  data?: {
    detail?: string;
  };
}

const EditRole = () => {
  const { roleId } = useParams<{ roleId: string }>();
  const navigate = useNavigate();
  const { showToast } = useToast();
  
  // Auto pagination navigation for back functionality
  const { backToListing } = useCompletePaginationNavigation(navigate, '/role-management');

  const {
    data: roleDetail,
    isLoading: isLoadingRole,
    error: roleError
  } = useGetRoleDetailQuery(
    { roleId: roleId || '' },
    { skip: !roleId }
  );

  const role = roleDetail?.role;
  const rolePermissions = roleDetail?.permissions || [];

  const extractedPermissionIds = rolePermissions.length > 0
    ? rolePermissions.map((p: any) => p.permission_details?.id || p.permission)
    : [];

  const extractedCategoryIds = Array.isArray(roleDetail?.categories)
    ? roleDetail.categories.map((cat: any) => cat.category)
    : [];

  const extractedLocationIds = Array.isArray(roleDetail?.locations)
    ? roleDetail.locations.map((loc: any) => loc.location)
    : [];

  const extractedStatusIds = Array.isArray(roleDetail?.statuses)
    ? roleDetail.statuses.map((status: any) => status.status)
    : [];

  const extractedDepartmentIds = Array.isArray(roleDetail?.departments)
    ? roleDetail.departments.map((dept: any) => dept.department)
    : [];

  const roleCategoryMapping = React.useMemo(() => {
    if (!Array.isArray(roleDetail?.categories)) return {};
    return roleDetail.categories.reduce((acc: any, cat: any) => {
      acc[cat.category] = cat.category_name;
      return acc;
    }, {});
  }, [roleDetail?.categories]);

  const [updateRole, { isLoading: isUpdating }] = useUpdateManageRoleMutation();

  useEffect(() => {
    if (role?.is_system_role) {
      showToast('System roles cannot be modified', 'error');
      backToListing();
    }
  }, [role, navigate]);

  useEffect(() => {
    if (roleError) {
      showToast('Failed to load role details', 'error');
      backToListing();
    }
  }, [roleError, navigate]);

  if (
    isLoadingRole
  ) {
    return (
      <div className="appWrapper">
        <div className="appGridContainer">
          <div className="gridWrapper">
            <div className="formWrapper">
              <div style={{ display: 'flex', justifyContent: 'center', padding: '40px' }}>
                <CircularProgress />
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!role || role?.is_system_role) {
    return null;
  }

  const handleSubmit = async (roleData: Partial<Role>) => {
    if (!roleId) {
      showToast('No role selected', 'error');
      return;
    }

    try {
      await updateRole({
        roleId,
        roleData
      }).unwrap();
      showToast('Role updated successfully', 'success');
      backToListing(); // Navigate back with preserved state
    } catch (err) {
      const errorObj = err as ErrorResponse;
      const errorMessage =
        errorObj && typeof errorObj === 'object' && 'data' in errorObj
          ? errorObj.data?.detail || 'Failed to update role'
          : 'Failed to update role';
      showToast(errorMessage, 'error');
      throw err;
    }
  };

  const initialData = {
    ...role,
    permission_ids: extractedPermissionIds,
    category_ids: extractedCategoryIds,
    location_ids: extractedLocationIds,
    status_ids: extractedStatusIds,
    department_ids: extractedDepartmentIds,
    roleCategoryMapping: roleCategoryMapping,
  } as Role & {
    permission_ids?: string[];
    category_ids?: string[];
    location_ids?: string[];
    status_ids?: string[];
    department_ids?: string[];
    roleCategoryMapping?: Record<string, string>;
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={backToListing} href="#" className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Edit Role: {role.name}
      </h3>

      <RoleForm
        initialData={initialData}
        onSubmit={handleSubmit}
        onCancel={backToListing}
        isLoading={isUpdating}
        title=""
        submitButtonText="Update Role"
      />
    </div>
  );
};

export default EditRole;
