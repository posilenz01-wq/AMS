# US-MDM-30: Add Location Hierarchy Column - Task Breakdown

## User Story
**As a** Facilities Manager,  
**I want to** have a location_hierarchy column in the location table,  
**So that** I can efficiently query and display the full hierarchical path of any location.

## Acceptance Criteria
- Add a location_hierarchy column to the Location table
- The column should store the full hierarchical path of each location
- The hierarchy path should be updated automatically when a location's parent changes
- The hierarchy path should be in a format that allows efficient querying (e.g., "/root/parent/child/")
- Existing locations should be updated with their correct hierarchy paths
- The location hierarchy should be displayed in the UI when viewing location details
- The location hierarchy should be used for filtering and searching locations

## Backend Tasks

### Database Changes
1. Create a database migration to add the location_hierarchy column:
   ```python
   # Create a new migration file
   class Migration(migrations.Migration):
       dependencies = [
           ('assets', 'previous_migration'),
       ]

       operations = [
           migrations.AddField(
               model_name='location',
               name='location_hierarchy',
               field=models.TextField(blank=True, null=True, help_text='Stores the full hierarchical path of the location'),
           ),
           migrations.AddIndex(
               model_name='location',
               index=models.Index(fields=['location_hierarchy'], name='idx_location_hierarchy'),
           ),
       ]
   ```

2. Update the Location model to include the new field:
   ```python
   class Location(models.Model):
       locationId = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
       siteId = models.ForeignKey(Site, on_delete=models.CASCADE, related_name='locations')
       name = models.CharField(max_length=100)
       locationType = models.CharField(max_length=50)
       description = models.TextField(blank=True, null=True)
       parentLocationId = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
       location_hierarchy = models.TextField(blank=True, null=True, help_text='Stores the full hierarchical path of the location')
       isActive = models.BooleanField(default=True)
       createdAt = models.DateTimeField(auto_now_add=True)
       updatedAt = models.DateTimeField(auto_now=True)
       createdBy = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_locations')
       updatedBy = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_locations')

       class Meta:
           indexes = [
               models.Index(fields=['location_hierarchy'], name='idx_location_hierarchy'),
               # ... other existing indexes
           ]
   ```

3. Create a data migration to populate the location_hierarchy field for existing locations:
   ```python
   def populate_location_hierarchy(apps, schema_editor):
       Location = apps.get_model('assets', 'Location')
       
       # Get all locations
       locations = Location.objects.all()
       
       # Helper function to build hierarchy path
       def build_hierarchy_path(location):
           path = []
           current = location
           
           # Traverse up the hierarchy
           while current:
               path.insert(0, str(current.locationId))
               current = current.parentLocationId
               
               # Prevent infinite loops in case of circular references
               if current and current.locationId in path:
                   break
           
           return '/' + '/'.join(path) + '/'
       
       # Update locations with no children first (bottom-up approach)
       updated = []
       while locations.exclude(locationId__in=updated).exists():
           for location in locations.exclude(locationId__in=updated):
               # Check if all children (if any) have been updated
               children = Location.objects.filter(parentLocationId=location.locationId)
               if not children.exists() or all(child.locationId in updated for child in children):
                   location.location_hierarchy = build_hierarchy_path(location)
                   location.save(update_fields=['location_hierarchy'])
                   updated.append(location.locationId)
   
   class Migration(migrations.Migration):
       dependencies = [
           ('assets', 'previous_migration'),  # The migration that adds the location_hierarchy field
       ]

       operations = [
           migrations.RunPython(populate_location_hierarchy, migrations.RunPython.noop),
       ]
   ```

### API Endpoints

1. Update the Location serializer to include the location_hierarchy field:
   ```python
   class LocationSerializer(serializers.ModelSerializer):
       class Meta:
           model = Location
           fields = [
               'locationId', 'siteId', 'name', 'locationType', 'description',
               'parentLocationId', 'location_hierarchy', 'isActive',
               'createdAt', 'updatedAt', 'createdBy', 'updatedBy'
           ]
   ```

