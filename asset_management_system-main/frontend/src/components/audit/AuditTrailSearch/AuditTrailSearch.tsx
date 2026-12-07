import {
    Clear as ClearIcon,
    History as HistoryIcon,
    Save as SaveIcon,
    Search as SearchIcon,
} from '@mui/icons-material';
import {
    Box,
    Button,
    Card,
    CardContent,
    CardHeader,
    Chip,
    Divider,
    FormControl,
    Grid,
    IconButton,
    InputLabel,
    MenuItem,
    Select,
    TextField,
    Tooltip,
    Typography,
} from '@mui/material';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import React, { useState } from 'react';

// Entity types for audit trail
const entityTypes = [
  { value: 'workflow_template', label: 'Workflow Template' },
  { value: 'workflow_transaction', label: 'Workflow Transaction' },
  { value: 'approval_task', label: 'Approval Task' },
  { value: 'workflow_condition', label: 'Workflow Condition' },
  { value: 'workflow_approval', label: 'Workflow Approval' },
];

// Action types for audit trail
const actionTypes = [
  { value: 'create', label: 'Create' },
  { value: 'update', label: 'Update' },
  { value: 'delete', label: 'Delete' },
  { value: 'approve', label: 'Approve' },
  { value: 'reject', label: 'Reject' },
  { value: 'reassign', label: 'Reassign' },
  { value: 'escalate', label: 'Escalate' },
];

export interface AuditTrailSearchParams {
  entity_type?: string;
  entity_id?: string;
  action?: string;
  user?: string;
  date_from?: string;
  date_to?: string;
  ip_address?: string;
  search?: string;
}

interface AuditTrailSearchProps {
  onSearch: (params: AuditTrailSearchParams) => void;
  isLoading?: boolean;
}

