import React, { useState, useEffect } from 'react';
import {
  Box,
  TextField,
  IconButton,
  Typography,
  CircularProgress,
  Tooltip,
} from '@mui/material';
import {
  Edit as EditIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
} from '@mui/icons-material';
import { FloorPlan, FloorPlanUpdateInput } from '../../../types/floorPlan.types';
import floorPlanService from '../../../services/floorPlanService';
import toast from '../../../utils/toast';
import { getErrorMessage } from '../../../utils/errorUtils';

interface FloorPlanMetadataEditorProps {
  floorPlan: FloorPlan;
  field: 'name' | 'description';
  onUpdate?: (updatedFloorPlan: FloorPlan) => void;
  variant?: 'inline' | 'dialog';
  multiline?: boolean;
  maxLength?: number;
}

const FloorPlanMetadataEditor: React.FC<FloorPlanMetadataEditorProps> = ({
  floorPlan,
  field,
  onUpdate,
  variant = 'inline',
  multiline = false,
  maxLength
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [value, setValue] = useState('');
  const [originalValue, setOriginalValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize values when component mounts or floorPlan changes
  useEffect(() => {
    const fieldValue = floorPlan[field] || '';
    setValue(fieldValue);
    setOriginalValue(fieldValue);
  }, [floorPlan, field]);

  const handleStartEdit = () => {
    setIsEditing(true);
    setError(null);
  };

  const handleCancelEdit = () => {
    setValue(originalValue);
    setIsEditing(false);
    setError(null);
  };

  const validateInput = (inputValue: string): string | null => {
    if (field === 'name') {
      if (!inputValue.trim()) {
        return 'Floor plan name is required';
      }
      if (inputValue.length < 2) {
        return 'Name must be at least 2 characters';
      }
      if (inputValue.length > 100) {
        return 'Name must be less than 100 characters';
      }
    }

    if (field === 'description') {
      if (maxLength && inputValue.length > maxLength) {
        return `Description must be less than ${maxLength} characters`;
      }
    }

    return null;
  };

  const handleSave = async () => {
    const trimmedValue = value.trim();
    const validationError = validateInput(trimmedValue);
    
    if (validationError) {
      setError(validationError);
      return;
    }

    // Check if value actually changed
    if (trimmedValue === originalValue) {
      setIsEditing(false);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const updateData: FloorPlanUpdateInput = {
        [field]: trimmedValue || undefined
      };

      const updatedFloorPlan = await floorPlanService.updateFloorPlan(floorPlan.id, updateData);
      
      setOriginalValue(trimmedValue);
      setIsEditing(false);
      
      toast.success(`Floor plan ${field} updated successfully`);
      onUpdate?.(updatedFloorPlan);
    } catch (err) {
      console.error(`Failed to update ${field}:`, err);
      const errorMessage = getErrorMessage(err, `Failed to update ${field}`);
      setError(errorMessage);
      toast.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' && !multiline) {
      event.preventDefault();
      handleSave();
    } else if (event.key === 'Escape') {
      handleCancelEdit();
    }
  };

  const getFieldLabel = () => {
    switch (field) {
      case 'name':
        return 'Floor Plan Name';
      case 'description':
        return 'Description';
      default:
        return field;
    }
  };

  const getDisplayValue = () => {
    const fieldValue = floorPlan[field];
    if (!fieldValue) {
      return field === 'description' ? 'No description provided' : 'Untitled';
    }
    return fieldValue;
  };

  if (isEditing) {
    return (
      <Box display="flex" alignItems="flex-start" gap={1} width="100%">
        <TextField
          fullWidth
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyPress}
          error={Boolean(error)}
          helperText={error || (maxLength ? `${value.length}/${maxLength}` : undefined)}
          placeholder={`Enter ${field}...`}
          multiline={multiline}
          rows={multiline ? 3 : 1}
          size="small"
          autoFocus
          disabled={loading}
          inputProps={{
            maxLength: maxLength
          }}
        />
        
        <Box display="flex" flexDirection="column" gap={0.5}>
          <Tooltip title="Save changes">
            <IconButton
              size="small"
              onClick={handleSave}
              disabled={loading}
              color="primary"
            >
              {loading ? <CircularProgress size={16} /> : <SaveIcon fontSize="small" />}
            </IconButton>
          </Tooltip>
          
          <Tooltip title="Cancel editing">
            <IconButton
              size="small"
              onClick={handleCancelEdit}
              disabled={loading}
            >
              <CancelIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>
    );
  }

  return (
    <Box display="flex" alignItems="center" gap={1} width="100%">
      <Box flex={1}>
        <Typography
          variant="body2"
          sx={{
            cursor: 'pointer',
            '&:hover': {
              backgroundColor: 'action.hover',
            },
            padding: '4px 8px',
            borderRadius: 1,
            minHeight: '24px',
            display: 'flex',
            alignItems: 'center',
            color: floorPlan[field] ? 'text.primary' : 'text.secondary',
            fontStyle: floorPlan[field] ? 'normal' : 'italic'
          }}
          onClick={handleStartEdit}
          title={`Click to edit ${field}`}
        >
          {getDisplayValue()}
        </Typography>
      </Box>
      
      <Tooltip title={`Edit ${getFieldLabel()}`}>
        <IconButton
          size="small"
          onClick={handleStartEdit}
          sx={{ opacity: 0.7, '&:hover': { opacity: 1 } }}
        >
          <EditIcon fontSize="small" />
        </IconButton>
      </Tooltip>
    </Box>
  );
};

export default FloorPlanMetadataEditor;