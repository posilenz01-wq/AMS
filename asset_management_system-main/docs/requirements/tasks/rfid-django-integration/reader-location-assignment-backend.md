# Reader Location Assignment - Backend Tasks

## Overview

This document outlines the backend tasks required to implement the Reader Location Assignment functionality. The implementation will allow Asset Managers to assign RFID readers to specific locations in the location hierarchy, enabling proper tracking of asset movements.

## User Story Reference

**Reader Location Assignment**

As an Asset Manager, I want to assign RFID readers to specific locations in the location hierarchy, so that asset movements can be properly tracked and associated with the correct locations.

## Backend Tasks

### Database Changes

1. **Update Reader Model**
   - Ensure the Reader model has a proper foreign key relationship to the Location model:
     ```python
     class Reader(models.Model):
         # Existing fields...
         location = models.ForeignKey(
             'Location',
             on_delete=models.SET_NULL,
             null=True,
             related_name='readers',
             verbose_name='Location'
         )
         # Other fields...
     ```
   - Add a method to get the full location hierarchy path:
     ```python
     def get_location_hierarchy(self):
         """Return the full location hierarchy path for this reader."""
         if not self.location:
             return []
         
         hierarchy = []
         current = self.location
         
         while current:
             hierarchy.insert(0, current)
             current = current.parent
         
         return hierarchy
     ```

2. **Update Location Model**
   - Ensure the Location model has a hierarchical structure:
     ```python
     class Location(models.Model):
         name = models.CharField(max_length=100, verbose_name='Location Name')
         code = models.CharField(max_length=50, unique=True, verbose_name='Location Code')
         parent = models.ForeignKey(
             'self',
             on_delete=models.CASCADE,
             null=True,
             blank=True,
             related_name='children',
             verbose_name='Parent Location'
         )
         # Other fields...
         
         def get_ancestors(self):
             """Return all ancestors of this location in order."""
             ancestors = []
             current = self.parent
             
             while current:
                 ancestors.insert(0, current)
                 current = current.parent
             
             return ancestors
         
         def get_descendants(self):
             """Return all descendants of this location."""
             descendants = []
             
             def collect_descendants(location):
                 children = location.children.all()
                 for child in children:
                     descendants.append(child)
                     collect_descendants(child)
             
             collect_descendants(self)
             return descendants
         
         def is_ancestor_of(self, location):
             """Check if this location is an ancestor of the given location."""
             current = location.parent
             
             while current:
                 if current == self:
                     return True
                 current = current.parent
             
             return False
         
         def is_descendant_of(self, location):
             """Check if this location is a descendant of the given location."""
             return location.is_ancestor_of(self)
     ```

### API Endpoints

1. **Reader Location Assignment API**
   - Update the Reader serializer to include location information:
     ```python
     class ReaderSerializer(serializers.ModelSerializer):
         location_name = serializers.StringRelatedField(source='location.name', read_only=True)
         location_path = serializers.SerializerMethodField(read_only=True)
         
         class Meta:
             model = Reader
             fields = [
                 # Existing fields...
                 'location',
                 'location_name',
                 'location_path',
                 # Other fields...
             ]
         
         def get_location_path(self, obj):
             """Return the full location path as a string."""
             if not obj.location:
                 return ''
             
             hierarchy = obj.get_location_hierarchy()
             return ' > '.join([loc.name for loc in hierarchy])
     ```
   - Ensure the Reader API endpoints support location assignment:
     - POST /api/readers/ - Create a reader with location
     - PUT/PATCH /api/readers/{id}/ - Update a reader's location
     - GET /api/readers/?location={id} - Filter readers by location

2. **Location Hierarchy API**
   - Create an API endpoint to retrieve the location hierarchy:
     ```python
     class LocationHierarchyView(APIView):
         permission_classes = [IsAuthenticated]
         
         def get(self, request):
             """Return the complete location hierarchy."""
             # Get all root locations (those without a parent)
             root_locations = Location.objects.filter(parent=None)
             
             # Build the hierarchy
             hierarchy = []
             for root in root_locations:
                 hierarchy.append(self._build_location_tree(root))
             
             return Response(hierarchy)
         
         def _build_location_tree(self, location):
             """Recursively build a location tree."""
             children = location.children.all()
             
             return {
                 'id': location.id,
                 'name': location.name,
                 'code': location.code,
                 'children': [self._build_location_tree(child) for child in children]
             }
     ```
   - Add the URL pattern:
     ```python
     path('api/locations/hierarchy/', LocationHierarchyView.as_view(), name='location-hierarchy'),
     ```

