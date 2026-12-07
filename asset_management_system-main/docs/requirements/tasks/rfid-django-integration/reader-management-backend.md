# Reader Registration and Management - Backend Tasks

## Overview

This document outlines the backend tasks required to implement the Reader Registration and Management functionality. The implementation will allow Asset Managers to register, view, edit, and delete RFID readers in the system.

## User Story Reference

**Reader Registration and Management**

As an Asset Manager, I want to register and manage RFID readers in the system, so that I can track and monitor assets using RFID technology.

## Backend Tasks

### Database Changes

1. **Create Reader Model**
   - Create a new model for RFID readers with the following fields:
     ```python
     class Reader(models.Model):
         name = models.CharField(max_length=100, unique=True, verbose_name='Reader Name')
         device_id = models.CharField(max_length=100, unique=True, verbose_name='Device ID')
         ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP Address')
         port = models.PositiveIntegerField(null=True, blank=True, verbose_name='Port')
         key = models.CharField(max_length=255, verbose_name='Authentication Key')
         location = models.ForeignKey(
             'Location',
             on_delete=models.SET_NULL,
             null=True,
             related_name='readers',
             verbose_name='Location'
         )
         reader_type = models.CharField(
             max_length=10,
             choices=[
                 ('ENTRY', 'Entry'),
                 ('EXIT', 'Exit'),
                 ('OTHER', 'Other'),
             ],
             default='OTHER',
             verbose_name='Reader Type'
         )
         is_active = models.BooleanField(default=True, verbose_name='Is Active')
         created_at = models.DateTimeField(auto_now_add=True, verbose_name='Created At')
         updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated At')
         last_seen = models.DateTimeField(null=True, blank=True, verbose_name='Last Seen')
         
         def __str__(self):
             return self.name
             
         class Meta:
             ordering = ['name']
             verbose_name = 'RFID Reader'
             verbose_name_plural = 'RFID Readers'
     ```
   - Create and run a migration to create the database table

2. **Create Reader Activity Log Model**
   - Create a model to track reader activity:
     ```python
     class ReaderActivityLog(models.Model):
         reader = models.ForeignKey(
             'Reader',
             on_delete=models.CASCADE,
             related_name='activity_logs',
             verbose_name='Reader'
         )
         activity_type = models.CharField(
             max_length=20,
             choices=[
                 ('CONNECT', 'Connect'),
                 ('DISCONNECT', 'Disconnect'),
                 ('AUTH_SUCCESS', 'Authentication Success'),
                 ('AUTH_FAILURE', 'Authentication Failure'),
                 ('DATA_RECEIVED', 'Data Received'),
                 ('ERROR', 'Error'),
             ],
             verbose_name='Activity Type'
         )
         timestamp = models.DateTimeField(auto_now_add=True, verbose_name='Timestamp')
         details = models.JSONField(null=True, blank=True, verbose_name='Details')
         
         class Meta:
             ordering = ['-timestamp']
             verbose_name = 'Reader Activity Log'
             verbose_name_plural = 'Reader Activity Logs'
     ```
   - Create and run a migration to create the database table

### API Endpoints

1. **Reader List and Create API**
   - Create a serializer for the Reader model:
     ```python
     class ReaderSerializer(serializers.ModelSerializer):
         location_name = serializers.StringRelatedField(source='location.name', read_only=True)
         
         class Meta:
             model = Reader
             fields = [
                 'id', 'name', 'device_id', 'ip_address', 'port', 'key',
                 'location', 'location_name', 'reader_type', 'is_active',
                 'created_at', 'updated_at', 'last_seen'
             ]
             read_only_fields = ['id', 'created_at', 'updated_at', 'last_seen']
     ```
   - Create a view for listing and creating readers:
     ```python
     class ReaderListCreateView(generics.ListCreateAPIView):
         queryset = Reader.objects.all()
         serializer_class = ReaderSerializer
         permission_classes = [IsAuthenticated, HasReaderManagementPermission]
         filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
         filterset_fields = ['reader_type', 'is_active', 'location']
         search_fields = ['name', 'device_id', 'ip_address']
         ordering_fields = ['name', 'created_at', 'updated_at', 'last_seen']
         
         def perform_create(self, serializer):
             serializer.save()
             # Log the creation
             LogEntry.objects.create(
                 user=self.request.user,
                 content_type=ContentType.objects.get_for_model(Reader),
                 object_id=serializer.instance.id,
                 object_repr=str(serializer.instance),
                 action_flag=ADDITION,
                 change_message='Reader created'
             )
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/', ReaderListCreateView.as_view(), name='reader-list-create'),
     ```

