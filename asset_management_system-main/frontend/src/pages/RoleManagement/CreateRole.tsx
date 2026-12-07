
import {
  Link,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import {
  useCreateManageRoleMutation,
  Role
} from '../../store/api/roleApi';
import RoleForm from '../../components/roles/RoleForm/RoleForm';
import { useToast } from '@/components/common/Toast/ToastProvider';
import Images from '@/assets/Images';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const CreateRole = () => {
  const navigate = useNavigate();
  const [createManageRole, { isLoading }] = useCreateManageRoleMutation();
  const { showToast } = useToast();
  
  // Auto pagination navigation for back functionality
  const { backToListing, toListing } = useCompletePaginationNavigation(navigate, '/role-management');

  const handleSubmit = async (roleData: Partial<Role>) => {
    try {
      await createManageRole({ roleData }).unwrap();
      showToast('Role created successfully', 'success');
      toListing(); // Navigate back with preserved state
    } catch (error) {
      const errorObj = error as {
        data?: { detail?: string };
      };
      const errorMessage =
        errorObj && typeof errorObj === 'object' && 'data' in errorObj
          ? errorObj.data?.detail || 'Failed to create role'
          : 'Failed to create role';
      showToast(errorMessage, 'error');
      throw error;
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={backToListing} href="#" className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Create New Role
      </h3>

      <RoleForm
        onSubmit={handleSubmit}
        onCancel={backToListing}
        isLoading={isLoading}
        title=""
        submitButtonText="Create Role"
      />
    </div>
  );
};

export default CreateRole;