3. **Readers by Location API**
   - Create an API endpoint to retrieve readers by location, including descendants:
     ```python
     class ReadersByLocationView(generics.ListAPIView):
         serializer_class = ReaderSerializer
         permission_classes = [IsAuthenticated]
         
         def get_queryset(self):
             """Return readers for a location and its descendants."""
             location_id = self.kwargs.get('location_id')
             
             try:
                 location = Location.objects.get(id=location_id)
                 
                 # Get all descendant locations
                 descendants = location.get_descendants()
                 
                 # Include the location itself
                 location_ids = [location.id] + [desc.id for desc in descendants]
                 
                 # Return readers for all these locations
                 return Reader.objects.filter(location_id__in=location_ids)
             except Location.DoesNotExist:
                 return Reader.objects.none()
     ```
   - Add the URL pattern:
     ```python
     path('api/locations/<int:location_id>/readers/', ReadersByLocationView.as_view(), name='location-readers'),
     ```

### Business Logic

1. **Location Matching Logic**
   - Implement logic to match asset movements with locations based on the reader's assigned location:
     ```python
     def match_asset_movement_with_location(asset_id, reader_id):
         """Match an asset movement with a location based on the reader."""
         try:
             reader = Reader.objects.get(id=reader_id)
             asset = Asset.objects.get(id=asset_id)
             
             if not reader.location:
                 return None
             
             # Get the reader's location and its ancestors
             location_hierarchy = reader.get_location_hierarchy()
             
             # Check for transfer requests that match any location in the hierarchy
             transfer_requests = TransferRequest.objects.filter(
                 asset=asset,
                 status='PENDING',
                 destination_location__in=location_hierarchy
             )
             
             if transfer_requests.exists():
                 # Match with the most specific location in the hierarchy
                 # that has a pending transfer request
                 for location in reversed(location_hierarchy):
                     matching_request = transfer_requests.filter(
                         destination_location=location
                     ).first()
                     
                     if matching_request:
                         return matching_request
             
             # If no matching transfer request, just record the movement
             # at the reader's assigned location
             return reader.location
         except (Reader.DoesNotExist, Asset.DoesNotExist):
             return None
     ```

2. **Asset Movement Tracking**
   - Implement logic to track asset movements using reader location information:
     ```python
     def track_asset_movement(asset_id, reader_id, timestamp=None):
         """Track an asset movement using reader location information."""
         try:
             reader = Reader.objects.get(id=reader_id)
             asset = Asset.objects.get(id=asset_id)
             
             if not reader.location:
                 return None
             
             if timestamp is None:
                 from django.utils import timezone
                 timestamp = timezone.now()
             
             # Determine movement type based on reader type
             movement_type = None
             if reader.reader_type == 'ENTRY':
                 movement_type = 'ENTRY'
             elif reader.reader_type == 'EXIT':
                 movement_type = 'EXIT'
             else:
                 movement_type = 'PRESENCE'
             
             # Create asset movement record
             movement = AssetMovement.objects.create(
                 asset=asset,
                 reader=reader,
                 location=reader.location,
                 timestamp=timestamp,
                 movement_type=movement_type
             )
             
             # Update asset's current location if this is an entry movement
             if movement_type == 'ENTRY':
                 asset.current_location = reader.location
                 asset.last_seen = timestamp
                 asset.save()
             
             # If this is an exit movement, only update last_seen
             elif movement_type == 'EXIT':
                 asset.last_seen = timestamp
                 asset.save()
             
             # For presence, just update last_seen
             else:
                 asset.last_seen = timestamp
                 asset.save()
             
             return movement
         except (Reader.DoesNotExist, Asset.DoesNotExist):
             return None
     ```

3. **Hierarchical Location Matching**
   - Implement logic to support hierarchical location matching:
     ```python
     def is_location_match(actual_location, expected_location):
         """
         Check if actual_location matches expected_location or any of its ancestors.
         This allows for hierarchical location matching.
         """
         if actual_location == expected_location:
             return True
         
         # Check if expected_location is an ancestor of actual_location
         return expected_location.is_ancestor_of(actual_location)
     ```

