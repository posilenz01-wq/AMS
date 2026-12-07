import React, { useState, useEffect, useMemo } from 'react';
import { 
  Box, 
  Button,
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
import { useSearchParams } from 'react-router-dom';
import { useGetAssetCategoriesDropdownQuery } from '@/store/api/assetApi';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import { useGetDepartmentsDropdownQuery } from '@/store/api/departmentAPI';

import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '../../../utils/treeUtils';
import { useDebounce } from '../../../hooks/useDebounce';

interface ReportFiltersProps {
  onFilterChange: (filters: ReportFilterValues) => void;
}

// interface LocationResponse {
//   count: number;
//   next: string | null;
//   previous: string | null;
//   results: Array<LocationType & { location_type: string }>;
// }

export interface ReportFilterValues {
  start_date: string;
  end_date: string;
  locations?: string;
  departments?: string;
  asset_categories?: string;
}

const ReportFilters: React.FC<ReportFiltersProps> = ({
  onFilterChange
}) => {
  // Default date range: last 3 months to today
  const defaultStartDate = subMonths(new Date(), 3);
  const defaultEndDate = new Date();

  // State for filter values
  const [startDate, setStartDate] = useState<Date | null>(defaultStartDate);
  const [endDate, setEndDate] = useState<Date | null>(defaultEndDate);
  
  // State for filter panel expansion
  const [expanded, setExpanded] = useState(false);
  
  // State for location and department data
  const [categoryFilter, setCategoryFilter] = useState<string[]>([]);
  const [locationFilter, setLocationFilter] = useState<string[]>([]);
  const [departmentFilter, setDepartmentFilter] = useState<string[]>([]);
  // const [locations, setLocations] = useState<Location[]>([]);
  const [, setSearchParams] = useSearchParams();

  // Dropdown state management
  const [categoryState, setCategoryState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const [locationState, setLocationState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [departmentState, setDepartmentState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const debouncedCategorySearch = useDebounce(categoryState?.search || '', 300);
  const debouncedLocationSearch = useDebounce(locationState?.search || '', 300);
  const debouncedDepartmentSearch = useDebounce(departmentState?.search || '', 300);
 
  const { data: categoriesData, isFetching: isCategoriesFetching } =
    useGetAssetCategoriesDropdownQuery({
      search: debouncedCategorySearch,
    });
  const { data: locationsData, isFetching: isLocationsFetching } =
    useGetLocationsDropdownQuery({
      search: debouncedLocationSearch,
    });
  const { data: departmentsData, isLoading: isDepartmentsLoading, isFetching: isDepartmentsFetching } =
    useGetDepartmentsDropdownQuery({
      dropdown: true,
      page: departmentState.page,
      limit: 25,
      search: debouncedDepartmentSearch,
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

  // Process departments data
  const departmentOptions = React.useMemo(() => {
    return departmentState.data.map((dept: any) => ({ label: dept.name, value: dept.id }));
  }, [departmentState.data]);


  // Department pagination
  useEffect(() => {
    if (departmentsData?.results) {
      setDepartmentState(prev => ({
        ...prev,
        data: prev.page === 1 ? departmentsData.results : [...prev.data, ...departmentsData.results],
        hasMore: !!departmentsData.next
      }));
    }
  }, [departmentsData]);

  // Search handlers
  const handleCategorySearch = (value: string) => setCategorySearch(value);

  const handleLocationSearch = (value: string) => setLocationSearch(value);

  const handleDepartmentSearch = (value: string) => {
    setDepartmentState(prev => ({
      ...prev,
      search: value,
      page: 1,
      data: [],        
      hasMore: true    
    }));
  };

  const handleDepartmentScrollEnd = () => {
    if (departmentState.hasMore && !isDepartmentsFetching) {
      setDepartmentState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  // Apply filters when any filter value changes, with debounce
  const formattedStart = useMemo(
    () => (startDate ? format(startDate, 'yyyy-MM-dd') : ''),
    [startDate]
  );

  const formattedEnd = useMemo(
    () => (endDate ? format(endDate, 'yyyy-MM-dd') : ''),
    [endDate]
  );

  useEffect(() => {
    if (!formattedStart || !formattedEnd) return;

    const filters = {
      start_date: formattedStart,
      end_date: formattedEnd,
      locations: locationFilter.join(','),
      departments: departmentFilter.join(','),
      asset_categories: categoryFilter.join(','),
    };

    const params = new URLSearchParams();

    Object.entries(filters).forEach(([key, value]) => {
      if (value) params.set(key, value);
    });

    setSearchParams(params);
    onFilterChange(filters);

  }, [
    formattedStart,
    formattedEnd,
    locationFilter,
    categoryFilter,
    departmentFilter,
    setSearchParams
  ]);

  const handleReset = () => {
    setStartDate(defaultStartDate);
    setEndDate(defaultEndDate);
    setLocationFilter([]);
    setDepartmentFilter([]);
    setCategoryFilter([]);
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
          <Box
            sx={{
              display: 'flex',
              gap: 2,
              flexWrap: 'wrap',
              mb: 3,
              alignItems: 'flex-start',
            }}
          >
            <Box sx={{ minWidth: 200 }}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Start Date</Typography>
              <DatePicker
                placeholder="Start Date"
                value={startDate}
                onChange={(newValue) => setStartDate(newValue)}
                slotProps={{ 
                  textField: { 
                    fullWidth: true,
                    size: "small",
                  },
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
              />
            </Box>
            <Box sx={{ minWidth: 200 }}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>End Date</Typography>
              <DatePicker
                placeholder="End Date"
                value={endDate}
                onChange={(newValue) => setEndDate(newValue)}
                slotProps={{ 
                  textField: { 
                    fullWidth: true,
                    size: "small",
                  },
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
                minDate={startDate || undefined}
              />
            </Box>
            <Box sx={{ minWidth: 200 }}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Location</Typography>
              <TreeSelect
                label="Location"
                items={locationTree}
                value={locationFilter}
                onChange={(values: any[]) =>
                  setLocationFilter(values.map(v => typeof v === 'string' ? v : v.id))
                }
                placeholder="Select Location"
                multiple
                searchable
                searchValue={locationState.search}
                onSearchChange={handleLocationSearch}
                isLoading={isLocationsFetching}
              />
            </Box>
            <Box sx={{ minWidth: 200 }}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Department
              </Typography>
              <AutoCompleteSelect
                fullwidth
                options={departmentOptions}
                value={departmentFilter}
                loading={isDepartmentsLoading || isDepartmentsFetching}
                placeholder="Select Department"
                multiple
                searchable
                searchValue={departmentState.search}
                onSearchChange={handleDepartmentSearch}
                onChange={(value) => setDepartmentFilter(value as string[])}
                onScrollEnd={handleDepartmentScrollEnd}
              />
            </Box>
            <Box sx={{ minWidth: 200 }}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>Category</Typography>
              <TreeSelect
                label="Category"
                items={categoryTree}
                value={categoryFilter}
                onChange={setCategoryFilter}
                placeholder="Select Category"
                multiple
                searchable
                searchValue={categoryState.search}
                onSearchChange={handleCategorySearch}
                isLoading={isCategoriesFetching}
              />
            </Box>
            <Box sx={{ minWidth: 200, display: 'flex', flexDirection: 'column', gap: 0.5 }}>
              <Typography variant="caption" sx={{ fontWeight: 500, visibility: 'hidden' }}>
                Reset
              </Typography>
              <Button
                variant="outlined"
                color="primary"
                startIcon={<RefreshIcon />}
                onClick={handleReset}
                size="small"
                sx={{ alignSelf: 'flex-end' }} // or 'center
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

export default ReportFilters;
