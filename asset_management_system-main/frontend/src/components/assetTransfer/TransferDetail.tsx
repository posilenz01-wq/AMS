import {
  CheckCircle as ApprovedIcon,
  Block as CancelledIcon,
  Done as CompletedIcon,
  Description as DocumentIcon,
  Download as DownloadIcon,
  DriveFileRenameOutline as DraftIcon,
  HourglassEmpty as PendingIcon,
  Cancel as RejectedIcon,
  Save as SaveIcon,
  Lock as LockIcon,
} from '@mui/icons-material';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '@/utils/treeUtils';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  Divider,
  FormControl,
  FormHelperText,
  InputLabel,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  MenuItem,
  Paper,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
  InputAdornment,
} from '@mui/material';
import { format } from 'date-fns';
import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { TRANSFER_REASONS, TRANSFER_STATUS } from '../../config/constants';
import { AssetTransferDocument, AssetTransferRequest as ServiceAssetTransferRequest } from '../../services/assetTransferService';
import api from '../../services/api';

import { useGetUsersDropdownQuery } from '@/store/api/userApi';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import { useGetDepartmentsDropdownQuery } from '@/store/api/departmentAPI';
import AutoCompleteSelect, { Option as AutocompleteOption } from '@/components/common/AutoCompleteSelect/AutoCompleteSelect';
import CustomFieldsDisplay from '@/components/common/CustomFieldsDisplay';
import { formatDate as formatDateUtil } from '@/utils/formatters';
import { getErrorMessage } from '@/utils/errorUtils';

// Enhanced interface with movement tracking fields - using the service interface as base
interface EnhancedAssetTransferRequest {
  id: string;
  transfer_number?: string;
  status?: string;
  reason: string;
  comments?: string;
  from_location: string;
  from_location_detail?: Location;
  to_location: string;
  to_location_detail?: Location;
  current_department: string;
  current_department_detail?: Department;
  target_department: string;
  target_department_detail?: Department;
  current_custodian: string;
  current_custodian_detail?: UserDropDown;
  target_custodian: string;
  target_custodian_detail?: UserDropDown;
  transfer_cost?: string;
  created_at?: string;
  updated_at?: string;
  created_by_detail?: UserDropDown;
  updated_by?: string;
  updated_by_detail?: User;
  details?: TransferDetailItem[];
  documents_detail?: AssetTransferDocument[];
  workflow_instance_detail?: WorkflowInstance;
  asset?: string;
  asset_ids?: string[];
  assets_detail?: any[];
  vehicle?: string;
  vehicle_detail?: {
    id: string;
    name: string;
    registration_number?: string;
    epc_id?: string;
  };
  tracking_type?: string;

  // Movement tracking fields
  movement_tracking_enabled?: boolean;
  custom_fields?: Record<string, any>;
  custom_fields_detail?: Record<string, any>;
}

interface MovementSessionReaderDetail {
  id: string;
  name: string;
  reader_type: string;
  reader_type_display: string;
  location_detail?: { id: string; name: string } | null;
}

interface MovementSessionUserDetail {
  id: string;
  name: string;
  email: string;
}

interface MovementSession {
  id: string;
  asset?: string | null;
  asset_detail?: { id: string; asset_tag: string; asset_name: string; name: string } | null;
  vehicle?: string | null;
  vehicle_detail?: { id: string; name: string; registration_number: string } | null;
  movement_type?: string | null;
  movement_type_display?: string | null;
  movement_status?: string | null;
  movement_status_display?: string | null;
  reader?: string | null;
  reader_detail?: MovementSessionReaderDetail | null;
  is_authorized: boolean;
  scanned_at?: string | null;
  force_closed_by?: string | null;
  force_closed_by_detail?: MovementSessionUserDetail | null;
  force_closure_comments?: string | null;
  created_at: string;
}
import {
  fetchTransferDocuments,
  fetchTransferRequestById,
  selectCurrentTransferRequest,
  selectError,
  selectLoading,
  updateTransferRequest,
} from '../../store/slices/assetTransferSlice';
import { AppDispatch } from '../../store/store';
import { downloadDocument } from '@/services/documentService';
import { UserDropDown } from '@/types/user.types';
import { useToast } from '../common/Toast/ToastProvider';
import { useCurrency } from '../common/CurrencyFormat';
import { useDebounce } from '@/hooks/useDebounce';
import { PermissionButton } from '../common/PermissionButton';

const DEBOUNCE_MS = 400;

interface Location {
  id: string;
  name: string;
  location_code?: string;
  address?: string;
  pincode?: string;
}

interface Department {
  id: string;
  name: string;
  code?: string;
  description?: string;
}

interface User {
  id: string;
  username?: string;
  email?: string;
  first_name?: string;
  last_name?: string;
  full_name?: string;
  name?: string;
}

interface AssetDetail {
  id: string;
  asset_code?: string;
  asset_name?: string;
  asset_tag?: string;
  serial_number?: string;
  category?: string;
  asset_category_detail?: {
    name?: string;
  };
  location_detail?: {
    name?: string;
    location_hierarchy?: string;
  };
  department_detail?: {
    name?: string;
  };
  manufacturer_detail?: {
    name: string;
  };
  model_detail?: {
    name: string;
  };
  purchase_date?: string;
  purchase_value?: string;
  current_value?: string;
}

interface TransferDetailItem {
  id: string;
  asset: string;
  asset_detail?: AssetDetail;
  from_location?: string;
  from_location_detail?: Location;
  current_custodian?: string;
  current_custodian_detail?: UserDropDown;
  current_department?: string;
  current_department_detail?: Department;
}

interface WorkflowInstance {
  id: string;
  transaction_id?: string;
  name?: string;
  status?: string;
  status_display?: string;
  workflow_template?: {
    name: string;
  };
  initiator?: {
    name: string;
  };
  submission_date?: string;
  completion_date?: string;
  estimated_completion_date?: string;
  current_approval_level?: string;
  current_step?: string;
  is_completed?: boolean;
  created_at?: string;
}

