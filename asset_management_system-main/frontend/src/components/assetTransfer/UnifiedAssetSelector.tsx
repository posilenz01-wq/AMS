import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  CircularProgress,
  IconButton,
  InputAdornment,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { Search as SearchIcon, Clear as ClearIcon } from '@mui/icons-material';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '@/utils/treeUtils';
import assetService from '../../services/assetService';
import { ApiEndpoints } from '../../services/ApiUrls';
import {
  addSelectedAsset,
  clearSelectedAssets,
  removeSelectedAsset,
  selectSelectedAssets,
} from '../../store/slices/assetTransferSlice';
import { AppDispatch } from '../../store/store';
import { useGetAssetCategoriesDropdownQuery } from '@/store/api/assetApi';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import { useGetDepartmentsDropdownQuery } from '../../store/api/departmentAPI';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { useDebounce } from '@/hooks/useDebounce';
import { Asset } from '@/store/api/assetApi';

interface PaginatedAssetResponse {
  results: Asset[];
  count: number;
  next?: string | null;
  previous?: string | null;
}

interface FormattedAsset {
  id: string;
  code: string;
  name: string;
  category: string;
  location: string;
  department?: string;
  custodian?: string;
  purchase_value: string;
  serial_number: string;
  asset_tag: string;
  asset_category_detail?: { id: string; name: string };
  location_detail?: { id: string; name: string };
  department_detail?: { id: string; name: string };
  assigned_to_detail?: { id: string; name: string } | null;
  location_tree?: any;
}

interface UnifiedAssetSelectorProps {
  mode: 'single' | 'bulk';
  selectedAssets?: Asset[];
  onAssetSelect?: (assets: Asset[]) => void;
  filters?: {
    categoryId?: string[];
    locationId?: string[];
    departmentId?: string[];
  };
  onClearFilters?: () => void;
  // When true, excludes assets already mid-transfer, mid-disposal, or on an
  // open movement-tracked activity from the results - for the asset
  // transfer creation flow specifically. Other UnifiedAssetSelector
  // consumers (e.g. audit request creation) leave this off and keep
  // seeing every asset.
  excludeEngagedAssets?: boolean;
}

