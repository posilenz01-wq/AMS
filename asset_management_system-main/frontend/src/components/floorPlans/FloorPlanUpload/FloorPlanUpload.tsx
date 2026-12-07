import React, { useState, useRef, useMemo, useEffect } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Dialog,
  DialogActions,
  DialogContent,
  LinearProgress,
  TextField,
  Typography,
  Alert,
  IconButton,
  Avatar,
  Chip,
  Stepper,
  Step,
  StepLabel,
  Fade,
  Zoom,
  Stack,
  Divider,
  CircularProgress,
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Delete as DeleteIcon,
  Description as DescriptionIcon,
  Image as ImageIcon,
  PictureAsPdf as PdfIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Close as CloseIcon,
} from '@mui/icons-material';
import floorPlanService from '@/services/floorPlanService';
import { FloorPlanUploadInput } from '@/types/floorPlan.types';
import toast from '@/utils/toast';
import { formatFileSize } from '@/utils/formatters';
import TreeSelect from '../../common/TreeSelect';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import { useDebounce } from '@/hooks/useDebounce';
import { transformToTreeStructure } from '@/utils/treeUtils';

const MAX_FILE_SIZE = 5 * 1024 * 1024;
const MIN_FILE_SIZE = 100 * 1024;

const ALLOWED_FILE_TYPES = [
  'application/pdf',
  'image/jpeg',
  'image/jpg',
  'image/png',
];

interface FloorPlanUploadProps {
  open: boolean;
  onClose: () => void;
  onSuccess?: (floorPlan: any) => void;
  preselectedLocation?: string;
}

interface FormData {
  name: string;
  description: string;
  location: string;
}

interface FormErrors {
  name?: string;
  description?: string;
  location?: string;
}

const getInitialFormData = (
  preselectedLocation?: string
): FormData => ({
  name: '',
  description: '',
  location: preselectedLocation || '',
});

