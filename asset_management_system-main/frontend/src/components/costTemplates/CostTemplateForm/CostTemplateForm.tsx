import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  IconButton,
  Paper,
  TextField,
  Typography,
} from '@mui/material';
import {
  Add as AddIcon,
  Delete as DeleteIcon,
  DragIndicator as DragIndicatorIcon,
} from '@mui/icons-material';
import { CostTemplate, CostTemplateItem } from '../../../types/schedule.types';

interface CostTemplateFormProps {
  initialData?: CostTemplate;
  onSubmit: (data: Partial<CostTemplate>) => void;
  onCancel: () => void;
  isSubmitting: boolean;
  error?: string;
  /** Field-level errors from a failed API submit, e.g. { name: "..." } */
  fieldErrors?: Record<string, string>;
}

const CostTemplateForm: React.FC<CostTemplateFormProps> = ({
  initialData,
  onSubmit,
  onCancel,
  isSubmitting,
  error,
  fieldErrors,
}) => {
  const [name, setName] = useState<string>('');
  const [costItems, setCostItems] = useState<CostTemplateItem[]>([]);
  const [nameError, setNameError] = useState<string>('');
  const [itemErrors, setItemErrors] = useState<Record<number, string>>({});

  useEffect(() => {
    if (fieldErrors?.name) {
      setNameError(fieldErrors.name);
    }
  }, [fieldErrors]);

  useEffect(() => {
    if (initialData) {
      setName(initialData.name);
      setCostItems(initialData.items || []);
    } else {
      // Initialize with one empty item
      setCostItems([
        {
          label: '',
          display_order: 0,
        },
      ]);
    }
  }, [initialData]);

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setName(value);
    if (value.trim()) {
      setNameError('');
    }
  };

  const handleAddItem = () => {
    setCostItems([
      ...costItems,
      {
        label: '',
        display_order: costItems.length,
      },
    ]);
  };

  const handleRemoveItem = (index: number) => {
    if (costItems.length === 1) {
      return; // Don't allow removing the last item
    }

    const newItems = costItems.filter((_, i) => i !== index);
    // Update display order
    const updatedItems = newItems.map((item, i) => ({
      ...item,
      display_order: i,
    }));
    setCostItems(updatedItems);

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

  const handleItemLabelChange = (index: number, value: string) => {
    const newItems = [...costItems];
    newItems[index] = {
      ...newItems[index],
      label: value,
    };
    setCostItems(newItems);

    // Clear error if value is not empty
    if (value.trim()) {
      const newItemErrors = { ...itemErrors };
      delete newItemErrors[index];
      setItemErrors(newItemErrors);
    }
  };


  const validateForm = (): boolean => {
    let isValid = true;
    const newItemErrors: Record<number, string> = {};

    if (!name.trim()) {
      setNameError('Template name is required');
      isValid = false;
    }
    else {
      setNameError('');
    }

    if (costItems.length === 0) {
      isValid = false;
    }

    // Check for empty labels and duplicates
    const labels = new Set<string>();
    costItems.forEach((item, index) => {
      if (!item.label.trim()) {
        newItemErrors[index] = 'Label is required';
        isValid = false;
      } else if (labels.has(item.label.toLowerCase())) {
        newItemErrors[index] = 'Duplicate label';
        isValid = false;
      } else {
        labels.add(item.label.toLowerCase());
      }
    });

    setItemErrors(newItemErrors);
    return isValid;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    // Sort items by display_order before submitting
    const sortedItems = [...costItems].sort((a, b) => a.display_order - b.display_order);

    // Normalize display_order values to ensure they are sequential
    const normalizedItems = sortedItems.map((item, index) => ({
      ...item,
      display_order: index
    }));

    onSubmit({
      name,
      items: normalizedItems,
    });
  };

  return (
    <form onSubmit={handleSubmit}>
      <Card>
        <CardContent>
          <Typography variant="h5" gutterBottom>
            Cost Template Details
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
                disabled={isSubmitting}
              />
            </Box>

            <Box>
              <Box
                sx={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  mb: 2,
                }}
              >
                <Typography variant="h6">Cost Items*</Typography>

                <Button
                  variant="outlined"
                  color="primary"
                  startIcon={<AddIcon />}
                  onClick={handleAddItem}
                >
                  Add Item
                </Button>
              </Box>

              <Paper sx={{ p: 2 }}>
                {costItems.length === 0 ? (
                  <Typography color="text.secondary" align="center">
                    No cost items added. Click "Add Item" to add a cost item.
                  </Typography>
                ) : (
                  costItems.map((item, index) => (
                    <Box
                      key={index}
                      sx={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        mb: 2,
                        p: 2,
                        border: '1px solid',
                        borderColor: itemErrors[index] ? 'error.main' : 'divider',
                        borderRadius: 1,
                      }}
                    >
                      <DragIndicatorIcon sx={{
                        color: 'text.secondary',
                        mr: 2,
                        alignSelf: 'center'
                      }} />
                      <TextField
                        fullWidth
                        label={`Cost label ${index + 1}`}
                        value={item.label}
                        onChange={(e) => handleItemLabelChange(index, e.target.value)}
                        error={!!itemErrors[index]}
                        helperText={itemErrors[index]}
                        disabled={isSubmitting}
                        sx={{ mb: 0 }}
                      />
                      <IconButton
                        color="error"
                        onClick={() => handleRemoveItem(index)}
                        disabled={isSubmitting || costItems.length === 1}
                        sx={{ ml: 2 }}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </Box>
                  ))
                )}
              </Paper>
            </Box>
          </Box>

          {error && (
            <Typography color="error" sx={{ mt: 2 }}>
              {error}
            </Typography>
          )}

          <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
            <Button
              variant="outlined"
              color="secondary"
              onClick={onCancel}
              disabled={isSubmitting}
              className='button button__bordered--primary'
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              color="primary"
              disabled={isSubmitting}
              startIcon={isSubmitting ? <CircularProgress size={20} /> : null}
              className='button button__solid--primary'
            >
              {initialData ? 'Update' : 'Create'} Cost Template
            </Button>
          </Box>
        </CardContent>
      </Card>
    </form>
  );
};

export default CostTemplateForm;