2. **Reader Detail API**
   - Create a view for retrieving, updating, and deleting a reader:
     ```python
     class ReaderDetailView(generics.RetrieveUpdateDestroyAPIView):
         queryset = Reader.objects.all()
         serializer_class = ReaderSerializer
         permission_classes = [IsAuthenticated, HasReaderManagementPermission]
         
         def perform_update(self, serializer):
             serializer.save()
             # Log the update
             LogEntry.objects.create(
                 user=self.request.user,
                 content_type=ContentType.objects.get_for_model(Reader),
                 object_id=serializer.instance.id,
                 object_repr=str(serializer.instance),
                 action_flag=CHANGE,
                 change_message='Reader updated'
             )
         
         def perform_destroy(self, instance):
             # Check if reader is associated with any active tracking
             if instance.has_active_tracking():
                 raise ValidationError(
                     "Cannot delete reader as it is associated with active tracking."
                 )
             
             # Log the deletion
             LogEntry.objects.create(
                 user=self.request.user,
                 content_type=ContentType.objects.get_for_model(Reader),
                 object_id=instance.id,
                 object_repr=str(instance),
                 action_flag=DELETION,
                 change_message='Reader deleted'
             )
             
             instance.delete()
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/<int:pk>/', ReaderDetailView.as_view(), name='reader-detail'),
     ```

3. **Reader Activity Log API**
   - Create a serializer for the ReaderActivityLog model:
     ```python
     class ReaderActivityLogSerializer(serializers.ModelSerializer):
         reader_name = serializers.StringRelatedField(source='reader.name', read_only=True)
         
         class Meta:
             model = ReaderActivityLog
             fields = ['id', 'reader', 'reader_name', 'activity_type', 'timestamp', 'details']
             read_only_fields = ['id', 'timestamp']
     ```
   - Create a view for listing reader activity logs:
     ```python
     class ReaderActivityLogListView(generics.ListAPIView):
         serializer_class = ReaderActivityLogSerializer
         permission_classes = [IsAuthenticated, HasReaderManagementPermission]
         filter_backends = [DjangoFilterBackend, OrderingFilter]
         filterset_fields = ['reader', 'activity_type']
         ordering_fields = ['timestamp']
         ordering = ['-timestamp']
         
         def get_queryset(self):
             reader_id = self.kwargs.get('reader_id')
             return ReaderActivityLog.objects.filter(reader_id=reader_id)
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/<int:reader_id>/activity-logs/', ReaderActivityLogListView.as_view(), name='reader-activity-logs'),
     ```

4. **Bulk Reader Import API**
   - Create a serializer for bulk importing readers:
     ```python
     class BulkReaderImportSerializer(serializers.Serializer):
         file = serializers.FileField()
         
         def validate_file(self, value):
             # Check file type (CSV, Excel)
             if not value.name.endswith(('.csv', '.xlsx', '.xls')):
                 raise serializers.ValidationError(
                     "Unsupported file format. Please upload a CSV or Excel file."
                 )
             return value
     ```
   - Create a view for bulk importing readers:
     ```python
     class BulkReaderImportView(generics.CreateAPIView):
         serializer_class = BulkReaderImportSerializer
         permission_classes = [IsAuthenticated, HasReaderManagementPermission]
         
         def perform_create(self, serializer):
             file = serializer.validated_data['file']
             
             # Process the file (CSV or Excel)
             # Implementation depends on the file format
             
             # For CSV:
             if file.name.endswith('.csv'):
                 reader_data = self.process_csv(file)
             # For Excel:
             else:
                 reader_data = self.process_excel(file)
             
             # Create readers
             created_count = 0
             error_count = 0
             errors = []
             
             for data in reader_data:
                 try:
                     reader_serializer = ReaderSerializer(data=data)
                     if reader_serializer.is_valid():
                         reader_serializer.save()
                         created_count += 1
                     else:
                         error_count += 1
                         errors.append({
                             'row': data.get('row_number', 'Unknown'),
                             'errors': reader_serializer.errors
                         })
                 except Exception as e:
                     error_count += 1
                     errors.append({
                         'row': data.get('row_number', 'Unknown'),
                         'errors': str(e)
                     })
             
             return Response({
                 'message': f'Import completed. {created_count} readers created, {error_count} errors.',
                 'created_count': created_count,
                 'error_count': error_count,
                 'errors': errors
             })
         
         def process_csv(self, file):
             # Implementation for processing CSV file
             pass
         
         def process_excel(self, file):
             # Implementation for processing Excel file
             pass
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/bulk-import/', BulkReaderImportView.as_view(), name='reader-bulk-import'),
     ```

