import DepartmentForm from '@/components/departments/DepartmentForm';
import LocationForm from '@/components/locations/LocationForm';
import SupplierForm from '@/components/suppliers/SupplierForm';
import InviteUserForm from '@/components/users/InviteUserForm';
import AssetCreate from '@/pages/AssetManagement/AssetCreate';
import UserEdit from '@/pages/UserManagement/UserEdit';
import { UserInviteInput } from '@/store/api/userApi';
import { Department, Location, SupplierInput } from '@/types/asset.types';

type ScreenTypeMap = {
  add_location: Partial<Location>;
  department_creation: Partial<Department>;
  add_asset: Partial<any>; // replace `any` with correct Asset type
  vendor_creation: SupplierInput;
  add_user: UserInviteInput;
  update_location: Partial<Location>;
  department_modification: Partial<Department>;
  vendor_modification: SupplierInput;
  update_user: any;
};

interface ApprovalFormEditScreenProps<T extends keyof ScreenTypeMap> {
  screenType: string;
  formData: ScreenTypeMap[T];
  modifiable: string[];
  workflowTransaction: string;
  setIsEditWorkflow: React.Dispatch<React.SetStateAction<boolean>>;
  approvalTaskRefetch: () => void;
}

const ApprovalFormEditScreen = <T extends keyof ScreenTypeMap>({
  screenType,
  formData,
  modifiable,
  workflowTransaction,
  setIsEditWorkflow,
  approvalTaskRefetch
}: ApprovalFormEditScreenProps<T>) => {
  
  const renderFormFields = (type: string, data: ScreenTypeMap[T], modifiable: string[], setIsEditWorkflow: React.Dispatch<React.SetStateAction<boolean>>, approvalTaskRefetch: () => void) => {
    switch (type) {
      case 'create_location':
      case 'update_location':
        return <LocationForm initialData={data as ScreenTypeMap['add_location']} isWorkflowEdit={true} modifiable={modifiable} workflowTransaction={workflowTransaction} setIsEditWorkflow={setIsEditWorkflow} approvalTaskRefetch={approvalTaskRefetch}  />;

      case 'create_department':
      case 'update_department':
        return <DepartmentForm initialData={data as ScreenTypeMap['department_creation']} isWorkflowEdit={true} modifiable={modifiable} workflowTransaction={workflowTransaction} setIsEditWorkflow={setIsEditWorkflow} approvalTaskRefetch={approvalTaskRefetch} />;

      case 'create_asset':
      case 'update_asset':
        return <AssetCreate assetData={data} isWorkflowEdit={true} modifiable={modifiable} workflowTransaction={workflowTransaction} setIsEditWorkflow={setIsEditWorkflow} approvalTaskRefetch={approvalTaskRefetch} />;

      case 'create_vendor':
      case 'update_vendor':
        return <SupplierForm initialData={data as ScreenTypeMap['vendor_creation']} isWorkflowEdit={true} modifiable={modifiable} workflowTransaction={workflowTransaction} setIsEditWorkflow={setIsEditWorkflow} approvalTaskRefetch={approvalTaskRefetch} />;

      case 'create_user':
        return <InviteUserForm initialData={data as ScreenTypeMap['add_user']} isWorkflowEdit={true} modifiable={modifiable} workflowTransaction={workflowTransaction} setIsEditWorkflow={setIsEditWorkflow} approvalTaskRefetch={approvalTaskRefetch} />

      case 'update_user':
        return <UserEdit initialData={data as ScreenTypeMap['update_user']} isWorkflowEdit={true} modifiable={modifiable} workflowTransaction={workflowTransaction} setIsEditWorkflow={setIsEditWorkflow} approvalTaskRefetch={approvalTaskRefetch} />

      default:
        return <div style={{ padding: '20px', textAlign: 'center', color: '#666' }}>No matching entity found to edit the form data</div>;
    }
  };

  return <div>{renderFormFields(screenType, formData, modifiable, setIsEditWorkflow, approvalTaskRefetch)}</div>;
};

export default ApprovalFormEditScreen;
