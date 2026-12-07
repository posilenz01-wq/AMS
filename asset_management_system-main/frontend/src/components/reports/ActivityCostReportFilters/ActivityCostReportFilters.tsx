import React, { useState, useEffect, useMemo } from 'react';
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

// Import services for data
import axios from '@/config/axiosConfig';
import { ApiEndpoints } from '@/services/ApiUrls';
import { ActivityCostReportFilter } from '@/services/reportService';
import { useDebounce } from '../../../hooks/useDebounce';
import { useGetActivityTypesDropdownQuery } from '../../../store/api/scheduleApi';
import { useGetAssetsDropdownQuery } from '../../../store/api/assetApi';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';

interface ActivityCostReportFiltersProps {
  onFilterChange: (filters: ActivityCostReportFilter) => void;
}

interface Asset {
  id: string;
  asset_name: string;
}

interface Schedule {
  id: string;
  name: string;
}

interface ActivityType {
  id: string;
  name: string;
}

const ActivityCostReportFilters: React.FC<ActivityCostReportFiltersProps> = ({
  onFilterChange
}) => {
  // Add a ref to track initial mount
  const isInitialMount = React.useRef(true);
  // Default date range: last 3 months to today
  const defaultStartDate = subMonths(new Date(), 3);
  const defaultEndDate = new Date();

  // State for filter values
  const [scheduleId, setScheduleId] = useState<string>('');
  const [scheduleName, setScheduleName] = useState<string>('');
  const [activityId, setActivityId] = useState<string>('');
  const [activityTypeId, setActivityTypeId] = useState<string>('');
  const [assetId, setAssetId] = useState<string>('');
  const [assetName, setAssetName] = useState<string>('');
  const [completionDateStart, setCompletionDateStart] = useState<Date | null>(defaultStartDate);
  const [completionDateEnd, setCompletionDateEnd] = useState<Date | null>(defaultEndDate);
  
  // State for filter panel expansion
  const [expanded, setExpanded] = useState(false);
  
  // State for data
  const [assets, setAssets] = useState<Asset[]>([]);
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [activityTypes, setActivityTypes] = useState<ActivityType[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const [activityTypeState, setActivityTypeState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const [assetState, setAssetState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const debouncedActivityTypeSearch = useDebounce(activityTypeState.search, 300);
  const debouncedAssetSearch = useDebounce(assetState.search, 300);

  const {
    data: activityTypeData,
    isLoading: isLoadingActivityTypes,
    isFetching: isActivityTypeFetching
  } = useGetActivityTypesDropdownQuery({ 
    page: activityTypeState.page, 
    dropdown: true,
    limit: 25, 
    search: debouncedActivityTypeSearch || undefined
  });

  const {
    data: assetData,
    isLoading: isLoadingAssets,
    isFetching: isAssetFetching
  } = useGetAssetsDropdownQuery({ 
    page: assetState.page, 
    dropdown: true,
    limit: 25, 
    search: debouncedAssetSearch || undefined
  });

  const activityTypeOptions = useMemo(() => {
    return activityTypeState.data.map((item: any) => ({
      label: item.name || 'Unknown Activity Type',
      value: item.id,
    }));
  }, [activityTypeState.data]);

  const assetOptions = useMemo(() => {
    return assetState.data.map((item: any) => ({
      label: item.asset_name || 'Unknown Asset',
      value: item.id,
    }));
  }, [assetState.data]);

  useEffect(() => {
    if (!activityTypeData) return;

    setActivityTypeState((prev) => {
      const merged =
        prev.page === 1
          ? [...activityTypeData]
          : [...prev.data, ...activityTypeData];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: activityTypeData.length === 25, // since limit = 25
      };
    });
  }, [activityTypeData]);

  useEffect(() => {
    if (!assetData?.results) return;

    setAssetState((prev) => {
      const merged =
        prev.page === 1
          ? [...assetData.results]
          : [...prev.data, ...assetData.results];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: !!assetData.next,
      };
    });
  }, [assetData]);

  const handleActivityTypeSearch = (value: string) => {
    setActivityTypeState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleAssetSearch = (value: string) => {
    setAssetState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleActivityTypeScrollEnd = () => {
    if (activityTypeState.hasMore && !isLoadingActivityTypes && !isActivityTypeFetching) {
      setActivityTypeState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  const handleAssetScrollEnd = () => {
    if (assetState.hasMore && !isLoadingAssets && !isAssetFetching) {
      setAssetState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  // Fetch data on component mount
  useEffect(() => {
    const fetchFilterData = async () => {
      setIsLoading(true);
      try {
        // Fetch schedules
        const schedulesResponse = await axios.get(`${ApiEndpoints.schedule.activities.list}`);
        setSchedules(schedulesResponse.data.results || []);
        
      } catch (error) {
        console.error('Error fetching filter data:', error);
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchFilterData();
  }, []);

  // Use a ref to store previous filter values to avoid unnecessary updates
  const prevFiltersRef = React.useRef<ActivityCostReportFilter | null>(null);
  
  // Apply filters when any filter value changes, with debounce
  useEffect(() => {
    // Create current filters object
    const currentFilters: ActivityCostReportFilter = {};
    
    if (scheduleId) {
      currentFilters.schedule_id = scheduleId;
    }
    
    if (scheduleName) {
      currentFilters.schedule_name = scheduleName;
    }
    
    if (activityId) {
      currentFilters.activity_id = activityId;
    }
    
    if (activityTypeId) {
      currentFilters.activity_type_id = activityTypeId;
    }
    
    if (assetId) {
      currentFilters.asset_id = assetId;
    }
    
    if (assetName) {
      currentFilters.asset_name = assetName;
    }
    
    if (completionDateStart) {
      currentFilters.completion_date_start = format(completionDateStart, 'yyyy-MM-dd');
    }
    
    if (completionDateEnd) {
      currentFilters.completion_date_end = format(completionDateEnd, 'yyyy-MM-dd');
    }
    
    // Check if filters have actually changed
    const prevFilters = prevFiltersRef.current;
    const filtersChanged = !prevFilters ||
      prevFilters.schedule_id !== currentFilters.schedule_id ||
      prevFilters.schedule_name !== currentFilters.schedule_name ||
      prevFilters.activity_id !== currentFilters.activity_id ||
      prevFilters.activity_type_id !== currentFilters.activity_type_id ||
      prevFilters.asset_id !== currentFilters.asset_id ||
      prevFilters.asset_name !== currentFilters.asset_name ||
      prevFilters.completion_date_start !== currentFilters.completion_date_start ||
      prevFilters.completion_date_end !== currentFilters.completion_date_end;
    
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
    scheduleId, 
    scheduleName, 
    activityId, 
    activityTypeId, 
    assetId, 
    assetName, 
    completionDateStart, 
    completionDateEnd, 
    onFilterChange
  ]);

  const handleAssetChange = (event: SelectChangeEvent) => {
    setAssetId(event.target.value);
  };

  const handleScheduleChange = (event: SelectChangeEvent) => {
    setScheduleId(event.target.value);
  };

  const handleActivityTypeChange = (event: SelectChangeEvent) => {
    setActivityTypeId(event.target.value);
  };

  const handleReset = () => {
    setScheduleId('');
    setScheduleName('');
    setActivityId('');
    setActivityTypeId('');
    setAssetId('');
    setAssetName('');
    setCompletionDateStart(defaultStartDate);
    setCompletionDateEnd(defaultEndDate);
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
            Report Filters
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
            {/* Schedule Filters */}
            <Grid item xs={12}>
              <Typography variant="subtitle2" sx={{ mt: 1, mb: 1 }}>
                Schedule Information
              </Typography>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <FormControl fullWidth size="small" margin="normal">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Schedule</Typography>
                <Select
                  labelId="schedule-select-label"
                  id="schedule-select"
                  value={scheduleId}
                  placeholder="Schedule"
                  onChange={handleScheduleChange}
                  disabled={isLoading}
                >
                  <MenuItem value="">
                    <em>All Schedules</em>
                  </MenuItem>
                  {schedules.map((schedule) => (
                    <MenuItem key={schedule.id} value={schedule.id}>
                      {schedule.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Schedule Name</Typography>
              <TextField
                fullWidth
                size="small"
                margin="normal"
                id="schedule-name"
                placeholder="Schedule Name"
                value={scheduleName}
                onChange={(e) => setScheduleName(e.target.value)}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Activity ID</Typography>
              <TextField
                fullWidth
                size="small"
                margin="normal"
                id="activity-id"
                placeholder="Activity ID"
                value={activityId}
                onChange={(e) => setActivityId(e.target.value)}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3} sx={{ width: '250px' }}>
              <FormControl fullWidth size="small" margin="normal">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Activity Type</Typography>
                <AutoCompleteSelect
                  fullwidth
                  options={activityTypeOptions}
                  loading={isLoadingActivityTypes || isActivityTypeFetching}
                  searchable
                  searchValue={activityTypeState.search}
                  onSearchChange={handleActivityTypeSearch}
                  value={activityTypeId || ''}
                  onChange={(value) => setActivityTypeId(value as string)}
                  onScrollEnd={handleActivityTypeScrollEnd}
                  placeholder="Activity Type"
                />
              </FormControl>
            </Grid>
          </Grid>

          {/* Divider */}
          <Grid item xs={12}>
            <Box
              sx={{
                borderBottom: '1px solid',
                borderColor: 'divider',
                mt: 1,
                mb: 3
              }}
            />
          </Grid>

          <Grid container spacing={2}>
            {/* Asset Filters */}
            <Grid item xs={12}>
              <Typography variant="subtitle2" sx={{ mt: 1, mb: 1 }}>
                Asset Information
              </Typography>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3} sx={{ width: '250px' }}>
              <FormControl fullWidth size="small" margin="normal">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Asset</Typography>
                <AutoCompleteSelect
                  fullwidth
                  options={assetOptions}
                  loading={isLoadingAssets || isAssetFetching}
                  searchable
                  searchValue={assetState.search}
                  onSearchChange={handleAssetSearch}
                  value={assetId}
                  onChange={(value) => setAsset(value as string)}
                  onScrollEnd={handleAssetScrollEnd}
                  placeholder="Asset"
                />
              </FormControl>
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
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
            </Grid>
            
            <Grid item xs={12} sm={3} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Completion Date Start</Typography>
              <DatePicker
                placeholder="Completion Date Start"
                value={completionDateStart}
                onChange={(newValue) => setCompletionDateStart(newValue)}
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
            
            <Grid item xs={12} sm={3} md={3}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Completion Date End</Typography>
              <DatePicker
                placeholder="Completion Date End"
                value={completionDateEnd}
                onChange={(newValue) => setCompletionDateEnd(newValue)}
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
                minDate={completionDateStart || undefined}
              />
            </Grid>
            
            <Grid item xs={12} sm={6} md={3}>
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
            </Grid>
          </Grid>
        </LocalizationProvider>
      </Collapse>
    </Paper>
  );
};

export default ActivityCostReportFilters;