const AuditTrailSearch: React.FC<AuditTrailSearchProps> = ({ onSearch, isLoading = false }) => {
  const [searchParams, setSearchParams] = useState<AuditTrailSearchParams>({});
  const [dateFrom, setDateFrom] = useState<Date | null>(null);
  const [dateTo, setDateTo] = useState<Date | null>(null);
  const [savedSearches, setSavedSearches] = useState<{ name: string; params: AuditTrailSearchParams }[]>([]);
  const [searchHistory, setSearchHistory] = useState<AuditTrailSearchParams[]>([]);
  const [showHistory, setShowHistory] = useState(false);

  const handleChange = (field: keyof AuditTrailSearchParams, value: string | null) => {
    setSearchParams(prev => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleDateFromChange = (date: Date | null) => {
    if (date && !isNaN(date.getTime())) {
      setDateFrom(date);
      handleChange('date_from', date.toISOString().split('T')[0]);
    } else {
      handleChange('date_from', null);
    }
  };

  const handleDateToChange = (date: Date | null) => {
    setDateTo(date);
    if (date) {
      handleChange('date_to', date.toISOString().split('T')[0]);
    } else {
      handleChange('date_to', null);
    }
  };

  const handleSearch = () => {
    // Add to search history
    setSearchHistory(prev => [searchParams, ...prev.slice(0, 9)]);
    
    // Perform search
    onSearch(searchParams);
  };

  const handleClear = () => {
    setSearchParams({});
    setDateFrom(null);
    setDateTo(null);
  };

  const handleSaveSearch = () => {
    const searchName = prompt('Enter a name for this search:');
    if (searchName) {
      setSavedSearches(prev => [...prev, { name: searchName, params: searchParams }]);
    }
  };

  const handleApplySavedSearch = (params: AuditTrailSearchParams) => {
    setSearchParams(params);
    
    // Set date pickers
    if (params.date_from) {
      setDateFrom(new Date(params.date_from));
    }
    if (params.date_to) {
      setDateTo(new Date(params.date_to));
    }
    
    // Close history panel
    setShowHistory(false);
    
    // Perform search
    onSearch(params);
  };

  return (
    <Card>
      <CardHeader 
        title="Audit Trail Search" 
        action={
          <Box sx={{ display: 'flex' }}>
            <Tooltip title="Search History">
              <IconButton onClick={() => setShowHistory(!showHistory)}>
                <HistoryIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Save Search">
              <IconButton onClick={handleSaveSearch} disabled={Object.keys(searchParams).length === 0}>
                <SaveIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Clear">
              <IconButton onClick={handleClear} disabled={Object.keys(searchParams).length === 0}>
                <ClearIcon />
              </IconButton>
            </Tooltip>
          </Box>
        }
      />
      <Divider />
      <CardContent>
        {showHistory && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle1" gutterBottom>
              Saved Searches
            </Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2 }}>
              {savedSearches.map((saved, index) => (
                <Chip
                  key={index}
                  label={saved.name}
                  onClick={() => handleApplySavedSearch(saved.params)}
                  onDelete={() => setSavedSearches(prev => prev.filter((_, i) => i !== index))}
                />
              ))}
              {savedSearches.length === 0 && (
                <Typography variant="body2" color="text.secondary">
                  No saved searches yet
                </Typography>
              )}
            </Box>
            
            <Typography variant="subtitle1" gutterBottom>
              Recent Searches
            </Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
              {searchHistory.map((params, index) => {
                // Create a label from the search params
                const labels = [];
                if (params.entity_type) labels.push(entityTypes.find(t => t.value === params.entity_type)?.label || params.entity_type);
                if (params.action) labels.push(actionTypes.find(a => a.value === params.action)?.label || params.action);
                if (params.search) labels.push(`"${params.search}"`);
                
                return (
                  <Chip
                    key={index}
                    label={labels.join(', ') || 'All records'}
                    onClick={() => handleApplySavedSearch(params)}
                  />
                );
              })}
              {searchHistory.length === 0 && (
                <Typography variant="body2" color="text.secondary">
                  No recent searches
                </Typography>
              )}
            </Box>
            <Divider sx={{ my: 2 }} />
          </Box>
        )}
        
        <Grid container spacing={2}>
          <Grid item xs={12} md={6}>
            <FormControl fullWidth>
              <InputLabel id="entity-type-label">Entity Type</InputLabel>
              <Select
                labelId="entity-type-label"
                id="entity-type"
                value={searchParams.entity_type || ''}
                label="Entity Type"
                onChange={(e) => handleChange('entity_type', e.target.value)}
              >
                <MenuItem value="">All</MenuItem>
                {entityTypes.map((type) => (
                  <MenuItem key={type.value} value={type.value}>
                    {type.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="Entity ID"
              value={searchParams.entity_id || ''}
              onChange={(e) => handleChange('entity_id', e.target.value)}
            />
          </Grid>
          
          <Grid item xs={12} md={6}>
            <FormControl fullWidth>
              <InputLabel id="action-label">Action</InputLabel>
              <Select
                labelId="action-label"
                id="action"
                value={searchParams.action || ''}
                label="Action"
                onChange={(e) => handleChange('action', e.target.value)}
              >
                <MenuItem value="">All</MenuItem>
                {actionTypes.map((type) => (
                  <MenuItem key={type.value} value={type.value}>
                    {type.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="User"
              value={searchParams.user || ''}
              onChange={(e) => handleChange('user', e.target.value)}
              placeholder="Username or email"
            />
          </Grid>
          
          <Grid item xs={12} md={6}>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                label="From Date"
                value={dateFrom}
                onChange={handleDateFromChange}
                slotProps={{ 
                  textField: { fullWidth: true },
                  actionBar: {
                    actions: ['clear'],
                  },              
                }}
              />
            </LocalizationProvider>
          </Grid>
          
          <Grid item xs={12} md={6}>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                label="To Date"
                value={dateTo}
                onChange={handleDateToChange}
                slotProps={{ 
                  textField: { fullWidth: true },
                  actionBar: {
                    actions: ['clear'],
                  },
                 }}
              />
            </LocalizationProvider>
          </Grid>
          
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="IP Address"
              value={searchParams.ip_address || ''}
              onChange={(e) => handleChange('ip_address', e.target.value)}
            />
          </Grid>
          
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="Search Text"
              value={searchParams.search || ''}
              onChange={(e) => handleChange('search', e.target.value)}
              placeholder="Search in audit records"
            />
          </Grid>
        </Grid>
        
        <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end' }}>
          <Button
            variant="contained"
            color="primary"
            startIcon={<SearchIcon />}
            onClick={handleSearch}
            disabled={isLoading}
          >
            {isLoading ? 'Searching...' : 'Search'}
          </Button>
        </Box>
      </CardContent>
    </Card>
  );
};

export default AuditTrailSearch;