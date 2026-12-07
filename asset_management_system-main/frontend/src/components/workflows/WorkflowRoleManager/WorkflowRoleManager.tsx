import {
  Add as AddIcon,
  Delete as DeleteIcon
} from '@mui/icons-material';
import {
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
  IconButton,
  InputLabel,
  List,
  ListItem,
  ListItemSecondaryAction,
  ListItemText,
  MenuItem,
  Paper,
  Select,
  SelectChangeEvent,
  TextField,
  Tooltip,
  Typography
} from '@mui/material';
import React, { useState } from 'react';
import {
  useAssignRoleToWorkflowTemplateMutation,
  useGetRolesQuery,
  useGetWorkflowTemplateRolesQuery,
  useRemoveRoleFromWorkflowTemplateMutation,
  WorkflowRoleAssignment
} from '../../../store/api/roleApi';

interface WorkflowRoleManagerProps {
  workflowTemplateId: string;
  workflowTemplateName?: string;
}

const WorkflowRoleManager: React.FC<WorkflowRoleManagerProps> = ({
  workflowTemplateId,
  workflowTemplateName
}) => {
  // State
  const [selectedRoleId, setSelectedRoleId] = useState<string>('');
  const [roleDescription, setRoleDescription] = useState<string>('');
  const [isAddingRole, setIsAddingRole] = useState<boolean>(false);
  const [confirmDialog, setConfirmDialog] = useState<{
    open: boolean;
    roleId: string;
    roleName: string;
  }>({
    open: false,
    roleId: '',
    roleName: ''
  });

  // API queries
  const { data: rolesData, isLoading: isLoadingRoles } = useGetRolesQuery();
  const { data: workflowRoles, isLoading: isLoadingWorkflowRoles, refetch } =
    useGetWorkflowTemplateRolesQuery(workflowTemplateId);

  // API mutations
  const [assignRole, { isLoading: isAssigning }] = useAssignRoleToWorkflowTemplateMutation();
  const [removeRole, { isLoading: isRemoving }] = useRemoveRoleFromWorkflowTemplateMutation();

  // Extract roles from paginated response and filter out roles that are already assigned
  const roles = rolesData || [];
  const availableRoles = roles.filter((role: { id: string }) =>
    !workflowRoles?.results.some(wr => wr.role === role.id)
  );

  // Handle description change
  const handleDescriptionChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRoleDescription(event.target.value);
  };

  // Handle add role
  const handleAddRole = async () => {
    if (!selectedRoleId) return;

    try {
      await assignRole({
        workflowTemplateId,
        roleId: selectedRoleId,
        description: roleDescription || "Role can initiate this workflow"
      }).unwrap();

      // Reset form
      setSelectedRoleId('');
      setRoleDescription('');
      setIsAddingRole(false);
      refetch();
    } catch (err) {
      console.error('Error assigning role:', err);
    }
  };

  // Handle remove role
  const handleRemoveRole = async (roleId: string) => {
    try {
      await removeRole({
        workflowTemplateId,
        roleId
      }).unwrap();
      
      setConfirmDialog({
        ...confirmDialog,
        open: false
      });
      
      refetch();
    } catch (err) {
      console.error('Error removing role:', err);
    }
  };

  // Handle open confirm dialog
  const handleOpenConfirmDialog = (roleId: string, roleName: string) => {
    setConfirmDialog({
      open: true,
      roleId,
      roleName
    });
  };

  // Handle close confirm dialog
  const handleCloseConfirmDialog = () => {
    setConfirmDialog({
      ...confirmDialog,
      open: false
    });
  };

  // Loading state
  const isLoading = isLoadingRoles || isLoadingWorkflowRoles || isAssigning || isRemoving;

  return (
    <Box>
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h5" gutterBottom>
          Role Configuration {workflowTemplateName && `for ${workflowTemplateName}`}
        </Typography>
        {/* <Typography variant="body1" paragraph>
          Configure which roles can initiate this workflow. Users with these roles will be able to start this workflow process.
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          Assign roles that should have access to this workflow. You can provide a description for each role to clarify their responsibilities.
        </Typography> */}

        <Divider sx={{ my: 2 }} />

        {/* Role List */}
        <Box sx={{ mb: 3 }}>
          <Typography variant="h6" gutterBottom>
            Assigned Roles
          </Typography>

          {isLoadingWorkflowRoles ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
              <CircularProgress size={24} />
            </Box>
          ) : workflowRoles?.results && Array.isArray(workflowRoles.results) && workflowRoles.results.length > 0 ? (
            <List>
              {workflowRoles.results.map((roleAssignment: WorkflowRoleAssignment) => (
                <ListItem key={roleAssignment.id} divider>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="subtitle1">
                          {roleAssignment.role_name || 'Unknown Role'}
                        </Typography>
                        <Chip
                          size="small"
                          label="Can Initiate"
                          color="primary"
                        />
                      </Box>
                    }
                    secondary={roleAssignment.description || 'No description provided'}
                  />
                  <ListItemSecondaryAction>
                    <Tooltip title="Remove Role">
                      <IconButton
                        edge="end"
                        onClick={() => handleOpenConfirmDialog(
                          roleAssignment.id,
                          roleAssignment.role_name || 'this role'
                        )}
                        disabled={isRemoving}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </Tooltip>
                  </ListItemSecondaryAction>
                </ListItem>
              ))}
            </List>
          ) : (
            <Typography variant="body2" color="text.secondary" sx={{ p: 2, textAlign: 'center' }}>
              No roles assigned to this workflow template yet.
            </Typography>
          )}
        </Box>

        {/* Add Role Form */}
        {isAddingRole ? (
          <Box sx={{ mt: 3 }}>
            <Typography variant="subtitle1" gutterBottom>
              Add Role
            </Typography>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              <FormControl fullWidth>
                <InputLabel id="role-select-label">Select Role</InputLabel>
                <Select
                  labelId="role-select-label"
                  value={selectedRoleId}
                  onChange={(e) => setSelectedRoleId(e.target.value)}
                  label="Select Role"
                  disabled={isLoading || availableRoles.length === 0}
                >
                  {availableRoles.length === 0 ? (
                    <MenuItem value="">
                      <em>No available roles</em>
                    </MenuItem>
                  ) : (
                    [
                      <MenuItem value="" key="empty">
                        <em>Select a role</em>
                      </MenuItem>,
                      ...availableRoles.map(role => (
                        <MenuItem key={role.id} value={role.id}>
                          {role.name}
                        </MenuItem>
                      )),
                    ]
                  )}
                </Select>
                <FormHelperText>
                  Select a role to assign to this workflow
                </FormHelperText>
              </FormControl>

              <TextField
                fullWidth
                label="Description"
                value={roleDescription}
                onChange={handleDescriptionChange}
                multiline
                rows={2}
                placeholder="Describe the role's responsibilities in this workflow"
                disabled={isLoading}
              />

              <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2, mt: 1 }}>
                <Button
                  variant="outlined"
                  onClick={() => {
                    setIsAddingRole(false);
                    setSelectedRoleId('');
                    setRoleDescription('');
                  }}
                  disabled={isLoading}
                >
                  Cancel
                </Button>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleAddRole}
                  disabled={isLoading || !selectedRoleId}
                >
                  {isAssigning ? <CircularProgress size={24} /> : 'Add Role'}
                </Button>
              </Box>
            </Box>
          </Box>
        ) : (
          <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 2 }}>
            <Button
              variant="contained"
              color="primary"
              startIcon={<AddIcon />}
              onClick={() => setIsAddingRole(true)}
              disabled={isLoading || availableRoles.length === 0}
            >
              Add Role
            </Button>
          </Box>
        )}
      </Paper>

      {/* Confirmation Dialog */}
      <Dialog
        open={confirmDialog.open}
        onClose={handleCloseConfirmDialog}
      >
        <DialogTitle>Remove Role</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to remove {confirmDialog.roleName} from this workflow template?
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseConfirmDialog} disabled={isRemoving}>
            Cancel
          </Button>
          <Button
            onClick={() => handleRemoveRole(confirmDialog.roleId)}
            color="error"
            disabled={isRemoving}
            autoFocus
          >
            {isRemoving ? <CircularProgress size={24} /> : 'Remove'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default WorkflowRoleManager;