### Admin Interface

1. **Reader Admin Location Integration**
   - Update the Reader admin interface to include location selection:
     ```python
     @admin.register(Reader)
     class ReaderAdmin(admin.ModelAdmin):
         # Existing fields...
         list_display = ['name', 'device_id', 'location', 'reader_type', 'is_active']
         list_filter = ['reader_type', 'is_active', 'location']
         search_fields = ['name', 'device_id']
         
         # Add a hierarchical location filter
         class LocationHierarchyFilter(admin.SimpleListFilter):
             title = 'location hierarchy'
             parameter_name = 'location_hierarchy'
             
             def lookups(self, request, model_admin):
                 # Get all root locations
                 roots = Location.objects.filter(parent=None)
                 
                 # Build a list of (id, name) tuples for all locations
                 # with proper indentation to show hierarchy
                 result = []
                 
                 def add_location(location, depth=0):
                     indent = '-- ' * depth
                     result.append((str(location.id), f'{indent}{location.name}'))
                     
                     for child in location.children.all():
                         add_location(child, depth + 1)
                 
                 for root in roots:
                     add_location(root)
                 
                 return result
             
             def queryset(self, request, queryset):
                 if not self.value():
                     return queryset
                 
                 try:
                     location = Location.objects.get(id=self.value())
                     descendants = location.get_descendants()
                     location_ids = [location.id] + [desc.id for desc in descendants]
                     return queryset.filter(location_id__in=location_ids)
                 except Location.DoesNotExist:
                     return queryset
         
         list_filter = [LocationHierarchyFilter, 'reader_type', 'is_active']
     ```

2. **Location Admin Reader Integration**
   - Update the Location admin interface to show assigned readers:
     ```python
     @admin.register(Location)
     class LocationAdmin(admin.ModelAdmin):
         list_display = ['name', 'code', 'parent', 'reader_count']
         list_filter = ['parent']
         search_fields = ['name', 'code']
         
         def reader_count(self, obj):
             """Return the number of readers assigned to this location."""
             return obj.readers.count()
         reader_count.short_description = 'Readers'
         
         def get_queryset(self, request):
             """Prefetch related readers for performance."""
             return super().get_queryset(request).prefetch_related('readers')
         
         # Add an inline for readers
         class ReaderInline(admin.TabularInline):
             model = Reader
             fields = ['name', 'device_id', 'reader_type', 'is_active']
             readonly_fields = ['name', 'device_id', 'reader_type', 'is_active']
             extra = 0
             can_delete = False
             
             def has_add_permission(self, request, obj=None):
                 return False
             
             def has_change_permission(self, request, obj=None):
                 return False
         
         inlines = [ReaderInline]
     ```

### Testing

1. **Model Tests**
   - Write tests for the location hierarchy methods:
     ```python
     class LocationHierarchyTest(TestCase):
         def setUp(self):
             # Create a location hierarchy
             self.root = Location.objects.create(name='Root', code='ROOT')
             self.building = Location.objects.create(
                 name='Building', code='BLDG', parent=self.root
             )
             self.floor = Location.objects.create(
                 name='Floor 1', code='FL1', parent=self.building
             )
             self.room = Location.objects.create(
                 name='Room 101', code='RM101', parent=self.floor
             )
         
         def test_get_ancestors(self):
             ancestors = self.room.get_ancestors()
             self.assertEqual(len(ancestors), 3)
             self.assertEqual(ancestors[0], self.root)
             self.assertEqual(ancestors[1], self.building)
             self.assertEqual(ancestors[2], self.floor)
         
         def test_get_descendants(self):
             descendants = self.root.get_descendants()
             self.assertEqual(len(descendants), 3)
             self.assertIn(self.building, descendants)
             self.assertIn(self.floor, descendants)
             self.assertIn(self.room, descendants)
         
         def test_is_ancestor_of(self):
             self.assertTrue(self.root.is_ancestor_of(self.room))
             self.assertTrue(self.building.is_ancestor_of(self.room))
             self.assertTrue(self.floor.is_ancestor_of(self.room))
             self.assertFalse(self.room.is_ancestor_of(self.root))
         
         def test_is_descendant_of(self):
             self.assertTrue(self.room.is_descendant_of(self.root))
             self.assertTrue(self.room.is_descendant_of(self.building))
             self.assertTrue(self.room.is_descendant_of(self.floor))
             self.assertFalse(self.root.is_descendant_of(self.room))
     ```