interface FormErrors {
  comments?: string;
  to_location?: string;
  target_department?: string;
  target_custodian?: string;
  reason?: string;
}

interface TransferDetailProps {
  transferId: string;
}

const TransferDetail: React.FC<TransferDetailProps> = ({ transferId }) => {
  const dispatch = useDispatch<AppDispatch>();
  const transferRequest = useSelector(selectCurrentTransferRequest);
  const loading = useSelector(selectLoading);
  const error = useSelector(selectError);

  const [isEditing, setIsEditing] = useState(false);
  const [editFormData, setEditFormData] = useState<
    Partial<EnhancedAssetTransferRequest>
  >({});
  const [formErrors, setFormErrors] = useState<FormErrors>({});
  const [movementSessions, setMovementSessions] = useState<MovementSession[]>([]);
  const [loadingMovementSessions, setLoadingMovementSessions] = useState(false);
  const [movementSessionsError, setMovementSessionsError] = useState<string | null>(null);

  const [forceCloseAction, setForceCloseAction] = useState<'checkout' | 'checkin' | null>(null);
  const [forceCloseComments, setForceCloseComments] = useState('');
  const [forceCloseSubmitting, setForceCloseSubmitting] = useState(false);

  // Search and pagination state for AutoCompleteSelect (API-based)
  const [departmentSearchValue, setDepartmentSearchValue] = useState('');
  const [departmentPage, setDepartmentPage] = useState(1);
  const [allDepartments, setAllDepartments] = useState<Department[]>([]);
  
  const [userSearchValue, setUserSearchValue] = useState('');
  const [userPage, setUserPage] = useState(1);
  const [allUsers, setAllUsers] = useState<User[]>([]);
  
  const debouncedDepartmentSearch = useDebounce(departmentSearchValue, DEBOUNCE_MS);
  const debouncedUserSearch = useDebounce(userSearchValue, DEBOUNCE_MS);
    
  // Reset page when search changes
  useEffect(() => {
    setDepartmentPage(1);
  }, [debouncedDepartmentSearch]);
  
  useEffect(() => {
    setUserPage(1);
  }, [debouncedUserSearch]);
  
  const { showToast } = useToast();

  const documents = transferRequest?.documents_detail;
  const assetsDetails = transferRequest?.details || [];
  const workflowInstance = transferRequest?.workflow_instance_detail;

  const currencySymbol = useCurrency().currencySymbol;
  useEffect(() => {
    if (transferRequest && !transferRequest.documents_detail) {
      dispatch(fetchTransferDocuments(transferId));
    }
  }, [transferId, dispatch, transferRequest?.id]);

  useEffect(() => {
    dispatch(fetchTransferRequestById(transferId));
  }, [dispatch, transferId]);

  useEffect(() => {
    if (transferRequest && isEditing) {
      setEditFormData({
        to_location: transferRequest.to_location || '',
        target_department: transferRequest.target_department || '',
        target_custodian: transferRequest.target_custodian || '',
        reason: transferRequest.reason || '',
        comments: transferRequest.comments || '',
      });
    }
  }, [transferRequest, isEditing]);

  // RTK Query hooks for data fetching
  const {
    data: locationsData,
    isLoading: loadingLocations,
    error: locationsError,
  } = useGetLocationsDropdownQuery(
    { include_tree: true },
    { skip: false }
  );

  const {
    data: departmentsData,
    isLoading: loadingDepartments,
    isFetching: isFetchingDepartments,
  } = useGetDepartmentsDropdownQuery(
    {
      search: debouncedDepartmentSearch,
      page: departmentPage,
      limit: 20,
    },
    { skip: !isEditing }
  );

  const {
    data: usersData,
    isLoading: loadingUsers,
    isFetching: isFetchingUsers,
  } = useGetUsersDropdownQuery(
    {
      name: debouncedUserSearch,
      page: userPage,
      limit: 20,
      locations: editFormData.to_location ? [editFormData.to_location] : [],
    },
    {
      skip: !isEditing || !editFormData.to_location,
    }
  );

  // Handle data accumulation for pagination
  useEffect(() => {
    if (departmentsData?.results) {
      if (departmentPage === 1) {
        setAllDepartments(departmentsData.results);
      } else {
        setAllDepartments(prev => [...prev, ...departmentsData.results]);
      }
    }
  }, [departmentsData, departmentPage]);

  useEffect(() => {
    if (usersData?.results) {
      if (userPage === 1) {
        setAllUsers(usersData.results);
      } else {
        setAllUsers(prev => [...prev, ...usersData.results]);
      }
    }
  }, [usersData, userPage]);

  // Extract data from RTK Query responses
  const locations = locationsData?.results || [];
  const departments = allDepartments;
  const users = allUsers;

  // Transform data for AutoCompleteSelect without client-side filtering
  const departmentOptions: AutocompleteOption[] = departments.map(dept => ({
    label: dept.name,
    value: dept.id
  }));

  const userOptions: AutocompleteOption[] = users.map(user => ({
    label: user.name || `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.username || 'Unknown User',
    value: user.id
  }));

  if (loading && !transferRequest) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        {typeof error === 'string'
          ? error
          : error.message || 'An error occurred'}
      </Alert>
    );
  }

  if (!transferRequest) {
    return <Alert severity="info">Transfer request not found</Alert>;
  }

  const getStatusIcon = (status?: string) => {
    switch (status) {
      case TRANSFER_STATUS.DRAFT:
        return <DraftIcon color="info" />;
      case TRANSFER_STATUS.APPROVED:
      case TRANSFER_STATUS.CHECKED_OUT:
      case TRANSFER_STATUS.CHECKED_IN:
        return <ApprovedIcon color="success" />;
      case TRANSFER_STATUS.REJECTED:
        return <RejectedIcon color="error" />;
      case TRANSFER_STATUS.COMPLETED:
        return <CompletedIcon color="primary" />;
      case TRANSFER_STATUS.CANCELLED:
        return <CancelledIcon />;
      case TRANSFER_STATUS.PENDING:
      default:
        return <PendingIcon color="warning" />;
    }
  };

  const getStatusChipProps = (status?: string) => {
    switch (status) {
      case TRANSFER_STATUS.DRAFT:
        return { label: 'Draft', color: 'info' as const };
      case TRANSFER_STATUS.PENDING:
        return { label: 'Pending', color: 'warning' as const };
      case TRANSFER_STATUS.APPROVED:
        return { label: 'Approved', color: 'success' as const };
      case TRANSFER_STATUS.CHECKED_OUT:
        return { label: 'Checked Out', color: 'warning' as const };
      case TRANSFER_STATUS.CHECKED_IN:
        return { label: 'Checked In', color: 'info' as const };
      case TRANSFER_STATUS.REJECTED:
        return { label: 'Rejected', color: 'error' as const };
      case TRANSFER_STATUS.COMPLETED:
        return { label: 'Completed', color: 'primary' as const };
      case TRANSFER_STATUS.CANCELLED:
        return { label: 'Cancelled', color: 'default' as const };
      default:
        return { label: 'Unknown', color: 'default' as const };
    }
  };

  const getReasonLabel = (reasonValue?: string) => {
    if (!reasonValue) return 'Not specified';
    const reason = TRANSFER_REASONS.find((r) => r.value === reasonValue);
    return reason ? reason.label : reasonValue;
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return 'N/A';
    return formatDateUtil(dateString, 'MMM d, yyyy h:mm a', 'Invalid date');
  };

  const handleEditClick = () => {
    setIsEditing(true);
  };

  const handleDownload = async () => {
    const documentId = transferRequest?.permit_detail?.document;
    if (!documentId) {
      showToast('Permit is not available yet. It is generated once the request is approved.', 'warning');
      return;
    }

    try {
      await downloadDocument(documentId);
      showToast('Asset Transfer Permit downloaded successfully!', 'success');
    } catch {
      showToast('Failed to download permit', 'error');
    }
  };

  const handleCancelClick = () => {
    setIsEditing(false);
    setFormErrors({});
    if (transferRequest) {
      setEditFormData({
        to_location: transferRequest.to_location || '',
        target_department: transferRequest.target_department || '',
        target_custodian: transferRequest.target_custodian || '',
        reason: transferRequest.reason || '',
      });
    }
  };

  const handleSelectChange = (e: {
    target: { name: string; value: string };
  }) => {
    const name = e.target.name as keyof EnhancedAssetTransferRequest;
    const value = e.target.value;

    // If location or department changes, clear the target custodian
    const updatedFormData = {
      ...editFormData,
      [name]: value,
    };

    if (
      (name === 'to_location' || name === 'target_department') &&
      editFormData.target_custodian
    ) {
      updatedFormData.target_custodian = '';
    }

    setEditFormData(updatedFormData);

    if (name in formErrors) {
      setFormErrors({
        ...formErrors,
        [name]: undefined,
      });
    }
  };

  const validateForm = (): boolean => {
    const errors: FormErrors = {
      comments: undefined,
      to_location: undefined,
      target_department: undefined,
      target_custodian: undefined,
      reason: undefined,
    };

    if (!editFormData.to_location) {
      errors.to_location = 'Destination location is required';
    }
    if (!editFormData.target_department) {
      errors.target_department = 'Target department is required';
    }
    if (!editFormData.target_custodian) {
      errors.target_custodian = 'Target custodian is required';
    }
    if (!editFormData.reason) {
      errors.reason = 'Reason for transfer is required';
    }

    setFormErrors(errors);
    return Object.values(errors).every(error => error === undefined);
  };

  const handleSaveClick = async () => {
    if (!validateForm()) {
      return;
    }

    try {
      await dispatch(
        updateTransferRequest({
          id: transferId,
          data: editFormData as Partial<ServiceAssetTransferRequest>,
        })
      );

      dispatch(fetchTransferRequestById(transferId));
      setIsEditing(false);
    } catch (error) {
      console.error('Error updating transfer request:', error);
    }
  };

  const handleSubmitForApproval = async () => {
    try {
      const submissionData = {
        ...transferRequest,
        status: TRANSFER_STATUS.PENDING,
      };

      await dispatch(
        updateTransferRequest({
          id: transferId,
          data: submissionData,
        })
      ).unwrap();

      dispatch(fetchTransferRequestById(transferId));

      showToast('Transfer request submitted for approval successfully!', 'success');
    } catch (error: any) {
      let errorMessage = 'Error submitting transfer request for approval.';
      if (error?.response?.data?.message) {
        errorMessage = error.response.data.message;
      } else if (error?.data?.message) {
        errorMessage = error.data.message;
      } else if (error?.message) {
        errorMessage = error.message;
      }

      showToast(errorMessage, 'error');
      console.error('Error submitting transfer request for approval:', error);
    }
  };

  const handleOpenForceCloseDialog = (action: 'checkout' | 'checkin') => {
    setForceCloseAction(action);
    setForceCloseComments('');
  };

  const handleCloseForceCloseDialog = () => {
    setForceCloseAction(null);
    setForceCloseComments('');
  };

  const handleForceCloseSubmit = async () => {
    if (!forceCloseAction || !forceCloseComments.trim()) return;

    const endpoint = forceCloseAction === 'checkout' ? 'force-checkout' : 'force-checkin';

    try {
      setForceCloseSubmitting(true);
      await api.post(`/assets/transfers/requests/${transferId}/${endpoint}/`, {
        comments: forceCloseComments.trim(),
      });

      dispatch(fetchTransferRequestById(transferId));
      fetchMovementSessions();
      showToast(
        forceCloseAction === 'checkout'
          ? 'Transfer force-checked-out successfully!'
          : 'Transfer force-checked-in successfully!',
        'success'
      );
      handleCloseForceCloseDialog();
    } catch (error: any) {
      const errorMessage = getErrorMessage(
        error,
        `Failed to force ${forceCloseAction === 'checkout' ? 'checkout' : 'check-in'}.`
      );
      showToast(errorMessage, 'error');
      console.error('Error force-closing transfer step:', error);
    } finally {
      setForceCloseSubmitting(false);
    }
  };

  // First asset is used to populate read-only source fields in the edit form
  const currentAssetDetail = assetsDetails[0] || null;

  const fetchMovementSessions = async () => {
    try {
      setLoadingMovementSessions(true);
      setMovementSessionsError(null);
      const response = await api.get(
        `/assets/transfers/requests/${transferId}/movement-sessions/`
      );
      setMovementSessions(response.data || []);
    } catch (error) {
      console.error('Error fetching movement sessions:', error);
      setMovementSessionsError('Failed to load movement sessions. Please try again later.');
    } finally {
      setLoadingMovementSessions(false);
    }
  };

  useEffect(() => {
    if (transferId) {
      fetchMovementSessions();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [transferId]);

  // Sessions come back newest-first, so the first checkout/checkin match is the latest one.
  const latestCheckoutSession = movementSessions.find(
    (s) => s.movement_status === 'checkout' || s.movement_status === 'force_checkout'
  );
  const latestCheckinSession = movementSessions.find(
    (s) => s.movement_status === 'checkin' || s.movement_status === 'force_checkin'
  );

  const formatReaderLocation = (session: MovementSession) => {
    if (!session.reader_detail) return 'Force-closed (no RFID scan)';
    const locationName = session.reader_detail.location_detail?.name;
    return locationName
      ? `${session.reader_detail.name} (${locationName})`
      : session.reader_detail.name;
  };

  const buildLocationHierarchy = (
    locationId?: string,
    locations: any[] = []
  ): string => {
    if (!locationId || !locations.length) return '';

    const locationMap = new Map();

    const flattenLocations = (nodes: any[]) => {
      nodes.forEach((node) => {
        locationMap.set(node.id, node);

        if (node.children?.length) {
          flattenLocations(node.children);
        }
      });
    };

    flattenLocations(locations);

    const hierarchy = [];
    let current = locationMap.get(locationId);

    while (current) {
      hierarchy.unshift(current.name);

      current = current.parent_location
        ? locationMap.get(current.parent_location)
        : null;
    }

    return hierarchy.join(' > ');
  };

  const to_location_hierarchy = buildLocationHierarchy(
    transferRequest?.to_location,
    locations
  );

  return (
    <Box>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 3,
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          <Typography variant="h6" component="h2">
            Transfer Request Details
          </Typography>
          <Chip
            {...getStatusChipProps(transferRequest.status)}
            size="small"
            sx={{ ml: 2 }}
          />
        </Box>

        <Box>
          {transferRequest.status === TRANSFER_STATUS.DRAFT && !isEditing && (
            <>
              <Button
                variant="outlined"
                color="primary"
                onClick={handleEditClick}
                sx={{ mr: 1 }}
              >
                Edit
              </Button>
              <Button
                variant="contained"
                color="primary"
                startIcon={<SaveIcon />}
                onClick={handleSubmitForApproval}
                disabled={loading}
              >
                Submit for Approval
              </Button>
            </>
          )}
          {transferRequest.status === TRANSFER_STATUS.PENDING && !isEditing && (
            <>
              <Button
                variant="outlined"
                color="primary"
                onClick={handleEditClick}
                sx={{ mr: 1 }}
              >
                Edit
              </Button>
              <Button
                variant="outlined"
                color="error"
                onClick={() => console.log('Cancel transfer request')}
              >
                Cancel
              </Button>
            </>
          )}
          {transferRequest.status === TRANSFER_STATUS.APPROVED && !isEditing && (
            <Button
              variant="outlined"
              color="warning"
              onClick={() => handleOpenForceCloseDialog('checkout')}
            >
              Force Checkout
            </Button>
          )}
          {transferRequest.status === TRANSFER_STATUS.CHECKED_OUT && !isEditing && (
            <Button
              variant="outlined"
              color="warning"
              onClick={() => handleOpenForceCloseDialog('checkin')}
            >
              Force Check-in
            </Button>
          )}
          {isEditing && (
            <>
              <Button
                variant="outlined"
                color="primary"
                startIcon={<SaveIcon />}
                onClick={handleSaveClick}
                disabled={loading}
                sx={{ mr: 1 }}
              >
                Save
              </Button>
              <Button
                variant="outlined"
                color="error"
                onClick={handleCancelClick}
                disabled={loading}
              >
                Cancel
              </Button>
            </>
          )}
          <PermissionButton 
            module="permit"
            permissionAction="view"
            fallbackPermission="download_at_permit"
            variant="contained" 
            color="primary" 
            onClick={handleDownload}
            className="button button__solid--primary"
          >
            Download Permit
          </PermissionButton>
        </Box>
      </Box>

      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="subtitle1" gutterBottom>
          Transfer Information
        </Typography>
        <Divider sx={{ mb: 2 }} />

        <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, pr: { sm: 1 } }}>
            <Typography variant="body2" color="text.secondary">Request Date</Typography>
            <Typography variant="body1">{formatDate(transferRequest.created_at)}</Typography>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, px: { md: 1 } }}>
            <Typography variant="body2" color="text.secondary">Last Updated</Typography>
            <Typography variant="body1">{formatDate(transferRequest.updated_at)}</Typography>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, pl: { sm: 1 } }}>
            <Typography variant="body2" color="text.secondary">Status</Typography>
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              {getStatusIcon(transferRequest.status)}
              <Typography variant="body1" sx={{ ml: 1 }}>{getStatusChipProps(transferRequest.status).label}</Typography>
            </Box>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, pr: { sm: 1 } }}>
            <Typography variant="body2" color="text.secondary">Reason</Typography>
            <Typography variant="body1">{getReasonLabel(transferRequest.reason)}</Typography>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, px: { md: 1 } }}>
            <Typography variant="body2" color="text.secondary">Requested On</Typography>
            <Typography variant="body1">{transferRequest.created_at ? new Date(transferRequest.created_at).toLocaleString('en-US') : 'N/A'}</Typography>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, pl: { sm: 1 } }}>
            <Typography variant="body2" color="text.secondary">Requested By</Typography>
            <Typography variant="body1">{transferRequest.created_by_detail?.name || 'N/A'}</Typography>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, pr: { sm: 1 } }}>
            <Typography variant="body2" color="text.secondary">Updated At</Typography>
            <Typography variant="body1">{transferRequest.updated_at ? new Date(transferRequest.updated_at).toLocaleString('en-US') : 'N/A'}</Typography>
          </Box>
          <Box sx={{ width: { xs: '100%', sm: '50%', md: '33.33%' }, mb: 2, px: { md: 1 } }}>
            <Typography variant="body2" color="text.secondary">Updated By</Typography>
            <Typography variant="body1">{transferRequest.updated_by_detail?.name || 'N/A'}</Typography>
          </Box>
        </Box>
        {transferRequest.comments && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="body2" color="text.secondary">Comments</Typography>
            <Typography variant="body1">{transferRequest.comments}</Typography>
          </Box>
        )}
      </Paper>

      {isEditing ? (
        <Paper sx={{ p: 3, mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Edit Transfer Details
          </Typography>
          <Divider sx={{ mb: 2 }} />

          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
            {/* Reason for Transfer (Editable) */}
            <FormControl fullWidth error={!!formErrors.reason} sx={{ mb: 2 }}>
              <InputLabel id="reason-label">Reason for Transfer *</InputLabel>
              <Select
                labelId="reason-label"
                id="reason"
                name="reason"
                value={editFormData.reason || ''}
                onChange={handleSelectChange}
                label="Reason for Transfer *"
                required
              >
                {TRANSFER_REASONS.map((reason) => (
                  <MenuItem key={reason.value} value={reason.value}>
                    {reason.label}
                  </MenuItem>
                ))}
              </Select>
              {formErrors.reason && (
                <FormHelperText>{formErrors.reason}</FormHelperText>
              )}
            </FormControl>

            {/* Source Location (Read-only with LockIcon) */}
            <TextField
              fullWidth
              id="from_location"
              name="from_location"
              label="Source Location"
              value={
                currentAssetDetail?.from_location_detail?.name ||
                transferRequest.from_location_detail?.name ||
                'N/A'
              }
              InputProps={{
                readOnly: true,
                endAdornment: (
                  <InputAdornment position="end">
                    <LockIcon color="action" />
                  </InputAdornment>
                ),
              }}
              sx={{ mb: 2 }}
            />

            {/* Destination Location (Editable) */}
            <FormControl
              fullWidth
              error={!!formErrors.to_location}
              sx={{ mb: 2 }}
            >
              {loadingLocations ? (
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    padding: '10px',
                  }}
                >
                  <CircularProgress size={20} style={{ marginRight: '10px' }} />
                  <span>Loading locations...</span>
                </div>
              ) : locationsError ? (
                <FormHelperText>
                  {typeof locationsError === 'string'
                    ? locationsError
                    : 'Failed to load locations. Please try again later.'}
                </FormHelperText>
              ) : (
                <TreeSelect
                  items={transformToTreeStructure(locations)}
                  value={editFormData.to_location || ''}
                  onChange={(value) => {
                    // If location changes, clear the target custodian
                    const updatedFormData = {
                      ...editFormData,
                      to_location: value,
                    };

                    if (editFormData.target_custodian) {
                      updatedFormData.target_custodian = '';
                    }

                    setEditFormData(updatedFormData);

                    // Clear error when field is edited
                    if (formErrors.to_location) {
                      setFormErrors({
                        ...formErrors,
                        to_location: undefined,
                      });
                    }
                  }}
                  onBlur={() => {
                    // Validate field if needed
                  }}
                  label="Destination Location *"
                  error={!!formErrors.to_location}
                  helperText={formErrors.to_location || ''}
                  placeholder="Select a location"
                />
              )}
              {formErrors.to_location && (
                <FormHelperText>{formErrors.to_location}</FormHelperText>
              )}
            </FormControl>

            {/* Current Department (Read-only with LockIcon) */}
            <TextField
              fullWidth
              id="current_department"
              name="current_department"
              label="Current Department"
              value={
                currentAssetDetail?.current_department_detail?.name ||
                transferRequest.current_department_detail?.name ||
                'N/A'
              }
              InputProps={{
                readOnly: true,
                endAdornment: (
                  <InputAdornment position="end">
                    <LockIcon color="action" />
                  </InputAdornment>
                ),
              }}
              sx={{ mb: 2 }}
            />

            {/* Target Department (Editable) */}
            <Box sx={{ mb: 2, width: '100%' }}>
              <Typography variant="body2" sx={{ mb: 0.5 }}>Target Department *</Typography>
              <AutoCompleteSelect
                options={departmentOptions}
                value={editFormData.target_department || ''}
                onChange={(value) => {
                  const updatedFormData = {
                    ...editFormData,
                    target_department: value as string,
                  };
                  
                  // Clear target custodian when department changes
                  if (editFormData.target_custodian) {
                    updatedFormData.target_custodian = '';
                  }
                  
                  setEditFormData(updatedFormData);
                  
                  // Clear error when field is edited
                  if (formErrors.target_department) {
                    setFormErrors({
                      ...formErrors,
                      target_department: undefined,
                    });
                  }
                }}
                placeholder="Select a department"
                loading={loadingDepartments || isFetchingDepartments}
                disabled={false}
                searchable={true}
                searchValue={departmentSearchValue}
                onSearchChange={setDepartmentSearchValue}
                onScrollEnd={() => {
                  if (departmentsData?.next && !isFetchingDepartments) {
                    setDepartmentPage(prev => prev + 1);
                  }
                }}   
              />
              {formErrors.target_department && (
                <FormHelperText error>{formErrors.target_department}</FormHelperText>
              )}
            </Box>

            <TextField
              fullWidth
              id="current_custodian"
              name="current_custodian"
              label="Current User"
              value={
                currentAssetDetail?.current_custodian_detail?.name ||
                transferRequest.current_custodian_detail?.name ||
                'N/A'
              }
              InputProps={{
                readOnly: true,
                endAdornment: (
                  <InputAdornment position="end">
                    <LockIcon color="action" />
                  </InputAdornment>
                ),
              }}
              sx={{ mb: 2 }}
            />

            {/* Target Custodian (Editable) */}
            <Box sx={{ mb: 2, width: '100%' }}>
              <Typography variant="body2" sx={{ mb: 0.5 }}>Target User *</Typography>
              <AutoCompleteSelect
                options={userOptions}
                value={editFormData.target_custodian || ''}
                onChange={(value) => {
                  setEditFormData({
                    ...editFormData,
                    target_custodian: value as string,
                  });
                  
                  // Clear error when field is edited
                  if (formErrors.target_custodian) {
                    setFormErrors({
                      ...formErrors,
                      target_custodian: undefined,
                    });
                  }
                }}
                placeholder={
                  !editFormData.to_location
                    ? 'Please select a location first'
                    : users.length === 0
                    ? 'No users found for the selected location'
                    : 'Select a user'
                }
                loading={loadingUsers || isFetchingUsers}
                disabled={!editFormData.to_location}
                searchable={true}
                searchValue={userSearchValue}
                onSearchChange={setUserSearchValue}
                onScrollEnd={() => {
                  if (usersData?.next && !isFetchingUsers) {
                    setUserPage(prev => prev + 1);
                  }
                }}
              />
              {formErrors.target_custodian && (
                <FormHelperText error>{formErrors.target_custodian}</FormHelperText>
              )}
            </Box>

            {/* Transfer Cost (Read-only with LockIcon) */}
            <TextField
              fullWidth
              id="transfer_cost"
              name="transfer_cost"
              label="Transfer Cost"
              value={
                transferRequest.transfer_cost
                  ? `${parseFloat(transferRequest.transfer_cost).toFixed(2)}`
                  : 'N/A'
              }
              InputProps={{
                readOnly: true,
                startAdornment: (
                  <Box component="span" sx={{ mr: 1 }}>
                    {currencySymbol}
                  </Box>
                ),
                endAdornment: (
                  <InputAdornment position="end">
                    <LockIcon color="action" />
                  </InputAdornment>
                ),
              }}
              sx={{ mb: 2 }}
            />

            {/* Comments (Editable) */}
            <TextField
              fullWidth
              id="comments"
              name="comments"
              label="Comments"
              value={editFormData.comments || ''}
              onChange={handleSelectChange} // Reusing handleSelectChange for simplicity
              multiline
              rows={4}
              error={!!formErrors.comments}
              helperText={formErrors.comments}
              sx={{ mb: 2 }}
            />
          </Box>
        </Paper>
      ) : (
        <Paper sx={{ p: 3, mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Asset Information
          </Typography>
          <Divider sx={{ mb: 2 }} />

          <TableContainer
            component={Paper}
            variant="outlined"
            sx={{ width: '100%', overflowX: 'auto' }}
          >
            <Table
              size="small"
              sx={{
                minWidth: 1500,
                '& th, & td': { whiteSpace: 'nowrap' },
              }}
            >
              <TableHead>
                <TableRow>
                  <TableCell>Asset Name</TableCell>
                  <TableCell>Asset Tag</TableCell>
                  <TableCell>Category</TableCell>
                  <TableCell>Purchase Date</TableCell>
                  <TableCell>Purchase Value</TableCell>
                  <TableCell>Current Value</TableCell>
                  <TableCell>From Location</TableCell>
                  <TableCell>To Location</TableCell>
                  <TableCell>Current User</TableCell>
                  <TableCell>Target User</TableCell>
                  <TableCell>Current Department</TableCell>
                  <TableCell>Target Department</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {assetsDetails.length > 0 ? (
                  assetsDetails.map((item, index) => (
                    <TableRow key={item.id || `asset-${index}`}>
                      <TableCell>
                        {item.asset_detail?.asset_name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.asset_detail?.asset_tag || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.asset_detail?.asset_category_detail?.name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.asset_detail?.purchase_date
                          ? format(
                              new Date(item.asset_detail.purchase_date),
                              'MMM d, yyyy'
                            )
                          : 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.asset_detail?.purchase_value
                          ? `${currencySymbol}${parseFloat(item.asset_detail.purchase_value).toFixed(2)}`
                          : 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.asset_detail?.current_value
                          ? `${currencySymbol}${parseFloat(item.asset_detail.current_value).toFixed(2)}`
                          : 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.from_location_detail?.name ||
                          item.asset_detail?.location_detail
                            ?.location_hierarchy ||
                          item.asset_detail?.location_detail?.name ||
                          'N/A'}
                      </TableCell>
                      <TableCell>
                        {to_location_hierarchy ||
                          transferRequest.to_location_detail?.name ||
                          'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.current_custodian_detail?.name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {transferRequest.target_custodian_detail?.name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {item.current_department_detail?.name || 'N/A'}
                      </TableCell>
                      <TableCell>
                        {transferRequest.target_department_detail?.name || 'N/A'}
                      </TableCell>
                    </TableRow>
                  ))
                ) : (
                  <TableRow>
                    <TableCell colSpan={12} align="center">
                      No asset information available
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        </Paper>
      )}

      {/* Vehicle Information Section - Always show this section */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            mb: 1,
          }}
        >
          <Typography variant="subtitle1" gutterBottom>
            RFID Movement Tracking
          </Typography>
          {transferRequest.movement_tracking_enabled && (
            <Chip
              label={
                transferRequest.tracking_type === 'vehicle'
                  ? 'Vehicle Tracking'
                  : 'Asset Tracking'
              }
              color="primary"
              size="small"
            />
          )}
        </Box>
        <Divider sx={{ mb: 2 }} />

        {!transferRequest.movement_tracking_enabled ? (
          <Alert severity="info" sx={{ mb: 2 }}>
            Movement tracking is not enabled for this transfer request.
          </Alert>
        ) : (
          <>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', mb: 2 }}>
              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pr: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Tracking Type
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 'medium' }}>
                  {transferRequest.tracking_type === 'vehicle'
                    ? 'Vehicle Tracking'
                    : 'Asset Tracking'}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {transferRequest.tracking_type === 'vehicle'
                    ? 'All assets are tracked with the vehicle'
                    : 'Individual assets are tracked separately'}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  px: { md: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Status
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  {latestCheckinSession ? (
                    <Chip label="Delivered" color="success" size="small" />
                  ) : latestCheckoutSession ? (
                    <Chip label="In Transit" color="warning" size="small" />
                  ) : (
                    <Chip label="Not Started" color="default" size="small" />
                  )}
                </Box>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pl: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Source Reader
                </Typography>
                <Typography variant="body1">
                  {latestCheckoutSession
                    ? formatReaderLocation(latestCheckoutSession)
                    : 'Not scanned yet'}
                </Typography>
              </Box>
            </Box>

            {transferRequest.tracking_type === 'vehicle' && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="subtitle2" gutterBottom>
                  Vehicle Information
                </Typography>
                <Divider sx={{ mb: 2 }} />

                <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                  <Box
                    sx={{
                      width: { xs: '100%', sm: '50%', md: '33.33%' },
                      mb: 2,
                      pr: { sm: 1 },
                    }}
                  >
                    <Typography variant="body2" color="text.secondary">
                      Vehicle Name
                    </Typography>
                    <Typography variant="body1">
                      {transferRequest.vehicle_detail?.name ||
                        'No vehicle assigned'}
                    </Typography>
                  </Box>

                  <Box
                    sx={{
                      width: { xs: '100%', sm: '50%', md: '33.33%' },
                      mb: 2,
                      px: { md: 1 },
                    }}
                  >
                    <Typography variant="body2" color="text.secondary">
                      Registration Number
                    </Typography>
                    <Typography variant="body1">
                      {transferRequest.vehicle_detail?.registration_number ||
                        'N/A'}
                    </Typography>
                  </Box>

                  <Box
                    sx={{
                      width: { xs: '100%', sm: '50%', md: '33.33%' },
                      mb: 2,
                      pl: { sm: 1 },
                    }}
                  >
                    <Typography variant="body2" color="text.secondary">
                      EPC ID (RFID Tag)
                    </Typography>
                    <Typography variant="body1">
                      {transferRequest.vehicle_detail?.epc_id ||
                        'No RFID tag assigned'}
                    </Typography>
                    {!transferRequest.vehicle_detail?.epc_id && (
                      <Typography variant="caption" color="error">
                        Vehicle has no RFID tag - tracking may not work properly
                      </Typography>
                    )}
                  </Box>
                </Box>
              </Box>
            )}

            <Box>
              <Typography variant="subtitle2" gutterBottom>
                Movement Timeline
              </Typography>
              <Divider sx={{ mb: 2 }} />

              <Box sx={{ display: 'flex', flexWrap: 'wrap' }}>
                <Box
                  sx={{
                    width: { xs: '100%', sm: '50%' },
                    mb: 2,
                    pr: { sm: 1 },
                  }}
                >
                  <Typography variant="body2" color="text.secondary">
                    Departure Time
                  </Typography>
                  <Typography variant="body1">
                    {latestCheckoutSession
                      ? formatDate(latestCheckoutSession.scanned_at ?? undefined)
                      : 'N/A'}
                  </Typography>
                  {latestCheckoutSession && (
                    <Typography variant="caption" color="text.secondary">
                      {latestCheckoutSession.reader
                        ? 'Scanned at exit reader'
                        : 'Force-closed'}
                    </Typography>
                  )}
                </Box>

                <Box
                  sx={{
                    width: { xs: '100%', sm: '50%' },
                    mb: 2,
                    pl: { sm: 1 },
                  }}
                >
                  <Typography variant="body2" color="text.secondary">
                    Arrival Time
                  </Typography>
                  <Typography variant="body1">
                    {latestCheckinSession
                      ? formatDate(latestCheckinSession.scanned_at ?? undefined)
                      : 'N/A'}
                  </Typography>
                  {latestCheckinSession && (
                    <Typography variant="caption" color="text.secondary">
                      {latestCheckinSession.reader
                        ? 'Scanned at entry reader'
                        : 'Force-closed'}
                    </Typography>
                  )}
                </Box>
              </Box>

              {latestCheckoutSession &&
                latestCheckinSession &&
                latestCheckoutSession.scanned_at &&
                latestCheckinSession.scanned_at && (
                  <Box sx={{ mt: 1 }}>
                    <Typography variant="body2" color="text.secondary">
                      Transit Duration
                    </Typography>
                    <Typography variant="body1">
                      {(() => {
                        try {
                          const checkout = new Date(latestCheckoutSession.scanned_at!);
                          const checkin = new Date(latestCheckinSession.scanned_at!);
                          const diffMs = checkin.getTime() - checkout.getTime();
                          const diffHrs = Math.floor(diffMs / (1000 * 60 * 60));
                          const diffMins = Math.floor(
                            (diffMs % (1000 * 60 * 60)) / (1000 * 60)
                          );
                          return `${diffHrs} hours, ${diffMins} minutes`;
                        } catch {
                          return 'Unable to calculate';
                        }
                      })()}
                    </Typography>
                  </Box>
                )}
            </Box>

            {/* Movement Sessions sub-card: the full RFID checkin/checkout audit trail */}
            <Paper variant="outlined" sx={{ p: 2, mt: 3 }}>
              <Typography variant="subtitle2" gutterBottom>
                Movement Sessions
              </Typography>
              <Divider sx={{ mb: 2 }} />

              {loadingMovementSessions ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                  <CircularProgress size={24} />
                </Box>
              ) : movementSessionsError ? (
                <Alert severity="error">{movementSessionsError}</Alert>
              ) : movementSessions.length === 0 ? (
                <Alert severity="info">No RFID scans recorded yet for this transfer.</Alert>
              ) : (
                <TableContainer sx={{ overflowX: 'auto' }}>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Timestamp</TableCell>
                        <TableCell>Event</TableCell>
                        <TableCell>Reader / Location</TableCell>
                        <TableCell>Authorized</TableCell>
                        <TableCell>Notes</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {movementSessions.map((session) => (
                        <TableRow key={session.id}>
                          <TableCell>{formatDate(session.scanned_at ?? undefined)}</TableCell>
                          <TableCell>
                            <Chip
                              label={session.movement_status_display || session.movement_status || 'N/A'}
                              color={
                                session.movement_status === 'force_checkout' ||
                                session.movement_status === 'force_checkin'
                                  ? 'warning'
                                  : session.movement_status === 'checkin'
                                    ? 'success'
                                    : 'info'
                              }
                              size="small"
                            />
                          </TableCell>
                          <TableCell>{formatReaderLocation(session)}</TableCell>
                          <TableCell>
                            <Chip
                              label={session.is_authorized ? 'Authorized' : 'Unauthorized'}
                              color={session.is_authorized ? 'success' : 'error'}
                              size="small"
                            />
                          </TableCell>
                          <TableCell>
                            {session.force_closed_by_detail
                              ? `${session.force_closed_by_detail.name}: ${session.force_closure_comments || ''}`
                              : '-'}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              )}
            </Paper>
          </>
        )}
      </Paper>

      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="subtitle1" gutterBottom>
          Documents
        </Typography>
        <Divider sx={{ mb: 2 }} />

        {!documents || !Array.isArray(documents) ? (
          <Typography variant="body1">No documents attached</Typography>
        ) : documents.length === 0 ? (
          <Typography variant="body1">No documents attached</Typography>
        ) : (
          <List>
            {documents.map((doc) => (
              <ListItem key={doc.id}>
                <ListItemIcon>
                  <DocumentIcon />
                </ListItemIcon>
                <ListItemText
                  primary={doc.filename || 'Document'}
                  secondary={`Uploaded at: ${formatDate(doc.updated_at)}`}
                />
                <Button
                  startIcon={<DownloadIcon />}
                  onClick={() => downloadDocument(doc.id!)}
                >
                  Download
                </Button>
              </ListItem>
            ))}
          </List>
        )}
      </Paper>

      <Paper sx={{ p: 3 }}>
        <Typography variant="subtitle1" gutterBottom>
          Workflow Status
        </Typography>
        <Divider sx={{ mb: 2 }} />

        {workflowInstance ? (
          <Box>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', mb: 2 }}>
              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pr: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Workflow ID
                </Typography>
                <Typography variant="body1">
                  {workflowInstance.transaction_id ||
                    workflowInstance.id ||
                    'N/A'}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  px: { md: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Template
                </Typography>
                <Typography variant="body1">
                  {workflowInstance.workflow_template?.name ||
                    workflowInstance.name ||
                    'N/A'}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pl: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Status
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  {getStatusIcon(workflowInstance.status)}
                  <Typography variant="body1" sx={{ ml: 1 }}>
                    {workflowInstance.status_display ||
                      workflowInstance.status ||
                      'N/A'}
                  </Typography>
                </Box>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pr: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Initiator
                </Typography>
                <Typography variant="body1">
                  {workflowInstance.initiator?.name || 'N/A'}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  px: { md: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Submission Date
                </Typography>
                <Typography variant="body1">
                  {formatDate(
                    workflowInstance.submission_date ||
                      workflowInstance.created_at
                  )}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pl: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  {workflowInstance.status === 'rejected'
                    ? 'Rejected on'
                    : workflowInstance.status === 'approved' || workflowInstance.status === 'completed'
                    ? 'Approved on'
                    : 'Completion Date'}
                </Typography>
                <Typography variant="body1">
                  {formatDate(workflowInstance.completion_date)}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pr: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Current Step
                </Typography>
                <Typography variant="body1">
                  {workflowInstance.current_step ||
                    workflowInstance.current_approval_level ||
                    'N/A'}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  px: { md: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Expected Completion
                </Typography>
                <Typography variant="body1">
                  {formatDate(workflowInstance.estimated_completion_date)}
                </Typography>
              </Box>

              <Box
                sx={{
                  width: { xs: '100%', sm: '50%', md: '33.33%' },
                  mb: 2,
                  pl: { sm: 1 },
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Completed
                </Typography>
                <Typography variant="body1">
                  {workflowInstance.is_completed ? 'Yes' : 'No'}
                </Typography>
              </Box>
            </Box>
          </Box>
        ) : (
          <Typography variant="body1">
            No workflow information available
          </Typography>
        )}
      </Paper>

      {/* Custom Form Details Section */}
      {transferRequest.custom_fields_detail && Object.keys(transferRequest.custom_fields_detail).length > 0 && (
        <Paper sx={{ p: 3, mb: 3 }}>
          <CustomFieldsDisplay
            customFields={transferRequest.custom_fields_detail}
            title="Custom Form Details"
            sectionClassName="pb_30 pt_30"
            columnClassName="col_50 mt_10 mb_10"
            entityType="asset_transfer"
          />
        </Paper>
      )}


      <Dialog
        open={forceCloseAction !== null}
        onClose={handleCloseForceCloseDialog}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>
          {forceCloseAction === 'checkout' ? 'Force Checkout' : 'Force Check-in'}
        </DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            {forceCloseAction === 'checkout'
              ? 'This manually closes the checkout step of this transfer without waiting for an RFID scan. Please provide a reason.'
              : 'This manually closes the check-in step of this transfer without waiting for an RFID scan. Please provide a reason.'}
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Comments"
            fullWidth
            multiline
            rows={3}
            value={forceCloseComments}
            onChange={(e) => setForceCloseComments(e.target.value)}
            error={forceCloseComments.trim() === ''}
            helperText={
              forceCloseComments.trim() === '' ? 'Comments are required' : ''
            }
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseForceCloseDialog} disabled={forceCloseSubmitting}>
            Cancel
          </Button>
          <Button
            onClick={handleForceCloseSubmit}
            color="warning"
            variant="contained"
            disabled={forceCloseSubmitting || forceCloseComments.trim() === ''}
          >
            {forceCloseSubmitting ? 'Submitting...' : 'Confirm'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default TransferDetail;
