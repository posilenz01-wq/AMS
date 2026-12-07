import React, { useState, useEffect, useMemo } from 'react';
import {
  Box,
  TextField,
  Typography,
  InputAdornment,
  Chip,
  CircularProgress,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Collapse,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  IconButton,
} from '@mui/material';
import {
  ExpandMore,
  ChevronRight,
  Search as SearchIcon,
  LocationOn,
  Business,
  Domain,
  Room,
  Clear as ClearIcon,
} from '@mui/icons-material';
import { LocationHierarchy } from '../../../types/floorPlan.types';
import floorPlanService from '../../../services/floorPlanService';

interface LocationSelectorProps {
  open: boolean;
  onClose: () => void;
  onSelect: (location: LocationHierarchy) => void;
  selectedLocationId?: string;
  title?: string;
  showFloorPlanCounts?: boolean;
}

interface LocationTreeItemProps {
  location: LocationHierarchy;
  searchTerm: string;
  onSelect: (location: LocationHierarchy) => void;
  selectedLocationId?: string;
  showFloorPlanCounts?: boolean;
}

const LocationTreeItem: React.FC<LocationTreeItemProps> = ({
  location,
  searchTerm,
  onSelect,
  selectedLocationId,
  showFloorPlanCounts = false
}) => {
  const [expanded, setExpanded] = useState(false);

  // Check if this location or any of its children match the search
  const matchesSearch = useMemo(() => {
    if (!searchTerm) return true;
    
    const searchLower = searchTerm.toLowerCase();
    const nameMatches = location.name.toLowerCase().includes(searchLower);
    const typeMatches = location.location_type.toLowerCase().includes(searchLower);
    
    return nameMatches || typeMatches;
  }, [location, searchTerm]);

  // Check if any children match the search
  const hasMatchingChildren = useMemo(() => {
    if (!searchTerm || !location.children) return false;
    
    const checkChildren = (children: LocationHierarchy[]): boolean => {
      return children.some(child => {
        const searchLower = searchTerm.toLowerCase();
        const nameMatches = child.name.toLowerCase().includes(searchLower);
        const typeMatches = child.location_type.toLowerCase().includes(searchLower);
        
        return nameMatches || typeMatches || (child.children && checkChildren(child.children));
      });
    };
    
    return checkChildren(location.children);
  }, [location.children, searchTerm]);

  // Auto-expand if search term matches children
  useEffect(() => {
    if (searchTerm && hasMatchingChildren) {
      setExpanded(true);
    }
  }, [searchTerm, hasMatchingChildren]);

  const getLocationIcon = (locationType: string) => {
    switch (locationType.toLowerCase()) {
      case 'company':
        return <Business fontSize="small" />;
      case 'site':
        return <Domain fontSize="small" />;
      case 'building':
        return <Room fontSize="small" />;
      default:
        return <LocationOn fontSize="small" />;
    }
  };

  const handleToggle = () => {
    setExpanded(!expanded);
  };

  const handleSelect = () => {
    onSelect(location);
  };

  // Don't render if doesn't match search and has no matching children
  if (searchTerm && !matchesSearch && !hasMatchingChildren) {
    return null;
  }

  const isSelected = selectedLocationId === location.id;
  const hasChildren = location.children && location.children.length > 0;

  return (
    <Box>
      <ListItem disablePadding>
        <ListItemButton
          onClick={handleSelect}
          selected={isSelected}
          sx={{
            pl: 2,
            '&:hover': {
              backgroundColor: 'action.hover',
            },
            backgroundColor: isSelected ? 'action.selected' : 'transparent',
          }}
        >
          <ListItemIcon sx={{ minWidth: 36 }}>
            {hasChildren && (
              <IconButton
                size="small"
                onClick={(e) => {
                  e.stopPropagation();
                  handleToggle();
                }}
              >
                {expanded ? <ExpandMore /> : <ChevronRight />}
              </IconButton>
            )}
            {!hasChildren && <Box sx={{ width: 24 }} />}
          </ListItemIcon>
          
          <ListItemIcon sx={{ minWidth: 36 }}>
            {getLocationIcon(location.location_type)}
          </ListItemIcon>
          
          <ListItemText
            primary={
              <Box display="flex" alignItems="center" gap={1}>
                <Typography
                  variant="body2"
                  sx={{
                    fontWeight: isSelected ? 'bold' : 'normal',
                    color: isSelected ? 'primary.main' : 'text.primary'
                  }}
                >
                  {location.name}
                </Typography>
                <Chip
                  label={location.location_type}
                  size="small"
                  variant="outlined"
                  sx={{ fontSize: '0.7rem', height: '20px' }}
                />
                {showFloorPlanCounts && location.floor_plan_count !== undefined && (
                  <Chip
                    label={`${location.floor_plan_count} plans`}
                    size="small"
                    color={location.floor_plan_count > 0 ? 'primary' : 'default'}
                    sx={{ fontSize: '0.7rem', height: '20px' }}
                  />
                )}
              </Box>
            }
          />
        </ListItemButton>
      </ListItem>
      
      {hasChildren && (
        <Collapse in={expanded}>
          <List component="div" disablePadding sx={{ pl: 2 }}>
            {location.children?.map((child) => (
              <LocationTreeItem
                key={child.id}
                location={child}
                searchTerm={searchTerm}
                onSelect={onSelect}
                selectedLocationId={selectedLocationId}
                showFloorPlanCounts={showFloorPlanCounts}
              />
            ))}
          </List>
        </Collapse>
      )}
    </Box>
  );
};

