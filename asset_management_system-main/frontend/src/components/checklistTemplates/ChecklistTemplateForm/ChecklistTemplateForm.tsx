import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Divider,
  FormHelperText,
  IconButton,
  Paper,
  TextField,
  Typography,
} from '@mui/material';
import {
  Add as AddIcon,
  ArrowBack as ArrowBackIcon,
  Delete as DeleteIcon,
  DragIndicator as DragIndicatorIcon,
} from '@mui/icons-material';
import { ChecklistTemplate, ChecklistTemplateItem } from '../../../types/schedule.types';
import scheduleService from '../../../services/scheduleService';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface ChecklistTemplateFormProps {
  mode: 'create' | 'edit';
  templateId?: string;
}

const ChecklistTemplateForm: React.FC<ChecklistTemplateFormProps> = ({ mode, templateId }) => {
  const navigate = useNavigate();
  
  // Auto pagination navigation for return to listing
  const { backToListing } = useAutoPaginationNavigation(navigate, '/checklist-templates');
  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  
  const [name, setName] = useState<string>('');
  const [items, setItems] = useState<ChecklistTemplateItem[]>([]);
  const [nameError, setNameError] = useState<string>('');
  const [itemsError, setItemsError] = useState<string>('');
  const [itemErrors, setItemErrors] = useState<Record<number, string>>({});

  useEffect(() => {
    // If editing, load the template data
    if (mode === 'edit' && templateId) {
      loadTemplate(templateId);
    } else if (mode === 'create') {
      // Add an empty item for new templates
      setItems([{ question: '', display_order: 0 }]);
    }
  }, [mode, templateId]);

  const loadTemplate = async (id: string) => {    
    try {
      setLoading(true);
      setError(null);
      
      const data = await scheduleService.getChecklistTemplateById(id);
      
      setName(data.name);
      setItems(data.items || []);
      
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load checklist template');
      console.error('Error loading checklist template:', err);
    }
  };

  const handleNameChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setName(event.target.value);
    if (event.target.value) {
      setNameError('');
    }
  };

  const handleAddItem = () => {
    const newItems = [
      ...items,
      {
        question: '',
        display_order: items.length,
      },
    ];
    setItems(newItems);
    setItemsError('');
  };

  const handleRemoveItem = (index: number) => {
    if (items.length === 1) {
      setItemsError('At least one checklist item is required');
      return;
    }
    
    const newItems = items.filter((_, i) => i !== index);
    
    // Update display order
    const updatedItems = newItems.map((item, i) => ({
      ...item,
      display_order: i,
    }));
    
    setItems(updatedItems);
    
    // Remove error for this item
    const newItemErrors = { ...itemErrors };
    delete newItemErrors[index];
    
    // Adjust keys for remaining items
    const adjustedItemErrors: Record<number, string> = {};
    Object.keys(newItemErrors).forEach((key) => {
      const keyNum = parseInt(key);
      if (keyNum > index) {
        adjustedItemErrors[keyNum - 1] = newItemErrors[keyNum];
      } else {
        adjustedItemErrors[keyNum] = newItemErrors[keyNum];
      }
    });
    
    setItemErrors(adjustedItemErrors);
  };

  const handleItemChange = (index: number, value: string) => {
    const newItems = [...items];
    newItems[index] = {
      ...newItems[index],
      question: value,
    };
    setItems(newItems);
    
    // Clear error if value is not empty
    if (value) {
      const newItemErrors = { ...itemErrors };
      delete newItemErrors[index];
      setItemErrors(newItemErrors);
    }
  };

  const validateForm = (): boolean => {
    let isValid = true;
    
    // Validate name
    if (!name) {
      setNameError('Template name is required');
      isValid = false;
    } else {
      setNameError('');
    }
    
    // Validate items
    if (items.length === 0) {
      setItemsError('At least one checklist item is required');
      isValid = false;
    } else {
      setItemsError('');
      
      // Validate each item
      const newItemErrors: Record<number, string> = {};
      const questions = new Set<string>();
      
      items.forEach((item, index) => {
        if (!item.question) {
          newItemErrors[index] = 'Question is required';
          isValid = false;
        } else if (questions.has(item.question)) {
          newItemErrors[index] = 'Duplicate question';
          isValid = false;
        } else {
          questions.add(item.question);
        }
      });
      
      setItemErrors(newItemErrors);
    }
    
    return isValid;
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    
    if (!validateForm()) {
      return;
    }
    
    try {
      setSubmitting(true);
      
      const templateData: Partial<ChecklistTemplate> = {
        name,
        items,
      };
      
      if (mode === 'create') {
        await scheduleService.createChecklistTemplate(templateData);
      } else if (mode === 'edit' && templateId) {
        await scheduleService.updateChecklistTemplate(templateId, templateData);
      }
      
      setSubmitting(false);
      backToListing();
    } catch (err: unknown) {
      setSubmitting(false);
      console.error('Error saving checklist template:', err);
      const { fieldErrors, message } = parseApiError(err);
      if (fieldErrors.name) {
        setNameError(fieldErrors.name);
      } else {
        setError(message || 'Failed to save checklist template');
      }
    }
  };

  const handleBack = () => {
    backToListing();
  };

  if (loading) {
    return (
      <div className="appWrapper">
        <Box sx={{ mb: 3, display: 'flex', alignItems: 'center' }}>
          <IconButton onClick={handleBack} sx={{ mr: 1 }}>
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h5" component="h1">
            {mode === 'create' ? 'Create Checklist Template' : 'Edit Checklist Template'}
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <Box sx={{ display: 'flex', alignItems: 'center' }}>
        {/* <IconButton onClick={handleBack} sx={{ mr: 1 }}>
          <ArrowBackIcon />
        </IconButton> */}
        {/* <Typography variant="h5" component="h1">
          {mode === 'create' ? 'Create Checklist Template' : 'Edit Checklist Template'}
        </Typography> */}
        <h3 className="pageTitle">{mode === 'create' ? 'Create Checklist Template' : 'Edit Checklist Template'}</h3>
      </Box>

      {error && (
        <Paper sx={{ p: 2, mb: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error}</Typography>
        </Paper>
      )}

      <form onSubmit={handleSubmit}>
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="h5" gutterBottom>
              Checklist Template Details
            </Typography>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
              <Box>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Template Name*
                </Typography>
                <TextField
                  placeholder="Template Name"
                  fullWidth
                  value={name}
                  onChange={handleNameChange}
                  error={!!nameError}
                  helperText={nameError}
                  disabled={submitting}
                />
              </Box>
            </Box>
          </CardContent>
        </Card>

        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
              <Typography variant="h6">
                Checklist Items*
              </Typography>
              <Button
                variant="outlined"
                color="primary"
                startIcon={<AddIcon />}
                onClick={handleAddItem}
              >
                Add Item
              </Button>
            </Box>
            <Divider sx={{ mb: 2 }} />
            
            {itemsError && (
              <FormHelperText error sx={{ mb: 2 }}>
                {itemsError}
              </FormHelperText>
            )}
            
            {items.map((item, index) => (
              <Box
                key={index}
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  mb: 2,
                  p: 2,
                  border: '1px solid',
                  borderColor: itemErrors[index] ? 'error.main' : 'divider',
                  borderRadius: 1,
                }}
              >
                <DragIndicatorIcon sx={{ color: 'text.secondary', mr: 2 }} />
                <TextField
                  fullWidth
                  label={`Checklist label ${index + 1}`}
                  value={item.question}
                  onChange={(e) => handleItemChange(index, e.target.value)}
                  error={!!itemErrors[index]}
                  helperText={itemErrors[index]}
                  sx={{ mb: 0 }}
                />
                <IconButton
                  color="error"
                  onClick={() => handleRemoveItem(index)}
                  sx={{ ml: 2 }}
                >
                  <DeleteIcon />
                </IconButton>
              </Box>
            ))}
          </CardContent>
        </Card>

        <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end',mb: 7 }}>
          <Button
            variant="outlined"
            onClick={handleBack}
            sx={{ mr: 2 }}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            variant="contained"
            color="primary"
            disabled={submitting}
          >
            {submitting ? <CircularProgress size={24} /> : mode === 'create' ? 'Create' : 'Save Changes'}
          </Button>
        </Box>
      </form>
    </div>
  );
};

export default ChecklistTemplateForm;