const UnifiedAssetSelector: React.FC<UnifiedAssetSelectorProps> = ({
  mode,
  selectedAssets: externalSelectedAssets,
  onAssetSelect: externalOnAssetSelect,
  filters: externalFilters,
  onClearFilters: externalOnClearFilters,
  excludeEngagedAssets = false,
}) => {
  const dispatch = useDispatch<AppDispatch>();

  // Use Redux state for bulk mode, props for single mode
  const reduxSelectedAssets = useSelector(selectSelectedAssets);
  const selectedAssets = externalSelectedAssets || (mode === 'bulk' ? reduxSelectedAssets : []);

  // Local state for assets and pagination
  const [searchResults, setSearchResults] = useState<FormattedAsset[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string[]>([]);
  const [locationFilter, setLocationFilter] = useState<string[]>([]);
  const [departmentFilter, setDepartmentFilter] = useState<string[]>([]);
  const [appliedFilters, setAppliedFilters] = useState({
    categoryId: [] as string[],
    locationId: [] as string[],
    departmentId: [] as string[]
  });

  const debouncedSearchQuery = useDebounce(searchQuery, 500);

  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [totalCount, setTotalCount] = useState(0);
  // Dropdown state management
  const [categorySearch, setCategorySearch] = useState('');
  const [locationSearch, setLocationSearch] = useState('');
  const [departmentState, setDepartmentState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  
  // Debounced search values
  const debouncedCategorySearch = useDebounce(categorySearch, 300);
  const debouncedLocationSearch = useDebounce(locationSearch, 300);
  const debouncedDepartmentSearch = useDebounce(departmentState.search, 300);
  
  const { data: categoriesData, isFetching: isCategoriesFetching } =
    useGetAssetCategoriesDropdownQuery({
      search: debouncedCategorySearch,
    });
  const { data: locationsData, isFetching: isLocationsFetching } =
    useGetLocationsDropdownQuery({
      search: debouncedLocationSearch,
    });
  const { data: departmentsData, isFetching: isDepartmentsFetching } =
    useGetDepartmentsDropdownQuery({
      dropdown: true,
      page: departmentState.page,
      limit: 25,
      search: debouncedDepartmentSearch,
    });

  // Process categories data
  const categoryTree = useMemo(() => {
    const data = categoriesData?.results || [];
    if (!data.length) return [];
    const categoriesWithParent = data.map((cat: any) => ({
      id: cat.id, name: cat.name, parent_category: cat.parent_category || null
    }));
    return transformToTreeStructure(categoriesWithParent);
  }, [categoriesData]);

  // Process locations data
  const locationTree = useMemo(() => {
    const data = locationsData?.results || [];
    if (!data.length) return [];
    const locationsWithParent = data.map((loc: any) => ({
      id: loc.id, name: loc.name, parent_location: loc.parent_location || null, site_name: loc.site_name || '',
    }));
    return transformToTreeStructure(locationsWithParent);
  }, [locationsData]);

  // Process departments data
  const departmentOptions = useMemo(() => {
    return departmentState.data.map((dept: any) => ({
      label: `${dept.name}${dept.department_code ? ` (${dept.department_code})` : ''}`,
      value: dept.id,
    }));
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
  const handleCategorySearch = (value: string) => {
    setCategorySearch(value);
  };

  const handleLocationSearch = (value: string) => {
    setLocationSearch(value);
  };

  const handleDepartmentSearch = (value: string) => {
    setDepartmentState(prev => ({ ...prev, search: value, page: 1, data: [] }));
  };

  // Use external filters if provided (for single mode), otherwise use internal filters
  const effectiveFilters = externalFilters || appliedFilters;

  // Fetch assets with pagination
  const fetchAssets = useCallback(
    async (pageNo: number) => {
      setLoading(true);
      setError(null);

      try {
        const response = await assetService.getAssets({
          search: debouncedSearchQuery.trim().length >= 3 ? debouncedSearchQuery.trim() : undefined,
          categoryId: effectiveFilters.categoryId?.length ? effectiveFilters.categoryId : undefined,
          locationId: effectiveFilters.locationId?.length ? effectiveFilters.locationId : undefined,
          departmentId: effectiveFilters.departmentId?.length ? effectiveFilters.departmentId : undefined,
          page: pageNo + 1,
          limit: rowsPerPage,
          endpoint: excludeEngagedAssets ? ApiEndpoints.assets.transferSelection : undefined,
        }) as unknown as Asset[] | PaginatedAssetResponse;

        let assets: Asset[] = [];
        let count = 0;

        if ('results' in response && response.results) {
          assets = Array.isArray(response.results) ? response.results : [];
          count = response.count || assets.length;
        } else if (Array.isArray(response)) {
          assets = response;
          count = assets.length;
        } else {
          console.warn('Unexpected API response format', response);
          assets = [];
          count = 0;
        }

        const formatted: FormattedAsset[] = assets.map((asset: any) => ({
          id: asset.id,
          code: asset.asset_tag || asset.serial_number || '',
          name: asset.asset_name || '',
          category: asset.asset_category_detail?.name || '',
          location: asset.location_detail?.name || '',
          department: asset.department_detail?.name,
          custodian: asset.assigned_to_detail?.name,
          purchase_value: asset.purchase_value,
          serial_number: asset.serial_number,
          asset_tag: asset.asset_tag,
          asset_category_detail: asset.asset_category_detail,
          location_detail: asset.location_detail,
          department_detail: asset.department_detail,
          assigned_to_detail: asset.assigned_to_detail,
          location_tree: asset.location_tree,
        }));

        setSearchResults(formatted);
        setTotalCount(count);
      } catch (err) {
        setError('Failed to load assets');
        console.error('Error fetching assets:', err);
      } finally {
        setLoading(false);
      }
    },
    [debouncedSearchQuery, effectiveFilters, rowsPerPage, excludeEngagedAssets]
  );

  // Load assets when search/filter changes
  useEffect(() => {
    setPage(0);
    fetchAssets(0);
  }, [debouncedSearchQuery, effectiveFilters, rowsPerPage, fetchAssets]);

  // Load assets when page changes
  useEffect(() => {
    if (page > 0) {
      fetchAssets(page);
    }
  }, [page, fetchAssets]);

  const handleApplyFilters = () => {
    const cleanedCategories = Array.isArray(categoryFilter)
      ? categoryFilter.filter(Boolean)
      : categoryFilter
      ? [categoryFilter]
      : [];

    const cleanedLocations = Array.isArray(locationFilter)
      ? locationFilter.filter(Boolean)
      : locationFilter
      ? [locationFilter]
      : [];

    setAppliedFilters({
      categoryId: cleanedCategories,
      locationId: cleanedLocations,
      departmentId: departmentFilter
    });
    setPage(0);
  };

  const handleClearFilters = () => {
    setCategoryFilter([]);
    setLocationFilter([]);
    setDepartmentFilter([]);
    setAppliedFilters({
      categoryId: [],
      locationId: [],
      departmentId: []
    });
    setPage(0);
    externalOnClearFilters?.();
  };

  const handleClearSearch = () => {
    setSearchQuery('');
    setPage(0);
  };

  const handlePageChange = (_event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  // Check if asset is selectable based on context
  const isAssetSelectable = (asset: FormattedAsset) => {
    // All assets are selectable regardless of department assignment
    return true;
  };

  const handleSelectAll = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (mode === 'single') return; // Single mode doesn't support select all
    
    const checked = event.target.checked;

    if (checked) {
      // Select all selectable assets from current page that aren't already selected
      const assetsToAdd: Asset[] = [];
      
      searchResults.forEach((asset: FormattedAsset) => {
        if (
          isAssetSelectable(asset) &&
          !selectedAssets.some((selected: any) => selected.id === asset.id)
        ) {
          const assetData = {
            id: asset.id,
            asset_name: asset.name,
            asset_tag: asset.asset_tag,
            serial_number: asset.serial_number,
            purchase_value: asset.purchase_value,
            asset_category_detail: asset.asset_category_detail,
            location_detail: asset.location_detail,
            department_detail: asset.department_detail,
            assigned_to_detail: asset.assigned_to_detail,
          } as Asset;
          assetsToAdd.push(assetData);
        }
      });

      if (externalOnAssetSelect) {
        const newAssets = [...selectedAssets, ...assetsToAdd];
        externalOnAssetSelect(newAssets as any);
      } else if (mode === 'bulk') {
        assetsToAdd.forEach(asset => dispatch(addSelectedAsset(asset as any)));
      }
    } else {
      // Deselect all assets from current page
      const assetIdsToRemove = searchResults
        .filter(asset => isAssetSelectable(asset))
        .map(asset => asset.id);

      if (externalOnAssetSelect) {
        const filteredAssets = selectedAssets.filter((selected: any) =>
          !assetIdsToRemove.includes(selected.id)
        );
        externalOnAssetSelect(filteredAssets as any);
      } else if (mode === 'bulk') {
        assetIdsToRemove.forEach(assetId => dispatch(removeSelectedAsset(assetId)));
      }
    }
  };

  const handleSelectAsset = (
    event: React.ChangeEvent<HTMLInputElement>,
    asset: FormattedAsset
  ) => {
    if (!isAssetSelectable(asset)) {
      event.preventDefault();
      return;
    }

    const assetData = {
      id: asset.id,
      asset_name: asset.name,
      asset_tag: asset.asset_tag,
      serial_number: asset.serial_number,
      purchase_value: asset.purchase_value,
      asset_category_detail: asset.asset_category_detail,
      location_detail: asset.location_detail,
      department_detail: asset.department_detail,
      assigned_to_detail: asset.assigned_to_detail,
    } as Asset;

    if (event.target.checked) {
      if (externalOnAssetSelect) {
        if (mode === 'single') {
          externalOnAssetSelect([assetData] as any);
        } else {
          externalOnAssetSelect([...selectedAssets, assetData] as any);
        }
      } else if (mode === 'bulk') {
        dispatch(addSelectedAsset(assetData as any));
      }
    } else {
      if (externalOnAssetSelect) {
        externalOnAssetSelect(selectedAssets.filter((a: any) => a.id !== asset.id) as any);
      } else if (mode === 'bulk') {
        dispatch(removeSelectedAsset(asset.id));
      }
    }
  };

  const isAssetSelected = (assetId: string) => {
    return selectedAssets.some((asset: any) => asset.id === assetId);
  };

  const handleClearSelection = () => {
    if (mode === 'single') {
      externalOnAssetSelect?.([]);
    } else if (mode === 'bulk') {
      dispatch(clearSelectedAssets());
    }
    // Don't need to manually set selectAll state - it will be calculated from areAllSelected
  };

  const areAllSelected =
    searchResults.length > 0 &&
    searchResults.filter(asset => isAssetSelectable(asset)).every((asset: FormattedAsset) => isAssetSelected(asset.id));

  const someSelected =
    searchResults.length > 0 &&
    searchResults.filter(asset => isAssetSelectable(asset)).some((asset: FormattedAsset) => isAssetSelected(asset.id));

  const hasFilterValues = categoryFilter.length > 0 || locationFilter.length > 0 || departmentFilter.length > 0;
  const hasAppliedFilters = effectiveFilters.categoryId?.length || effectiveFilters.locationId?.length || effectiveFilters.departmentId?.length;


  return (
    <Box>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          {mode === 'single' ? 'Select Asset' : 'Select Assets for Bulk Audit'}
        </Typography>
        <Typography variant="body2" color="text.secondary" gutterBottom>
          {mode === 'single'
            ? 'Search for an Asset for the Audit Request.'
            : 'Search for assets and select the ones you want to Audit Request. You can select multiple assets for Bulk Audit.'
          }
        </Typography>
        
      </Box>

      {/* Filters - only show if not using external filters */}
      {!externalFilters && (
        <Box
          sx={{
            mb: 2,
            display: 'flex',
            flexWrap: 'wrap',
            gap: 2,
            alignItems: 'flex-start',
          }}
        >
          <Box sx={{ minWidth: 200, flex: 1 }}>
            <Typography variant="caption" gutterBottom>
              Category
            </Typography>
            <TreeSelect
              label="Category"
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
          </Box>

          <Box sx={{ minWidth: 200, flex: 1 }}>
            <Typography variant="caption" gutterBottom>
              Location
            </Typography>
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
              searchValue={locationSearch}
              onSearchChange={handleLocationSearch}
              isLoading={isLocationsFetching}
            />
          </Box>

          <Box sx={{ minWidth: 200, flex: 1 }}>
            <Typography variant="caption" gutterBottom>
              Department
            </Typography>
            <AutoCompleteSelect
              fullwidth
              options={departmentOptions}
              value={departmentFilter}
              onChange={(value) => setDepartmentFilter(value as string[])}
              placeholder="Select Department"
              multiple
              searchable
              searchValue={departmentState.search}
              onSearchChange={(value) => handleDepartmentSearch(value || '')}
              onScrollEnd={() =>
                departmentState.hasMore &&
                !isDepartmentsFetching &&
                setDepartmentState((prev) => ({
                  ...prev,
                  page: prev.page + 1,
                }))
              }
              loading={isDepartmentsFetching}
              sx={{
                '& .MuiOutlinedInput-notchedOutline': {
                  border: 'none',
                },
              }}
            />
          </Box>
        </Box>
      )}

      <Box sx={{
        flex: '1 1 calc(50% - 8px)', 
        minWidth: '240px', 
        display: 'flex', 
        alignItems: 'flex-start',
        flexDirection: 'column',
        gap: 1,
        }}
      >
        <Typography variant="caption" gutterBottom>
          Search Assets
        </Typography>
        <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 1, width: '100%' }}>  
          <TextField
            variant="outlined"
            size="small"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search assets... (min. 3 characters)"
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon />
                </InputAdornment>
              ),
              endAdornment: searchQuery && (
                <InputAdornment position="end">
                  <IconButton
                    size="small"
                    onClick={handleClearSearch}
                    edge="end"
                  >
                    <ClearIcon />
                  </IconButton>
                </InputAdornment>
              ),
            }}
            helperText={searchQuery.length > 0 && searchQuery.length < 3 ?
              "Minimum 3 characters required for search" : " "}
            sx={{ minWidth: 200, flex: 1 }}
            disabled={false}
          />
          {!externalFilters && (
            <>
              <Button 
                variant="outlined" 
                onClick={handleClearFilters} 
                disabled={!hasAppliedFilters}
              >
                Clear Filters
              </Button>
              <Button 
                variant="contained" 
                onClick={handleApplyFilters} 
                disabled={!hasFilterValues}
              >
                Apply Filters
              </Button>
            </>
          )}
        </Box>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Box
        sx={{
          mb: 2,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <Typography variant="subtitle1">
          {selectedAssets.length} asset{selectedAssets.length !== 1 ? 's' : ''} selected
        </Typography>

        {selectedAssets.length > 0 && (
          <Button
            variant="outlined"
            color="primary"
            onClick={handleClearSelection}
            size="small"
          >
            Clear Selection
          </Button>
        )}
      </Box>

      <TableContainer component={Paper}>
        <Table sx={{ minWidth: 650 }} aria-label="asset selection table">
          <TableHead>
            <TableRow sx={{ backgroundColor: '#f5f5f5' }}>
              <TableCell padding="checkbox">
                {mode === 'bulk' && (
                  <Checkbox
                    indeterminate={someSelected && !areAllSelected}
                    checked={areAllSelected}
                    onChange={handleSelectAll}
                    disabled={searchResults.filter(asset => isAssetSelectable(asset)).length === 0}
                  />
                )}
              </TableCell>
              <TableCell sx={{ fontWeight: 'bold' }}>Asset Tag</TableCell>
              <TableCell sx={{ fontWeight: 'bold' }}>Name</TableCell>
              <TableCell sx={{ fontWeight: 'bold' }}>Category</TableCell>
              <TableCell sx={{ fontWeight: 'bold' }}>Location</TableCell>
              <TableCell sx={{ fontWeight: 'bold' }}>Department</TableCell>
              <TableCell sx={{ fontWeight: 'bold' }}>Custodian</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={7} align="center">
                  <CircularProgress size={24} sx={{ my: 2 }} />
                </TableCell>
              </TableRow>
            ) : searchResults.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} align="center">
                  <Typography variant="body2" sx={{ py: 2 }}>
                    {searchQuery.trim().length > 0
                      ? 'No assets found matching your search criteria'
                      : 'Use the search field or filters to find assets'}
                  </Typography>
                </TableCell>
              </TableRow>
            ) : (
              searchResults.map((asset: FormattedAsset) => {
                const isSelectable = isAssetSelectable(asset);
                const isSelected = isAssetSelected(asset.id);
                return (
                  <TableRow
                    key={asset.id}
                    hover={isSelectable}
                    selected={isSelected}
                    sx={{
                      opacity: isSelectable ? 1 : 0.5,
                      cursor: isSelectable ? 'pointer' : 'not-allowed'
                    }}
                  >
                    <TableCell padding="checkbox">
                      <Checkbox
                        checked={isSelected}
                        onChange={(event) => handleSelectAsset(event, asset)}
                        disabled={!isSelectable}
                      />
                    </TableCell>
                    <TableCell>{asset.code}</TableCell>
                    <TableCell>{asset.name}</TableCell>
                    <TableCell>{asset.category}</TableCell>
                    <TableCell>
                      {asset.location || 'N/A'}
                    </TableCell>
                    <TableCell>
                      {asset.department ? (
                        asset.department
                      ) : (
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <Typography variant="body2" color="text.secondary">
                            No Department
                          </Typography>
                        </Box>
                      )}
                    </TableCell>
                    <TableCell>{asset.custodian || 'N/A'}</TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <TablePagination
        component="div"
        count={totalCount}
        page={page}
        onPageChange={handlePageChange}
        rowsPerPage={rowsPerPage}
        onRowsPerPageChange={handleRowsPerPageChange}
        rowsPerPageOptions={PAGE_SIZE_OPTIONS}
      />

      {selectedAssets.length > 0 && (
        <Box sx={{ mt: 3, p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
          <Typography variant="subtitle1" gutterBottom>
            Selected Assets ({selectedAssets.length})
          </Typography>
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
            {selectedAssets.map((asset: any) => (
              <Chip
                key={asset.id}
                label={`${asset.code || asset.asset_tag} - ${asset.name || asset.asset_name}`}
                onDelete={() => {
                  if (mode === 'single') {
                    externalOnAssetSelect?.([]);
                  } else if (externalOnAssetSelect) {
                    externalOnAssetSelect(
                      selectedAssets.filter((a: any) => a.id !== asset.id) as any
                    );
                  } else {
                    dispatch(removeSelectedAsset(asset.id));
                  }
                }}
                sx={{ mb: 1 }}
              />
            ))}
          </Box>
        </Box>
      )}
    </Box>
  );
};

export default UnifiedAssetSelector;