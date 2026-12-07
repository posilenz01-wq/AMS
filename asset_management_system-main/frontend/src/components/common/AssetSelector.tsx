import React, { useState, useEffect } from 'react';
import {
  TextField,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  Typography,
  Box,
  Paper,
  CircularProgress,
  IconButton,
  Divider,
  Autocomplete
} from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';
import assetService from '../../services/assetService';

// Define the API response structure based on the actual data
interface ApiAssetDetail {
  id: string;
  name: string;
}

interface ApiAsset {
  id: string;
  asset_tag: string;
  asset_name: string;
  company: string;
  description: string;
  asset_category: string;
  asset_category_detail: ApiAssetDetail;
  asset_status: string;
  asset_status_detail: ApiAssetDetail;
  asset_condition: null;
  asset_condition_detail: null;
  parent_asset: null;
  parent_asset_detail: null;
  manufacturer: string;
  manufacturer_detail: ApiAssetDetail;
  model: string;
  model_detail: ApiAssetDetail;
  serial_number: string;
  purchase_value: string;
  current_value: null;
  purchase_date: string;
  location: string;
  location_detail: ApiAssetDetail;
  department: string;
  department_detail: ApiAssetDetail;
  assigned_to: null;
  assigned_to_detail: null | ApiAssetDetail;
  assigned_to_email: null;
  tags: string[];
  total_expense: number;
  created_at: string;
  updated_at: string;
}

// Define the pagination response interface
interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

interface Asset {
  id: string;
  name: string;
  asset_code?: string;
  category?: string;
  location?: string;
  department?: string;
  custodian?: string;
}

interface AssetSelectorFilters {
  categoryId?: string[];
  locationId?: string[];
  departmentId?: string[];
}

interface AssetSelectorProps {
  selectedAssets: Asset[];
  onAssetSelect: (assets: Asset[]) => void;
  multiple?: boolean;
  disabled?: boolean;
  filters?: AssetSelectorFilters;
}