2. Update the location list endpoint to support filtering by hierarchy:
   ```python
   class LocationListView(APIView):
       def get(self, request):
           # Get query parameters
           site_id = request.query_params.get('siteId')
           search = request.query_params.get('search')
           location_type = request.query_params.get('locationType')
           parent_location_id = request.query_params.get('parentLocationId')
           is_active = request.query_params.get('isActive')
           hierarchy_path = request.query_params.get('hierarchyPath')
           
           # Build query
           query = Q()
           
           if site_id:
               query &= Q(siteId=site_id)
           
           if search:
               query &= Q(name__icontains=search)
           
           if location_type:
               query &= Q(locationType=location_type)
           
           if parent_location_id:
               query &= Q(parentLocationId=parent_location_id)
           elif parent_location_id == '':
               query &= Q(parentLocationId__isnull=True)
           
           if is_active is not None:
               is_active = is_active.lower() == 'true'
               query &= Q(isActive=is_active)
           
           # New filter for hierarchy path
           if hierarchy_path:
               query &= Q(location_hierarchy__startswith=hierarchy_path)
           
           # Execute query with pagination
           # ... rest of the method remains the same
   ```

### Business Logic

1. Update the location creation service to set the location_hierarchy field:
   ```python
   def create_location(location_data, current_user):
       # ... existing validation code ...
       
       # Generate unique ID
       location_id = generate_uuid()
       
       # Set audit fields
       location_data['locationId'] = location_id
       location_data['createdBy'] = current_user.id
       location_data['updatedBy'] = current_user.id
       
       # Calculate location hierarchy
       parent_location_id = location_data.get('parentLocationId')
       if parent_location_id:
           parent_location = db.get('Location', {'locationId': parent_location_id})
           if parent_location:
               parent_hierarchy = parent_location.get('location_hierarchy', f'/{parent_location_id}/')
               location_data['location_hierarchy'] = f"{parent_hierarchy[:-1]}/{location_id}/"
           else:
               location_data['location_hierarchy'] = f"/{location_id}/"
       else:
           location_data['location_hierarchy'] = f"/{location_id}/"
       
       # Insert into database
       db.insert('Location', location_data)
       
       # Return complete location record
       return get_location_by_id(location_id)
   ```

2. Update the location update service to update the location_hierarchy field when parent changes:
   ```python
   def update_location(location_id, update_data, current_user):
       # Retrieve current location data
       current_location = get_location_by_id(location_id)
       if not current_location:
           raise NotFoundError("Location not found")
       
       # Check if parent is changing
       if 'parentLocationId' in update_data and update_data['parentLocationId'] != current_location.get('parentLocationId'):
           # Validate new parent
           new_parent_id = update_data['parentLocationId']
           
           # Prevent circular references
           if new_parent_id:
               if new_parent_id == location_id:
                   raise ValidationError("Location cannot be its own parent")
               
               # Check if the new parent would create a circular reference
               if is_circular_reference(location_id, new_parent_id, []):
                   raise ValidationError("Circular reference detected in location hierarchy")
               
               # Get new parent's hierarchy
               new_parent = db.get('Location', {'locationId': new_parent_id})
               if not new_parent:
                   raise ValidationError("Parent location not found")
               
               parent_hierarchy = new_parent.get('location_hierarchy', f'/{new_parent_id}/')
               new_hierarchy = f"{parent_hierarchy[:-1]}/{location_id}/"
           else:
               new_hierarchy = f"/{location_id}/"
           
           # Update this location's hierarchy
           update_data['location_hierarchy'] = new_hierarchy
           
           # Begin transaction to update this location and all its descendants
           with db.transaction():
               # Update this location
               db.update('Location', {'locationId': location_id}, update_data)
               
               # Update all descendants recursively
               update_descendants_hierarchy(location_id, new_hierarchy)
       else:
           # No parent change, just update the location
           db.update('Location', {'locationId': location_id}, update_data)
       
       # Return updated location
       return get_location_by_id(location_id)
   ```

