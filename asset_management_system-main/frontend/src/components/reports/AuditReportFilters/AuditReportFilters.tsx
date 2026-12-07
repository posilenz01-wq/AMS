import React, { useState, useEffect } from 'react';
import {
  Box,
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
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { 
  FilterList as FilterIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Refresh as RefreshIcon
} from '@mui/icons-material';

// Import services for location and category data
import { AuditReportFilter } from '@/services/reportService';

import { useSearchParams } from 'react-router-dom';
import { useGetAssetCategoriesDropdownQuery } from '@/store/api/assetApi';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '../../../utils/treeUtils';
import { useDebounce } from '../../../hooks/useDebounce';

interface AuditReportFiltersProps {
  onFilterChange: (filters: AuditReportFilter) => void;
}

interface AuditType {
  value: string;
  label: string;
}

interface Category {
  id: string;
  name: string;
  parent_category: string | null;
}

interface Location {
  id: string;
  name: string;
  parent_location: string | null;
  site_name: string | null;
}

interface Outcome {
  value: string;
  label: string;
}

const AuditReportFilters: React.FC<AuditReportFiltersProps> = ({
  onFilterChange
}) => {
  // State for filter values
  const [auditId, setAuditId] = useState<string>('');
  const [auditName, setAuditName] = useState<string>('');
  const [auditType, setAuditType] = useState<string>('');
  const [auditedBy, setAuditedBy] = useState<string>('');
  const [assetCode, setAssetCode] = useState<string>('');
  const [assetName, setAssetName] = useState<string>('');
  const [categoryFilter, setCategoryFilter] = useState<string[]>([]);
  const [locationFilter, setLocationFilter] = useState<string[]>([]);
  const [outcome, setOutcome] = useState<string>('');
  
  // State for filter panel expansion
  const [expanded, setExpanded] = useState(false);
  const [, setSearchParams] = useSearchParams();

  // Dropdown state management
  const [categorySearch, setCategorySearch] = useState('');
  const [locationSearch, setLocationSearch] = useState('');

  const debouncedCategorySearch = useDebounce(categorySearch, 300);
  const debouncedLocationSearch = useDebounce(locationSearch, 300);
    
  // Audit types
  const auditTypes: AuditType[] = [
    { value: 'self', label: 'Self Audit' },
    { value: 'aided', label: 'Aided Audit' }
  ];

  // Outcome options
  const outcomes: Outcome[] = [
    { value: 'present', label: 'Present' },
    { value: 'not_present', label: 'Not Present' }
  ];

  const { data: categoriesData, isFetching: isCategoriesFetching } =
  useGetAssetCategoriesDropdownQuery({
    search: debouncedCategorySearch || '',
  });
  const { data: locationsData, isFetching: isLocationsFetching } =
  useGetLocationsDropdownQuery({
    search: debouncedLocationSearch || '',
  });

  // Process categories data
  const categoryTree = React.useMemo(() => {
    const data = categoriesData?.results || [];
    if (!data.length) return [];
      const categoriesWithParent = data.map((cat: any) => ({
      id: cat.id, name: cat.name, parent_category: cat.parent_category || null
    }));
    return transformToTreeStructure(categoriesWithParent);
  }, [categoriesData]);

  // Process locations data
  const locationTree = React.useMemo(() => {
    const data = locationsData?.results || [];
    if (!data.length) return [];
      const locationsWithParent = data.map((loc: any) => ({
      id: loc.id, name: loc.name, parent_location: loc.parent_location || null, site_name: loc.site_name || '',
    }));
    return transformToTreeStructure(locationsWithParent);
  }, [locationsData]);

  // Search handlers
  const handleCategorySearch = (value: string) => {
    setCategorySearch(value);
  };

  const handleLocationSearch = (value: string) => {
    setLocationSearch(value);
  };

  // Apply filters when any filter value changes, with debounce
  useEffect(() => {
    const params = new URLSearchParams();

    // Optional filters
    if (auditId) params.set('audit_id', auditId);
    if (auditName) params.set('audit_name', auditName);
    if (auditType) params.set('audit_type', auditType);
    if (auditedBy) params.set('audited_by', auditedBy);
    if (assetCode) params.set('asset_code', assetCode);
    if (assetName) params.set('asset_name', assetName);
    if (outcome) params.set('outcome', outcome);

    if (locationFilter.length)
      params.set('locations', locationFilter.join(','));
    
    if (categoryFilter.length)
      params.set('asset_categories', categoryFilter.join(','));

    // Update the URL search params
    setSearchParams(params, { replace: true });

    // Trigger filter change callback
    onFilterChange({
      audit_id: auditId,
      audit_name: auditName,
      audit_type: auditType,
      audited_by: auditedBy,
      asset_code: assetCode,
      asset_name: assetName,
      outcome: outcome,
      locations: locationFilter.join(','),
      asset_categories: categoryFilter.join(','),
    });

  }, [
    auditId,
    auditName,
    auditType,
    auditedBy,
    assetCode,
    assetName,
    outcome,
    locationFilter,
    categoryFilter,
    setSearchParams,
    onFilterChange,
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
    setAuditedBy('');
    setAssetCode('');
    setAssetName('');
    setCategoryFilter([]);
    setLocationFilter([]);
    setOutcome('');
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
          Audit Report Filters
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
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {/* Audit Filters */}
            <Typography variant="subtitle2" sx={{ mt: 1, mb: 1 }}>
              Audit Information
            </Typography>
            
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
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
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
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
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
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
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Audited By</Typography>
                <TextField
                  fullWidth
                  size="small"
                  margin="normal"
                  id="audited-by"
                  placeholder="Audited By"
                  value={auditedBy}
                  onChange={(e) => setAuditedBy(e.target.value)}
                />
              </Box>
            </Box>
            
            {/* Asset Filters */}
            <Typography variant="subtitle2" sx={{ mt: 1, mb: 1 }}>
              Asset Information
            </Typography>
            
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2 }}>
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Asset Code</Typography>
                <TextField
                  fullWidth
                  size="small"
                  margin="normal"
                  id="asset-code"
                  placeholder="Asset Code"
                  value={assetCode}
                  onChange={(e) => setAssetCode(e.target.value)}
                />
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Asset Name</Typography>
                <TextField
                  fullWidth
                  size="small"
                  margin="normal"
                  id="asset-name"
                  placeholder="Asset Name"
                  value={assetName}
                  onChange={(e) => setAssetName(e.target.value)}
                />
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Catgeory</Typography>
                <FormControl fullWidth size="small" margin="normal">
                  <TreeSelect
                    items={categoryTree}
                    value={categoryFilter}
                    onChange={setCategoryFilter}
                    placeholder="Select Category"
                    multiple
                    searchable
                    searchValue={categorySearch}
                    onSearchChange={handleCategorySearch}
                    isLoading={isCategoriesFetching}
                  />
                </FormControl>
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Location</Typography>
                <FormControl fullWidth size="small" margin="normal">
                  <TreeSelect
                    items={locationTree}
                    value={locationFilter}
                    onChange={(values: any[]) =>
                      setLocationFilter(values.map(v => typeof v === 'string' ? v : v.id))
                    }
                    placeholder="Select Location"
                    multiple
                    searchable
                    searchValue={locationSearch}
                    onSearchChange={handleLocationSearch}
                    isLoading={isLocationsFetching}
                  />
                </FormControl>
              </Box>
              
              <Box sx={{ flex: '1 1 300px', minWidth: '300px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Outcome</Typography>
                <FormControl fullWidth size="small" margin="normal">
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
              </Box>
            </Box>
            
            <Box sx={{ mt: 2, display: 'flex', justifyContent: 'flex-start' }}>
              <Button
                variant="outlined"
                color="primary"
                startIcon={<RefreshIcon />}
                onClick={handleReset}
                size="small"
              >
                Reset Filters
              </Button>
            </Box>
          </Box>
        </LocalizationProvider>
      </Collapse>
    </Paper>
  );
};

export default AuditReportFilters;