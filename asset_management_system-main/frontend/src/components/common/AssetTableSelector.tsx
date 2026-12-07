import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Checkbox,
  Typography,
  CircularProgress,
  Alert,
  TextField,
  InputAdornment,
  Button,
  IconButton,
  TablePagination
} from '@mui/material';
import { Search as SearchIcon, Clear as ClearIcon } from '@mui/icons-material';
import assetService from '../../services/assetService';
import { ApiEndpoints } from '../../services/ApiUrls';
import { Asset } from '@/store/api/assetApi';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { useDebounce } from '@/hooks/useDebounce';

interface AssetTableSelectorProps {
  selectedAssets: Asset[];
  onAssetSelect: (assets: Asset[]) => void;
  setSelectedAssets: (assets: Asset[]) => void;
  filters?: {
    categoryId?: string[];
    locationId?: string[];
    departmentId?: string[];
  };
  onClearFilters?: () => void;
  maxSelection?: number;
  refreshTrigger?: number;
  // When true, excludes assets already mid-transfer, already awaiting
  // disposal, or on an open movement-tracked activity from the results -
  // for the asset disposal creation flow specifically. Other
  // AssetTableSelector consumers leave this off and keep seeing every asset.
  excludeEngagedAssets?: boolean;
}

const AssetTableSelector: React.FC<AssetTableSelectorProps> = ({
  selectedAssets,
  onAssetSelect,
  setSelectedAssets,
  filters,
  onClearFilters,
  maxSelection,
  refreshTrigger,
  excludeEngagedAssets,
}) => {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [totalCount, setTotalCount] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [appliedFilters, setAppliedFilters] = useState(filters);

  const debouncedSearchQuery = useDebounce(searchQuery, 500);
  
  const fetchAssets = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: any = {
        search: debouncedSearchQuery.trim().length >= 3 ? debouncedSearchQuery.trim() : undefined,
        page: page + 1,
        limit: rowsPerPage,
        endpoint: excludeEngagedAssets ? ApiEndpoints.assets.disposalSelection : undefined,
      };

      if (appliedFilters?.categoryId?.length) params.categoryId = appliedFilters.categoryId;
      if (appliedFilters?.locationId?.length) params.locationId = appliedFilters.locationId;
      if (appliedFilters?.departmentId?.length) params.departmentId = appliedFilters.departmentId;

      const response: any = await assetService.getAssets(params);
      
      if (response?.results) {
        setAssets(response.results);
        setTotalCount(response.count || 0);
      } else if (Array.isArray(response)) {
        setAssets(response);
        setTotalCount(response.length);
      } else {
        setAssets([]);
        setTotalCount(0);
      }
    } catch (err) {
      console.error('Error fetching assets:', err);
      setError('Failed to load assets');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAssets();
  }, [debouncedSearchQuery, appliedFilters, page, rowsPerPage, refreshTrigger, excludeEngagedAssets]);

  const handlePageChange = (_event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const handleFilters = () => {    
    setAppliedFilters(filters);
    setPage(0);
  };

  const handleClearFilters = () => {
    setAppliedFilters({ categoryId: [], locationId: [], departmentId: [] });
    setPage(0);
    onClearFilters?.();
  };

  const handleClearSearch = () => {
    setSearchQuery('');
    setPage(0);
  };

  const isAssetSelectable = (asset: Asset) => {
    // All assets are selectable regardless of department assignment
    return true;
  };

  const handleSelectAllClick = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (maxSelection === 1) return;
    
    if (event.target.checked) {
      // Select all selectable assets from current page that aren't already selected
      const assetsToAdd: Asset[] = [];
      
      assets.forEach(asset => {
        if (isAssetSelectable(asset) && !selectedAssets.some(item => item.id === asset.id)) {
          assetsToAdd.push(asset);
        }
      });
      
      const newSelected = [...selectedAssets, ...assetsToAdd];
      onAssetSelect(newSelected);
    } else {
      // Deselect all assets from current page
      const assetIdsToRemove = assets
        .filter(asset => isAssetSelectable(asset))
        .map(asset => asset.id);
      
      const newSelected = selectedAssets.filter(
        selected => !assetIdsToRemove.includes(selected.id)
      );
      onAssetSelect(newSelected);
    }
  };

  const handleClearSelection = () => {
    setSelectedAssets([]);
    onAssetSelect([]);
  };

  const handleClick = (_event: React.MouseEvent<unknown>, asset: Asset) => {
    if (!isAssetSelectable(asset)) return;
    
    const selectedIndex = selectedAssets.findIndex(item => item.id === asset.id);
    let newSelected: Asset[] = [];

    if (selectedIndex === -1) {
      if (maxSelection === 1) {
        newSelected = [asset];
      } else {
        newSelected = newSelected.concat(selectedAssets, asset);
      }
    } else if (selectedIndex === 0) {
      newSelected = newSelected.concat(selectedAssets.slice(1));
    } else if (selectedIndex === selectedAssets.length - 1) {
      newSelected = newSelected.concat(selectedAssets.slice(0, -1));
    } else if (selectedIndex > 0) {
      newSelected = newSelected.concat(
        selectedAssets.slice(0, selectedIndex),
        selectedAssets.slice(selectedIndex + 1),
      );
    }

    onAssetSelect(newSelected);
  };

  const isSelected = (id: string) => selectedAssets.some(item => item.id === id);

  const selectableAssets = assets.filter(asset => isAssetSelectable(asset));
  const isAllSelected = selectableAssets.length > 0 && selectableAssets.every(asset => isSelected(asset.id));
  const someSelected = selectableAssets.length > 0 && selectableAssets.some(asset => isSelected(asset.id));

  const hasFilterValues = filters?.categoryId?.length || filters?.locationId?.length || filters?.departmentId?.length;
  const hasAppliedFilters = appliedFilters?.categoryId?.length || appliedFilters?.locationId?.length || appliedFilters?.departmentId?.length;

  return (
    <Box>
      <Box 
        sx={{
        flex: '1 1 calc(50% - 8px)', 
        minWidth: '240px', 
        display: 'flex', 
        alignItems: 'flex-start',
        flexDirection: 'column',
        gap: 1,
        }}
      >
      <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
        Search Assets
      </Typography>
      <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 1, width: '100%' }}>  
        <TextField
          fullWidth
          variant="outlined"
          placeholder="Search assets... (min. 3 characters)"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          InputProps={{
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon />
              </InputAdornment>
            ),
            endAdornment: searchQuery && (
              <InputAdornment position="end">
                <IconButton size="small" onClick={handleClearSearch} edge="end">
                  <ClearIcon />
                </IconButton>
              </InputAdornment>
            ),
          }}
          size="small"
          helperText={
            searchQuery.length > 0 && searchQuery.length < 3
              ? 'Minimum 3 characters required for search'
              : ' '
          }
        />
        <Box sx={{ display: 'flex', gap: 1, flexShrink: 0 }}>
          <Button
            variant="outlined"
            size="medium"
            onClick={handleClearFilters}
            disabled={!hasAppliedFilters}
            sx={{
              minWidth: 'auto',
              whiteSpace: 'nowrap',
              px: 2
            }}
          >
            Clear Filters
          </Button>
          <Button
            variant="contained"
            size="medium"
            onClick={handleFilters}
            disabled={!hasFilterValues}
            sx={{
              minWidth: 'auto',
              whiteSpace: 'nowrap',
              px: 2
            }}
          >
            Apply Filters
          </Button>
          </Box>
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
        <Typography variant="body2" color="text.secondary">
          {selectedAssets.length} asset(s) selected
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

      <Paper variant="outlined">
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell padding="checkbox">
                  {maxSelection !== 1 && (
                    <Checkbox
                      indeterminate={someSelected && !isAllSelected}
                      checked={isAllSelected}
                      onChange={handleSelectAllClick}
                      disabled={selectableAssets.length === 0}
                    />
                  )}
                </TableCell>
                <TableCell>Asset Tag</TableCell>
                <TableCell>Name</TableCell>
                <TableCell>Category</TableCell>
                <TableCell>Location</TableCell>
                <TableCell>Department</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={7} align="center" sx={{ py: 3 }}>
                    <CircularProgress size={30} />
                  </TableCell>
                </TableRow>
              ) : assets.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} align="center" sx={{ py: 3 }}>
                    <Typography variant="body2" color="textSecondary">
                      No assets found
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                assets.map((asset) => {
                  const isItemSelected = isSelected(asset.id);
                  const isSelectable = isAssetSelectable(asset);
                  return (
                    <TableRow
                      hover={isSelectable}
                      onClick={(event) => handleClick(event, asset)}
                      role="checkbox"
                      aria-checked={isItemSelected}
                      tabIndex={-1}
                      key={asset.id}
                      selected={isItemSelected}
                      sx={{
                        cursor: isSelectable ? 'pointer' : 'not-allowed',
                        opacity: isSelectable ? 1 : 0.5,
                      }}
                    >
                      <TableCell padding="checkbox">
                        <Checkbox
                          checked={isItemSelected}
                          disabled={!isSelectable}
                        />
                      </TableCell>
                      <TableCell>{asset.asset_tag}</TableCell>
                      <TableCell>{asset.asset_name}</TableCell>
                      <TableCell>
                        {typeof asset.asset_category_detail === 'object'
                          ? asset.asset_category_detail?.name
                          : asset.asset_category}
                      </TableCell>
                      <TableCell>
                        {typeof asset.location_detail === 'object' &&
                        asset.location_detail?.location_hierarchy
                          ? asset.location_detail?.location_hierarchy
                          : asset.location_detail?.name || '-'}
                      </TableCell>
                      <TableCell>
                        {typeof asset.department_detail === 'object'
                          ? asset.department_detail?.name
                          : asset.department}
                      </TableCell>
                      <TableCell>
                        {typeof asset.asset_status_detail === 'object'
                          ? asset.asset_status_detail?.name
                          : asset.asset_status}
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          rowsPerPageOptions={PAGE_SIZE_OPTIONS}
          component="div"
          count={totalCount}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={handlePageChange}
          onRowsPerPageChange={handleRowsPerPageChange}
        />
      </Paper>
    </Box>
  );
};

export default AssetTableSelector;