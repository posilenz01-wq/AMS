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
import { ActivitySLAReportFilter } from '@/services/reportService';
import { useDebounce } from '../../../hooks/useDebounce';
import { useGetActivityTypesDropdownQuery } from '../../../store/api/scheduleApi';
import { useGetAssetsDropdownQuery } from '../../../store/api/assetApi';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';

interface ActivitySLAReportFiltersProps {
  onFilterChange: (filters: ActivitySLAReportFilter) => void;
}

interface Schedule {
  id: string;
  name: string;
}

const ActivitySLAReportFilters: React.FC<ActivitySLAReportFiltersProps> = ({
  onFilterChange
}) => {
  // Add a ref to track initial mount
  const isInitialMount = React.useRef(true);
  // Default date range: last 3 months to today
  const defaultStartDate = subMonths(new Date(), 3);
  const defaultEndDate = new Date();

  // State for filter values
  const [asset, setAsset] = useState<string>('');
  const [scheduleId, setScheduleId] = useState<string>('');
  const [activityId, setActivityId] = useState<string>('');
  const [activityType, setActivityType] = useState<string>('');
  const [assetId, setAssetId] = useState<string>('');
  const [startDate, setStartDate] = useState<Date | null>(defaultStartDate);
  const [endDate, setEndDate] = useState<Date | null>(defaultEndDate);
  
  // State for filter panel expansion
  const [expanded, setExpanded] = useState(false);
  
  // State for data
  const [schedules, setSchedules] = useState<Schedule[]>([]);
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
  const prevFiltersRef = React.useRef<ActivitySLAReportFilter | null>(null);
  
  // Apply filters when any filter value changes, with debounce
  useEffect(() => {
    // Create current filters object
    const currentFilters: ActivitySLAReportFilter = {};
    
    if (scheduleId) {
      currentFilters.schedule_id = scheduleId;
    }
    
    if (activityId) {
      currentFilters.activity_id = activityId;
    }
    
    if (activityType) {
      currentFilters.activity_type = activityType;
    }
    
    if (assetId) {
      currentFilters.asset_id = assetId;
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
      prevFilters.schedule_id !== currentFilters.schedule_id ||
      prevFilters.activity_id !== currentFilters.activity_id ||
      prevFilters.activity_type !== currentFilters.activity_type ||
      prevFilters.asset_id !== currentFilters.asset_id ||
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
    scheduleId, 
    activityId, 
    activityType, 
    assetId, 
    startDate, 
    endDate, 
    onFilterChange
  ]);

  const handleAssetChange = (event: SelectChangeEvent) => {
    setAssetId(event.target.value);
  };

  const handleScheduleChange = (event: SelectChangeEvent) => {
    setScheduleId(event.target.value);
  };

  const handleActivityTypeChange = (event: SelectChangeEvent) => {
    setActivityType(event.target.value);
  };

  const handleReset = () => {
    setScheduleId('');
    setActivityId('');
    setActivityType('');
    setAssetId('');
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
          <Grid container spacing={6}>
              {/* Schedule Information */}
              <Grid item xs={12}>
                <Typography variant="subtitle1" fontWeight={600} sx={{ mt: 1 }}>
                  Schedule Information
                </Typography>
              </Grid>

              <Grid item xs={12} sm={6} md={3}>
                <FormControl fullWidth size="small">
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Schedule</Typography>
                  <Select
                    labelId="schedule-select-label"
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
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Activity ID</Typography>
                <TextField
                  fullWidth
                  size="small"
                  placeholder="Activity ID"
                  value={activityId}
                  onChange={(e) => setActivityId(e.target.value)}
                />
              </Grid>

              <Grid item xs={12} sm={12} md={12} sx={{ width: '250px' }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Activity Type</Typography>
                <AutoCompleteSelect
                  fullwidth
                  options={activityTypeOptions}
                  loading={isLoadingActivityTypes || isActivityTypeFetching}
                  placeholder="Select Activity Type"
                  searchable
                  searchValue={activityTypeState.search}
                  onSearchChange={handleActivityTypeSearch}
                  value={activityType || ''}
                  onChange={(value) => setActivityType(value as string)}
                  onScrollEnd={handleActivityTypeScrollEnd}
                />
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

            {/* Asset Information */}
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <Typography variant="subtitle1" fontWeight={600}>
                  Asset Information
                </Typography>
              </Grid>

              <Grid item xs={12} sm={12} md={12} sx={{ width: '250px' }}>
                <FormControl fullWidth size="small">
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
                    placeholder="Select Asset"
                  />
                </FormControl>
              </Grid>

              <Grid item xs={12} sm={12} md={12}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Start Date</Typography>
                <DatePicker
                  placeholder="Start Date"
                  value={startDate}
                  onChange={(newValue) => setStartDate(newValue)}
                  slotProps={{
                    textField: { fullWidth: true, size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                />
              </Grid>

              <Grid item xs={12} sm={12} md={12}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>End Date</Typography>
                <DatePicker
                  placeholder="End Date"
                  value={endDate}
                  onChange={(newValue) => setEndDate(newValue)}
                  minDate={startDate || undefined}
                  slotProps={{
                    textField: { fullWidth: true, size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                />
              </Grid>

              <Grid item xs={12} sm={6} md={3}>
                <Button
                  variant="outlined"
                  startIcon={<RefreshIcon />}
                  onClick={handleReset}
                  fullWidth
                  sx={{ height: 40 }}
                >
                  Reset Filters
                </Button>
              </Grid>
            </Grid>
        </LocalizationProvider>
      </Collapse>
    </Paper>
  );
};

export default ActivitySLAReportFilters;
