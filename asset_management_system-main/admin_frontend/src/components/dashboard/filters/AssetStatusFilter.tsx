import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Button,
  Chip,
  Stack,
  IconButton,
  Collapse,
  useTheme,
  alpha,
  SelectChangeEvent,
  CircularProgress
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import {
  FilterList as FilterIcon,
  Close as CloseIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Save as SaveIcon,
  Delete as DeleteIcon
} from '@mui/icons-material';
import { AssetFilters } from '../../../services/assetStatusService';
import api from '../../../services/api';
import { ApiEndpoints } from '../../../services/ApiUrls';

// Props interface
interface AssetStatusFilterProps {
  onApplyFilters: (filters: AssetFilters) => void;
  onClearFilters: () => void;
  initialFilters?: AssetFilters;
}

// Department interface
interface Department {
  id: string;
  name: string;
}

const AssetStatusFilter: React.FC<AssetStatusFilterProps> = ({
  onApplyFilters,
  onClearFilters,
  initialFilters
}) => {
  const theme = useTheme();
  const [expanded, setExpanded] = useState<boolean>(false);
  const [filters, setFilters] = useState<AssetFilters>(initialFilters || {});
  const [departments, setDepartments] = useState<Department[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [activeFiltersCount, setActiveFiltersCount] = useState<number>(0);
  const [savedFilters, setSavedFilters] = useState<{ name: string; filters: AssetFilters }[]>([]);
  const [filterName, setFilterName] = useState<string>('');
  const [showSaveFilter, setShowSaveFilter] = useState<boolean>(false);

  // Load reference data
  useEffect(() => {
    const loadReferenceData = async () => {
      setIsLoading(true);
      try {
        // Load departments
        const departmentsResponse = await api.get(`${ApiEndpoints.departments.list}`);
        setDepartments(departmentsResponse.data.results || []);
      } catch (error) {
        console.error('Error loading reference data:', error);
      } finally {
        setIsLoading(false);
      }
    };
    
    loadReferenceData();
  }, []);

  // Count active filters
  useEffect(() => {
    let count = 0;
    if (filters.department_id) count++;
    if (filters.acquisition_date_from) count++;
    if (filters.acquisition_date_to) count++;
    if (filters.value_from) count++;
    if (filters.value_to) count++;
    
    setActiveFiltersCount(count);
  }, [filters]);

  // Handle filter changes
  const handleFilterChange = (field: keyof AssetFilters, value: string | number | null) => {
    setFilters(prev => ({
      ...prev,
      [field]: value
    }));
  };

  // Handle department change
  const handleDepartmentChange = (event: SelectChangeEvent<string>) => {
    handleFilterChange('department_id', event.target.value);
  };

  // Handle date changes
  const handleDateFromChange = (date: Date | null) => {
    handleFilterChange('acquisition_date_from', date ? date.toISOString().split('T')[0] : null);
  };

  const handleDateToChange = (date: Date | null) => {
    handleFilterChange('acquisition_date_to', date ? date.toISOString().split('T')[0] : null);
  };

  // Handle value changes
  const handleValueFromChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value ? parseFloat(event.target.value) : null;
    handleFilterChange('value_from', value);
  };

  const handleValueToChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value ? parseFloat(event.target.value) : null;
    handleFilterChange('value_to', value);
  };

  // Apply filters
  const handleApplyFilters = () => {
    onApplyFilters(filters);
  };

  // Clear filters
  const handleClearFilters = () => {
    setFilters({});
    onClearFilters();
  };

  // Toggle filter panel
  const toggleFilterPanel = () => {
    setExpanded(!expanded);
  };

  // Save current filter
  const handleSaveFilter = () => {
    if (!filterName.trim()) return;
    
    const newSavedFilter = {
      name: filterName,
      filters: { ...filters }
    };
    
    setSavedFilters([...savedFilters, newSavedFilter]);
    setFilterName('');
    setShowSaveFilter(false);
  };

  // Load saved filter
  const handleLoadFilter = (savedFilter: { name: string; filters: AssetFilters }) => {
    setFilters(savedFilter.filters);
    onApplyFilters(savedFilter.filters);
  };

  // Delete saved filter
  const handleDeleteFilter = (index: number) => {
    const updatedFilters = [...savedFilters];
    updatedFilters.splice(index, 1);
    setSavedFilters(updatedFilters);
  };

  // Render active filter chips
  const renderActiveFilterChips = () => {
    const chips = [];
    
    if (filters.department_id) {
      const department = departments.find(d => d.id === filters.department_id);
      chips.push(
        <Chip
          key="department"
          label={`Department: ${department?.name || filters.department_id}`}
          onDelete={() => handleFilterChange('department_id', null)}
          size="small"
        />
      );
    }
    
    if (filters.acquisition_date_from) {
      chips.push(
        <Chip
          key="dateFrom"
          label={`From Date: ${filters.acquisition_date_from}`}
          onDelete={() => handleFilterChange('acquisition_date_from', null)}
          size="small"
        />
      );
    }
    
    if (filters.acquisition_date_to) {
      chips.push(
        <Chip
          key="dateTo"
          label={`To Date: ${filters.acquisition_date_to}`}
          onDelete={() => handleFilterChange('acquisition_date_to', null)}
          size="small"
        />
      );
    }
    
    if (filters.value_from) {
      chips.push(
        <Chip
          key="valueFrom"
          label={`Min Value: ${filters.value_from}`}
          onDelete={() => handleFilterChange('value_from', null)}
          size="small"
        />
      );
    }
    
    if (filters.value_to) {
      chips.push(
        <Chip
          key="valueTo"
          label={`Max Value: ${filters.value_to}`}
          onDelete={() => handleFilterChange('value_to', null)}
          size="small"
        />
      );
    }
    
    return chips;
  };

  return (
    <Paper
      elevation={0}
      sx={{
        borderRadius: 2,
        border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
        mb: 3
      }}
    >
      {/* Filter header */}
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          p: 2,
          backgroundColor: alpha(theme.palette.primary.main, 0.05),
          borderBottom: expanded ? `1px solid ${alpha(theme.palette.divider, 0.1)}` : 'none'
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', position: 'relative' }}>
          {isLoading ? (
            <CircularProgress size={20} sx={{ mr: 1 }} />
          ) : (
            <FilterIcon sx={{ mr: 1, color: theme.palette.primary.main }} />
          )}
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            Filters
            {activeFiltersCount > 0 && (
              <Chip
                label={activeFiltersCount}
                size="small"
                color="primary"
                sx={{ ml: 1, height: 20, fontSize: '0.75rem' }}
              />
            )}
          </Typography>
        </Box>
        <Box>
          <IconButton size="small" onClick={toggleFilterPanel}>
            {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </IconButton>
        </Box>
      </Box>
      
      {/* Active filters */}
      {activeFiltersCount > 0 && !expanded && (
        <Box sx={{ p: 2 }}>
          <Stack direction="row" spacing={1} flexWrap="wrap" gap={1}>
            {renderActiveFilterChips()}
            <Chip
              label="Clear All"
              color="primary"
              variant="outlined"
              size="small"
              onClick={handleClearFilters}
              deleteIcon={<CloseIcon />}
              onDelete={handleClearFilters}
            />
          </Stack>
        </Box>
      )}
      
      {/* Filter panel */}
      <Collapse in={expanded}>
        <Box sx={{ p: 3 }}>
          <LocalizationProvider dateAdapter={AdapterDateFns}>
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 1fr' }, gap: 2 }}>
              {/* Department filter */}
              <FormControl fullWidth size="small">
                <InputLabel id="department-label">Department</InputLabel>
                <Select
                  labelId="department-label"
                  id="department-select"
                  value={filters.department_id || ''}
                  label="Department"
                  onChange={handleDepartmentChange}
                >
                  <MenuItem value="">
                    <em>All Departments</em>
                  </MenuItem>
                  {departments.map(department => (
                    <MenuItem key={department.id} value={department.id}>
                      {department.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              
              {/* Date range filters */}
              <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                <DatePicker
                  label="Acquisition From"
                  value={filters.acquisition_date_from ? new Date(filters.acquisition_date_from) : null}
                  onChange={handleDateFromChange}
                  slotProps={{ 
                    textField: { size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                />
                <DatePicker
                  label="Acquisition To"
                  value={filters.acquisition_date_to ? new Date(filters.acquisition_date_to) : null}
                  onChange={handleDateToChange}
                  slotProps={{ 
                    textField: { size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    },
                   }}
                />
              </Box>
              
              {/* Value range filters */}
              <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                <TextField
                  label="Min Value"
                  type="number"
                  size="small"
                  value={filters.value_from || ''}
                  onChange={handleValueFromChange}
                  InputProps={{ inputProps: { min: 0 } }}
                />
                <TextField
                  label="Max Value"
                  type="number"
                  size="small"
                  value={filters.value_to || ''}
                  onChange={handleValueToChange}
                  InputProps={{ inputProps: { min: 0 } }}
                />
              </Box>
            </Box>
            
            {/* Filter actions */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 3 }}>
              <Box>
                <Button
                  variant="outlined"
                  color="primary"
                  size="small"
                  onClick={() => setShowSaveFilter(!showSaveFilter)}
                  startIcon={<SaveIcon />}
                  sx={{ mr: 1 }}
                >
                  Save Filter
                </Button>
                {savedFilters.length > 0 && (
                  <FormControl size="small" sx={{ minWidth: 150 }}>
                    <InputLabel id="saved-filters-label">Saved Filters</InputLabel>
                    <Select
                      labelId="saved-filters-label"
                      id="saved-filters-select"
                      value=""
                      label="Saved Filters"
                      onChange={(e) => {
                        const index = parseInt(e.target.value);
                        if (!isNaN(index) && index >= 0 && index < savedFilters.length) {
                          handleLoadFilter(savedFilters[index]);
                        }
                      }}
                    >
                      <MenuItem value="">
                        <em>Select a filter</em>
                      </MenuItem>
                      {savedFilters.map((filter, index) => [
                        <MenuItem
                          key={index}
                          value={index.toString()}
                          sx={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            width: '100%',
                            pr: 1
                          }}
                        >
                          {filter.name}
                          <DeleteIcon
                            fontSize="small"
                            sx={{
                              ml: 1,
                              cursor: 'pointer',
                              '&:hover': { color: theme.palette.error.main }
                            }}
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDeleteFilter(index);
                            }}
                          />
                        </MenuItem>
                      ])}
                    </Select>
                  </FormControl>
                )}
              </Box>
              <Box>
                <Button
                  variant="outlined"
                  color="inherit"
                  size="small"
                  onClick={handleClearFilters}
                  sx={{ mr: 1 }}
                >
                  Clear
                </Button>
                <Button
                  variant="contained"
                  color="primary"
                  size="small"
                  onClick={handleApplyFilters}
                >
                  Apply Filters
                </Button>
              </Box>
            </Box>
            
            {/* Save filter form */}
            {showSaveFilter && (
              <Box sx={{ mt: 2, display: 'flex', alignItems: 'center' }}>
                <TextField
                  label="Filter Name"
                  size="small"
                  value={filterName}
                  onChange={(e) => setFilterName(e.target.value)}
                  sx={{ flexGrow: 1, mr: 1 }}
                />
                <Button
                  variant="contained"
                  color="primary"
                  size="small"
                  onClick={handleSaveFilter}
                  disabled={!filterName.trim()}
                >
                  Save
                </Button>
              </Box>
            )}
          </LocalizationProvider>
        </Box>
      </Collapse>
    </Paper>
  );
};

export default AssetStatusFilter;