3. Implement helper function to update descendants' hierarchies:
   ```python
   def update_descendants_hierarchy(parent_id, parent_hierarchy):
       # Get all direct children
       children = db.query('Location', {'parentLocationId': parent_id})
       
       for child in children:
           child_id = child['locationId']
           child_hierarchy = f"{parent_hierarchy[:-1]}/{child_id}/"
           
           # Update child's hierarchy
           db.update('Location', {'locationId': child_id}, {'location_hierarchy': child_hierarchy})
           
           # Recursively update this child's descendants
           update_descendants_hierarchy(child_id, child_hierarchy)
   ```

4. Add a function to get all locations in a hierarchy:
   ```python
   def get_locations_in_hierarchy(hierarchy_path):
       # Query locations that have the given path as a prefix of their hierarchy
       locations = db.query('Location', {'location_hierarchy__startswith': hierarchy_path})
       return locations
   ```

## Frontend Tasks

### UI Components

1. Update the LocationDetail component to display the location hierarchy:
   ```tsx
   // LocationDetail.tsx
   import React from 'react';
   import { Typography, Breadcrumbs, Link } from '@mui/material';
   
   interface LocationDetailProps {
     location: {
       locationId: string;
       name: string;
       locationType: string;
       description?: string;
       location_hierarchy?: string;
       // ... other fields
     };
     onNavigateToLocation?: (locationId: string) => void;
   }
   
   const LocationDetail: React.FC<LocationDetailProps> = ({ location, onNavigateToLocation }) => {
     // Parse the hierarchy path into location IDs
     const hierarchyIds = location.location_hierarchy
       ? location.location_hierarchy.split('/').filter(id => id)
       : [];
     
     // Fetch location names for the breadcrumb (in a real implementation, you'd use a cache or context)
     const [hierarchyNames, setHierarchyNames] = useState<Record<string, string>>({});
     
     useEffect(() => {
       const fetchLocationNames = async () => {
         const names: Record<string, string> = {};
         
         for (const id of hierarchyIds) {
           if (id === location.locationId) {
             names[id] = location.name;
           } else {
             try {
               const response = await api.get(`/api/master/locations/${id}`);
               names[id] = response.data.name;
             } catch (error) {
               console.error(`Error fetching location name for ${id}:`, error);
               names[id] = 'Unknown';
             }
           }
         }
         
         setHierarchyNames(names);
       };
       
       if (hierarchyIds.length > 0) {
         fetchLocationNames();
       }
     }, [location.location_hierarchy, location.locationId, location.name]);
     
     return (
       <div>
         {/* Location hierarchy breadcrumb */}
         {hierarchyIds.length > 0 && (
           <Breadcrumbs aria-label="location hierarchy">
             {hierarchyIds.map((id, index) => {
               const isLast = index === hierarchyIds.length - 1;
               
               return isLast ? (
                 <Typography key={id} color="text.primary">
                   {hierarchyNames[id] || 'Loading...'}
                 </Typography>
               ) : (
                 <Link
                   key={id}
                   color="inherit"
                   href="#"
                   onClick={(e) => {
                     e.preventDefault();
                     if (onNavigateToLocation) {
                       onNavigateToLocation(id);
                     }
                   }}
                 >
                   {hierarchyNames[id] || 'Loading...'}
                 </Link>
               );
             })}
           </Breadcrumbs>
         )}
         
         {/* Rest of the location details */}
         <Typography variant="h5">{location.name}</Typography>
         <Typography variant="subtitle1">{location.locationType}</Typography>
         {location.description && (
           <Typography variant="body1">{location.description}</Typography>
         )}
         {/* ... other location details */}
       </div>
     );
   };
   
   export default LocationDetail;
   ```