### Validation and Business Logic

1. **Reader Validation**
   - Implement validation for reader fields:
     ```python
     def validate(self, data):
         # Validate IP address and port for fixed readers
         if data.get('ip_address') and not data.get('port'):
             raise serializers.ValidationError(
                 "Port is required when IP address is provided."
             )
         
         # Validate device ID format (implementation depends on requirements)
         device_id = data.get('device_id')
         if device_id and not self.is_valid_device_id(device_id):
             raise serializers.ValidationError(
                 "Invalid device ID format."
             )
         
         # Validate that location exists
         location_id = data.get('location')
         if location_id and not Location.objects.filter(id=location_id).exists():
             raise serializers.ValidationError(
                 "Invalid location."
             )
         
         return data
         
     def is_valid_device_id(self, device_id):
         # Implementation depends on device ID format requirements
         # Example: Check if it matches a specific pattern
         import re
         return bool(re.match(r'^[A-Za-z0-9\-]+$', device_id))
     ```

2. **Reader Active Tracking Check**
   - Implement a method to check if a reader is associated with active tracking:
     ```python
     def has_active_tracking(self):
         # Check if the reader is associated with any active asset tracking
         # Implementation depends on how asset tracking is implemented
         # Example:
         from asset_tracking.models import AssetTracking
         return AssetTracking.objects.filter(
             reader=self,
             status='ACTIVE'
         ).exists()
     ```

3. **Reader Connection Status**
   - Implement a method to check the reader's connection status:
     ```python
     def get_connection_status(self):
         # Check if the reader is currently connected
         # Implementation depends on how reader connections are tracked
         # Example:
         if not self.last_seen:
             return 'NEVER_CONNECTED'
         
         from django.utils import timezone
         time_diff = timezone.now() - self.last_seen
         
         # If last seen within the last 5 minutes, consider it connected
         if time_diff.total_seconds() < 300:
             return 'CONNECTED'
         else:
             return 'DISCONNECTED'
     ```

### Admin Interface

1. **Reader Admin**
   - Create an admin interface for managing readers:
     ```python
     @admin.register(Reader)
     class ReaderAdmin(admin.ModelAdmin):
         list_display = ['name', 'device_id', 'ip_address', 'port', 'location', 'reader_type', 'is_active', 'last_seen']
         list_filter = ['reader_type', 'is_active', 'location']
         search_fields = ['name', 'device_id', 'ip_address']
         readonly_fields = ['created_at', 'updated_at', 'last_seen']
         fieldsets = [
             (None, {
                 'fields': ['name', 'device_id', 'is_active']
             }),
             ('Network Configuration', {
                 'fields': ['ip_address', 'port']
             }),
             ('Security', {
                 'fields': ['key']
             }),
             ('Location and Type', {
                 'fields': ['location', 'reader_type']
             }),
             ('Timestamps', {
                 'fields': ['created_at', 'updated_at', 'last_seen'],
                 'classes': ['collapse']
             })
         ]
     ```

2. **Reader Activity Log Admin**
   - Create an admin interface for viewing reader activity logs:
     ```python
     @admin.register(ReaderActivityLog)
     class ReaderActivityLogAdmin(admin.ModelAdmin):
         list_display = ['reader', 'activity_type', 'timestamp']
         list_filter = ['activity_type', 'reader']
         readonly_fields = ['reader', 'activity_type', 'timestamp', 'details']
         
         def has_add_permission(self, request):
             return False
         
         def has_change_permission(self, request, obj=None):
             return False
     ```

### Testing

