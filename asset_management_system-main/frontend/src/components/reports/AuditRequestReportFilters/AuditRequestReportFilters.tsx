import React, { useState, useEffect } from 'react';
import { 
  Box, 
  Grid, 
  TextField, 
  Button, 
  FormControl, 
  InputLabel, 
  Select, 
  MenuItem, 
  SelectChangeEvent,
  Typography,
  IconButton,
  Collapse,
  Paper,
  ButtonBase
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { 
  FilterList as FilterIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Refresh as RefreshIcon
} from '@mui/icons-material';
import { format, subMonths } from 'date-fns';

// Import services
import { AuditRequestReportFilter } from '@/services/reportService';

interface AuditRequestReportFiltersProps {
  onFilterChange: (filters: AuditRequestReportFilter) => void;
}

interface AuditType {
  value: string;
  label: string;
}

interface Outcome {
  value: string;
  label: string;
}

const AuditRequestReportFilters: React.FC<AuditRequestReportFiltersProps> = ({
  onFilterChange
}) => {
  // Add a ref to track initial mount
  const isInitialMount = React.useRef(true);
  // Default date range: last 3 months to today
  const defaultStartDate = subMonths(new Date(), 3);
  const defaultEndDate = new Date();

  // State for filter values
  const [auditId, setAuditId] = useState<string>('');
  const [auditName, setAuditName] = useState<string>('');
  const [auditType, setAuditType] = useState<string>('');
  const [auditUser, setAuditUser] = useState<string>('');
  const [reverifier, setReverifier] = useState<string>('');
  const [outcome, setOutcome] = useState<string>('');
  const [startDate, setStartDate] = useState<Date | null>(defaultStartDate);
  const [endDate, setEndDate] = useState<Date | null>(defaultEndDate);
  
  // State for filter panel expansion
  const [expanded, setExpanded] = useState(false);

  // Audit types
  const auditTypes: AuditType[] = [
    { value: 'self', label: 'Self Audit' },
    { value: 'aided', label: 'Aided Audit' }
  ];

  // Outcome options
  const outcomes: Outcome[] = [
    { value: 'pending', label: 'Pending' },
    { value: 'in_progress', label: 'In Progress' },
    { value: 'pending_reverifier', label: 'Pending with Reverifier' },
    { value: 'completed', label: 'Completed' },
    { value: 'expired', label: 'Expired' }
  ];

  // Use a ref to store previous filter values to avoid unnecessary updates
  const prevFiltersRef = React.useRef<AuditRequestReportFilter | null>(null);
  
  // Apply filters when any filter value changes, with debounce
  useEffect(() => {
    // Create current filters object
    const currentFilters: AuditRequestReportFilter = {};
    
    if (auditId) {
      currentFilters.audit_id = auditId;
    }
    
    if (auditName) {
      currentFilters.audit_name = auditName;
    }
    
    if (auditType) {
      currentFilters.audit_type = auditType;
    }
    
    if (auditUser) {
      currentFilters.audit_user = auditUser;
    }
    
    if (reverifier) {
      currentFilters.reverifier = reverifier;
    }
    
    if (outcome) {
      currentFilters.outcome = outcome;
    }
    
    if (startDate) {
      currentFilters.start_date = format(startDate, 'yyyy-MM-dd');
    }
    
    if (endDate) {
      currentFilters.end_date = format(endDate, 'yyyy-MM-dd');
    }
    
    // Check if filters have actually changed
    const prevFilters = prevFiltersRef.current;
    const filtersChanged = !prevFilters ||
      prevFilters.audit_id !== currentFilters.audit_id ||
      prevFilters.audit_name !== currentFilters.audit_name ||
      prevFilters.audit_type !== currentFilters.audit_type ||
      prevFilters.audit_user !== currentFilters.audit_user ||
      prevFilters.reverifier !== currentFilters.reverifier ||
      prevFilters.outcome !== currentFilters.outcome ||
      prevFilters.start_date !== currentFilters.start_date ||
      prevFilters.end_date !== currentFilters.end_date;
    
    // Skip the first render to avoid double API calls
    if (isInitialMount.current) {
      isInitialMount.current = false;
      prevFiltersRef.current = currentFilters;
      return;
    }
    
    if (filtersChanged) {
      // Use timeout to debounce filter changes
      const timeoutId = setTimeout(() => {
        prevFiltersRef.current = currentFilters;
        onFilterChange(currentFilters);
      }, 300);
      
      // Clean up timeout on component unmount or when dependencies change
      return () => clearTimeout(timeoutId);
    }
  }, [
    auditId, 
    auditName, 
    auditType, 
    auditUser, 
    reverifier, 
    outcome, 
    startDate, 
    endDate, 
    onFilterChange
  ]);

  const handleAuditTypeChange = (event: SelectChangeEvent) => {
    setAuditType(event.target.value);
  };

  const handleOutcomeChange = (event: SelectChangeEvent) => {
    setOutcome(event.target.value);
  };

  const handleReset = () => {
    setAuditId('');
    setAuditName('');
    setAuditType('');
    setAuditUser('');
    setReverifier('');
    setOutcome('');
    setStartDate(defaultStartDate);
    setEndDate(defaultEndDate);
  };

  const toggleExpanded = () => {
    setExpanded(!expanded);
  };

  return (
    <Paper 
      elevation={1}
      sx={{ 
        mb: 3, 
        p: 2,
        borderRadius: 2,
      }}
    >
      <Box 
        sx={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: expanded ? 2 : 0,
        }}
      >
        <ButtonBase
          onClick={toggleExpanded}
          aria-expanded={expanded}
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-start',
            width: '100%',
          }}
        >
        <FilterIcon sx={{ mr: 1, color: 'primary.main' }} />
          <Typography variant="subtitle1" fontWeight={500}>
            Audit Request Report Filters
          </Typography>
        </ButtonBase>
        <Box>
          <IconButton 
            size="small" 
            onClick={toggleExpanded}
            aria-expanded={expanded}
            aria-label="toggle filters"
          >
            {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </IconButton>
        </Box>
      </Box>
      
      <Collapse in={expanded}>
        <LocalizationProvider dateAdapter={AdapterDateFns}>
          <Grid container spacing={2}>
            {/* Audit Filters */}
            <Grid item xs={12}>
              <Typography variant="subtitle2" sx={{ mt: 1, mb: 1 }}>
                Audit Information
              </Typography>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Audit Id</Typography>
              <TextField
                fullWidth
                size="small"
                margin="normal"
                id="audit-id"
                placeholder="Audit ID"
                value={auditId}
                onChange={(e) => setAuditId(e.target.value)}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Audit Name</Typography>
              <TextField
                fullWidth
                size="small"
                margin="normal"
                id="audit-name"
                placeholder="Audit Name"
                value={auditName}
                onChange={(e) => setAuditName(e.target.value)}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth size="small" margin="normal">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Audit Type</Typography>
                <Select
                  labelId="audit-type-select-label"
                  id="audit-type-select"
                  value={auditType}
                  placeholder="Audit Type"
                  onChange={handleAuditTypeChange}
                >
                  <MenuItem value="">
                    <em>All Types</em>
                  </MenuItem>
                  {auditTypes.map((type) => (
                    <MenuItem key={type.value} value={type.value}>
                      {type.label}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Audit User</Typography>
              <TextField
                fullWidth
                size="small"
                margin="normal"
                id="audit-user"
                placeholder="Audit User"
                value={auditUser}
                onChange={(e) => setAuditUser(e.target.value)}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Reverifier</Typography>
              <TextField
                fullWidth
                size="small"
                margin="normal"
                id="reverifier"
                placeholder="Reverifier"
                value={reverifier}
                onChange={(e) => setReverifier(e.target.value)}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth size="small" margin="normal">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Outcome</Typography>
                <Select
                  labelId="outcome-select-label"
                  id="outcome-select"
                  value={outcome}
                  placeholder="Outcome"
                  onChange={handleOutcomeChange}
                >
                  <MenuItem value="">
                    <em>All Outcomes</em>
                  </MenuItem>
                  {outcomes.map((item) => (
                    <MenuItem key={item.value} value={item.value}>
                      {item.label}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Start Date</Typography>
              <DatePicker
                placeholder="Start Date"
                value={startDate}
                onChange={(newValue) => setStartDate(newValue)}
                slotProps={{ 
                  textField: { 
                    fullWidth: true,
                    size: "small",
                    margin: "normal"
                  },
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>End Date</Typography>
              <DatePicker
                placeholder="End Date"
                value={endDate}
                onChange={(newValue) => setEndDate(newValue)}
                slotProps={{ 
                  textField: { 
                    fullWidth: true,
                    size: "small",
                    margin: "normal"
                  },
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
                minDate={startDate || undefined}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Box sx={{ mt: 2, display: 'flex', justifyContent: 'flex-start' }}>
                <Button
                  variant="outlined"
                  color="secondary"
                  startIcon={<RefreshIcon />}
                  onClick={handleReset}
                  size="small"
                >
                  Reset Filters
                </Button>
              </Box>
            </Grid>
          </Grid>
        </LocalizationProvider>
      </Collapse>
    </Paper>
  );
};

export default AuditRequestReportFilters;