import {
  AccessTime as AccessTimeIcon,
  Cancel as CancelIcon,
  Category as CategoryIcon,
  CheckCircle as CheckCircleIcon,
  Description as DescriptionIcon,
  Event as EventIcon,
  PersonAdd as PersonAddIcon,
  Person as PersonIcon,
  Print as PrintIcon,
} from '@mui/icons-material';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Link,
  Step,
  StepLabel,
  Stepper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useGetWorkflowTransactionByIdQuery } from '../../store/api/workflowTransactionApi';
import { isErrorWithMessage } from '../../utils/errorUtils';
import Images from '@/assets/Images';
import { formatDate as formatDateUtil } from '@/utils/formatters';
import { useResolveUUIDsMutation } from '@/store/api/uuidResolverApi';
import styles from '../../pages/AssetManagement/AssetDetails/AssetDetails.module.scss';

interface WorkflowTransactionDetailProps {
  transactionId: string;
  onBack?: () => void;
}

const WorkflowTransactionDetail: React.FC<WorkflowTransactionDetailProps> = ({
  transactionId,
  onBack
}) => {
  const navigate = useNavigate();
  const [resolvedFormData, setResolvedFormData] = useState<Record<string, any> | null>(null);
  const [resolveUUIDs] = useResolveUUIDsMutation();
  
  // Use RTK Query hook to fetch transaction details
  const { 
    data: transactionData, 
    isLoading, 
    error 
  } = useGetWorkflowTransactionByIdQuery(transactionId, { 
    skip: !transactionId 
  });

  useEffect(() => {
    const fetchResolvedData = async () => {
      if (transactionData?.transaction?.form_data) {
        try {
          const result = await resolveUUIDs(transactionData.transaction.form_data).unwrap();
          setResolvedFormData(result.data);
        } catch (error) {
          console.error('Error resolving UUIDs:', error);
          setResolvedFormData(transactionData.transaction.form_data);
        }
      } else {
        setResolvedFormData(null);
      }
    };
    fetchResolvedData();
  }, [transactionId, transactionData?.transaction?.form_data, resolveUUIDs]);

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

  // Format date
  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'N/A';
    return formatDateUtil(dateString, 'MMM d, yyyy h:mm a', dateString);
  };

  // Handle back button click
  const handleBack = () => {
    if (onBack) {
      onBack();
    } else {
      navigate('/approval-tasks/workflow-transactions');
    }
  };

  // Handle print button click
  const handlePrint = () => {
    window.print();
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

  // Render object helper function
  const renderObject = (obj: Record<string, any>, isNested = false): React.ReactElement[] => {
    if (!obj || typeof obj !== 'object') return [];
    
    return Object.entries(obj).map(([key, value]) => {
      if (value !== null && typeof value === "object" && !Array.isArray(value)) {
        // For nested objects, render them as a subsection
        return (
          <div key={key} className="col_100 mt_10 mb_10">
            <label className="label" style={{ textTransform: "capitalize", fontWeight: 'bold' }}>
              {key.replace(/_/g, " ")}
            </label>
            <div style={{ paddingLeft: isNested ? '0px' : '20px', marginTop: '10px' }}>
              <div className="d_flex wrap">
                {renderObject(value, true)}
              </div>
            </div>
          </div>
        );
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

  // Loading state
  if (isLoading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Transaction Details
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (error || !transactionData) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Transaction Details
        </h3>
        <Alert severity="error">
          {isErrorWithMessage(error)
            ? error.data?.error || 'Error loading transaction details'
            : 'Error loading transaction details. The transaction may not exist or you may not have permission to view it.'}
        </Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' ,marginTop: '20px'}}>
        <h3 className="pageTitle" style={{ margin: 0 }}>
          <Link onClick={handleBack} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Transaction Details
        </h3>
        <Tooltip title="Print">
          <Button onClick={handlePrint} variant="outlined" size="small">
            <PrintIcon />
          </Button>
        </Tooltip>
      </div>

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
                  Transaction: {transactionData.transaction.transaction_id}
                </h4>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '15px',
                  }}
                >
                  {renderStatusChip(transactionData.transaction.status)}
                </div>
              </div>

              {/* Transaction Details */}
              <section className="border_bottom pb_20 pt_20">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  <DescriptionIcon sx={{ verticalAlign: 'middle', mr: 1 }} />
                  Transaction Details
                </h4>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">
                      <CategoryIcon sx={{ verticalAlign: 'middle', mr: 0.5, fontSize: '0.9rem' }} />
                      Workflow Template
                    </label>
                    <h5 className="body1">
                      {transactionData.transaction.workflow_template?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">
                      <PersonIcon sx={{ verticalAlign: 'middle', mr: 0.5, fontSize: '0.9rem' }} />
                      Initiator
                    </label>
                    <h5 className="body1">
                      {transactionData.transaction.initiator?.full_name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">
                      <EventIcon sx={{ verticalAlign: 'middle', mr: 0.5, fontSize: '0.9rem' }} />
                      Reference Object
                    </label>
                    <h5 className="body1" style={{ textTransform: 'capitalize' }}>
                      {transactionData.transaction.reference_object_type} ({transactionData.transaction.reference_object_id})
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">
                      <AccessTimeIcon sx={{ verticalAlign: 'middle', mr: 0.5, fontSize: '0.9rem' }} />
                      Current Approval Level
                    </label>
                    <h5 className="body1">
                      Level {transactionData.transaction.current_approval_level}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">
                      <AccessTimeIcon sx={{ verticalAlign: 'middle', mr: 0.5, fontSize: '0.9rem' }} />
                      Submission Date
                    </label>
                    <h5 className="body1">
                      {formatDate(transactionData.transaction.submission_date)}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">
                      <CheckCircleIcon sx={{ verticalAlign: 'middle', mr: 0.5, fontSize: '0.9rem' }} />
                      Completion Date
                    </label>
                    <h5 className="body1">
                      {formatDate(transactionData.transaction.completion_date)}
                    </h5>
                  </div>
                </div>
              </section>

              {/* Form Data Section */}
              <section className="border_bottom pb_20 pt_20">
                <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                  Form Data
                </h4>
                <div className="d_flex wrap">
                  {renderObject(resolvedFormData || transactionData.transaction.form_data || {})}
                </div>
              </section>

              {/* Workflow Progress */}
              {transactionData.levels && transactionData.levels.length > 0 && (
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
                  {transactionData.levels.length === 1 ? (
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
                          transactionData.levels[0].status === 'approved' ? '#4caf50' :
                          transactionData.levels[0].status === 'rejected' ? '#f44336' : '#ff9800'
                        }`,
                        borderRadius: '8px',
                        backgroundColor: `${
                          transactionData.levels[0].status === 'approved' ? '#e8f5e8' :
                          transactionData.levels[0].status === 'rejected' ? '#ffeaea' : '#fff3e0'
                        }`,
                        minWidth: '200px',
                        justifyContent: 'center'
                      }}>
                        {transactionData.levels[0].status === 'approved' ? (
                          <CheckCircleIcon sx={{ color: '#4caf50', mr: 1 }} />
                        ) : transactionData.levels[0].status === 'rejected' ? (
                          <CancelIcon sx={{ color: '#f44336', mr: 1 }} />
                        ) : (
                          <AccessTimeIcon sx={{ color: '#ff9800', mr: 1 }} />
                        )}
                        <div>
                          <Typography variant="subtitle1" fontWeight="bold">
                            {transactionData.levels[0].description}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            {transactionData.levels[0].status === 'approved' ? 'Approved' :
                             transactionData.levels[0].status === 'rejected' ? 'Rejected' : 'Pending'}
                          </Typography>
                        </div>
                      </div>
                    </div>
                  ) : transactionData.levels.length <= 4 ? (
                    // 2-4 Levels - Horizontal Cards Layout
                    <div style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: '15px',
                      flexWrap: 'wrap'
                    }}>
                      {transactionData.levels.map((level, index) => (
                        <div key={level.id} style={{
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
                              level.status === 'approved' ? '#4caf50' :
                              level.status === 'rejected' ? '#f44336' : '#e0e0e0'
                            }`,
                            borderRadius: '8px',
                            backgroundColor: `${
                              level.status === 'approved' ? '#e8f5e8' :
                              level.status === 'rejected' ? '#ffeaea' : '#f5f5f5'
                            }`,
                            width: '100%',
                            textAlign: 'center'
                          }}>
                            <div style={{ marginBottom: '8px' }}>
                              {level.status === 'approved' ? (
                                <CheckCircleIcon sx={{ color: '#4caf50', fontSize: '24px' }} />
                              ) : level.status === 'rejected' ? (
                                <CancelIcon sx={{ color: '#f44336', fontSize: '24px' }} />
                              ) : (
                                <AccessTimeIcon sx={{ color: '#ff9800', fontSize: '24px' }} />
                              )}
                            </div>
                            <Typography variant="body2" fontWeight="bold" style={{ marginBottom: '4px' }}>
                              Level {level.level}
                            </Typography>
                            <Typography variant="caption" color="text.secondary" style={{ textAlign: 'center' }}>
                              {level.description}
                            </Typography>
                          </div>
                          {index < transactionData.levels.length - 1 && (
                            <div style={{
                              width: '30px',
                              height: '2px',
                              backgroundColor: level.status === 'approved' ? '#4caf50' : '#e0e0e0',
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
                      {transactionData.levels.map((level) => (
                        <Step key={level.id} completed={level.status === 'approved'}>
                          <StepLabel error={level.status === 'rejected'}>
                            <Typography variant="caption">
                              L{level.level}
                            </Typography>
                          </StepLabel>
                        </Step>
                      ))}
                    </Stepper>
                  )}
                </section>
              )}

              {/* Approval Tasks */}
              {transactionData.tasks && transactionData.tasks.length > 0 && (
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
                              {(task.assigned_to_role_name || task.assigned_to_role) && (
                                <Typography component="span" variant="body2" display="block">
                                  Assigned Role: {task.assigned_to_role_name ?? task.assigned_to_role}
                                </Typography>
                              )}
                              {task.assigned_to_user && (
                                <Typography component="span" variant="body2" display="block">
                                  Assigned User: {task.assigned_to_user.full_name ?? task.assigned_to_user.username ?? task.assigned_to_user.id}
                                </Typography>
                              )}
                              {task.completed_date && (
                                <Typography component="span" variant="body2" display="block">
                                  Completed: {formatDate(task.completed_date)}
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
              )}

              {/* Workflow History */}
              {transactionData.history && transactionData.history.length > 0 && (
                <section className="pb_20 pt_20">
                  <h4 style={{ marginBottom: '20px', color: '#333', borderBottom: '2px solid #007bff', paddingBottom: '10px' }}>
                    Workflow History
                  </h4>
                  <div style={{ backgroundColor: '#ffffff', border: '1px solid #dee2e6', borderRadius: '8px', padding: '20px' }}>
                    {transactionData.history.map((entry, index) => (
                      <div key={entry.id} style={{
                        marginBottom: index === transactionData.history.length - 1 ? 0 : '20px',
                        paddingBottom: index === transactionData.history.length - 1 ? 0 : '20px',
                        borderBottom: index === transactionData.history.length - 1 ? 'none' : '1px solid #e9ecef'
                      }}>
                        <div style={{ marginBottom: '8px' }}>
                          <h5 style={{
                            margin: 0,
                            fontSize: '16px',
                            fontWeight: 'bold',
                            color: '#333',
                            textTransform: 'capitalize'
                          }}>
                            {(entry.action_type_display || entry.action_type || '').replace(/_/g, ' ')}
                          </h5>
                        </div>
                        
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '20px', marginBottom: '8px' }}>
                          <div>
                            <span style={{ fontSize: '14px', color: '#6c757d', fontWeight: '500' }}>Date: </span>
                            <span style={{ fontSize: '14px', color: '#495057' }}>
                              {formatDate(entry.action_date)}
                            </span>
                          </div>
                          <div>
                            <span style={{ fontSize: '14px', color: '#6c757d', fontWeight: '500' }}>User: </span>
                            <span style={{ fontSize: '14px', color: '#495057' }}>
                              {entry.user?.full_name || 'System'}
                            </span>
                          </div>
                        </div>
                        
                        {entry.comments && (
                          <div style={{ marginTop: '8px' }}>
                            <span style={{ fontSize: '14px', color: '#6c757d', fontWeight: '500' }}>Comments: </span>
                            <span style={{ fontSize: '14px', color: '#495057' }}>
                              {entry.comments}
                            </span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default WorkflowTransactionDetail;