const FloorPlanUpload: React.FC<FloorPlanUploadProps> = ({
  open,
  onClose,
  onSuccess,
  preselectedLocation,
}) => {
  const [uploading, setUploading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string>('');
  const [formData, setFormData] = useState<FormData>(
    getInitialFormData(preselectedLocation)
  );
  const [formErrors, setFormErrors] = useState<FormErrors>({});
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Internal location state — isolated from parent to prevent re-rendering the list on search
  const [locationSearch, setLocationSearch] = useState('');
  const debouncedLocationSearch = useDebounce(locationSearch, 400);

  const resetForm = () => {
    setSelectedFile(null);
    setFileError('');
    setFormErrors({});
    setLocationSearch('');
    setFormData(getInitialFormData(preselectedLocation));

    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const {
    data: locationsData,
    isLoading: isLocationsLoading,
    isFetching: isLocationsFetching,
    isError: isLocationsError,
    refetch: refetchLocations,
  } = useGetLocationsDropdownQuery({
    search: debouncedLocationSearch,
  });

  const locationTree = useMemo(() => {
    const locations = locationsData?.results || [];
    if (!locations.length) return [];
    return transformToTreeStructure(
      locations.map((loc: any) => ({
        id: loc.id,
        name: loc.name,
        parent_location: loc.parent_location ?? null,
        site_name: loc.site_name ?? '',
      }))
    );
  }, [locationsData]);

  // Reset form when dialog opens
  useEffect(() => {
    if (open) {
      resetForm();
    }
  }, [open, preselectedLocation]);

  const validateFile = (file: File): string => {
    if (file.size < MIN_FILE_SIZE) {
      return 'File size must be at least 100KB';
    }

    if (file.size > MAX_FILE_SIZE) {
      return 'File size must be less than 5MB';
    }

    if (!ALLOWED_FILE_TYPES.includes(file.type)) {
      return 'Only PDF, JPG, and PNG files are allowed';
    }

    return '';
  };

  const validateForm = (): boolean => {
    const errors: FormErrors = {};

    if (!formData.name.trim()) {
      errors.name = 'Floor plan name is required';
    } else if (formData.name.length < 2) {
      errors.name = 'Name must be at least 2 characters';
    } else if (formData.name.length > 100) {
      errors.name = 'Name must be less than 100 characters';
    }

    if (!formData.location.trim()) {
      errors.location = 'Location is required';
    }

    if (formData.description && formData.description.length > 500) {
      errors.description = 'Description must be less than 500 characters';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleInputChange = (field: keyof FormData, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    
    // Clear error for this field
    if (formErrors[field]) {
      setFormErrors(prev => ({ ...prev, [field]: undefined }));
    }
  };

  const processSelectedFile = (file: File) => {
    const error = validateFile(file);

    if (error) {
      setFileError(error);
      setSelectedFile(null);
      return;
    }

    setFileError('');
    setSelectedFile(file);

    if (!formData.name) {
      const nameWithoutExtension = file.name.replace(/\.[^/.]+$/, '');
      setFormData(prev => ({
        ...prev,
        name: nameWithoutExtension,
      }));
    }
  };

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) processSelectedFile(file);
  };

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault();
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    const file = event.dataTransfer.files[0];
    if (file) processSelectedFile(file);
  };

  const removeFile = () => {
    setSelectedFile(null);
    setFileError('');
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    
    if (!selectedFile) {
      setFileError('Please select a file to upload');
      return;
    }

    if (!validateForm()) {
      return;
    }

    setUploading(true);

    try {
      const uploadData: FloorPlanUploadInput = {
        name: formData.name,
        description: formData.description || undefined,
        location: formData.location,
        file: selectedFile,
      };

      const floorPlan = await floorPlanService.uploadFloorPlan(uploadData);
      toast.success('Floor plan uploaded successfully!');
      onSuccess?.(floorPlan);
      handleClose();
    } catch (error: any) {

      
      // Simplified error handling - let backend handle validation properly
      let errorMessage = 'Failed to upload floor plan';
      
      if (error.response?.data) {
        const errorData = error.response.data;

        
        // Handle validation errors from backend
        if (errorData.errors) {

          
          // Map backend validation errors to form fields
          if (errorData.errors.name) {
            const nameErrors = Array.isArray(errorData.errors.name)
              ? errorData.errors.name
              : [errorData.errors.name];
            setFormErrors((prev: FormErrors) => ({
              ...prev,
              name: nameErrors[0]
            }));
          }
          
          if (errorData.errors.location_id) {
            const locationErrors = Array.isArray(errorData.errors.location_id)
              ? errorData.errors.location_id
              : [errorData.errors.location_id];
            setFormErrors((prev: FormErrors) => ({
              ...prev,
              location: locationErrors[0]
            }));
          }
          
          if (errorData.errors.file) {
            const fileErrors = Array.isArray(errorData.errors.file)
              ? errorData.errors.file
              : [errorData.errors.file];
            setFileError(fileErrors[0]);
          }
          
          // Use the first error message for toast
          const firstError = Object.values(errorData.errors)[0];
          errorMessage = Array.isArray(firstError) ? firstError[0] : firstError;
        } else if (errorData.error) {
          errorMessage = errorData.error;
        } else if (errorData.message) {
          errorMessage = errorData.message;
        } else if (errorData.detail) {
          errorMessage = errorData.detail;
        }
      } else if (error.message) {
        errorMessage = error.message;
      }
            
      // Show error message to user
      toast.error(errorMessage);
     

    } finally {
      setUploading(false);
    }
  };

  const handleClose = () => {
    resetForm();
    onClose();
  };

  const getFileIcon = (file: File) => {
    if (file.type === 'application/pdf') {
      return <PdfIcon color="error" />;
    }

    if (file.type.startsWith('image/')) {
      return <ImageIcon color="primary" />;
    }

    return <DescriptionIcon />;
  };

  const steps = ['Select File', 'Enter Details', 'Upload'];
  const currentStep = !selectedFile ? 0 : uploading ? 2 : 1;

  const isLocationsLoading_combined = isLocationsLoading || isLocationsFetching;

  return (
    <Dialog
      open={open}
      onClose={handleClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          minHeight: '600px',
          borderRadius: 3,
          boxShadow: 6,
        }
      }}
    >
      {/* Enhanced Header */}
      <Box sx={{
        bgcolor: 'primary.main',
        color: 'primary.contrastText',
        p: 3,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Avatar sx={{ bgcolor: 'primary.dark', width: 48, height: 48 }}>
            <CloudUploadIcon />
          </Avatar>
          <Box>
            <Typography variant="h5" fontWeight={600}>
              Upload Floor Plan
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              Add a new floor plan to your collection
            </Typography>
          </Box>
        </Box>
        <IconButton
          onClick={handleClose}
          disabled={uploading}
          sx={{
            color: 'primary.contrastText',
            '&:hover': { bgcolor: 'primary.dark' }
          }}
        >
          <CloseIcon />
        </IconButton>
      </Box>

      {/* Progress Stepper */}
      <Box sx={{ px: 3, pt: 2 }}>
        <Stepper activeStep={currentStep} alternativeLabel>
          {steps.map((label) => (
            <Step key={label}>
              <StepLabel>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>
      </Box>

      <form onSubmit={handleSubmit}>
        <DialogContent sx={{ p: 3 }}>
          <Box display="flex" flexDirection="column" gap={3}>
            {/* Enhanced File Upload Area */}
            <Card
              variant="outlined"
              sx={{
                borderRadius: 2,
                overflow: 'hidden',
                ...(selectedFile && { borderColor: 'success.main' })
              }}
            >
              <CardContent sx={{ p: 0 }}>
                <Box
                  onDragOver={handleDragOver}
                  onDrop={handleDrop}
                  onClick={() => fileInputRef.current?.click()}
                  sx={{
                    border: selectedFile ? '2px solid' : '2px dashed',
                    borderColor: selectedFile ? 'success.main' : 'grey.300',
                    borderRadius: 2,
                    p: 4,
                    textAlign: 'center',
                    cursor: 'pointer',
                    bgcolor: selectedFile ? 'success.50' : 'grey.50',
                    transition: 'border-color 0.2s ease-in-out, background-color 0.2s ease-in-out',
                    '&:hover': {
                      borderColor: selectedFile ? 'success.dark' : 'primary.main',
                      bgcolor: selectedFile ? 'success.100' : 'primary.50',
                    },
                  }}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png"
                    onChange={handleFileSelect}
                    style={{ display: 'none' }}
                  />
                  
                  <Zoom in={!selectedFile} mountOnEnter unmountOnExit>
                    <Box>
                      <CloudUploadIcon sx={{ fontSize: 64, color: 'primary.main', mb: 2 }} />
                      <Typography variant="h5" fontWeight={600} gutterBottom color="text.primary">
                        Drag & drop your floor plan here
                      </Typography>
                      <Typography variant="body1" color="text.secondary" sx={{ mb: 2 }}>
                        or click to browse files
                      </Typography>
                      <Stack direction="row" spacing={1} justifyContent="center" flexWrap="wrap">
                        <Chip label="PDF" size="small" variant="outlined" />
                        <Chip label="JPG" size="small" variant="outlined" />
                        <Chip label="PNG" size="small" variant="outlined" />
                      </Stack>
                      <Typography variant="caption" color="text.disabled" sx={{ mt: 1, display: 'block' }}>
                        Maximum file size: 5MB • Minimum image dimensions: 400x300px
                      </Typography>
                    </Box>
                  </Zoom>

                  <Zoom in={Boolean(selectedFile)} mountOnEnter unmountOnExit>
                    <Box>
                      <CheckCircleIcon sx={{ fontSize: 64, color: 'success.main', mb: 2 }} />
                      <Typography variant="h6" fontWeight={600} color="success.main">
                        File Selected Successfully!
                      </Typography>
                    </Box>
                  </Zoom>
                </Box>

                {/* Enhanced Selected File Display */}
                <Fade in={Boolean(selectedFile)} mountOnEnter unmountOnExit>
                  <Box>
                    {selectedFile && (
                      <Box sx={{ p: 2, bgcolor: 'background.default' }}>
                        <Card variant="outlined" sx={{ borderRadius: 2 }}>
                          <CardContent sx={{ p: 2 }}>
                            <Box display="flex" alignItems="center" justifyContent="space-between">
                              <Box display="flex" alignItems="center" gap={2}>
                                <Avatar sx={{ bgcolor: 'primary.main' }}>
                                  {getFileIcon(selectedFile)}
                                </Avatar>
                                <Box>
                                  <Typography variant="subtitle1" fontWeight={600}>
                                    {selectedFile.name}
                                  </Typography>
                                  <Stack direction="row" spacing={1} alignItems="center">
                                    <Chip
                                      label={formatFileSize(selectedFile.size)}
                                      size="small"
                                      sx={{
                                        bgcolor: 'primary.main',
                                        color: 'primary.contrastText',
                                        fontWeight: 500
                                      }}
                                    />
                                    <Chip
                                      label={selectedFile.type.split('/')[1].toUpperCase()}
                                      size="small"
                                      sx={{
                                        bgcolor: 'secondary.main',
                                        color: 'secondary.contrastText',
                                        fontWeight: 500
                                      }}
                                    />
                                  </Stack>
                                </Box>
                              </Box>
                              <IconButton
                                onClick={removeFile}
                                size="small"
                                sx={{
                                  color: 'error.main',
                                  '&:hover': { bgcolor: 'error.50' }
                                }}
                              >
                                <DeleteIcon />
                              </IconButton>
                            </Box>
                          </CardContent>
                        </Card>
                      </Box>
                    )}
                  </Box>
                </Fade>

                {fileError && (
                  <Fade in={Boolean(fileError)}>
                    <Alert
                      severity="error"
                      sx={{
                        m: 2,
                        borderRadius: 2,
                        '& .MuiAlert-icon': {
                          fontSize: '1.5rem'
                        }
                      }}
                      icon={<ErrorIcon />}
                    >
                      <Typography variant="body2" fontWeight={500}>
                        {fileError}
                      </Typography>
                    </Alert>
                  </Fade>
                )}
              </CardContent>
            </Card>

            <Divider />

            {/* Enhanced Form Fields */}
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Floor Plan Name
              </Typography>
              <TextField
                fullWidth
                placeholder="Floor Plan Name"
                value={formData.name}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => handleInputChange('name', e.target.value)}
                error={Boolean(formErrors.name)}
                helperText={formErrors.name || 'Enter a descriptive name for your floor plan'}
                required
                variant="outlined"
                sx={{
                  '& .MuiOutlinedInput-root': {
                    borderRadius: 2,
                  }
                }}
              />

              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Description
              </Typography>
              <TextField
                fullWidth
                placeholder="Description"
                value={formData.description}
                onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => handleInputChange('description', e.target.value)}
                error={Boolean(formErrors.description)}
                helperText={formErrors.description || 'Optional: Add additional details about this floor plan'}
                multiline
                rows={3}
                variant="outlined"
                sx={{
                  '& .MuiOutlinedInput-root': {
                    borderRadius: 2,
                  }
                }}
              />

              {/* Location Hierarchy Dropdown - Following AssetDetails Pattern */}
              <Box>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Location *
                </Typography>
                <TreeSelect
                  items={locationTree}
                  value={formData.location}
                  onChange={(locationId: string) => {
                    handleInputChange('location', locationId);
                  }}
                  onBlur={() => {
                    // Optional: Add validation on blur if needed
                  }}
                  placeholder="Select a location"
                  disabled={Boolean(preselectedLocation) || isLocationsLoading_combined}
                  error={Boolean(formErrors.location)}
                  helperText={
                    formErrors.location ||
                    (preselectedLocation
                      ? 'Location is pre-selected for this upload'
                      : 'Select a location to associate with this floor plan'
                    )
                  }
                  multiple={false}
                  searchable={true}
                  searchValue={locationSearch}
                  onSearchChange={setLocationSearch}
                  isLoading={isLocationsLoading_combined}
                  menuWidth={320}
                />
                
                {isLocationsError && (
                  <Box sx={{ mt: 1 }}>
                    <Typography variant="caption" color="error">
                      Failed to load locations.{' '}
                      <span
                        style={{ cursor: 'pointer', textDecoration: 'underline' }}
                        onClick={refetchLocations}
                      >
                        Retry
                      </span>
                    </Typography>
                  </Box>
                )}

                {/* Loading state when no locations are available */}
                {isLocationsLoading_combined && locationTree.length === 0 && (
                  <Box sx={{ display: 'flex', justifyContent: 'center', py: 2 }}>
                    <CircularProgress size={24} />
                  </Box>
                )}
                
                {/* Info message when no locations are available */}
                {!isLocationsLoading_combined && locationTree.length === 0 && !isLocationsError && (
                  <Alert severity="info" sx={{ mt: 1 }}>
                    No locations available. Please create a location first.
                  </Alert>
                )}
              </Box>

              {/* Enhanced Upload Progress */}
              <Fade in={uploading}>
                <Card
                  variant="outlined"
                  sx={{
                    borderRadius: 2,
                    bgcolor: 'primary.50',
                    borderColor: 'primary.main'
                  }}
                >
                  <CardContent sx={{ p: 3 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                      <Avatar sx={{ bgcolor: 'primary.main' }}>
                        <CloudUploadIcon />
                      </Avatar>
                      <Box>
                        <Typography variant="h6" fontWeight={600} color="primary.main">
                          Uploading Floor Plan...
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Please wait while we process your file
                        </Typography>
                      </Box>
                    </Box>
                    <LinearProgress
                      variant="indeterminate"
                      sx={{
                        borderRadius: 1,
                        height: 8,
                        bgcolor: 'primary.100',
                        '& .MuiLinearProgress-bar': {
                          borderRadius: 1,
                        }
                      }}
                    />
                  </CardContent>
                </Card>
              </Fade>
            </Box>
          </Box>
        </DialogContent>

        <DialogActions sx={{ p: 3, gap: 2, bgcolor: 'grey.50' }}>
          <Button
            onClick={handleClose}
            disabled={uploading}
            variant="outlined"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 500,
              px: 3
            }}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            variant="contained"
            disabled={uploading || !selectedFile || Boolean(fileError)}
            startIcon={uploading ? <CircularProgress size={20} color="inherit" /> : <CloudUploadIcon />}
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 4,
              py: 1.5
            }}
          >
            {uploading ? 'Uploading...' : 'Upload Floor Plan'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
};

export default FloorPlanUpload;
