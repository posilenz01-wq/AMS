import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
} from '@mui/material';
import {
  ArrowForward as ArrowForwardIcon,
} from '@mui/icons-material';
import {
  useGetEntityOptionsQuery,
} from '../../../store/api/customFormsApi';
import { EntityOption } from '../../../types/customForms.types';

interface CustomFormBuilderProps {
  entityType?: string;
  contentTypeId?: string;
}

export const CustomFormBuilder: React.FC<CustomFormBuilderProps> = ({
  entityType,
  contentTypeId,
}) => {
  const navigate = useNavigate();
  
  // State
  const [selectedEntityType, setSelectedEntityType] = useState<string>(entityType || '');
  const [selectedContentTypeId, setSelectedContentTypeId] = useState<string>(contentTypeId || '');

  // API Queries
  const {
    data: entityOptions = [],
    isLoading: isLoadingEntities,
    error: entityOptionsError
  } = useGetEntityOptionsQuery();

  // Effects
  useEffect(() => {
    if (entityType && contentTypeId) {
      setSelectedEntityType(entityType);
      setSelectedContentTypeId(contentTypeId);
    }
  }, [entityType, contentTypeId]);

  // Handlers
  const handleEntitySelect = (entity: EntityOption) => {
    setSelectedEntityType(entity.value);
    setSelectedContentTypeId(entity.content_type_id);
    
    // Navigate to the Custom Forms Menu to manage sections and fields
    navigate('/custom-forms/menu');
  };

  return (
    <Box p={3}>
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" gutterBottom>
          Custom Forms Management
        </Typography>
        <Typography variant="subtitle1" color="text.secondary">
          Select an entity type to create and manage custom forms
        </Typography>
      </Box>

      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Select Entity Type
          </Typography>
          <Typography variant="body2" color="text.secondary" paragraph>
            Choose the entity type you want to create custom forms for.
          </Typography>
          
          {isLoadingEntities ? (
            <Box sx={{ p: 4, textAlign: 'center' }}>
              <Typography>Loading entities...</Typography>
            </Box>
          ) : entityOptionsError ? (
            <Box sx={{ p: 2, textAlign: 'center' }}>
              <Typography variant="body2" color="error" gutterBottom>
                Failed to load entity options from API.
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Error: {JSON.stringify(entityOptionsError)}
              </Typography>
            </Box>
          ) : entityOptions.length === 0 ? (
            <Box sx={{ p: 4, textAlign: 'center' }}>
              <Typography variant="h6" gutterBottom>
                No Available Entities
              </Typography>
              <Typography variant="body2" color="text.secondary">
                All entity types already have custom forms configured. 
                Use the Custom Forms Menu to manage existing forms.
              </Typography>
              <Button
                variant="contained"
                onClick={() => navigate('/custom-forms/menu')}
                sx={{ mt: 2 }}
                startIcon={<ArrowForwardIcon />}
              >
                Go to Custom Forms Menu
              </Button>
            </Box>
          ) : (
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
              {entityOptions.map((entity: EntityOption) => (
                <Box key={entity.value} sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                  <Card
                    sx={{
                      cursor: 'pointer',
                      transition: 'all 0.2s ease-in-out',
                      '&:hover': { 
                        bgcolor: 'action.hover',
                        transform: 'translateY(-2px)',
                        boxShadow: 2
                      }
                    }}
                    onClick={() => handleEntitySelect(entity)}
                  >
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        {entity.label}
                      </Typography>
                      <Typography variant="body2" color="text.secondary" paragraph>
                        Create custom forms for {entity.label.toLowerCase()}
                      </Typography>
                      <Button
                        variant="outlined"
                        size="small"
                        startIcon={<ArrowForwardIcon />}
                        sx={{ mt: 1 }}
                      >
                        Select
                      </Button>
                    </CardContent>
                  </Card>
                </Box>
              ))}
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Help Section */}
      <Card sx={{ mt: 3, bgcolor: 'grey.50' }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            About Custom Forms
          </Typography>
          <Typography variant="body2" color="text.secondary" paragraph>
            Custom forms allow you to add additional fields and sections to existing entity forms. 
            Once you select an entity type, you can:
          </Typography>
          <Box component="ul" sx={{ pl: 2, m: 0 }}>
            <Typography component="li" variant="body2" color="text.secondary">
              Create custom sections to organize your fields
            </Typography>
            <Typography component="li" variant="body2" color="text.secondary">
              Add various field types (text, dropdown, date, etc.)
            </Typography>
            <Typography component="li" variant="body2" color="text.secondary">
              Configure field validation rules and requirements
            </Typography>
            <Typography component="li" variant="body2" color="text.secondary">
              Manage system field visibility and requirements
            </Typography>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default CustomFormBuilder;