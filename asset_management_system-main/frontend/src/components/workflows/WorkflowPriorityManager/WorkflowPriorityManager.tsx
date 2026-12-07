import InfoIcon from '@mui/icons-material/Info';
import RestoreIcon from '@mui/icons-material/Restore';
import SaveIcon from '@mui/icons-material/Save';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Paper,
  Slider,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useGetWorkflowEventsQuery } from '../../../store/api/workflowEventApi';
import { useGetWorkflowEntitiesQuery } from '../../../store/api/workflowEntityApi';
import {
  useBulkUpdatePrioritiesMutation,
  useGetPriorityStatsQuery,
  useGetWorkflowTemplatesQuery
} from '../../../store/api/workflowTemplateApi';

interface WorkflowPriorityItem {
  id: string;
  name: string;
  entityType: string;
  entityTypeName: string;
  eventType: string;
  eventTypeName: string;
  priority: number;
  originalPriority: number;
}

const WorkflowPriorityManager: React.FC = () => {
  // Fetch workflow templates
  const { data: templatesData, isLoading: isLoadingTemplates } = useGetWorkflowTemplatesQuery({});
  const { data: entities } = useGetWorkflowEntitiesQuery();
  const { data: events } = useGetWorkflowEventsQuery();
  useGetPriorityStatsQuery(); // Used for future priority visualization
  
  // Bulk update mutation
  const [bulkUpdatePriorities, { isLoading: isUpdating, error: updateError, isSuccess }] = useBulkUpdatePrioritiesMutation();
  
  // State for workflow priorities
  const [workflowPriorities, setWorkflowPriorities] = useState<WorkflowPriorityItem[]>([]);
  const [hasChanges, setHasChanges] = useState<boolean>(false);
  const [successMessage, setSuccessMessage] = useState<string>('');
  
  // Create lookup maps for entities and events
  const entityMap = React.useMemo(() => {
    if (!entities) return new Map();
    return new Map(entities.map(entity => [entity.value, entity.label]));
  }, [entities]);

  const eventMap = React.useMemo(() => {
    if (!events) return new Map();
    return new Map(events.map(event => [event.value, event.label]));
  }, [events]);
  
  // Initialize workflow priorities from fetched data
  useEffect(() => {
    if (templatesData?.results) {
      const priorities = templatesData.results.map(template => ({
        id: template.id,
        name: template.name,
        entityType: template.entity_type || '',
        entityTypeName: template.entity_type ? (entityMap.get(template.entity_type) || 'Unknown') : '',
        eventType: template.event_type || '',
        eventTypeName: template.event_type ? (eventMap.get(template.event_type) || 'Unknown') : '',
        priority: template.priority || 5,
        originalPriority: template.priority || 5
      }));
      
      // Sort by priority (descending)
      priorities.sort((a, b) => b.priority - a.priority);
      
      setWorkflowPriorities(priorities);
    }
  }, [templatesData, entityMap, eventMap]);
  
  // Reset success message after 5 seconds
  useEffect(() => {
    if (isSuccess) {
      setSuccessMessage('Priorities updated successfully');
      const timer = setTimeout(() => {
        setSuccessMessage('');
      }, 5000);
      
      return () => clearTimeout(timer);
    }
  }, [isSuccess]);
  
  // Handle priority change
  const handlePriorityChange = (id: string, newPriority: number) => {
    setWorkflowPriorities(prev => 
      prev.map(item => 
        item.id === id 
          ? { ...item, priority: newPriority } 
          : item
      )
    );
    
    // Check if there are any changes
    const hasAnyChanges = workflowPriorities.some(item => 
      item.id === id 
        ? newPriority !== item.originalPriority
        : item.priority !== item.originalPriority
    );
    
    setHasChanges(hasAnyChanges);
  };
  
  // Handle save changes
  const handleSaveChanges = async () => {
    // Get only changed items
    const changedItems = workflowPriorities
      .filter(item => item.priority !== item.originalPriority)
      .map(item => ({
        id: item.id,
        priority: item.priority
      }));
    
    if (changedItems.length === 0) return;
    
    try {
      await bulkUpdatePriorities({ priorities: changedItems }).unwrap();
      
      // Update original priorities
      setWorkflowPriorities(prev => 
        prev.map(item => ({
          ...item,
          originalPriority: item.priority
        }))
      );
      
      setHasChanges(false);
    } catch (err) {
      console.error('Error updating priorities:', err);
    }
  };
  
  // Handle reset changes
  const handleResetChanges = () => {
    setWorkflowPriorities(prev => 
      prev.map(item => ({
        ...item,
        priority: item.originalPriority
      }))
    );
    
    setHasChanges(false);
  };
  
  // Priority marks for slider
  const priorityMarks = [
    { value: 1, label: '1' },
    { value: 5, label: '5' },
    { value: 10, label: '10' }
  ];
  
  return (
    <Paper sx={{ p: 3, mb: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h6">
          Workflow Priorities
          <Tooltip title="Higher priority workflows are executed first when multiple workflows apply">
            <InfoIcon fontSize="small" sx={{ ml: 1, verticalAlign: 'middle' }} />
          </Tooltip>
        </Typography>
        <Box>
          <Button
            variant="outlined"
            startIcon={<RestoreIcon />}
            onClick={handleResetChanges}
            disabled={!hasChanges || isUpdating}
            sx={{ mr: 1 }}
          >
            Reset
          </Button>
          <Button
            variant="contained"
            color="primary"
            startIcon={isUpdating ? <CircularProgress size={24} /> : <SaveIcon />}
            onClick={handleSaveChanges}
            disabled={!hasChanges || isUpdating}
          >
            Save Changes
          </Button>
        </Box>
      </Box>
      
      {successMessage && (
        <Alert severity="success" sx={{ mb: 2 }}>
          {successMessage}
        </Alert>
      )}
      
      {updateError && (
        <Alert severity="error" sx={{ mb: 2 }}>
          Failed to update priorities. Please try again.
        </Alert>
      )}
      
      {isLoadingTemplates ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
          <CircularProgress />
        </Box>
      ) : (
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Entity Type</TableCell>
                <TableCell>Event Type</TableCell>
                <TableCell sx={{ width: '300px' }}>Priority</TableCell>
                <TableCell sx={{ width: '100px' }}>Value</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {workflowPriorities.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} align="center">
                    No workflow templates found
                  </TableCell>
                </TableRow>
              ) : (
                workflowPriorities.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell>{item.name}</TableCell>
                    <TableCell>{item.entityTypeName || '-'}</TableCell>
                    <TableCell>{item.eventTypeName || '-'}</TableCell>
                    <TableCell>
                      <Slider
                        value={item.priority}
                        onChange={(_, value) => handlePriorityChange(item.id, value as number)}
                        min={1}
                        max={10}
                        step={1}
                        marks={priorityMarks}
                        valueLabelDisplay="auto"
                        disabled={isUpdating}
                      />
                    </TableCell>
                    <TableCell>
                      <TextField
                        type="number"
                        value={item.priority}
                        onChange={(e) => {
                          const value = parseInt(e.target.value);
                          if (!isNaN(value) && value >= 1 && value <= 10) {
                            handlePriorityChange(item.id, value);
                          }
                        }}
                        inputProps={{ min: 1, max: 10 }}
                        size="small"
                        disabled={isUpdating}
                        sx={{ width: '70px' }}
                      />
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Paper>
  );
};

export default WorkflowPriorityManager;