2. Update the LocationList component to display hierarchical information:
   ```tsx
   // LocationList.tsx
   import React from 'react';
   import { Table, TableBody, TableCell, TableHead, TableRow, Chip } from '@mui/material';
   
   interface LocationListProps {
     locations: Array<{
       locationId: string;
       name: string;
       locationType: string;
       location_hierarchy?: string;
       // ... other fields
     }>;
     onSelectLocation: (locationId: string) => void;
   }
   
   const LocationList: React.FC<LocationListProps> = ({ locations, onSelectLocation }) => {
     // Helper function to get hierarchy depth
     const getHierarchyDepth = (hierarchy?: string) => {
       if (!hierarchy) return 0;
       return (hierarchy.match(/\//g) || []).length - 1;
     };
     
     // Helper function to format location name with indentation based on hierarchy
     const formatLocationName = (location: { name: string; location_hierarchy?: string }) => {
       const depth = getHierarchyDepth(location.location_hierarchy);
       const indentation = depth > 1 ? `${'\u00A0'.repeat((depth - 1) * 4)}└─ ` : '';
       return `${indentation}${location.name}`;
     };
     
     return (
       <Table>
         <TableHead>
           <TableRow>
             <TableCell>Name</TableCell>
             <TableCell>Type</TableCell>
             <TableCell>Level</TableCell>
             {/* ... other columns */}
           </TableRow>
         </TableHead>
         <TableBody>
           {locations.map(location => (
             <TableRow 
               key={location.locationId}
               onClick={() => onSelectLocation(location.locationId)}
               hover
             >
               <TableCell>{formatLocationName(location)}</TableCell>
               <TableCell>{location.locationType}</TableCell>
               <TableCell>
                 <Chip 
                   label={`Level ${getHierarchyDepth(location.location_hierarchy)}`} 
                   size="small" 
                   color={getHierarchyDepth(location.location_hierarchy) === 1 ? "primary" : "default"}
                 />
               </TableCell>
               {/* ... other cells */}
             </TableRow>
           ))}
         </TableBody>
       </Table>
     );
   };
   
   export default LocationList;
   ```

### API Integration

