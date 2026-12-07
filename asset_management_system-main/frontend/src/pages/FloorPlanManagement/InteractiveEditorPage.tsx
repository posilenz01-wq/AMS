import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Container,
  Alert,
  CircularProgress,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  SelectChangeEvent,
  Paper,
  Chip,
  Stack,
  Avatar,
} from '@mui/material';
import {
  Map as FloorPlanIcon,
  ArrowBack as ArrowBackIcon,
} from '@mui/icons-material';
import floorPlanService from '../../services/floorPlanService';
import { FloorPlan } from '../../types/floorPlan.types';
import FloorPlanEditor from '../../components/floorPlans/FloorPlanEditor';
import toast from '../../utils/toast';

const InteractiveEditorPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [floorPlans, setFloorPlans] = useState<FloorPlan[]>([]);
  const [selectedFloorPlan, setSelectedFloorPlan] = useState<FloorPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingFloorPlan, setLoadingFloorPlan] = useState(false);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    loadFloorPlans();
  }, []);

  useEffect(() => {
    let active = true;

    const loadFloorPlanDetails = async () => {
      if (!id) {
        setSelectedFloorPlan(null);
        return;
      }

      try {
        setLoadingFloorPlan(true);
        setError('');

        const floorPlan =
          await floorPlanService.getFloorPlanById(id);

        if (active) {
          setSelectedFloorPlan(floorPlan);
        }
      } catch (err) {
        console.error(err);

        if (active) {
          setError('Floor plan not found');
          toast.error('Failed to load floor plan');
        }
      } finally {
        if (active) {
          setLoadingFloorPlan(false);
        }
      }
    };

    loadFloorPlanDetails();

    return () => {
      active = false;
    };
  }, [id]);

  const loadFloorPlans = async () => {
    setLoading(true);
    setError('');
    
    try {
      const data = await floorPlanService.getFloorPlans();
      setFloorPlans(data.results || []);
    } catch (err: any) {
      console.error('Failed to load floor plans:', err);
      setError('Failed to load floor plans');
      toast.error('Failed to load floor plans');
    } finally {
      setLoading(false);
    }
  };

  const handleFloorPlanSelect = (
    event: SelectChangeEvent<string>
  ) => {
    navigate(`/interactive-editor/${event.target.value}`, {
      replace: true,
    });
  };

  const handleSave = () => {
    toast.success('Floor plan changes saved successfully!');
  };

  const handleBackToSelection = () => {
    setSelectedFloorPlan(null);
    navigate('/interactive-editor', { replace: true });
  };

  if (loading) {
    return (
      <Container>
        <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );
  }

  if (error && !floorPlans.length) {
    return (
      <Container>
        <Alert severity="error" sx={{ mt: 2 }}>
          {error}
        </Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="xl" sx={{ py: 3 }}>
      {!selectedFloorPlan ? (
        // Floor Plan Selection View
        <>
          {/* Header */}
          <Box sx={{ mb: 4 }}>
            <Typography variant="h4" component="h1" gutterBottom>
              Interactive Floor Plan Editor
            </Typography>
            <Typography variant="body1" color="text.secondary">
              Select a floor plan to start editing with the interactive editor. You can add polygons, view assigned assets, and manage floor plan elements.
            </Typography>
          </Box>

          {/* Floor Plan Selection */}
          <Paper sx={{ p: 4, borderRadius: 2 }}>
            <Typography variant="h6" gutterBottom>
              Select Floor Plan to Edit
            </Typography>
            
            {floorPlans.length === 0 ? (
              <Alert severity="info" sx={{ mt: 2 }}>
                No floor plans available. Please upload a floor plan first.
                <Button
                  variant="outlined"
                  onClick={() => navigate('/floor-plans')}
                  sx={{ ml: 2 }}
                >
                  Go to Floor Plans
                </Button>
              </Alert>
            ) : (
              <Box sx={{ mt: 3 }}>
                <FormControl fullWidth sx={{ mb: 3 }}>
                  <InputLabel>Choose Floor Plan</InputLabel>
                  <Select
                    value={id || ''}
                    label="Choose Floor Plan"
                    onChange={handleFloorPlanSelect}
                    disabled={loadingFloorPlan}
                  >
                    {floorPlans.map((floorPlan) => (
                      <MenuItem key={floorPlan.id} value={floorPlan.id}>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, width: '100%' }}>
                          <Avatar sx={{ bgcolor: 'primary.main', width: 32, height: 32 }}>
                            <FloorPlanIcon fontSize="small" />
                          </Avatar>
                          <Box sx={{ flex: 1 }}>
                            <Typography variant="subtitle1" fontWeight={600}>
                              {floorPlan.name}
                            </Typography>
                            <Stack direction="row" spacing={1} sx={{ mt: 0.5 }}>
                              {floorPlan.document?.mime_type && (
                                <Chip
                                  label={floorPlan.document.mime_type.split('/')[1]?.toUpperCase() || 'UNKNOWN'}
                                  size="small"
                                  sx={{ bgcolor: 'primary.100', color: 'primary.700' }}
                                />
                              )}
                              <Chip
                                label={`${floorPlan.width}×${floorPlan.height}px`}
                                size="small"
                                sx={{ bgcolor: 'secondary.100', color: 'secondary.700' }}
                              />
                              {floorPlan.location_name && (
                                <Chip
                                  label={floorPlan.location_name}
                                  size="small"
                                  variant="outlined"
                                />
                              )}
                            </Stack>
                          </Box>
                        </Box>
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>

                {loadingFloorPlan && (
                  <Box sx={{ display: 'flex', justifyContent: 'center', mt: 2 }}>
                    <CircularProgress size={24} />
                    <Typography variant="body2" sx={{ ml: 2 }}>
                      Loading floor plan...
                    </Typography>
                  </Box>
                )}
              </Box>
            )}
          </Paper>
        </>
      ) : (
        // Interactive Editor View
        <>
          {/* Header with Back Button */}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
            <Box>
              <Typography variant="h4" component="h1" gutterBottom>
                Interactive Editor : {selectedFloorPlan.name}
              </Typography>
              <Typography variant="body1" color="text.secondary">
                Use the interactive editor to add polygons, view assigned assets, and manage floor plan elements.
              </Typography>
            </Box>
            <Button
              variant="outlined"
              onClick={handleBackToSelection}
              startIcon={<ArrowBackIcon />}
              sx={{ borderRadius: 2 }}
            >
              Back to Selection
            </Button>
          </Box>
          


          {/* Interactive Editor */}
          <Paper sx={{ borderRadius: 2, overflow: 'hidden' }}>
            <Box sx={{ height: {xs: '500px', md: '800px'} }}>
              <FloorPlanEditor
                floorPlan={selectedFloorPlan}
                onSave={handleSave}
              />
            </Box>
          </Paper>
        </>
      )}
    </Container>
  );
};

export default InteractiveEditorPage;