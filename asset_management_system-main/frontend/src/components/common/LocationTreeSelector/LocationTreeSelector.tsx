import React, { useState, useEffect } from 'react';
import {
  Box,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Typography,
  Collapse,
  IconButton,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  LocationOn as LocationIcon,
  Business as BusinessIcon,
  Room as RoomIcon,
} from '@mui/icons-material';
import { useGetLocationHierarchyQuery } from '../../../store/api/locationApi';

export interface LocationNode {
  id: string;
  name: string;
  location_type: string;
  parent_location?: string;
  children?: LocationNode[];
  site_name?: string;
  has_floor_plans?: boolean;
  floor_plan_count?: number;
}

interface LocationTreeSelectorProps {
  value?: string;
  onChange: (locationId: string, locationName: string) => void;
  label?: string;
  required?: boolean;
  disabled?: boolean;
  error?: boolean;
  helperText?: string;
  showFloorPlanCount?: boolean;
  filterByFloorPlans?: boolean;
  // Required props for location hierarchy API
  siteId: string;
  rootLocationId: string;
}

const LocationTreeSelector: React.FC<LocationTreeSelectorProps> = ({
  value,
  onChange,
  label = "Location",
  required = false,
  disabled = false,
  error = false,
  helperText,
  showFloorPlanCount = false,
  filterByFloorPlans = false,
  siteId,
  rootLocationId,
}: LocationTreeSelectorProps) => {
  const [locations, setLocations] = useState<LocationNode[]>([]);
  const [flatLocations, setFlatLocations] = useState<Map<string, LocationNode>>(new Map());
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  const [open, setOpen] = useState(false);

  // Use the location hierarchy API
  const {
    data: hierarchyData,
    isLoading,
    isError,
    error: apiError,
    refetch,
  } = useGetLocationHierarchyQuery({
    siteId,
    rootLocationId,
  });

  // Process hierarchy data when it changes
  useEffect(() => {
    if (hierarchyData) {
      console.log('LocationTreeSelector: Processing hierarchy data:', hierarchyData);
      
      // Convert hierarchy data to LocationNode format
      const convertHierarchyToLocationNodes = (nodes: any[]): LocationNode[] => {
        return nodes.map(node => ({
          id: node.id,
          name: node.name,
          location_type: node.location_type || 'Location',
          parent_location: node.parent_location,
          site_name: node.site_name,
          has_floor_plans: node.has_floor_plans,
          floor_plan_count: node.floor_plan_count || 0,
          children: node.children ? convertHierarchyToLocationNodes(node.children) : [],
        }));
      };

      let locationTree: LocationNode[] = [];
      
      // Handle both cases: array of nodes or single object
      if (Array.isArray(hierarchyData)) {
        locationTree = convertHierarchyToLocationNodes(hierarchyData);
      } else {
        locationTree = convertHierarchyToLocationNodes([hierarchyData]);
      }

      // Filter by floor plans if needed
      if (filterByFloorPlans) {
        locationTree = filterNodesByFloorPlans(locationTree);
      }

      setLocations(locationTree);
      
      // Create flat map for quick lookups
      const flatMap = new Map<string, LocationNode>();
      const addToFlatMap = (nodes: LocationNode[]) => {
        nodes.forEach(node => {
          flatMap.set(node.id, node);
          if (node.children) {
            addToFlatMap(node.children);
          }
        });
      };
      addToFlatMap(locationTree);
      setFlatLocations(flatMap);
    }
  }, [hierarchyData, filterByFloorPlans]);

  const filterNodesByFloorPlans = (nodes: LocationNode[]): LocationNode[] => {
    return nodes.filter(node => {
      const hasFloorPlans = node.has_floor_plans || (node.floor_plan_count && node.floor_plan_count > 0);
      const hasChildrenWithFloorPlans = node.children && filterNodesByFloorPlans(node.children).length > 0;
      
      if (hasChildrenWithFloorPlans) {
        node.children = filterNodesByFloorPlans(node.children!);
      }
      
      return hasFloorPlans || hasChildrenWithFloorPlans;
    });
  };

  const toggleExpanded = (nodeId: string, event: React.MouseEvent) => {
    event.stopPropagation();
    const newExpanded = new Set(expandedNodes);
    if (newExpanded.has(nodeId)) {
      newExpanded.delete(nodeId);
    } else {
      newExpanded.add(nodeId);
    }
    setExpandedNodes(newExpanded);
  };

  const handleLocationSelect = (locationId: string) => {
    const location = flatLocations.get(locationId);
    if (location) {
      onChange(locationId, location.name);
      setOpen(false);
    }
  };

  const getLocationIcon = (locationType: string) => {
    switch (locationType.toLowerCase()) {
      case 'building':
      case 'site':
        return <BusinessIcon fontSize="small" />;
      case 'room':
      case 'office':
        return <RoomIcon fontSize="small" />;
      default:
        return <LocationIcon fontSize="small" />;
    }
  };

  const renderLocationNode = (node: LocationNode, level: number = 0): React.ReactNode => {
    const hasChildren = node.children && node.children.length > 0;
    const isExpanded = expandedNodes.has(node.id);
    const isSelected = value === node.id;

    return (
      <Box key={node.id}>
        <MenuItem
          value={node.id}
          onClick={() => handleLocationSelect(node.id)}
          selected={isSelected}
          sx={{
            pl: 2 + level * 2,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            minHeight: 48,
            '&:hover': {
              backgroundColor: 'action.hover',
            },
            ...(isSelected && {
              backgroundColor: 'primary.50',
              '&:hover': {
                backgroundColor: 'primary.100',
              },
            }),
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flex: 1 }}>
            {hasChildren && (
              <IconButton
                size="small"
                onClick={(e: React.MouseEvent) => toggleExpanded(node.id, e)}
                sx={{ p: 0.5 }}
              >
                {isExpanded ? <ExpandLessIcon fontSize="small" /> : <ExpandMoreIcon fontSize="small" />}
              </IconButton>
            )}
            {!hasChildren && <Box sx={{ width: 24 }} />}
            
            {getLocationIcon(node.location_type)}
            
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
              <Typography variant="body2" fontWeight={isSelected ? 600 : 400}>
                {node.name}
              </Typography>
              <Box sx={{ display: 'flex', gap: 0.5, alignItems: 'center' }}>
                <Chip
                  label={node.location_type}
                  size="small"
                  sx={{
                    height: 20,
                    fontSize: '0.75rem',
                    bgcolor: 'grey.100',
                    color: 'grey.700',
                  }}
                />
                {showFloorPlanCount && node.floor_plan_count !== undefined && (
                  <Chip
                    label={`${node.floor_plan_count} plans`}
                    size="small"
                    sx={{
                      height: 20,
                      fontSize: '0.75rem',
                      bgcolor: 'primary.100',
                      color: 'primary.700',
                    }}
                  />
                )}
              </Box>
            </Box>
          </Box>
        </MenuItem>
        
        {hasChildren && (
          <Collapse in={isExpanded} timeout="auto" unmountOnExit>
            {node.children!.map(child => renderLocationNode(child, level + 1))}
          </Collapse>
        )}
      </Box>
    );
  };

  const selectedLocation = value ? flatLocations.get(value) : null;

  // Show error state
  if (isError) {
    return (
      <Alert severity="error" sx={{ mt: 1 }}>
        <Typography variant="caption">
          Failed to load location hierarchy.{' '}
          <span
            style={{ cursor: 'pointer', textDecoration: 'underline' }}
            onClick={() => refetch()}
          >
            Retry
          </span>
        </Typography>
      </Alert>
    );
  }

  return (
    <FormControl fullWidth error={error}>
      <InputLabel id="location-selector-label" required={required}>
        {label}
      </InputLabel>
      <Select
        labelId="location-selector-label"
        value={value || ''}
        onChange={() => {}} // Handled by individual menu items
        label={label}
        displayEmpty
        disabled={disabled || isLoading}
        open={open}
        onOpen={() => setOpen(true)}
        onClose={() => setOpen(false)}
        renderValue={() => {
          if (isLoading) {
            return (
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <CircularProgress size={16} />
                <Typography variant="body2">Loading locations...</Typography>
              </Box>
            );
          }
          
          if (selectedLocation) {
            return (
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                {getLocationIcon(selectedLocation.location_type)}
                <Typography variant="body2">{selectedLocation.name}</Typography>
                <Chip
                  label={selectedLocation.location_type}
                  size="small"
                  sx={{
                    height: 20,
                    fontSize: '0.75rem',
                    bgcolor: 'primary.100',
                    color: 'primary.700',
                  }}
                />
              </Box>
            );
          }
          
          return <Typography variant="body2" color="text.secondary">{`Select ${label.toLowerCase()}`}</Typography>;
        }}
        MenuProps={{
          PaperProps: {
            sx: {
              maxHeight: 400,
              '& .MuiMenuItem-root': {
                whiteSpace: 'normal',
              },
            },
          },
        }}
      >
        {isLoading ? (
          <MenuItem disabled>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, py: 2 }}>
              <CircularProgress size={20} />
              <Typography>Loading locations...</Typography>
            </Box>
          </MenuItem>
        ) : locations.length === 0 ? (
          <MenuItem disabled>
            <Typography color="text.secondary">
              No locations available in hierarchy
            </Typography>
          </MenuItem>
        ) : [
            <MenuItem key="no-selection" value="">
              <Typography color="text.secondary" fontStyle="italic">
                No location selected
              </Typography>
            </MenuItem>,
            ...locations.map((location: LocationNode) => renderLocationNode(location))
          ]
        }
      </Select>
      {(helperText || required) && (
        <Typography variant="caption" color={error ? 'error' : 'text.secondary'} sx={{ mt: 0.5, ml: 1.5 }}>
          {required && !helperText && `${label} is required`}
          {helperText}
        </Typography>
      )}
    </FormControl>
  );
};

export default LocationTreeSelector;