1. Update the location service to include the location_hierarchy field:
   ```typescript
   // locationService.ts
   
   interface Location {
     locationId: string;
     siteId: string;
     name: string;
     locationType: string;
     description?: string;
     parentLocationId?: string;
     location_hierarchy?: string;
     isActive: boolean;
     // ... other fields
   }
   
   async function getLocations(params: {
     siteId?: string;
     search?: string;
     locationType?: string;
     parentLocationId?: string;
     isActive?: boolean;
     hierarchyPath?: string;  // New parameter
     page?: number;
     pageSize?: number;
     sortBy?: string;
     sortOrder?: 'asc' | 'desc';
   }): Promise<{ totalCount: number; results: Location[] }> {
     try {
       const response = await api.get('/api/master/locations', { params });
       return response.data;
     } catch (error) {
       console.error('Error fetching locations:', error);
       throw error;
     }
   }
   
   async function getLocationById(locationId: string): Promise<Location> {
     try {
       const response = await api.get(`/api/master/locations/${locationId}`);
       return response.data;
     } catch (error) {
       console.error(`Error fetching location ${locationId}:`, error);
       throw error;
     }
   }
   
   async function createLocation(locationData: Omit<Location, 'locationId' | 'location_hierarchy'>): Promise<Location> {
     try {
       const response = await api.post('/api/master/locations', locationData);
       return response.data;
     } catch (error) {
       console.error('Error creating location:', error);
       throw error;
     }
   }
   
   async function updateLocation(locationId: string, locationData: Partial<Omit<Location, 'locationId' | 'location_hierarchy'>>): Promise<Location> {
     try {
       const response = await api.put(`/api/master/locations/${locationId}`, locationData);
       return response.data;
     } catch (error) {
       console.error(`Error updating location ${locationId}:`, error);
       throw error;
     }
   }
   
   // New function to get locations by hierarchy path
   async function getLocationsByHierarchy(hierarchyPath: string): Promise<Location[]> {
     try {
       const response = await api.get('/api/master/locations', {
         params: { hierarchyPath }
       });
       return response.data.results;
     } catch (error) {
       console.error('Error fetching locations by hierarchy:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Update the LocationHierarchy component to use the location_hierarchy field:
   ```tsx
   // LocationHierarchy.tsx
   import React, { useState, useEffect } from 'react';
   import { TreeView, TreeItem } from '@mui/lab';
   import { ExpandMore, ChevronRight } from '@mui/icons-material';
   import { getLocations } from '../../services/locationService';
   
   interface LocationNode {
     locationId: string;
     name: string;
     locationType: string;
     location_hierarchy: string;
     children: LocationNode[];
   }
   
   interface LocationHierarchyProps {
     siteId: string;
     onSelectLocation?: (locationId: string) => void;
   }
   
   const LocationHierarchy: React.FC<LocationHierarchyProps> = ({ siteId, onSelectLocation }) => {
     const [locations, setLocations] = useState<LocationNode[]>([]);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState<string | null>(null);
     
     useEffect(() => {
       const fetchLocations = async () => {
         try {
           setLoading(true);
           const response = await getLocations({ siteId });
           
           // Build hierarchy tree
           const locationMap: Record<string, LocationNode> = {};
           const rootNodes: LocationNode[] = [];
           
           // First pass: create all nodes
           response.results.forEach(location => {
             locationMap[location.locationId] = {
               ...location,
               children: []
             };
           });
           
           // Second pass: build the tree
           response.results.forEach(location => {
             const node = locationMap[location.locationId];
             
             if (!location.parentLocationId) {
               rootNodes.push(node);
             } else if (locationMap[location.parentLocationId]) {
               locationMap[location.parentLocationId].children.push(node);
             }
           });
           
           // Sort nodes by name at each level
           const sortNodes = (nodes: LocationNode[]) => {
             nodes.sort((a, b) => a.name.localeCompare(b.name));
             nodes.forEach(node => {
               if (node.children.length > 0) {
                 sortNodes(node.children);
               }
             });
           };
           
           sortNodes(rootNodes);
           setLocations(rootNodes);
         } catch (err) {
           setError('Failed to load locations');
           console.error(err);
         } finally {
           setLoading(false);
         }
       };
       
       if (siteId) {
         fetchLocations();
       }
     }, [siteId]);
     
     const renderTree = (node: LocationNode) => (
       <TreeItem
         key={node.locationId}
         nodeId={node.locationId}
         label={`${node.name} (${node.locationType})`}
         onClick={() => onSelectLocation && onSelectLocation(node.locationId)}
       >
         {node.children.map(childNode => renderTree(childNode))}
       </TreeItem>
     );
     
     if (loading) return <div>Loading...</div>;
     if (error) return <div>Error: {error}</div>;
     
     return (
       <TreeView
         defaultCollapseIcon={<ExpandMore />}
         defaultExpandIcon={<ChevronRight />}
       >
         {locations.map(node => renderTree(node))}
       </TreeView>
     );
   };
   
   export default LocationHierarchy;
   ```

2. Update the LocationManagement page to support filtering by hierarchy:
   ```tsx
   // LocationList.tsx
   import React, { useState, useEffect } from 'react';
   import { 
     TextField, Button, FormControl, InputLabel, Select, MenuItem,
     Grid, Paper, Typography, Divider, Breadcrumbs, Link
   } from '@mui/material';
   import { getLocations, getLocationById } from '../../services/locationService';
   
   const LocationList: React.FC = () => {
     const [locations, setLocations] = useState([]);
     const [filters, setFilters] = useState({
       siteId: '',
       search: '',
       locationType: '',
       parentLocationId: '',
       hierarchyPath: '',
       isActive: true
     });
     const [currentHierarchy, setCurrentHierarchy] = useState<Array<{id: string, name: string}>>([]);
     
     // Fetch locations based on filters
     useEffect(() => {
       const fetchLocations = async () => {
         try {
           const response = await getLocations(filters);
           setLocations(response.results);
         } catch (error) {
           console.error('Error fetching locations:', error);
         }
       };
       
       fetchLocations();
     }, [filters]);
     
     // Fetch hierarchy names when hierarchyPath changes
     useEffect(() => {
       const fetchHierarchyNames = async () => {
         if (!filters.hierarchyPath) {
           setCurrentHierarchy([]);
           return;
         }
         
         const locationIds = filters.hierarchyPath.split('/').filter(id => id);
         const hierarchy = [];
         
         for (const id of locationIds) {
           try {
             const location = await getLocationById(id);
             hierarchy.push({ id, name: location.name });
           } catch (error) {
             console.error(`Error fetching location ${id}:`, error);
             hierarchy.push({ id, name: 'Unknown' });
           }
         }
         
         setCurrentHierarchy(hierarchy);
       };
       
       fetchHierarchyNames();
     }, [filters.hierarchyPath]);
     
     // Handle clicking on a location to drill down
     const handleLocationClick = (locationId: string, locationHierarchy: string) => {
       setFilters(prev => ({
         ...prev,
         hierarchyPath: locationHierarchy
       }));
     };
     
     // Handle breadcrumb navigation
     const handleBreadcrumbClick = (index: number) => {
       if (index < 0) {
         // Clear hierarchy filter
         setFilters(prev => ({
           ...prev,
           hierarchyPath: ''
         }));
       } else {
         // Navigate to specific level in hierarchy
         const newPath = '/' + currentHierarchy.slice(0, index + 1).map(item => item.id).join('/') + '/';
         setFilters(prev => ({
           ...prev,
           hierarchyPath: newPath
         }));
       }
     };
     
     return (
       <div>
         {/* Filter controls */}
         <Paper sx={{ p: 2, mb: 2 }}>
           <Grid container spacing={2}>
             {/* ... other filter controls ... */}
             
             {/* Hierarchy breadcrumb navigation */}
             {currentHierarchy.length > 0 && (
               <Grid item xs={12}>
                 <Breadcrumbs>
                   <Link 
                     href="#" 
                     onClick={(e) => {
                       e.preventDefault();
                       handleBreadcrumbClick(-1);
                     }}
                   >
                     All Locations
                   </Link>
                   
                   {currentHierarchy.map((item, index) => {
                     const isLast = index === currentHierarchy.length - 1;
                     
                     return isLast ? (
                       <Typography key={item.id} color="text.primary">
                         {item.name}
                       </Typography>
                     ) : (
                       <Link
                         key={item.id}
                         href="#"
                         onClick={(e) => {
                           e.preventDefault();
                           handleBreadcrumbClick(index);
                         }}
                       >
                         {item.name}
                       </Link>
                     );
                   })}
                 </Breadcrumbs>
               </Grid>
             )}
           </Grid>
         </Paper>
         
         {/* Location list */}
         <LocationListTable 
           locations={locations} 
           onSelectLocation={handleLocationClick} 
         />
       </div>
     );
   };
   
   export default LocationList;
   ```

## Dependencies & Assumptions

### Prerequisites
- Access to the database schema to create migration
- Understanding of the existing Location model and related code
- Ability to test the system thoroughly after changes

### Assumptions
- The Location table already exists with a parentLocationId field for establishing hierarchy
- The hierarchy will be represented as a path of location IDs separated by slashes (e.g., "/root_id/parent_id/child_id/")
- The maximum depth of the hierarchy is not expected to exceed database limitations for text field length
- The system will maintain hierarchy integrity (no circular references)

### Risks
- Performance impact for very deep hierarchies or large number of locations
- Potential for data inconsistency if hierarchy updates fail midway
- Migration might take significant time for large datasets