2. **API Tests**
   - Write tests for the location hierarchy API:
     ```python
     class LocationHierarchyAPITest(APITestCase):
         def setUp(self):
             self.user = User.objects.create_user(
                 username='testuser',
                 password='testpassword'
             )
             self.client.force_authenticate(user=self.user)
             
             # Create a location hierarchy
             self.root = Location.objects.create(name='Root', code='ROOT')
             self.building = Location.objects.create(
                 name='Building', code='BLDG', parent=self.root
             )
             self.floor = Location.objects.create(
                 name='Floor 1', code='FL1', parent=self.building
             )
             self.room = Location.objects.create(
                 name='Room 101', code='RM101', parent=self.floor
             )
         
         def test_location_hierarchy_api(self):
             response = self.client.get('/api/locations/hierarchy/')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             
             # Check that the hierarchy is correct
             self.assertEqual(len(response.data), 1)  # One root
             root_data = response.data[0]
             self.assertEqual(root_data['name'], 'Root')
             self.assertEqual(len(root_data['children']), 1)  # One building
             
             building_data = root_data['children'][0]
             self.assertEqual(building_data['name'], 'Building')
             self.assertEqual(len(building_data['children']), 1)  # One floor
             
             floor_data = building_data['children'][0]
             self.assertEqual(floor_data['name'], 'Floor 1')
             self.assertEqual(len(floor_data['children']), 1)  # One room
             
             room_data = floor_data['children'][0]
             self.assertEqual(room_data['name'], 'Room 101')
             self.assertEqual(len(room_data['children']), 0)  # No children
     ```

3. **Integration Tests**
   - Write tests for the asset movement tracking with location hierarchy:
     ```python
     class AssetMovementLocationTest(TestCase):
         def setUp(self):
             # Create a location hierarchy
             self.root = Location.objects.create(name='Root', code='ROOT')
             self.building = Location.objects.create(
                 name='Building', code='BLDG', parent=self.root
             )
             self.floor = Location.objects.create(
                 name='Floor 1', code='FL1', parent=self.building
             )
             self.room = Location.objects.create(
                 name='Room 101', code='RM101', parent=self.floor
             )
             
             # Create readers at different levels
             self.building_reader = Reader.objects.create(
                 name='Building Reader',
                 device_id='BLDG-RDR',
                 location=self.building,
                 reader_type='ENTRY'
             )
             
             self.room_reader = Reader.objects.create(
                 name='Room Reader',
                 device_id='ROOM-RDR',
                 location=self.room,
                 reader_type='ENTRY'
             )
             
             # Create an asset
             self.asset = Asset.objects.create(
                 name='Test Asset',
                 asset_id='ASSET-001'
             )
             
             # Create a transfer request for the room
             self.transfer_request = TransferRequest.objects.create(
                 asset=self.asset,
                 destination_location=self.room,
                 status='PENDING'
             )
         
         def test_hierarchical_location_matching(self):
             # Test that a scan at the building entrance matches a transfer request for a room
             match = match_asset_movement_with_location(
                 self.asset.id, self.building_reader.id
             )
             
             self.assertIsNotNone(match)
             self.assertEqual(match, self.transfer_request)
             
             # Test that a scan at the room entrance also matches
             match = match_asset_movement_with_location(
                 self.asset.id, self.room_reader.id
             )
             
             self.assertIsNotNone(match)
             self.assertEqual(match, self.transfer_request)
     ```

## Dependencies

- Location Master with hierarchical location structure must be implemented
- Reader Registration and Management functionality must be implemented
- Asset tracking functionality must be implemented

## Assumptions

- The system has a Location model with a hierarchical structure
- The system has a Reader model for storing reader information
- The system has an Asset model for tracking assets
- The system has a TransferRequest model for tracking asset transfers

## Notes

- The system supports hierarchical location matching, where a scan at a higher level in the hierarchy (e.g., building entrance) can be matched with a transfer request for a more specific location within that hierarchy (e.g., specific room)
- Location matching logic will consider a match valid if it occurs at any level of the hierarchy above the specific location