const AssetSelector: React.FC<AssetSelectorProps> = ({
  selectedAssets,
  onAssetSelect,
  multiple = false,
  disabled = false,
  filters
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [allAssets, setAllAssets] = useState<Asset[]>([]);
  const [filteredAssets, setFilteredAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [inputValue, setInputValue] = useState('');

  // Load all assets on component mount or when filters change
  useEffect(() => {
    const fetchAllAssets = async () => {
      setLoading(true);
      setError(null);
      try {
        console.log('Fetching assets...');
        
        const params: any = {};
        if (filters?.categoryId && filters.categoryId.length > 0) {
            params.categoryId = filters.categoryId;
        }
        if (filters?.locationId && filters.locationId.length > 0) {
            params.locationId = filters.locationId;
        }
        if (filters?.departmentId && filters.departmentId.length > 0) {
            params.departmentId = filters.departmentId;
        }

        // Get the assets from the API using dropdown endpoint
        const assetResponse: unknown = await assetService.getAssetsDropdown(params);
        console.log('Assets response:', assetResponse);
        
        // Extract assets array from the response
        let assets: ApiAsset[] = [];
        
        if (Array.isArray(assetResponse)) {
          // If the response is already an array, use it directly
          assets = assetResponse as ApiAsset[];
          console.log('Response is an array, using directly');
        } else if (typeof assetResponse === 'object' && assetResponse) {
          // Check for pagination format with results array
          if ('results' in assetResponse && Array.isArray((assetResponse as Record<string, unknown>).results)) {
            assets = (assetResponse as PaginatedResponse<ApiAsset>).results;
            const paginatedResponse = assetResponse as PaginatedResponse<ApiAsset>;
            console.log('Using results array from paginated response, count:', paginatedResponse.count);
          } else if ('data' in assetResponse && Array.isArray((assetResponse as Record<string, unknown>).data)) {
            assets = (assetResponse as { data: ApiAsset[] }).data;
            console.log('Using data array from response');
          } else {
            console.error('Response has unexpected format:', assetResponse);
            throw new Error('Invalid response format: could not find assets array');
          }
        } else {
          console.error('Response has unexpected type:', typeof assetResponse);
          throw new Error('Invalid response format: unexpected type');
        }
        
        // Transform assets to match the expected format
        const formattedAssets = assets.map(asset => ({
          id: asset.id,
          name: asset.asset_name || '',
          asset_code: asset.asset_tag || asset.serial_number || '',
          category: asset.asset_category_detail?.name || '',
          location: asset.location_detail?.name || '',
          department: asset.department_detail?.name || '',
          custodian: asset.assigned_to_detail ? asset.assigned_to_detail.name : ''
        }));
        
        console.log('Formatted assets:', formattedAssets.length);
        setAllAssets(formattedAssets);
        setFilteredAssets(formattedAssets);
      } catch (err) {
        console.error('Error fetching assets:', err);
        
        // More detailed error logging
        if (err instanceof Error) {
          console.error('Error message:', err.message);
          console.error('Error stack:', err.stack);
        }
        
        // Set a more specific error message based on the error
        let errorMessage = 'Failed to load assets. Please try again later.';
        if (err instanceof Error) {
          if (err.message.includes('API call failed')) {
            errorMessage = 'Network error: Could not connect to the server. Please check your connection.';
          } else if (err.message.includes('Invalid response format')) {
            errorMessage = 'Server returned an unexpected response format. Please contact support.';
          } else if (err.message.includes('No data received')) {
            errorMessage = 'No asset data received from the server. Please try again.';
          }
        }
        
        setError(errorMessage);
        setAllAssets([]);
        setFilteredAssets([]);
      } finally {
        setLoading(false);
      }
    };

    fetchAllAssets();
  }, [filters]);

  // Filter assets based on search term
  useEffect(() => {
    if (!searchTerm || searchTerm.length < 2) {
      setFilteredAssets(allAssets);
      return;
    }

    const lowerSearchTerm = searchTerm.toLowerCase();
    const filtered = allAssets.filter(asset => 
      (asset.name && asset.name.toLowerCase().includes(lowerSearchTerm)) ||
      (asset.asset_code && asset.asset_code.toLowerCase().includes(lowerSearchTerm))
    );
    
    setFilteredAssets(filtered);
  }, [searchTerm, allAssets]);

  const handleInputChange = (event: React.SyntheticEvent, value: string) => {
    setInputValue(value);
    if (value.length >= 2) {
      setSearchTerm(value);
    } else if (value.length === 0) {
      setSearchTerm('');
    }
  };

  const handleAssetSelect = (asset: Asset) => {
    if (disabled) return;

    if (multiple) {
      // Check if asset is already selected
      const isSelected = selectedAssets.some(selected => selected.id === asset.id);
      
      if (isSelected) {
        // Remove asset if already selected
        onAssetSelect(selectedAssets.filter(selected => selected.id !== asset.id));
      } else {
        // Add asset to selection
        onAssetSelect([...selectedAssets, asset]);
      }
    } else {
      // Single selection mode
      onAssetSelect([asset]);
      setSearchTerm('');
    }
  };

  const removeAsset = (assetId: string) => {
    if (disabled) return;
    onAssetSelect(selectedAssets.filter(asset => asset.id !== assetId));
  };

  const availableOptions = filteredAssets.filter(
    opt => !selectedAssets.some(sel => sel.id === opt.id)
  );

  return (
    <Box className="asset-selector">
      <Box sx={{ mb: 3 }}>
        <Autocomplete
          id="asset-search"
          options={filteredAssets.filter(
            opt => !selectedAssets.some(sel => sel.id === opt.id)
          )}
          loading={loading}
          inputValue={inputValue}
          onInputChange={handleInputChange}
          value={null}
          getOptionLabel={(option) => `${option.asset_code || ''} - ${option.name || ''}`}
          isOptionEqualToValue={(option, value) => option.id === (value as any)?.id}
          onChange={(event, value) => {
            if (value) {
              handleAssetSelect(value as Asset);
              setInputValue('');
              setSearchTerm('');
            }
          }}
          renderInput={(params) => (
            <TextField
              {...params}
              placeholder="Search assets by code or name"
              variant="outlined"
              size="small"
              error={!!error}
              helperText={error || 'Enter at least 2 characters to search'}
              InputProps={{
                ...params.InputProps,
                endAdornment: (
                  <>
                    {loading ? <CircularProgress color="inherit" size={20} /> : null}
                    {params.InputProps.endAdornment}
                  </>
                ),
              }}
            />
          )}
          renderOption={(props, option) => (
            <li {...props} key={option.id}>
              <Box sx={{ width: '100%' }}>
                <Typography variant="body1">
                  {option.asset_code ? `${option.asset_code} - ` : ''}{option.name || ''}
                </Typography>
                {(option.category || option.location) && (
                  <Typography variant="body2" color="text.secondary">
                    {option.category && `Category: ${option.category}`}
                    {option.category && option.location && ' | '}
                    {option.location && `Location: ${option.location}`}
                  </Typography>
                )}
              </Box>
            </li>
          )}
          noOptionsText={
            inputValue.length < 2
              ? "Type at least 2 characters to search"
              : "No assets found matching your search"
          }
        />
      </Box>

      {selectedAssets.length > 0 && (
        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle2" gutterBottom>
            Selected Assets:
          </Typography>
          <Paper variant="outlined">
            <List dense>
              {selectedAssets.map((asset, index) => [
                ...(index > 0 ? [<Divider key={`divider-${asset.id}`} />] : []),
                <ListItem key={asset.id}>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center' }}>
                        <Typography variant="body1" component="span">
                          {asset.name || ''}
                        </Typography>
                        {asset.asset_code && (
                          <Typography variant="body2" color="text.secondary" sx={{ ml: 1 }}>
                            ({asset.asset_code})
                          </Typography>
                        )}
                        {asset.category && (
                          <Typography variant="body1" component="span" sx={{ ml: 1 }}>
                            Category:
                            <Typography variant="body1" component="span" color="text.secondary" sx={{ ml: 1 }}>
                              {asset.category}
                            </Typography>
                          </Typography>
                        )}
                        {asset.location && (
                          <Typography variant="body1" component="span" sx={{ ml: 1 }}>
                            Location:
                            <Typography variant="body1" component="span" color="text.secondary" sx={{ ml: 1 }}>
                              {asset.location}
                            </Typography>
                          </Typography>
                        )}
                      </Box>
                    }
                  />
                  {!disabled && (
                    <ListItemSecondaryAction>
                      <IconButton
                        edge="end"
                        aria-label="delete"
                        onClick={() => removeAsset(asset.id)}
                        size="small"
                        color="error"
                      >
                        <DeleteIcon />
                      </IconButton>
                    </ListItemSecondaryAction>
                  )}
                </ListItem>
              ])}
            </List>
          </Paper>
        </Box>
      )}
    </Box>
  );
};

export default AssetSelector;