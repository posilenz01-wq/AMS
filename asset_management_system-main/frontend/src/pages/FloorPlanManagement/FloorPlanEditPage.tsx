import React, { useEffect, useState, useRef, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';
import {
  Box,
  Button,
  Card,
  CardContent,
  FormControlLabel,
  Switch,
  TextField,
  Typography,
  Alert,
  CircularProgress,
  IconButton,
  Avatar,
  Chip,
  Stack,
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Delete as DeleteIcon,
  Image as ImageIcon,
  PictureAsPdf as PdfIcon,
  CheckCircle as CheckCircleIcon,
} from '@mui/icons-material';
import floorPlanService from '../../services/floorPlanService';
import { FloorPlan, FloorPlanUpdateInput } from '../../types/floorPlan.types';
import toast from '../../utils/toast';
import { showErrorToast } from '../../utils/errorUtils';
import TreeSelect from '../../components/common/TreeSelect';
import { TreeSelectItem } from '../../components/common/TreeSelect';
import { useGetLocationsDropdownQuery } from '../../store/api/locationApi';
import { useGetFloorPlanByIdQuery } from '../../store/api/floorPlanApi';
import { transformToTreeStructure } from '../../utils/treeUtils';
import { useDebounce } from '../../hooks/useDebounce';

const DEBOUNCE_MS = 400;

const FloorPlanEditPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  // Auto pagination navigation for back functionality
  const { toListing, backToListing } = useCompletePaginationNavigation(navigate, '/floor-plans');
  
  const [saving, setSaving] = useState(false);
  
  // Use RTK Query hook instead of service call
  const {
    data: floorPlan,
    isLoading: loading,
    isError,
    error: floorPlanError,
  } = useGetFloorPlanByIdQuery(id!, {
    skip: !id, // Skip query if no id
  });

  // Form state
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    location: '',
    is_deleted: false,
  });
  
  const [formErrors, setFormErrors] = useState<{
    name?: string;
    description?: string;
    location?: string;
  }>({});

  // Image upload state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string>('');
  const [uploading, setUploading] = useState(false);
  const [filePreviewUrl, setFilePreviewUrl] = useState<string>('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Location management - simplified without pagination
  const [locationSearch, setLocationSearch] = useState('');
  const debouncedLocationSearch = useDebounce(locationSearch, DEBOUNCE_MS);

  // API call for locations - without pagination
  const {
    data: locationsData,
    isLoading: isLocationsLoading,
    isFetching: isLocationsFetching,
    isError: isLocationsError,
    refetch: refetchLocations,
  } = useGetLocationsDropdownQuery({
    search: debouncedLocationSearch,
  });

  // Transform flat locations to tree structure - direct from API response
  const locationTree = useMemo(() => {
    if (!locationsData?.results?.length) {
      return [];
    }
    
    const withParent = locationsData.results.map((loc: any) => ({
      id: loc.id,
      name: loc.name,
      parent_location: loc.parent_location ?? null,
      site_name: loc.site_name ?? '',
    }));
    
    return transformToTreeStructure(withParent);
  }, [locationsData?.results]);

  // Location handlers - simplified
  const handleLocationSearchChange = (value: string) => {
    setLocationSearch(value);
  };

  const isLocationsLoading_combined = isLocationsLoading || isLocationsFetching;

  // Update form data when floor plan data is loaded
  useEffect(() => {
    if (floorPlan) {
      setFormData({
        name: floorPlan.name,
        description: floorPlan.description || '',
        location: floorPlan.location_detail?.id || floorPlan.location || '',
        is_deleted: floorPlan.is_deleted ?? false,
      });
    }
  }, [floorPlan]);

  // Cleanup preview URL on unmount
  useEffect(() => {
    return () => {
      if (filePreviewUrl) {
        URL.revokeObjectURL(filePreviewUrl);
      }
    };
  }, [filePreviewUrl]);

  const validateForm = (): boolean => {
    const errors: typeof formErrors = {};

    if (!formData.name.trim()) {
      errors.name = 'Floor plan name is required';
    } else if (formData.name.length < 2) {
      errors.name = 'Name must be at least 2 characters';
    } else if (formData.name.length > 100) {
      errors.name = 'Name must be less than 100 characters';
    }

    if (!formData.location.trim()) {
      errors.location = 'Location is required for floor plan';
    }

    if (formData.description && formData.description.length > 500) {
      errors.description = 'Description must be less than 500 characters';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleInputChange = (field: keyof typeof formData, value: string | boolean) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    
    // Clear error for this field
    if (field in formErrors) {
      setFormErrors(prev => ({ ...prev, [field]: undefined }));
    }
  };

  const handleSubmit = async () => {
    if (!validateForm() || !floorPlan) {
      return;
    }

    setSaving(true);

    try {
      const updateData: FloorPlanUpdateInput = {
        name: formData.name,
        description: formData.description || undefined,
        location: formData.location || undefined,
        is_deleted: formData.is_deleted,
      };

      await floorPlanService.updateFloorPlan(floorPlan.id, updateData);
      toast.success('Floor plan updated successfully!');
      
      // If floor plan is marked as deleted, navigate to list page
      // Otherwise, navigate to the detail page
      if (formData.is_deleted) {
        toListing(); // Use toListing for final navigation (clears saved state)
      } else {
        navigate(`/floor-plans/${floorPlan.id}`);
      }
    } catch (error: any) {
      console.error('Update error:', error);
      
      // Enhanced error handling - similar to FloorPlanUpload
      let errorMessage = 'Failed to update floor plan';
      
      if (error.response?.data) {
        const errorData = error.response.data;
        
        // Handle validation errors from backend
        // For update API, errors come directly as field names (not wrapped in "errors")
        if (errorData.name) {
          const nameErrors = Array.isArray(errorData.name)
            ? errorData.name
            : [errorData.name];
          setFormErrors((prev) => ({
            ...prev,
            name: nameErrors[0]
          }));
        }
        
        if (errorData.location) {
          const locationErrors = Array.isArray(errorData.location)
            ? errorData.location
            : [errorData.location];
          setFormErrors((prev) => ({
            ...prev,
            location: locationErrors[0]
          }));
        }
        
        if (errorData.description) {
          const descriptionErrors = Array.isArray(errorData.description)
            ? errorData.description
            : [errorData.description];
          setFormErrors((prev) => ({
            ...prev,
            description: descriptionErrors[0]
          }));
        }
        
        // Use the first error message for toast
        if (errorData.name || errorData.location || errorData.description) {
          const firstError = errorData.name || errorData.location || errorData.description;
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
      setSaving(false);
    }
  };

  const handleCancel = () => {
    if (floorPlan) {
      navigate(`/floor-plans/${floorPlan.id}`);
    } else {
      backToListing(); // Use backToListing to preserve saved state
    }
  };

  // Image upload functions
  const validateFile = (file: File): string => {
    // Check file size (100KB to 5MB)
    if (file.size < 100 * 1024) {
      return 'File size must be at least 100KB';
    }
    if (file.size > 5 * 1024 * 1024) {
      return 'File size must be less than 5MB';
    }

    // Check file type
    const allowedTypes = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'];
    if (!allowedTypes.includes(file.type)) {
      return 'Only PDF, JPG, and PNG files are allowed';
    }

    return '';
  };

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      const error = validateFile(file);
      if (error) {
        setFileError(error);
        setSelectedFile(null);
        setFilePreviewUrl('');
      } else {
        setFileError('');
        setSelectedFile(file);
        generateFilePreview(file);
      }
    }
  };

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault();
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    const file = event.dataTransfer.files[0];
    if (file) {
      const error = validateFile(file);
      if (error) {
        setFileError(error);
        setSelectedFile(null);
        setFilePreviewUrl('');
      } else {
        setFileError('');
        setSelectedFile(file);
        generateFilePreview(file);
      }
    }
  };

  const removeFile = () => {
    setSelectedFile(null);
    setFileError('');
    setFilePreviewUrl('');
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleImageUpload = async () => {
    if (!selectedFile || !floorPlan) {
      setFileError('Please select a file to upload');
      return;
    }

    setUploading(true);

    try {
      // Create FormData for file upload
      const formData = new FormData();
      formData.append('file', selectedFile);

      // Call the update image API
      await floorPlanService.updateFloorPlanImage(floorPlan.id, formData);
      
      toast.success('Floor plan image updated successfully!');
      setSelectedFile(null);
      setFilePreviewUrl('');
      
      // The RTK Query will automatically refetch the data
    } catch (error) {
      console.error('Image upload error:', error);
      showErrorToast(error, 'Failed to update floor plan image');
    } finally {
      setUploading(false);
    }
  };

  const generateFilePreview = (file: File) => {
    // Only generate preview for image files
    if (file.type.startsWith('image/')) {
      const reader = new FileReader();
      reader.onload = (e) => {
        setFilePreviewUrl(e.target?.result as string);
      };
      reader.readAsDataURL(file);
    } else {
      // For non-image files (like PDF), clear the preview URL
      setFilePreviewUrl('');
    }
  };

  const getFileIcon = (file: File) => {
    if (file.type === 'application/pdf') {
      return <PdfIcon color="error" />;
    } else if (file.type.startsWith('image/')) {
      return <ImageIcon color="primary" />;
    }
    return <ImageIcon />;
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileFormat = (mimeType?: string) => {
    if (!mimeType) return 'UNKNOWN';
    const format = mimeType.includes('/') ? mimeType.split('/')[1]: mimeType;
    return format ? format.toUpperCase() : 'UNKNOWN';
  };

  if (loading) {
    return (
      <div className="appWrapper">
        <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  if (isError || !floorPlan) {
    return (
      <div className="appWrapper">
        <Alert severity="error" sx={{ mt: 2 }}>
          {floorPlanError ? 'Failed to load floor plan details' : 'Floor plan not found'}
        </Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Edit Floor Plan</h3>

      <div className="singlePageForm">
        <div className="formContent" style={{ paddingBottom: '20px' }}>
          {/* Basic Details Section */}
          <Card sx={{ borderRadius: 2, mb: 3 }}>
            <CardContent sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom sx={{ mb: 3 }}>
                Basic Details
              </Typography>
              
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                {/* Name and Status Row */}
                <Box sx={{ display: 'flex', gap: 3, flexWrap: 'wrap' }}>
                  <Box sx={{ flex: 1, minWidth: 300 }}>
                    <TextField
                      fullWidth
                      label="Floor Plan Name"
                      value={formData.name}
                      onChange={(e) => handleInputChange('name', e.target.value)}
                      error={Boolean(formErrors.name)}
                      helperText={formErrors.name}
                      required
                      variant="outlined"
                      sx={{
                        '& .MuiOutlinedInput-root': {
                          borderRadius: 2,
                        }
                      }}
                    />
                  </Box>
                  <Box sx={{ display: 'flex', alignItems: 'center', minWidth: 200 }}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={!formData.is_deleted}
                          onChange={(e) => handleInputChange('is_deleted', !e.target.checked)}
                          color="primary"
                        />
                      }
                      label="Active"
                    />
                  </Box>
                </Box>

                {/* Description Field */}
                <TextField
                  fullWidth
                  label="Description"
                  value={formData.description}
                  onChange={(e) => handleInputChange('description', e.target.value)}
                  error={Boolean(formErrors.description)}
                  helperText={formErrors.description}
                  multiline
                  rows={3}
                  variant="outlined"
                  sx={{
                    '& .MuiOutlinedInput-root': {
                      borderRadius: 2,
                    }
                  }}
                />

                {/* Location Field with Hierarchical Selector */}
                <Box>
                  <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 500 }}>
                    Location *
                  </Typography>
                  <TreeSelect
                    items={locationTree}
                    value={formData.location}
                    onChange={(locationId) => {
                      handleInputChange('location', locationId);
                    }}
                    label="Location"
                    placeholder="Select a location"
                    disabled={isLocationsLoading_combined}
                    error={Boolean(formErrors.location)}
                    helperText={formErrors.location || "Location is required for floor plan"}
                    multiple={false}
                    searchable={true}
                    searchValue={locationSearch}
                    onSearchChange={handleLocationSearchChange}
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
              </Box>
            </CardContent>
          </Card>

          {/* Current Floor Plan Image Section */}
          <Card sx={{ borderRadius: 2 }}>
            <CardContent sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom sx={{ mb: 3 }}>
                Current Floor Plan Image
              </Typography>
              
              <Box sx={{ display: 'flex', gap: 2, alignItems: 'center', mb: 3 }}>
                <Avatar sx={{ bgcolor: 'primary.main', width: 48, height: 48 }}>
                  <ImageIcon />
                </Avatar>
                <Box sx={{ flex: 1 }}>
                  <Typography variant="subtitle1" fontWeight={600}>
                    {floorPlan.original_document_detail?.filename || floorPlan.file_name || 'Floor Plan Image'}
                  </Typography>
                  <Stack direction="row" spacing={1} sx={{ mt: 1 }}>
                    <Chip
                      label={getFileFormat(floorPlan.original_document_detail?.file_type)}
                      size="small"
                      sx={{ bgcolor: 'primary.100', color: 'primary.700' }}
                    />
                    <Chip
                      label={`${floorPlan.width}×${floorPlan.height}px`}
                      size="small"
                      sx={{ bgcolor: 'secondary.100', color: 'secondary.700' }}
                    />
                  </Stack>
                </Box>
              </Box>

              {/* File Upload Area with Drag and Drop */}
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
                      transition: 'all 0.3s ease-in-out',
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
                    
                    {!selectedFile ? (
                      <Box>
                        <CloudUploadIcon sx={{ fontSize: 64, color: 'primary.main', mb: 2 }} />
                        <Typography variant="h6" fontWeight={600} gutterBottom>
                          Drag & drop your new floor plan here
                        </Typography>
                        <Typography variant="body1" color="text.secondary" sx={{ mb: 2 }}>
                          or click to browse files
                        </Typography>
                        <Stack direction="row" spacing={1} justifyContent="center" flexWrap="wrap">
                          <Chip label="PDF" size="small" variant="outlined" />
                          <Chip label="JPG" size="small" variant="outlined" />
                          <Chip label="PNG" size="small" variant="outlined" />
                        </Stack>
                      </Box>
                    ) : (
                      <Box>
                        <CheckCircleIcon sx={{ fontSize: 64, color: 'success.main', mb: 2 }} />
                        <Typography variant="h6" fontWeight={600} color="success.main">
                          Ready to Upload
                        </Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                          File selected and validated
                        </Typography>
                      </Box>
                    )}
                  </Box>

                  {/* Selected File Display with Preview */}
                  {selectedFile && (
                    <Box sx={{ p: 2, bgcolor: 'background.default' }}>
                      <Card variant="outlined" sx={{ borderRadius: 2 }}>
                        <CardContent sx={{ p: 2 }}>
                          {/* File Preview Section */}
                          {filePreviewUrl ? (
                            // Image Preview for JPEG/PNG
                            <Box sx={{ mb: 2 }}>
                              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                                Preview:
                              </Typography>
                              <Box
                                sx={{
                                  display: 'flex',
                                  justifyContent: 'center',
                                  mb: 2,
                                  border: '1px solid',
                                  borderColor: 'grey.300',
                                  borderRadius: 2,
                                  overflow: 'hidden',
                                  bgcolor: 'grey.50',
                                  minHeight: '120px',
                                  alignItems: 'center'
                                }}
                              >
                                <img
                                  src={filePreviewUrl}
                                  alt="File preview"
                                  style={{
                                    maxWidth: '100%',
                                    maxHeight: '200px',
                                    objectFit: 'contain',
                                    display: 'block'
                                  }}
                                  onError={(e) => {
                                    console.error('Image preview failed to load');
                                    setFilePreviewUrl('');
                                  }}
                                />
                              </Box>
                            </Box>
                          ) : selectedFile.type === 'application/pdf' ? (
                            // PDF File Display
                            <Box sx={{ mb: 2, textAlign: 'center', py: 3 }}>
                              <PdfIcon sx={{ fontSize: 48, color: 'error.main', mb: 1 }} />
                              <Typography variant="h6" fontWeight={600} color="text.primary">
                                {selectedFile.name}
                              </Typography>
                              <Typography variant="body2" color="text.secondary">
                                PDF Document
                              </Typography>
                            </Box>
                          ) : null}

                          {/* File Details and Actions */}
                          <Box
                            display="flex"
                            alignItems="center"
                            justifyContent="space-between"
                            flexWrap="wrap"
                            gap={2}
                          >
                            <Box display="flex" alignItems="center" gap={2} sx={{ minWidth: 0, flex: 1 }}>
                              <Avatar sx={{ bgcolor: 'primary.main' }}>
                                {getFileIcon(selectedFile)}
                              </Avatar>
                              <Box sx={{ minWidth: 0, flex: 1 }}>
                                <Typography
                                  variant="subtitle1"
                                  fontWeight={600}
                                  sx={{
                                    overflow: 'hidden',
                                    textOverflow: 'ellipsis',
                                    whiteSpace: 'nowrap'
                                  }}
                                >
                                  {selectedFile.name}
                                </Typography>
                                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                                  <Chip
                                    label={formatFileSize(selectedFile.size)}
                                    size="small"
                                    sx={{ bgcolor: 'primary.main', color: 'primary.contrastText' }}
                                  />
                                  <Chip
                                    label={selectedFile.type.split('/')[1].toUpperCase()}
                                    size="small"
                                    sx={{ bgcolor: 'secondary.main', color: 'secondary.contrastText' }}
                                  />
                                </Stack>
                              </Box>
                            </Box>
                            <Box sx={{ display: 'flex', gap: 1, flexShrink: 0 }}>
                              <Button
                                variant="contained"
                                onClick={handleImageUpload}
                                disabled={Boolean(fileError) || uploading}
                                startIcon={uploading ? <CircularProgress size={16} color="inherit" /> : <CloudUploadIcon />}
                                size="small"
                                sx={{ borderRadius: 1.5 }}
                              >
                                {uploading ? 'Uploading...' : 'Upload'}
                              </Button>
                              <IconButton
                                onClick={removeFile}
                                size="small"
                                sx={{ color: 'error.main' }}
                                aria-label="Remove file"
                              >
                                <DeleteIcon />
                              </IconButton>
                            </Box>
                          </Box>
                        </CardContent>
                      </Card>
                    </Box>
                  )}

                  {fileError && (
                    <Alert severity="error" sx={{ m: 2, borderRadius: 2 }}>
                      {fileError}
                    </Alert>
                  )}
                </CardContent>
              </Card>
            </CardContent>
          </Card>
        </div>

        {/* Sticky Footer with Buttons - Matching AssetCreate */}
        <div
          style={{
            backgroundColor: '#fdfdfd',
            borderTop: '1px solid #e0e0e0',
            padding: '16px 24px',
            display: 'flex',
            justifyContent: 'flex-end',
            alignItems: 'center',
            gap: '10px',
            boxShadow: '0 -2px 10px rgba(0, 0, 0, 0.1)',
            marginBottom:'50px'
          }}
        >
          <Button variant="outlined" onClick={handleCancel}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={handleSubmit}
            disabled={saving}
            className="button button__solid--primary"
          >
            {saving ? (
              <CircularProgress size={24} />
            ) : (
              'Edit Floor Plan'
            )}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default FloorPlanEditPage;