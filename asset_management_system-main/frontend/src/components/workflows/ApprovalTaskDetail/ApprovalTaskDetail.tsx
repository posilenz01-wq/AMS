import {
  AccessTime as AccessTimeIcon,
  Block as BlockIcon,
  Cancel as CancelIcon,
  CheckCircle as CheckCircleIcon,
  PersonAdd as PersonAddIcon,
  Person as PersonIcon,
  GetApp as DownloadIcon,
  Visibility as PreviewIcon,
} from '@mui/icons-material';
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
  FormControl,
  IconButton,
  InputLabel,
  Link,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  MenuItem,
  Select,
  Step,
  StepLabel,
  Stepper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import { format, parseISO } from 'date-fns';
import React, { useState, useEffect, useMemo, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { formatDate as formatDateUtil } from '@/utils/formatters';
import {
  useApproveTaskMutation,
  useCancelTaskMutation,
  useGetApprovalTaskByIdQuery,
  useGetOverrideUsersQuery,
  useReassignTaskMutation,
  useRejectTaskMutation,
} from '../../../store/api/approvalTaskApi';
import { useGetRolesQuery } from '../../../store/api/workflowApprovalApi';
import useAuth0Role from '@/hooks/useAuth0Role';
import { useAuth0 } from '@auth0/auth0-react';
import ApprovalFormEditScreen from './ApprovalFormEditScreen';
import { useGetWorkflowTransactionByIdQuery } from '@/store/api/workflowTransactionApi';
import { skipToken } from '@reduxjs/toolkit/query';
import { Role } from '@/store/api/roleApi';
import Images from '@/assets/Images';
import { useResolveUUIDsMutation } from '@/store/api/uuidResolverApi';
import styles from '../../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';
import { getScreenType } from '@/utils/workflowScreenMapper';
import { useSearchParams } from 'react-router-dom';
import ImageGallery from '@/components/common/ImageGallery';
import { handleDownload, handlePreview } from '@/services/documentService';
import { usePermissions } from '@/contexts/PermissionsContext';
import { parseApiError } from '@/utils/apiFieldErrors';

interface ApprovalTaskDetailProps {
  taskId: string;
  onBack?: () => void;
}

const getRoleFullName = (
    userId: string | undefined,
    users: Role[] | undefined
  ): string => {
    
    if (!userId || !users) return "N/A";

    const foundUser = users.find((u) => u.id === userId);
    return foundUser
      ? foundUser.name
      : "N/A";
  };

  // Utility function to format status text to Title Case
  const formatStatusText = (status: string): string => {
    if (!status) return '--';
    return status
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(' ');
  };

  const notModifiable: string[] = ['asset_transfer', 'asset_disposal'];

const ApprovalTaskDetail: React.FC<ApprovalTaskDetailProps> = ({
  taskId,
  onBack,
}) => {
  const navigate = useNavigate();
  
  // Auto pagination navigation for return functionality
  const pagination = useCompletePaginationNavigation(navigate, '/approval-tasks');

  // State
  const [approveDialogOpen, setApproveDialogOpen] = useState(false);
  const [rejectDialogOpen, setRejectDialogOpen] = useState(false);
  const [reassignDialogOpen, setReassignDialogOpen] = useState(false);
  const [cancelDialogOpen, setCancelDialogOpen] = useState(false);
  const [comments, setComments] = useState('');
  const [newApprover, setNewApprover] = useState<string>('');
  const [reassignReason, setReassignReason] = useState<string>('');
  const [reassignError, setReassignError] = useState<string>('');
  const {roles: userRole} = useAuth0Role();
  const { user } = useAuth0();
  const [isEditWorkflow, setIsEditWorkflow] = useState<boolean>(false);
  const [resolvedFormData, setResolvedFormData] = useState<Record<string, any> | null>(null);
  const [resolveUUIDs] = useResolveUUIDsMutation();

  // API queries
  const {
    data: task,
    isLoading,
    refetch,
  } = useGetApprovalTaskByIdQuery(taskId);
  const queryArg = task?.workflow_transaction?.id ?? skipToken;
  const { data: transactionData, refetch: refetchTransaction } = useGetWorkflowTransactionByIdQuery(queryArg);
  const { data: roles } = useGetRolesQuery(undefined, {skip: !transactionData});

  // Only users with the "Override task" permission can be selected for reassignment
  const { data: userData } = useGetOverrideUsersQuery(undefined, {
    skip: !transactionData,
    refetchOnMountOrArgChange: true,
  });
  
  // API mutations
  const [approveTask, { isLoading: isApproving }] = useApproveTaskMutation();
  const [rejectTask, { isLoading: isRejecting }] = useRejectTaskMutation();
  const [reassignTask, { isLoading: isReassigning }] =
    useReassignTaskMutation();
  const [cancelTask, { isLoading: isCancelling }] = useCancelTaskMutation();
  const { hasActionPermission } = usePermissions();
  // "Override task" permission: allows cancelling the workflow of any open task
  const canOverrideTasks = hasActionPermission('workflow', 'override');
  const isActionInProgress = isApproving || isRejecting || isReassigning || isCancelling;

  const formDataString = useMemo(
    () => JSON.stringify(task?.workflow_transaction?.form_data),
    [task?.workflow_transaction?.form_data]
  );

  useEffect(() => {
    const fetchResolvedData = async () => {
      if (task?.workflow_transaction?.form_data) {
        try {
          const result = await resolveUUIDs(task.workflow_transaction.form_data).unwrap();
          setResolvedFormData(result.data);
        } catch (error) {
          console.error('Error resolving UUIDs:', error);
          setResolvedFormData(task.workflow_transaction.form_data);
        }
      } else {
        setResolvedFormData(null);
      }
    };
    fetchResolvedData();
  }, [taskId, formDataString, resolveUUIDs]);
       
  const [searchParams] = useSearchParams();
  const autoApproveTriggered = useRef(false);
  useEffect(() => {
    if (autoApproveTriggered.current) return;
    const action = searchParams.get('action');
    if (action === 'approve') {
      autoApproveTriggered.current = true;
      handleApproveTask();
    }
    else if (action === 'reject') {
      autoApproveTriggered.current = true;
      handleRejectTask();
    }
    else{
      console.log("invalid or no action query param, not auto approving/rejecting");
    }
  }, []);

  // Handle back
  const handleBack = () => {
    if (onBack) {
      onBack();
    } else {
      // Use auto pagination navigation to restore saved state
      pagination.backToListing();
    }
  };

  // Handle approve task
  const handleApproveTask = async () => {
    try {
      await approveTask({
        id: taskId,
        comments: comments,
        workflowTransactionId: task?.workflow_transaction?.id,
      }).unwrap();

      setApproveDialogOpen(false);
      setComments('');
      refetch();
      // Also refetch the workflow transaction data to update progress and tasks sections
      if (refetchTransaction) {
        refetchTransaction();
      }
    } catch (err) {
      console.error('Error approving task:', err);
    }
  };

  // Handle reject task
  const handleRejectTask = async () => {
    try {
      await rejectTask({
        id: taskId,
        comments: comments,
        workflowTransactionId: task?.workflow_transaction?.id,
      }).unwrap();

      setRejectDialogOpen(false);
      setComments('');
      refetch();
      // Also refetch the workflow transaction data to update progress and tasks sections
      if (refetchTransaction) {
        refetchTransaction();
      }
    } catch (err) {
      console.error('Error rejecting task:', err);
    }
  };

  // Handle reassign task
  const handleReassignTask = async () => {
    try {
      // Role tasks are reassigned to a role, user tasks to a user with the Override task permission
      const isRoleTask = task?.approval_level?.approval_mode === 'user_role';
      setReassignError('');
      await reassignTask({
        id: taskId,
        reason: reassignReason,
        workflowTransactionId: task?.workflow_transaction?.id,
        ...(isRoleTask ? { assigned_to_role: newApprover } : { assigned_to_user: newApprover }),
      }).unwrap();

      setReassignDialogOpen(false);
      setNewApprover('');
      setReassignReason('');
      refetch();
      // Also refetch the workflow transaction data to update progress and tasks sections
      if (refetchTransaction) {
        refetchTransaction();
      }
    } catch (err) {
      console.error('Error reassigning task:', err);
      const { fieldErrors, message } = parseApiError(err);
      setReassignError(message || Object.values(fieldErrors)[0] || 'Failed to reassign the task.');
    }
  };

  // Handle cancel workflow (Override task permission)
  const handleCancelTask = async () => {
    try {
      await cancelTask({
        id: taskId,
        comments: comments,
        workflowTransactionId: task?.workflow_transaction?.id,
      }).unwrap();

      setCancelDialogOpen(false);
      setComments('');
      refetch();
      // Also refetch the workflow transaction data to update progress and tasks sections
      if (refetchTransaction) {
        refetchTransaction();
      }
    } catch (err) {
      console.error('Error cancelling task:', err);
    }
  };

  // Get status chip color based on status
  const getStatusChipColor = (status: string): "default" | "primary" | "secondary" | "error" | "info" | "success" | "warning" | undefined => {
    switch (status) {
      case 'pending':
        return 'warning';
      case 'approved':
        return 'success';
      case 'rejected':
        return 'error';
      case 'in_progress':
        return 'info';
      default:
        return 'default';
    }
  };

  // Render status chip
  const renderStatusChip = (status: string, isOverdue?: boolean) => {
    switch (status) {
      case 'pending':
        return (
          <Chip
            label={isOverdue ? 'Overdue' : 'Pending'}
            color={isOverdue ? 'error' : 'warning'}
            size="small"
            icon={<AccessTimeIcon />}
          />
        );
      case 'approved':
        return (
          <Chip
            label="Approved"
            color="success"
            size="small"
            icon={<CheckCircleIcon />}
          />
        );
      case 'rejected':
        return (
          <Chip
            label="Rejected"
            color="error"
            size="small"
            icon={<CancelIcon />}
          />
        );
      default:
        return <Chip label={status} size="small" />;
    }
  };

  // Format date
  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'N/A';
    return formatDateUtil(dateString, 'MMM d, yyyy h:mm a', dateString);
  };

  // Format date for warranty details (without time)
  const formatWarrantyDate = (dateString: string | null) => {
    if (!dateString) return "--";
    try {
      return format(parseISO(dateString), 'MMM d, yyyy');
    } catch {
      return dateString;
    }
  };

  // Overdue Time Calculation
  function isCurrentTimeGreater(inputDateTime: string | null): boolean {
    if (inputDateTime) {
      const inputDate = new Date(inputDateTime);
      const now = new Date();
      return now > inputDate;
    } else return false;
  }

  // Loading state
  if (isLoading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Approval Task Details
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (!task) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Approval Task Details
        </h3>
        <Alert severity="error">
          Error loading approval task. The task may not exist or you may not
          have permission to view it.
        </Alert>
      </div>
    );
  }

  const allowEdit = (() => {
    // Check if task is pending first
    if (task?.task?.status !== 'pending') {
      return false;
    }
    
    // Check if user has permission to edit
    const hasRolePermission = userRole.some(
      (role) => role.id === task?.task?.assigned_to_role
    );
    const hasUserPermission =
      user?.sub === task?.task?.assigned_to_user?.id;
    
    return hasRolePermission || hasUserPermission;
  })();

  const handleEdiForm = () => {
    setIsEditWorkflow(!isEditWorkflow);
  }

  const renderWarrantyDetails = (warranties: any[]): React.ReactElement[] => {
    if (!warranties || !Array.isArray(warranties) || warranties.length === 0) {
      return [
        <div key="no-warranty" className="col_33 mt_10 mb_10">
          <label className="label">Warranty Details</label>
          <h5 className="body1">No warranty details available</h5>
        </div>
      ];
    }

    const warrantyFields: React.ReactElement[] = [];
    const rawWarranties = task?.workflow_transaction?.form_data?.warranties;

    warranties.forEach((warranty, index) => {
      const prefix = warranties.length > 1 ? `Warranty ${index + 1} - ` : '';
      const rawDocumentIds: string[] = Array.isArray(rawWarranties?.[index]?.document_ids)
        ? rawWarranties[index].document_ids
        : [];

      warrantyFields.push(
        <div key={`warranty_from_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}Warranty Frommkk</label>
          <h5 className="body1">{formatWarrantyDate(warranty.warranty_from) || '--'}</h5>
        </div>,
        <div key={`warranty_to_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}Warranty To</label>
          <h5 className="body1">{formatWarrantyDate(warranty.warranty_to) || '--'}</h5>
        </div>,
        <div key={`warranty_vendor_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}Warranty Vendor</label>
          <h5 className="body1">{warranty.warranty_vendor_detail?.name || warranty.warranty_vendor || '--'}</h5>
        </div>,
        <div key={`amc_vendor_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}AMC Vendor</label>
          <h5 className="body1">{warranty.amc_vendor_detail?.name || warranty.amc_vendor || '--'}</h5>
        </div>,
        <div key={`amc_start_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}AMC Start Date</label>
          <h5 className="body1">{formatWarrantyDate(warranty.amc_start_date) || '--'}</h5>
        </div>,
        <div key={`amc_end_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}AMC End Date</label>
          <h5 className="body1">{formatWarrantyDate(warranty.amc_end_date) || '--'}</h5>
        </div>,
        <div key={`insurance_start_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}Insurance Start Date</label>
          <h5 className="body1">{formatWarrantyDate(warranty.insurance_start_date) || '--'}</h5>
        </div>,
        <div key={`insurance_end_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}Insurance End Date</label>
          <h5 className="body1">{formatWarrantyDate(warranty.insurance_end_date) || '--'}</h5>
        </div>,
        <div key={`warranty_documents_${index}`} className="col_33 mt_10 mb_10">
          <label className="label">{prefix}Documents</label>
          <div>
            {rawDocumentIds.length === 0 ? (
              <h5 className="body1">--</h5>
            ) : (
              rawDocumentIds.map((id) => (
                <span key={id}>
                  <Tooltip title="View">
                    <IconButton size="small" onClick={() => handlePreview({ id } as any)}>
                      <PreviewIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Download">
                    <IconButton size="small" onClick={() => handleDownload({ id } as any)}>
                      <DownloadIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </span>
              ))
            )}
          </div>
        </div>
      );
    });

    return warrantyFields;
  };

  const renderObject = (
    obj: Record<string, any>,
    rawObj: Record<string, any> | null | undefined = null,
    isNested = false
  ): React.ReactElement[] => {
    if (!obj || typeof obj !== 'object') return [];

    return Object.entries(obj).map(([key, value]) => {
      const rawSibling = rawObj && typeof rawObj === 'object' ? rawObj[key] : undefined;

      // Special handling for warranty details
      if (key === 'warranties' && Array.isArray(value)) {
        return (
          <React.Fragment key={key}>
            {renderWarrantyDetails(value)}
          </React.Fragment>
        );
      }

      // Special handling for image/document previews.
      // The UUID resolver replaces these ids with filenames for display, so the
      // original document ids (needed to fetch a preview) must come from the raw
      // (unresolved) counterpart at the same path — not just the top-level form_data,
      // since these ids can also appear nested (e.g. inside each warranty entry).
      if (key === 'image_ids' || key === 'document_ids') {
        const isImages = key === 'image_ids';
        const documentIds: string[] = Array.isArray(rawSibling) ? rawSibling : (Array.isArray(value) ? value : []);

        let content: React.ReactElement;
        if (documentIds.length === 0) {
          content = <h5 className="body1">No {isImages ? 'images' : 'documents'} available</h5>;
        } else if (isImages) {
          content = <ImageGallery images={documentIds.map((id) => ({ id }))} width="120px" height="80px" />;
        } else {
          content = (
            <>
              {documentIds.map((id) => (
                <span key={id}>
                  <Tooltip title="View">
                    <IconButton size="small" onClick={() => handlePreview({ id } as any)}>
                      <PreviewIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Download">
                    <IconButton size="small" onClick={() => handleDownload({ id } as any)}>
                      <DownloadIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </span>
              ))}
            </>
          );
        }

        return (
          <div key={key} className="col_100 mt_10 mb_10">
            <label className="label" style={{ textTransform: "capitalize", fontWeight: 'bold' }}>
              {isImages ? 'Images' : 'Documents'}
            </label>
            <div style={{ marginTop: '10px' }}>{content}</div>
          </div>
        );
      }

      // Handle arrays
      if (Array.isArray(value)) {
        return (
          <div key={key} className="col_100 mt_10 mb_10">
            <label className="label" style={{ textTransform: "capitalize", fontWeight: 'bold' }}>
              {key.replace(/_/g, " ")}
            </label>
            <div style={{ marginTop: '10px' }}>
              {value.length === 0 ? (
                <h5 className="body1">No items available</h5>
              ) : (
                value.map((item, index) => (
                  <div key={index} style={{ marginBottom: '10px' }}>
                    {typeof item === 'object' ? (
                      <div className="d_flex wrap">
                        {renderObject(item, Array.isArray(rawSibling) ? rawSibling[index] : undefined, true)}
                      </div>
                    ) : (
                      <h5 className="body1">{String(item)}</h5>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        );
      }
      
      if (value !== null && typeof value === "object" && !Array.isArray(value)) {
        // For nested objects like purchase_info, financial_info, render them as sections with proper alignment
        const sectionFields = Object.entries(value);
        
        // If it's a small object (<=3 fields), render inline
        if (sectionFields.length <= 3) {
          return (
            <React.Fragment key={key}>
              {sectionFields.map(([subKey, subValue]) => (
                <div key={`${key}_${subKey}`} className="col_33 mt_10 mb_10">
                  <label className="label" style={{ textTransform: "capitalize" }}>
                    {subKey.replace(/_/g, " ")}
                  </label>
                  <h5 className="body1">
                    {subValue === null || subValue === "" ? "--" : String(subValue)}
                  </h5>
                </div>
              ))}
            </React.Fragment>
          );
        } else {
          // For larger objects, render as a section
          return (
            <div key={key} className="col_100 mt_10 mb_10">
              <label className="label" style={{ textTransform: "capitalize", fontWeight: 'bold', marginBottom: '10px', display: 'block' }}>
                {key.replace(/_/g, " ")}
              </label>
              <div className="d_flex wrap">
                {renderObject(value, rawSibling, true)}
              </div>
            </div>
          );
        }
      } else {
        // For primitive values, render as normal field
        return (
          <div key={key} className="col_33 mt_10 mb_10">
            <label className="label" style={{ textTransform: "capitalize" }}>
              {key.replace(/_/g, " ")}
            </label>
            <h5 className="body1">
              {value === null || value === "" ? "--" : String(value)}
            </h5>
          </div>
        );
      }
    });
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={handleBack} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Approval Task Details
      </h3>

      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className={`${styles.assetDetWrapper}`}>
            <div className={`${styles.assetDetContainer} bordered r10`}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <h4>
                  {task.workflow_transaction?.form_name || 'Approval Task'}
                </h4>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '15px',
                  }}
                >
                  {renderStatusChip(
                    task.task.status,
                    isCurrentTimeGreater(task.task?.due_date)
                  )}
                  {task.task.status === 'pending' && (
                    <>
                      <Button
                        variant="contained"
                        color="success"
                        startIcon={<CheckCircleIcon />}
                        onClick={() => setApproveDialogOpen(true)}
                        disabled={isActionInProgress}
                        size="small"
                      >
                        Approve
                      </Button>

                      <Button
                        variant="contained"
                        color="error"
                        startIcon={<CancelIcon />}
                        onClick={() => setRejectDialogOpen(true)}
                        disabled={isActionInProgress}
                        size="small"
                      >
                        Reject
                      </Button>

                      <Button
                        variant="outlined"
                        startIcon={<PersonAddIcon />}
                        onClick={() => {
                          setNewApprover('');
                          setReassignError('');
                          setReassignDialogOpen(true);
                        }}
                        disabled={isActionInProgress}
                        size="small"
                      >
                        Reassign
                      </Button>

                      {canOverrideTasks && (
                        <Button
                          variant="outlined"
                          color="error"
                          startIcon={<BlockIcon />}
                          onClick={() => setCancelDialogOpen(true)}
                          disabled={isActionInProgress}
                          size="small"
                        >
                          Cancel Workflow
                        </Button>
                      )}
                    </>
                  )}
                </div>
              </div>

              {/* Task Status and Comments - Only show if there are additional details */}
              {(task.task?.completed_date || task.task.due_date || task.task.comments) && (
                <section className={`border_bottom ${styles.assetBasic}`}>
                  <div className="d_flex">
                    {task.task?.completed_date && (
                      <div className="col">
                        <label className="label">
                          {task.task.status === 'approved' ? 'Approved On' : 'Rejected On'}
                        </label>
                        <h5 className="body1">{formatDate(task.task.completed_date)}</h5>
                      </div>
                    )}
                    {task.task.due_date && task.task.status === 'pending' && (
                      <div className="col">
                        <label className="label">Due Date</label>
                        <h5 className="body1">{formatDate(task.task.due_date)}</h5>
                      </div>
                    )}
                    {task.task.comments && (
                      <div className="col">
                        <label className="label">Comments</label>
                        <h5 className="body1">{task.task.comments}</h5>
                      </div>
                    )}
                  </div>
                </section>
              )}

              {/* Transaction Details */}
              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Form Name</label>
                    <h5 className="body1">
                      {task.workflow_transaction?.form_name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Category</label>
                    <h5 className="body1" style={{ textTransform: 'capitalize' }}>
                      {task.workflow_transaction?.category || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Event Type</label>
                    <h5 className="body1">
                      {task.workflow_template?.event_type_display || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Initiated Date</label>
                    <h5 className="body1">
                      {task.workflow_transaction?.submission_date
                        ? formatDate(task.workflow_transaction.submission_date)
                        : '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Initiated By</label>
                    <h5 className="body1">
                      {task.workflow_transaction?.initiated_by?.name || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              {/* Additional Transaction Details */}
              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Transaction ID</label>
                    <h5 className="body1">
                      {task.workflow_transaction?.id || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Current Status</label>
                    <h5 className="body1">
                      {formatStatusText(task.workflow_transaction?.status || '')}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Approval Level</label>
                    <h5 className="body1">
                      {task.approval_level?.level ? `Level ${task.approval_level.level}` : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Approval Description</label>
                    <h5 className="body1">
                      {task.approval_level?.description || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Assigned To Role</label>
                    <h5 className="body1">
                      {task.task?.assigned_to_role ? getRoleFullName(task.task.assigned_to_role, roles) : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Assigned To User</label>
                    <h5 className="body1">
                      {task.task?.assigned_to_user?.full_name || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              {/* Form Data Section */}
              <section className="border_bottom pb_20 pt_20">
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    marginBottom: '20px',
                  }}
                >
                  <h4 style={{ color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                    Form Data
                  </h4>
                  {!notModifiable.includes(getScreenType(
                    task.workflow_template.event_type,
                    task.workflow_template.entity_type
                  )) && (
                    <div style={{ display: 'flex', gap: '10px' }}>
                      <Tooltip
                        title={
                          !allowEdit
                            ? "You don't have permission to edit"
                            : isEditWorkflow
                              ? 'Complete the form submission'
                              : 'Edit the form fields'
                        }
                      >
                        <span>
                          <Button
                            variant="contained"
                            disabled={
                              !allowEdit ||
                              isEditWorkflow ||
                              !task?.workflow_transaction?.form_data ||
                              Object.keys(task?.workflow_transaction?.form_data || {}).length === 0
                            }
                            onClick={() => handleEdiForm()}
                          >
                            Edit Form
                          </Button>
                        </span>
                      </Tooltip>
                      {isEditWorkflow && (
                        <Button
                          variant="contained"
                          onClick={() => handleEdiForm()}
                        >
                          Close Edit
                        </Button>
                      )}
                    </div>
                  )}
                </div>
                {!isEditWorkflow && (
                  <div className="d_flex wrap">
                    {renderObject(resolvedFormData || task.workflow_transaction.form_data || {}, task.workflow_transaction.form_data || {})}
                  </div>
                )}
                {isEditWorkflow &&
                  task.workflow_template.event_type &&
                  task.workflow_template.entity_type &&
                  task.workflow_transaction.form_data && (
                    <ApprovalFormEditScreen
                      screenType={getScreenType(
                        task.workflow_template.event_type,
                        task.workflow_template.entity_type
                      )}
                      formData={task.workflow_transaction.form_data}
                      modifiable={task.approval_level.modifiable_fields}
                      workflowTransaction={task.workflow_transaction.id}
                      setIsEditWorkflow={setIsEditWorkflow}
                      approvalTaskRefetch={refetch}
                    />
                  )}
              </section>

              {/* Data Change Details */}
              <section className="border_bottom pb_20 pt_20">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Data Change Details
                </h4>
                {task?.data_changes &&
                Array.isArray(task?.data_changes) &&
                task?.data_changes.length > 0 ? (
                  <TableContainer>
                    <Table sx={{ borderCollapse: 'collapse' }}>
                      <TableHead>
                        <TableRow
                          sx={{
                            '&:hover': {
                              backgroundColor: 'transparent',
                            },
                          }}
                        >
                          <TableCell
                            sx={{
                              fontWeight: 'normal',
                              color: '#6c7785',
                              border: 0,
                              backgroundColor: 'transparent',
                            }}
                          >
                            Field
                          </TableCell>
                          <TableCell
                            sx={{
                              fontWeight: 'normal',
                              color: '#6c7785',
                              border: 0,
                              backgroundColor: 'transparent',
                            }}
                          >
                            Old Value
                          </TableCell>
                          <TableCell
                            sx={{
                              fontWeight: 'normal',
                              color: '#6c7785',
                              border: 0,
                              backgroundColor: 'transparent',
                            }}
                          >
                            New Value
                          </TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {task.data_changes.map((h, index) => (
                          <TableRow
                            key={index}
                            sx={{
                              '&:hover': {
                                backgroundColor: 'transparent',
                              },
                            }}
                          >
                            <TableCell
                              sx={{ fontWeight: '500', color: 'black', border: 0, textTransform: 'capitalize' }}
                            >
                              {h.field}
                            </TableCell>
                            <TableCell
                              sx={{ fontWeight: '500', color: 'black', border: 0 }}
                            >
                              {h.old_value || '-'}
                            </TableCell>
                            <TableCell
                              sx={{ fontWeight: '500', color: 'black', border: 0 }}
                            >
                              {h.new_value || '-'}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                ) : (
                  <Typography>No data available</Typography>
                )}
              </section>

              {/* Workflow Progress and Tasks */}
              {transactionData && transactionData.tasks && transactionData.tasks.length > 0 && (
                <>
                  <section className="border_bottom pb_20 pt_20">
                    <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                      Workflow Progress
                    </h4>
                    <div style={{ marginBottom: '20px' }}>
                      <Typography variant="body2" color="text.secondary">
                        {transactionData.progress.completed_levels} of {transactionData.progress.total_levels} levels completed ({transactionData.progress.percentage}%)
                      </Typography>
                    </div>
                    
                    {/* Adaptive Progress Layout */}
                    {transactionData.tasks.length === 1 ? (
                      // Single Level - Simple Card Layout
                      <div style={{
                        display: 'flex',
                        justifyContent: 'center',
                        alignItems: 'center',
                        padding: '20px'
                      }}>
                        <div style={{
                          display: 'flex',
                          alignItems: 'center',
                          padding: '15px 25px',
                          border: `2px solid ${
                            transactionData.tasks[0].status === 'approved' ? '#4caf50' :
                            transactionData.tasks[0].status === 'rejected' ? '#f44336' : '#ff9800'
                          }`,
                          borderRadius: '8px',
                          backgroundColor: `${
                            transactionData.tasks[0].status === 'approved' ? '#e8f5e8' :
                            transactionData.tasks[0].status === 'rejected' ? '#ffeaea' : '#fff3e0'
                          }`,
                          minWidth: '200px',
                          justifyContent: 'center'
                        }}>
                          {transactionData.tasks[0].status === 'approved' ? (
                            <CheckCircleIcon sx={{ color: '#4caf50', mr: 1 }} />
                          ) : transactionData.tasks[0].status === 'rejected' ? (
                            <CancelIcon sx={{ color: '#f44336', mr: 1 }} />
                          ) : (
                            <AccessTimeIcon sx={{ color: '#ff9800', mr: 1 }} />
                          )}
                          <div>
                            <Typography variant="subtitle1" fontWeight="bold">
                              {transactionData.tasks[0].approval_level.description}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                              {transactionData.tasks[0].status === 'approved' ? 'Approved' :
                               transactionData.tasks[0].status === 'rejected' ? 'Rejected' : 'Pending'}
                            </Typography>
                          </div>
                        </div>
                      </div>
                    ) : transactionData.tasks.length <= 4 ? (
                      // 2-4 Levels - Horizontal Cards Layout
                      <div style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        gap: '15px',
                        flexWrap: 'wrap'
                      }}>
                        {transactionData.tasks.map((task, index) => (
                          <div key={task.id} style={{
                            display: 'flex',
                            alignItems: 'center',
                            flex: '1',
                            minWidth: '150px'
                          }}>
                            <div style={{
                              display: 'flex',
                              flexDirection: 'column',
                              alignItems: 'center',
                              padding: '12px',
                              border: `2px solid ${
                                task.status === 'approved' ? '#4caf50' :
                                task.status === 'rejected' ? '#f44336' :
                                index < transactionData.transaction.current_approval_level - 1 ? '#4caf50' : '#e0e0e0'
                              }`,
                              borderRadius: '8px',
                              backgroundColor: `${
                                task.status === 'approved' ? '#e8f5e8' :
                                task.status === 'rejected' ? '#ffeaea' :
                                index < transactionData.transaction.current_approval_level - 1 ? '#e8f5e8' : '#f5f5f5'
                              }`,
                              width: '100%',
                              textAlign: 'center'
                            }}>
                              <div style={{ marginBottom: '8px' }}>
                                {task.status === 'approved' ? (
                                  <CheckCircleIcon sx={{ color: '#4caf50', fontSize: '24px' }} />
                                ) : task.status === 'rejected' ? (
                                  <CancelIcon sx={{ color: '#f44336', fontSize: '24px' }} />
                                ) : index < transactionData.transaction.current_approval_level - 1 ? (
                                  <CheckCircleIcon sx={{ color: '#4caf50', fontSize: '24px' }} />
                                ) : (
                                  <AccessTimeIcon sx={{ color: '#ff9800', fontSize: '24px' }} />
                                )}
                              </div>
                              <Typography variant="body2" fontWeight="bold" style={{ marginBottom: '4px' }}>
                                Level {task.approval_level.level}
                              </Typography>
                              <Typography variant="caption" color="text.secondary" style={{ textAlign: 'center' }}>
                                {task.approval_level.description}
                              </Typography>
                            </div>
                            {index < transactionData.tasks.length - 1 && (
                              <div style={{
                                width: '30px',
                                height: '2px',
                                backgroundColor: index < transactionData.transaction.current_approval_level - 1 ? '#4caf50' : '#e0e0e0',
                                margin: '0 10px'
                              }} />
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      // 5+ Levels - Compact Stepper Layout
                      <Stepper
                        activeStep={transactionData.transaction.current_approval_level - 1}
                        alternativeLabel
                        sx={{
                          '& .MuiStepLabel-label': {
                            fontSize: '0.75rem'
                          }
                        }}
                      >
                        {transactionData.tasks.map((task) => (
                          <Step key={task.id} completed={task.status === 'approved'}>
                            <StepLabel error={task.status === 'rejected'}>
                              <Typography variant="caption">
                                L{task.approval_level.level}
                              </Typography>
                            </StepLabel>
                          </Step>
                        ))}
                      </Stepper>
                    )}
                  </section>
                  
                  <section className="pb_20 pt_20">
                    <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                      Approval Tasks
                    </h4>
                    <List>
                      {transactionData.tasks.map((task) => (
                        <ListItem key={task.id} divider>
                          <ListItemIcon>
                            {task.status === 'approved' ? (
                              <PersonIcon color="success" />
                            ) : task.status === 'rejected' ? (
                              <PersonIcon color="error" />
                            ) : (
                              <PersonIcon />
                            )}
                          </ListItemIcon>
                          <ListItemText
                            primary={`Level ${task.approval_level.level}: ${task.approval_level.description}`}
                            secondary={
                              <>
                                <Typography component="span" variant="body2">
                                  Status:
                                  <Chip
                                    label={task.status_display}
                                    color={getStatusChipColor(task.status)}
                                    size="small"
                                    sx={{ ml: 1 }}
                                  />
                                </Typography>
                                <Typography component="span" variant="body2" display="block">
                                  Assigned: {formatDate(task.assigned_date)}
                                </Typography>
                                {task.assigned_to_role && (
                                  <Typography component="span" variant="body2" display="block">
                                    Assigned Role: {getRoleFullName(task.assigned_to_role, roles)}
                                  </Typography>
                                )}
                                {task.assigned_to_user && (
                                  <Typography component="span" variant="body2" display="block">
                                    Assigned To: {typeof task.assigned_to_user === 'string'
                                      ? task.assigned_to_user
                                      : task.assigned_to_user.full_name}
                                  </Typography>
                                )}
                                {task.completed_date && (
                                  <Typography component="span" variant="body2" display="block">
                                    Completed: {formatDate(task.completed_date)}
                                  </Typography>
                                )}
                                {task.completed_by && (
                                  <Typography component="span" variant="body2" display="block">
                                    Completed By: {task.completed_by.full_name || task.completed_by.username}
                                  </Typography>
                                )}
                                {task.comments && (
                                  <Typography component="span" variant="body2" display="block">
                                    Comments: {task.comments}
                                  </Typography>
                                )}
                              </>
                            }
                          />
                        </ListItem>
                      ))}
                    </List>
                  </section>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Approve dialog */}
      <Dialog
        open={approveDialogOpen}
        onClose={() => setApproveDialogOpen(false)}
      >
        <DialogTitle>Approve Task</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to approve this task? You can add optional
            comments below.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Comments (Optional)"
            fullWidth
            multiline
            rows={3}
            value={comments}
            onChange={(e) => setComments(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setApproveDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleApproveTask}
            color="success"
            variant="contained"
            disabled={isApproving}
          >
            {isApproving ? <CircularProgress size={24} /> : 'Approve'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Reject dialog */}
      <Dialog
        open={rejectDialogOpen}
        onClose={() => setRejectDialogOpen(false)}
      >
        <DialogTitle>Reject Task</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Please provide a reason for rejecting this task.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Rejection Reason"
            fullWidth
            multiline
            rows={3}
            value={comments}
            onChange={(e) => setComments(e.target.value)}
            error={comments.trim() === ''}
            helperText={
              comments.trim() === '' ? 'Rejection reason is required' : ''
            }
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejectDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleRejectTask}
            color="error"
            variant="contained"
            disabled={isRejecting || comments.trim() === ''}
          >
            {isRejecting ? <CircularProgress size={24} /> : 'Reject'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Reassign dialog */}
      <Dialog
        open={reassignDialogOpen}
        onClose={() => setReassignDialogOpen(false)}
      >
        <DialogTitle>Reassign Task</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Please select a new approver and provide a reason for reassignment.
          </DialogContentText>
          <FormControl fullWidth margin="dense">
            <InputLabel>{task.approval_level?.approval_mode === 'user_role' ? 'New Approver Role' : 'New Approver User'}</InputLabel>
            <Select
              value={newApprover}
              onChange={(e) => { setNewApprover(e.target.value); setReassignError(''); }}
              label={task.approval_level?.approval_mode === 'user_role' ? 'New Approver Role' : 'New Approver User'}
            >
              <MenuItem value="">
                <em>{task.approval_level?.approval_mode === 'user_role' ? 'Select a role' : 'Select a user'}</em>
              </MenuItem>
              {task.approval_level?.approval_mode === 'user_role'
                ? roles
                    ?.filter((role) => role.id !== task.task.assigned_to_role)
                    .map((role) => (
                      <MenuItem key={role.id} value={role.id}>
                        {role.name}{' '}
                        {role.user_count !== undefined && `(${role.user_count} users)`}
                      </MenuItem>
                    ))
                : userData?.results
                    ?.filter((user) => user.id !== task.task.assigned_to_user?.id)
                    .map((user) => (
                      <MenuItem key={user.id} value={user.id}>
                        {user.first_name} {user.last_name}
                      </MenuItem>
                    ))}
            </Select>
          </FormControl>
          <TextField
            margin="dense"
            label="Reassignment Reason"
            fullWidth
            multiline
            rows={3}
            value={reassignReason}
            onChange={(e) => setReassignReason(e.target.value)}
            error={reassignReason.trim() === ''}
            helperText={
              reassignReason.trim() === ''
                ? 'Reassignment reason is required'
                : ''
            }
          />
          {reassignError && (
            <Typography color="error" variant="body2" sx={{ mt: 1 }}>
              {reassignError}
            </Typography>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setReassignDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleReassignTask}
            variant="contained"
            disabled={
              isReassigning || !newApprover || reassignReason.trim() === ''
            }
          >
            {isReassigning ? <CircularProgress size={24} /> : 'Reassign'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Cancel workflow dialog (Override task permission) */}
      <Dialog
        open={cancelDialogOpen}
        onClose={() => setCancelDialogOpen(false)}
      >
        <DialogTitle>Cancel Workflow</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Cancelling this task will cancel the whole workflow transaction.
            This cannot be undone. You can add optional comments below.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Comments (Optional)"
            fullWidth
            multiline
            rows={3}
            value={comments}
            onChange={(e) => setComments(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCancelDialogOpen(false)}>Close</Button>
          <Button
            onClick={handleCancelTask}
            color="error"
            variant="contained"
            disabled={isCancelling}
          >
            {isCancelling ? <CircularProgress size={24} /> : 'Cancel Workflow'}
          </Button>
        </DialogActions>
      </Dialog>
    </div>
  );
};

export default ApprovalTaskDetail;
