import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Button,
  Chip,
  Grid,
  Collapse,
  IconButton,
  Divider,
} from '@mui/material';
import {
  FilterList as FilterIcon,
  Clear as ClearIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Search as SearchIcon,
} from '@mui/icons-material';
// DatePicker imports removed - using regular TextField for date inputs
import { FloorPlanFilters as FloorPlanFiltersType } from '../../../types/floorPlan.types';
import floorPlanService from '../../../services/floorPlanService';

interface FloorPlanFiltersProps {
  filters: FloorPlanFiltersType;
  onFiltersChange: (filters: FloorPlanFiltersType) => void;
  onApplyFilters: () => void;
  onClearFilters: () => void;
  loading?: boolean;
  showAdvanced?: boolean;
}

interface LocationOption {
  id: string;
  name: string;
  location_type: string;
}

const FloorPlanFilters: React.FC<FloorPlanFiltersProps> = ({
  filters,
  onFiltersChange,
  onApplyFilters,
  onClearFilters,
  loading = false,
  showAdvanced = true
}) => {
  const [expanded, setExpanded] = useState(false);
  const [locations, setLocations] = useState<LocationOption[]>([]);
  const [loadingLocations, setLoadingLocations] = useState(false);

  // Load locations for filter dropdown
  useEffect(() => {
    loadLocations();
  }, []);

  const loadLocations = async () => {
    setLoadingLocations(true);
    try {
      const locationData = await floorPlanService.getLocationsForUpload();
      setLocations(locationData);
    } catch (error) {
      console.error('Failed to load locations:', error);
      setLocations([]);
    } finally {
      setLoadingLocations(false);
    }
  };

  const handleFilterChange = (field: keyof FloorPlanFiltersType, value: any) => {
    const updatedFilters = { ...filters, [field]: value };
    onFiltersChange(updatedFilters);
  };


  const getActiveFiltersCount = () => {
    let count = 0;
    if (filters.search) count++;
    if (filters.location) count++;
    if (filters.file_type) count++;
    if (filters.date_from) count++;
    if (filters.date_to) count++;
    return count;
  };

  const hasActiveFilters = getActiveFiltersCount() > 0;

  const handleClearAll = () => {
    onClearFilters();
  };

  return (
    <Card>
      <CardContent>
        <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
          <Box display="flex" alignItems="center" gap={1}>
            <FilterIcon />
            <Typography variant="h6">
              Filters
            </Typography>
            {hasActiveFilters && (
              <Chip
                label={`${getActiveFiltersCount()} active`}
                size="small"
                color="primary"
                variant="outlined"
              />
            )}
          </Box>
          
          <Box display="flex" alignItems="center" gap={1}>
            {hasActiveFilters && (
              <Button
                size="small"
                startIcon={<ClearIcon />}
                onClick={handleClearAll}
                color="secondary"
              >
                Clear All
              </Button>
            )}
            
            {showAdvanced && (
              <IconButton
                size="small"
                onClick={() => setExpanded(!expanded)}
              >
                {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
              </IconButton>
            )}
          </Box>
        </Box>

        {/* Basic Filters - Always Visible */}
        <Grid container spacing={2} mb={2}>
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="Search floor plans..."
              value={filters.search || ''}
              onChange={(e) => handleFilterChange('search', e.target.value)}
              placeholder="Search by name or description"
              InputProps={{
                startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />
              }}
              size="small"
            />
          </Grid>
          
          <Grid item xs={12} md={6}>
            <FormControl fullWidth size="small">
              <InputLabel>Location</InputLabel>
              <Select
                value={filters.location || ''}
                onChange={(e) => handleFilterChange('location', e.target.value)}
                label="Location"
                disabled={loadingLocations}
              >
                <MenuItem value="">
                  <em>All Locations</em>
                </MenuItem>
                {loadingLocations && (
                  <MenuItem disabled>
                    <em>Loading locations...</em>
                  </MenuItem>
                )}
                {locations.map((location) => (
                  <MenuItem key={location.id} value={location.id}>
                    {location.name} ({location.location_type})
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
        </Grid>

        {/* Advanced Filters - Collapsible */}
        {showAdvanced && (
          <Collapse in={expanded}>
            <Divider sx={{ mb: 2 }} />
            
            <Grid container spacing={2} mb={2}>
              <Grid item xs={12} md={4}>
                <FormControl fullWidth size="small">
                  <InputLabel>File Type</InputLabel>
                  <Select
                    value={filters.file_type || ''}
                    onChange={(e) => handleFilterChange('file_type', e.target.value)}
                    label="File Type"
                  >
                    <MenuItem value="">
                      <em>All Types</em>
                    </MenuItem>
                    <MenuItem value="PDF">PDF</MenuItem>
                    <MenuItem value="JPG">JPG</MenuItem>
                    <MenuItem value="PNG">PNG</MenuItem>
                  </Select>
                </FormControl>
              </Grid>
              
              <Grid item xs={12} md={4}>
                <TextField
                  fullWidth
                  size="small"
                  label="Created From"
                  type="date"
                  value={filters.date_from || ''}
                  onChange={(e) => handleFilterChange('date_from', e.target.value)}
                  InputLabelProps={{
                    shrink: true,
                  }}
                />
              </Grid>
              
              <Grid item xs={12} md={4}>
                <TextField
                  fullWidth
                  size="small"
                  label="Created To"
                  type="date"
                  value={filters.date_to || ''}
                  onChange={(e) => handleFilterChange('date_to', e.target.value)}
                  InputLabelProps={{
                    shrink: true,
                  }}
                />
              </Grid>
            </Grid>
          </Collapse>
        )}

        {/* Action Buttons */}
        <Box display="flex" gap={1} justifyContent="flex-end">
          <Button
            variant="outlined"
            onClick={onApplyFilters}
            disabled={loading}
            startIcon={<FilterIcon />}
          >
            Apply Filters
          </Button>
        </Box>

        {/* Active Filters Display */}
        {hasActiveFilters && (
          <Box mt={2}>
            <Typography variant="caption" color="text.secondary" gutterBottom>
              Active Filters:
            </Typography>
            <Box display="flex" flexWrap="wrap" gap={1} mt={1}>
              {filters.search && (
                <Chip
                  label={`Search: "${filters.search}"`}
                  size="small"
                  onDelete={() => handleFilterChange('search', '')}
                  deleteIcon={<ClearIcon />}
                  sx={{
                    bgcolor: 'primary.main',
                    color: 'primary.contrastText',
                    fontWeight: 500,
                    '& .MuiChip-deleteIcon': {
                      color: 'primary.contrastText'
                    }
                  }}
                />
              )}
              
              {filters.location && (
                <Chip
                  label={`Location: ${locations.find(l => l.id === filters.location)?.name || filters.location}`}
                  size="small"
                  onDelete={() => handleFilterChange('location', '')}
                  deleteIcon={<ClearIcon />}
                  sx={{
                    bgcolor: 'secondary.main',
                    color: 'secondary.contrastText',
                    fontWeight: 500,
                    '& .MuiChip-deleteIcon': {
                      color: 'secondary.contrastText'
                    }
                  }}
                />
              )}
              
              {filters.file_type && (
                <Chip
                  label={`Type: ${filters.file_type}`}
                  size="small"
                  onDelete={() => handleFilterChange('file_type', '')}
                  deleteIcon={<ClearIcon />}
                  sx={{
                    bgcolor: 'info.main',
                    color: 'info.contrastText',
                    fontWeight: 500,
                    '& .MuiChip-deleteIcon': {
                      color: 'info.contrastText'
                    }
                  }}
                />
              )}
              
              {filters.date_from && (
                <Chip
                  label={`From: ${filters.date_from}`}
                  size="small"
                  onDelete={() => handleFilterChange('date_from', undefined)}
                  deleteIcon={<ClearIcon />}
                  sx={{
                    bgcolor: 'success.main',
                    color: 'success.contrastText',
                    fontWeight: 500,
                    '& .MuiChip-deleteIcon': {
                      color: 'success.contrastText'
                    }
                  }}
                />
              )}
              
              {filters.date_to && (
                <Chip
                  label={`To: ${filters.date_to}`}
                  size="small"
                  onDelete={() => handleFilterChange('date_to', undefined)}
                  deleteIcon={<ClearIcon />}
                  sx={{
                    bgcolor: 'warning.main',
                    color: 'warning.contrastText',
                    fontWeight: 500,
                    '& .MuiChip-deleteIcon': {
                      color: 'warning.contrastText'
                    }
                  }}
                />
              )}
            </Box>
          </Box>
        )}
      </CardContent>
    </Card>
  );
};

export default FloorPlanFilters;