const LocationSelector: React.FC<LocationSelectorProps> = ({
  open,
  onClose,
  onSelect,
  selectedLocationId,
  title = 'Select Location',
  showFloorPlanCounts = false
}) => {
  const [locations, setLocations] = useState<LocationHierarchy[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedLocation, setSelectedLocation] = useState<LocationHierarchy | null>(null);

  // Load location hierarchy when dialog opens
  useEffect(() => {
    if (open) {
      loadLocationHierarchy();
    }
  }, [open]);

  const loadLocationHierarchy = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const hierarchyData = await floorPlanService.getLocationHierarchy();
      setLocations(hierarchyData);
    } catch (err: any) {
      console.error('Failed to load location hierarchy:', err);
      setError('Failed to load locations');
    } finally {
      setLoading(false);
    }
  };

  const handleLocationSelect = (location: LocationHierarchy) => {
    setSelectedLocation(location);
  };

  const handleConfirm = () => {
    if (selectedLocation) {
      onSelect(selectedLocation);
      handleClose();
    }
  };

  const handleClose = () => {
    setSearchTerm('');
    setSelectedLocation(null);
    onClose();
  };

  const clearSearch = () => {
    setSearchTerm('');
  };

  // Filter locations based on search term
  const filteredLocations = useMemo(() => {
    if (!searchTerm) return locations;
    
    const filterLocations = (locs: LocationHierarchy[]): LocationHierarchy[] => {
      return locs.filter(location => {
        const searchLower = searchTerm.toLowerCase();
        const nameMatches = location.name.toLowerCase().includes(searchLower);
        const typeMatches = location.location_type.toLowerCase().includes(searchLower);
        
        // Check if any children match
        const hasMatchingChildren = location.children && 
          filterLocations(location.children).length > 0;
        
        return nameMatches || typeMatches || hasMatchingChildren;
      }).map(location => ({
        ...location,
        children: location.children ? filterLocations(location.children) : undefined
      }));
    };
    
    return filterLocations(locations);
  }, [locations, searchTerm]);

  return (
    <Dialog
      open={open}
      onClose={handleClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: { height: '70vh', maxHeight: '600px' }
      }}
    >
      <DialogTitle>
        <Box display="flex" alignItems="center" gap={1}>
          <LocationOn />
          {title}
        </Box>
      </DialogTitle>

      <DialogContent>
        <Box display="flex" flexDirection="column" gap={2} height="100%">
          {/* Search Field */}
          <TextField
            fullWidth
            placeholder="Search locations..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon />
                </InputAdornment>
              ),
              endAdornment: searchTerm && (
                <InputAdornment position="end">
                  <Button
                    size="small"
                    onClick={clearSearch}
                    sx={{ minWidth: 'auto', p: 0.5 }}
                  >
                    <ClearIcon fontSize="small" />
                  </Button>
                </InputAdornment>
              )
            }}
          />

          {/* Selected Location Display */}
          {selectedLocation && (
            <Box
              p={2}
              border={1}
              borderColor="primary.main"
              borderRadius={1}
              bgcolor="primary.50"
            >
              <Typography variant="subtitle2" color="primary.main" gutterBottom>
                Selected Location:
              </Typography>
              <Box display="flex" alignItems="center" gap={1}>
                <Business fontSize="small" />
                <Typography variant="body2">
                  {selectedLocation.name} ({selectedLocation.location_type})
                </Typography>
                {showFloorPlanCounts && selectedLocation.floor_plan_count !== undefined && (
                  <Chip
                    label={`${selectedLocation.floor_plan_count} floor plans`}
                    size="small"
                    color="primary"
                  />
                )}
              </Box>
            </Box>
          )}

          {/* Loading State */}
          {loading && (
            <Box display="flex" justifyContent="center" alignItems="center" py={4}>
              <CircularProgress />
              <Typography variant="body2" sx={{ ml: 2 }}>
                Loading locations...
              </Typography>
            </Box>
          )}

          {/* Error State */}
          {error && (
            <Alert severity="error" onClose={() => setError(null)}>
              {error}
            </Alert>
          )}

          {/* Location Tree */}
          {!loading && !error && (
            <Box flex={1} overflow="auto">
              {filteredLocations.length === 0 ? (
                <Typography variant="body2" color="text.secondary" textAlign="center" py={4}>
                  {searchTerm ? 'No locations match your search' : 'No locations available'}
                </Typography>
              ) : (
                <List sx={{ flexGrow: 1, overflowY: 'auto', maxHeight: '400px' }}>
                  {filteredLocations.map((location) => (
                    <LocationTreeItem
                      key={location.id}
                      location={location}
                      searchTerm={searchTerm}
                      onSelect={handleLocationSelect}
                      selectedLocationId={selectedLocation?.id}
                      showFloorPlanCounts={showFloorPlanCounts}
                    />
                  ))}
                </List>
              )}
            </Box>
          )}
        </Box>
      </DialogContent>

      <DialogActions>
        <Button onClick={handleClose}>
          Cancel
        </Button>
        <Button
          variant="contained"
          onClick={handleConfirm}
          disabled={!selectedLocation}
        >
          Select Location
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default LocationSelector;