1. **Model Tests**
   - Write tests for the Reader model:
     ```python
     class ReaderModelTest(TestCase):
         def setUp(self):
             self.location = Location.objects.create(name='Test Location')
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 ip_address='192.168.1.100',
                 port=8080,
                 key='test-key',
                 location=self.location,
                 reader_type='ENTRY'
             )
         
         def test_reader_creation(self):
             self.assertEqual(self.reader.name, 'Test Reader')
             self.assertEqual(self.reader.device_id, 'TEST-001')
             self.assertEqual(self.reader.ip_address, '192.168.1.100')
             self.assertEqual(self.reader.port, 8080)
             self.assertEqual(self.reader.key, 'test-key')
             self.assertEqual(self.reader.location, self.location)
             self.assertEqual(self.reader.reader_type, 'ENTRY')
             self.assertTrue(self.reader.is_active)
         
         def test_reader_str(self):
             self.assertEqual(str(self.reader), 'Test Reader')
         
         def test_connection_status(self):
             # Test with no last_seen
             self.assertEqual(self.reader.get_connection_status(), 'NEVER_CONNECTED')
             
             # Test with recent last_seen
             from django.utils import timezone
             self.reader.last_seen = timezone.now()
             self.reader.save()
             self.assertEqual(self.reader.get_connection_status(), 'CONNECTED')
             
             # Test with old last_seen
             import datetime
             self.reader.last_seen = timezone.now() - datetime.timedelta(minutes=10)
             self.reader.save()
             self.assertEqual(self.reader.get_connection_status(), 'DISCONNECTED')
     ```

2. **API Tests**
   - Write tests for the Reader API endpoints:
     ```python
     class ReaderAPITest(APITestCase):
         def setUp(self):
             self.user = User.objects.create_user(
                 username='testuser',
                 password='testpassword'
             )
             self.client.force_authenticate(user=self.user)
             
             self.location = Location.objects.create(name='Test Location')
             self.reader_data = {
                 'name': 'Test Reader',
                 'device_id': 'TEST-001',
                 'ip_address': '192.168.1.100',
                 'port': 8080,
                 'key': 'test-key',
                 'location': self.location.id,
                 'reader_type': 'ENTRY'
             }
         
         def test_create_reader(self):
             response = self.client.post('/api/readers/', self.reader_data)
             self.assertEqual(response.status_code, status.HTTP_201_CREATED)
             self.assertEqual(Reader.objects.count(), 1)
             reader = Reader.objects.first()
             self.assertEqual(reader.name, 'Test Reader')
         
         def test_list_readers(self):
             Reader.objects.create(**self.reader_data)
             response = self.client.get('/api/readers/')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertEqual(len(response.data), 1)
         
         def test_retrieve_reader(self):
             reader = Reader.objects.create(**self.reader_data)
             response = self.client.get(f'/api/readers/{reader.id}/')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertEqual(response.data['name'], 'Test Reader')
         
         def test_update_reader(self):
             reader = Reader.objects.create(**self.reader_data)
             updated_data = {
                 'name': 'Updated Reader',
                 'device_id': 'TEST-001',
                 'ip_address': '192.168.1.100',
                 'port': 8080,
                 'key': 'test-key',
                 'location': self.location.id,
                 'reader_type': 'EXIT'
             }
             response = self.client.put(f'/api/readers/{reader.id}/', updated_data)
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             reader.refresh_from_db()
             self.assertEqual(reader.name, 'Updated Reader')
             self.assertEqual(reader.reader_type, 'EXIT')
         
         def test_delete_reader(self):
             reader = Reader.objects.create(**self.reader_data)
             response = self.client.delete(f'/api/readers/{reader.id}/')
             self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
             self.assertEqual(Reader.objects.count(), 0)
         
         def test_delete_reader_with_active_tracking(self):
             reader = Reader.objects.create(**self.reader_data)
             
             # Mock the has_active_tracking method to return True
             with patch.object(Reader, 'has_active_tracking', return_value=True):
                 response = self.client.delete(f'/api/readers/{reader.id}/')
                 self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                 self.assertEqual(Reader.objects.count(), 1)
     ```

## Dependencies

- Location Master must be set up with appropriate locations
- User Management system must be implemented with appropriate permissions
- Network infrastructure must be in place for fixed readers

## Assumptions

- The system has a Location model with a hierarchical structure
- The system has a User model with authentication and permissions
- The system has a logging mechanism for audit trails

## Notes

- IP Address and Port configuration may be revisited once more clarity is obtained on reader specifications
- Authentication key requirements will be revisited once more clarity is obtained on reader specifications
- The implementation should be flexible to accommodate different types of RFID readers