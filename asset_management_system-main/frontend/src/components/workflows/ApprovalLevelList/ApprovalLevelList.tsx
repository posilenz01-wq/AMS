import {
  Add as AddIcon,
  ArrowDownward as ArrowDownIcon,
  ArrowUpward as ArrowUpIcon,
  Delete as DeleteIcon,
  Edit as EditIcon
} from '@mui/icons-material';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  IconButton,
  List,
  ListItem,
  Stack,
  Tooltip,
  Typography
} from '@mui/material';
import React, { useState } from 'react';
import {
  ApprovalLevel,
  useDeleteApprovalLevelMutation,
  useGetApprovalLevelsQuery,
  useReorderApprovalLevelsMutation
} from '../../../store/api/workflowApprovalApi';
import ApprovalLevelForm from '../ApprovalLevelForm';
import styles from '../../../pages/AssetManagement/AssetCreate/AssetCreate.module.scss';
import ConfirmDeleteDialog from '@/components/common/Table/ConfirmDeleteDialog';
import { UploadedByName } from '@/components/common/UploadedByName';

interface ApprovalLevelListProps {
  workflowTemplateId: string;
  workflowTemplateEntityType: string;
  workflowTemplateEventType: string;
}

const ApprovalLevelList: React.FC<ApprovalLevelListProps> = ({ 
  workflowTemplateId, 
  workflowTemplateEntityType, 
  workflowTemplateEventType 
}) => {
  // State
  const [isAddingLevel, setIsAddingLevel] = useState(false);
  const [editingLevel, setEditingLevel] = useState<ApprovalLevel | null>(null);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [levelToDelete, setLevelToDelete] = useState<string | null>(null);
  
  // API queries
  const { data: approvalLevelsData, isLoading, refetch } = useGetApprovalLevelsQuery(workflowTemplateId);
  
  // API mutations
  const [reorderApprovalLevels, { isLoading: isReordering }] = useReorderApprovalLevelsMutation();
  const [deleteApprovalLevel, { isLoading: isDeleting }] = useDeleteApprovalLevelMutation();
  
  // Extract approval levels from paginated response
  const approvalLevels = approvalLevelsData || [];
  
  
  // Handle move up
  const handleMoveUp = async (index: number) => {
    if (index <= 0 || !approvalLevels || approvalLevels.length < 2) {
      return;
    }
    
    const reorderedLevels = [...approvalLevels];
    const temp = reorderedLevels[index];
    reorderedLevels[index] = reorderedLevels[index - 1];
    reorderedLevels[index - 1] = temp;
    
    const levelIds = reorderedLevels.map((level, i) => ({id:level.id, level:i + 1}));    
    
    try {
      await reorderApprovalLevels({
        workflowTemplateId,
        levelIds
      }).unwrap();
      
      refetch();
    } catch (err) {
      console.error('Error reordering approval levels:', err);
    }
  };
  
  // Handle move down
  const handleMoveDown = async (index: number) => {
    if (!approvalLevels || index >= approvalLevels.length - 1) {
      return;
    }
    
    const reorderedLevels = [...approvalLevels];
    const temp = reorderedLevels[index];
    reorderedLevels[index] = reorderedLevels[index + 1];
    reorderedLevels[index + 1] = temp;
    
    const levelIds = reorderedLevels.map((level, i) => ({id:level.id, level: i + 1}));
    
    try {
      await reorderApprovalLevels({
        workflowTemplateId,
        levelIds
      }).unwrap();
      
      refetch();
    } catch (err) {
      console.error('Error reordering approval levels:', err);
    }
  };
  
  // Handle delete
  const handleDelete = (levelId: string) => {
    setLevelToDelete(levelId);
    setDeleteDialogOpen(true);
  };

  const handleConfirmDelete = async () => {
    if (!levelToDelete) return;

    try {
      await deleteApprovalLevel({id: levelToDelete, workflowTemplateId}).unwrap();
      refetch();
    } catch (err) {
      console.error('Error deleting approval level:', err);
    } finally {
      setDeleteDialogOpen(false);
      setLevelToDelete(null);
    }
  };

  const handleCancelDelete = () => {
    setDeleteDialogOpen(false);
    setLevelToDelete(null);
  };
  
  // Handle save (add/edit)
  const handleSave = () => {
    setIsAddingLevel(false);
    setEditingLevel(null);
    refetch();
  };
  
  // Handle cancel (add/edit)
  const handleCancel = () => {
    setIsAddingLevel(false);
    setEditingLevel(null);
  };
  
  // Render approval level card
  const renderApprovalLevelCard = (level: ApprovalLevel, index: number) => {
    return (
      <ListItem key={level.id} sx={{ px: 0, py: 1 }}>
        <Card sx={{ width: '100%', backgroundColor: '#fdfdfd' }}>
          <CardContent sx={{ p: 2 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Box sx={{ flexGrow: 1 }}>
                <Typography variant="subtitle1" fontWeight="bold" sx={{ color: '#000000', fontSize: '16px' }}>
                  Level {level.level}: {level.approval_mode === 'user_role' ? 'Role-based' : 'User-based'} Approval
                  {!level.approval_required && ' (Optional)'}
                </Typography>
                
                <Typography variant="body2" sx={{ color: '#576473', fontSize: '14px', mt: 0.5 }}>
                  {level.approval_mode === 'user_role' && (
                    <>Approver Role: {level.role_details?.name || 'Unknown Role'}</>
                  )}
                  {level.approval_mode === 'specific_user' && level.specific_user !== undefined && (
                    <>
                      Approver: {level.specific_user ? <UploadedByName userId={level.specific_user} /> : 'Not assigned'}
                    </>
                  )}
                </Typography>
                
                <Typography variant="body2" sx={{ color: '#576473', fontSize: '14px', mt: 0.5 }}>
                  Reminder: {level.reminder_sla_value} {level.reminder_sla_unit} | 
                  Escalation: {level.escalation_sla_value} {level.escalation_sla_unit}
                </Typography>
                
                {level.description && (
                  <Typography variant="body2" sx={{ mt: 1, color: '#000000', fontSize: '14px' }}>
                    {level.description}
                  </Typography>
                )}
              </Box>
              
              <Stack direction="row" spacing={1}>
                <Tooltip title="Move Up">
                  <span>
                    <IconButton
                      size="small"
                      onClick={() => handleMoveUp(index)}
                      disabled={isReordering || isDeleting || index === 0}
                      sx={{ 
                        '&:hover': { 
                          backgroundColor: 'rgba(0, 0, 0, 0.04)',
                          transform: 'scale(1.1)'
                        }
                      }}
                    >
                      <ArrowUpIcon fontSize="small" />
                    </IconButton>
                  </span>
                </Tooltip>
                <Tooltip title="Move Down">
                  <span>
                    <IconButton
                      size="small"
                      onClick={() => handleMoveDown(index)}
                      disabled={isReordering || isDeleting || index === approvalLevels.length - 1}
                      sx={{ 
                        '&:hover': { 
                          backgroundColor: 'rgba(0, 0, 0, 0.04)',
                          transform: 'scale(1.1)'
                        }
                      }}
                    >
                      <ArrowDownIcon fontSize="small" />
                    </IconButton>
                  </span>
                </Tooltip>
                <Tooltip title="Edit">
                  <IconButton
                    size="small"
                    onClick={() => setEditingLevel(level)}
                    disabled={isReordering || isDeleting}
                    sx={{ 
                      '&:hover': { 
                        backgroundColor: 'rgba(0, 0, 0, 0.04)',
                        transform: 'scale(1.1)'
                      }
                    }}
                  >
                    <EditIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Delete">
                  <IconButton
                    size="small"
                    onClick={() => handleDelete(level.id)}
                    disabled={isReordering || isDeleting}
                    sx={{ 
                      '&:hover': { 
                        backgroundColor: 'rgba(255, 0, 0, 0.04)',
                        transform: 'scale(1.1)'
                      }
                    }}
                  >
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Stack>
            </Box>
          </CardContent>
        </Card>
      </ListItem>
    );
  };
  
  // Loading state
  if (isLoading) {
    return (
      <div className={styles.AssetStepsContainer}>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  return (
    <div className={styles.AssetStepsContainer}>
      {/* Header with Add Button */}
      <div className={styles.formContainer}>
        <div className={styles.formFields} style={{ width: '100%' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <div>
              {approvalLevels.length > 0 && (
                <label style={{ fontSize: '14px', color: '#000000', fontWeight: 500 }}>
                  Current Approval Levels ({approvalLevels.length})
                </label>
              )}
            </div>
            <Button
              variant="contained"
              startIcon={<AddIcon />}
              onClick={() => setIsAddingLevel(true)}
              disabled={isAddingLevel || !!editingLevel || isReordering || isDeleting}
              className="button button__solid--primary"
              sx={{
                textTransform: 'none',
                fontSize: '14px',
                fontWeight: 500
              }}
            >
              Add Approval Level
            </Button>
          </div>
        </div>
      </div>
      
      {/* Current Approval Levels */}
      {approvalLevels.length > 0 && (
        <div className={styles.formContainer}>
          <div className={styles.formFields} style={{ width: '100%' }}>
            <List sx={{ p: 0 }}>
              {approvalLevels.map((level, index) => renderApprovalLevelCard(level, index))}
            </List>
            
            {(isReordering || isDeleting) && (
              <div style={{ display: 'flex', justifyContent: 'center', padding: '16px' }}>
                <CircularProgress size={24} />
              </div>
            )}
            
            <div style={{ marginTop: '16px' }}>
              <p style={{
                color: '#576473',
                fontSize: '12px',
                margin: 0
              }}>
                Use the up and down arrows to change the order of approval levels. Approvals will be processed in the order shown.
              </p>
            </div>
          </div>
        </div>
      )}
      
      {/* Form Section */}
      {(isAddingLevel || editingLevel) && (
        <ApprovalLevelForm
          workflowTemplateId={workflowTemplateId}
          workflowTemplateEntityType={workflowTemplateEntityType}
          workflowTemplateEventType={workflowTemplateEventType}
          approvalLevel={editingLevel || undefined}
          isEdit={!!editingLevel}
          onSave={handleSave}
          onCancel={handleCancel}
        />
      )}

      <ConfirmDeleteDialog
        open={deleteDialogOpen}
        title="Delete Approval Level"
        message="Are you sure you want to delete this approval level?"
        onConfirm={handleConfirmDelete}
        onCancel={handleCancelDelete}
      />
    </div>
  );
};

export default ApprovalLevelList;