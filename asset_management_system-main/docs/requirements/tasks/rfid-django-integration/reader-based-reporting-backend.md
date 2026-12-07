# Reader-Based Reporting - Backend Tasks

## Overview

This document outlines the backend tasks required to implement the Reader-Based Reporting functionality as described in the user story US-RFID-DJANGO-27. The implementation will allow Asset Managers to generate reports showing all vehicles and assets scanned by each reader, with filtering and export capabilities.

## User Story Reference

**US-RFID-DJANGO-27: Reader-wise Asset Report**

As an Asset Manager, I want to generate reports showing all vehicles and assets scanned by each reader, so that I can analyze movement patterns and verify proper system operation.

## Backend Tasks

### Database Changes

1. **Create Asset Scan Model**
   - Create a model to store asset scan data:
     ```python
     class AssetScan(models.Model):
         reader = models.ForeignKey(
             'Reader',
             on_delete=models.CASCADE,
             related_name='asset_scans',
             verbose_name='Reader'
         )
         asset = models.ForeignKey(
             'Asset',
             on_delete=models.CASCADE,
             related_name='scans',
             verbose_name='Asset'
         )
         epc_id = models.CharField(max_length=255, verbose_name='EPC ID')
         timestamp = models.DateTimeField(verbose_name='Timestamp')
         is_vehicle = models.BooleanField(default=False, verbose_name='Is Vehicle')
         vehicle_type = models.CharField(
             max_length=50,
             null=True,
             blank=True,
             verbose_name='Vehicle Type'
         )
         
         class Meta:
             ordering = ['-timestamp']
             verbose_name = 'Asset Scan'
             verbose_name_plural = 'Asset Scans'
             indexes = [
                 models.Index(fields=['reader']),
                 models.Index(fields=['asset']),
                 models.Index(fields=['timestamp']),
                 models.Index(fields=['is_vehicle']),
             ]
     ```
   - Create and run a migration to create the database table

2. **Update Reader Model**
   - Add a method to get scan statistics:
     ```python
     def get_scan_statistics(self, start_date=None, end_date=None):
         """Get scan statistics for this reader."""
         from django.utils import timezone
         from django.db.models import Count
         
         # Set default date range if not provided
         if not start_date:
             start_date = timezone.now() - timezone.timedelta(days=30)
         if not end_date:
             end_date = timezone.now()
         
         # Get scan counts
         scans = self.asset_scans.filter(
             timestamp__gte=start_date,
             timestamp__lte=end_date
         )
         
         total_scans = scans.count()
         asset_count = scans.values('asset').distinct().count()
         vehicle_count = scans.filter(is_vehicle=True).values('asset').distinct().count()
         
         # Get scans by hour of day
         from django.db.models.functions import ExtractHour
         scans_by_hour = scans.annotate(
             hour=ExtractHour('timestamp')
         ).values('hour').annotate(
             count=Count('id')
         ).order_by('hour')
         
         # Get scans by day
         from django.db.models.functions import TruncDate
         scans_by_day = scans.annotate(
             day=TruncDate('timestamp')
         ).values('day').annotate(
             count=Count('id')
         ).order_by('day')
         
         return {
             'total_scans': total_scans,
             'asset_count': asset_count,
             'vehicle_count': vehicle_count,
             'scans_by_hour': list(scans_by_hour),
             'scans_by_day': list(scans_by_day),
         }
     ```

### API Endpoints

1. **Asset Scan API**
   - Create a serializer for the AssetScan model:
     ```python
     class AssetScanSerializer(serializers.ModelSerializer):
         reader_name = serializers.StringRelatedField(source='reader.name', read_only=True)
         reader_location = serializers.StringRelatedField(source='reader.location.name', read_only=True)
         reader_type = serializers.StringRelatedField(source='reader.reader_type', read_only=True)
         asset_id = serializers.StringRelatedField(source='asset.asset_id', read_only=True)
         asset_name = serializers.StringRelatedField(source='asset.name', read_only=True)
         
         class Meta:
             model = AssetScan
             fields = [
                 'id', 'reader', 'reader_name', 'reader_location', 'reader_type',
                 'asset', 'asset_id', 'asset_name', 'epc_id', 'timestamp',
                 'is_vehicle', 'vehicle_type'
             ]
             read_only_fields = ['id', 'timestamp']
     ```
   - Create a view for listing asset scans:
     ```python
     class AssetScanListView(generics.ListAPIView):
         serializer_class = AssetScanSerializer
         permission_classes = [IsAuthenticated]
         filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
         filterset_fields = ['reader', 'asset', 'is_vehicle', 'vehicle_type']
         search_fields = ['epc_id', 'asset__asset_id', 'asset__name', 'reader__name']
         ordering_fields = ['timestamp', 'reader__name', 'asset__name']
         ordering = ['-timestamp']
         
         def get_queryset(self):
             queryset = AssetScan.objects.all()
             
             # Filter by date range
             start_date = self.request.query_params.get('start_date')
             end_date = self.request.query_params.get('end_date')
             
             if start_date:
                 try:
                     start_date = parse_datetime(start_date)
                     queryset = queryset.filter(timestamp__gte=start_date)
                 except ValueError:
                     pass
             
             if end_date:
                 try:
                     end_date = parse_datetime(end_date)
                     queryset = queryset.filter(timestamp__lte=end_date)
                 except ValueError:
                     pass
             
             # Filter by reader type
             reader_type = self.request.query_params.get('reader_type')
             if reader_type:
                 queryset = queryset.filter(reader__reader_type=reader_type)
             
             # Only include Entry/Exit readers by default
             include_other = self.request.query_params.get('include_other_readers')
             if not include_other or include_other.lower() != 'true':
                 queryset = queryset.filter(
                     reader__reader_type__in=['ENTRY', 'EXIT']
                 )
             
             return queryset
     ```
   - Add the URL pattern:
     ```python
     path('api/asset-scans/', AssetScanListView.as_view(), name='asset-scan-list'),
     ```

2. **Reader Scan Statistics API**
   - Create a view for retrieving reader scan statistics:
     ```python
     class ReaderScanStatisticsView(APIView):
         permission_classes = [IsAuthenticated]
         
         def get(self, request, reader_id):
             try:
                 reader = Reader.objects.get(id=reader_id)
                 
                 # Get date range from query params
                 start_date = request.query_params.get('start_date')
                 end_date = request.query_params.get('end_date')
                 
                 if start_date:
                     try:
                         start_date = parse_datetime(start_date)
                     except ValueError:
                         start_date = None
                 
                 if end_date:
                     try:
                         end_date = parse_datetime(end_date)
                     except ValueError:
                         end_date = None
                 
                 # Get statistics
                 statistics = reader.get_scan_statistics(start_date, end_date)
                 
                 return Response(statistics)
             except Reader.DoesNotExist:
                 return Response(
                     {'error': 'Reader not found'},
                     status=status.HTTP_404_NOT_FOUND
                 )
     ```
   - Add the URL pattern:
     ```python
     path('api/readers/<int:reader_id>/scan-statistics/', ReaderScanStatisticsView.as_view(), name='reader-scan-statistics'),
     ```

3. **Asset Scan Export API**
   - Create a view for exporting asset scans:
     ```python
     class AssetScanExportView(APIView):
         permission_classes = [IsAuthenticated]
         
         def get(self, request):
             # Get the queryset using the same filters as the list view
             queryset = AssetScanListView().get_queryset()
             
             # Get the format from query params
             export_format = request.query_params.get('format', 'csv').lower()
             
             if export_format == 'csv':
                 return self._export_csv(queryset)
             elif export_format == 'excel':
                 return self._export_excel(queryset)
             elif export_format == 'pdf':
                 return self._export_pdf(queryset)
             else:
                 return Response(
                     {'error': 'Unsupported format'},
                     status=status.HTTP_400_BAD_REQUEST
                 )
         
         def _export_csv(self, queryset):
             """Export asset scans as CSV."""
             import csv
             from django.http import HttpResponse
             
             response = HttpResponse(content_type='text/csv')
             response['Content-Disposition'] = 'attachment; filename="asset_scans.csv"'
             
             writer = csv.writer(response)
             writer.writerow([
                 'Reader ID', 'Reader Name', 'Location', 'Reader Type',
                 'Asset ID', 'Asset Name', 'EPC ID', 'Timestamp',
                 'Is Vehicle', 'Vehicle Type'
             ])
             
             for scan in queryset:
                 writer.writerow([
                     scan.reader.id,
                     scan.reader.name,
                     scan.reader.location.name if scan.reader.location else 'N/A',
                     scan.reader.reader_type,
                     scan.asset.asset_id,
                     scan.asset.name,
                     scan.epc_id,
                     scan.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                     'Yes' if scan.is_vehicle else 'No',
                     scan.vehicle_type or 'N/A'
                 ])
             
             return response
         
         def _export_excel(self, queryset):
             """Export asset scans as Excel."""
             import xlwt
             from django.http import HttpResponse
             
             response = HttpResponse(content_type='application/ms-excel')
             response['Content-Disposition'] = 'attachment; filename="asset_scans.xls"'
             
             wb = xlwt.Workbook(encoding='utf-8')
             ws = wb.add_sheet('Asset Scans')
             
             # Write header
             row_num = 0
             columns = [
                 'Reader ID', 'Reader Name', 'Location', 'Reader Type',
                 'Asset ID', 'Asset Name', 'EPC ID', 'Timestamp',
                 'Is Vehicle', 'Vehicle Type'
             ]
             
             for col_num, column_title in enumerate(columns):
                 ws.write(row_num, col_num, column_title)
             
             # Write data
             for scan in queryset:
                 row_num += 1
                 row = [
                     scan.reader.id,
                     scan.reader.name,
                     scan.reader.location.name if scan.reader.location else 'N/A',
                     scan.reader.reader_type,
                     scan.asset.asset_id,
                     scan.asset.name,
                     scan.epc_id,
                     scan.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                     'Yes' if scan.is_vehicle else 'No',
                     scan.vehicle_type or 'N/A'
                 ]
                 
                 for col_num, cell_value in enumerate(row):
                     ws.write(row_num, col_num, cell_value)
             
             wb.save(response)
             return response
         
         def _export_pdf(self, queryset):
             """Export asset scans as PDF."""
             from reportlab.lib import colors
             from reportlab.lib.pagesizes import letter, landscape
             from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
             from django.http import HttpResponse
             
             response = HttpResponse(content_type='application/pdf')
             response['Content-Disposition'] = 'attachment; filename="asset_scans.pdf"'
             
             # Create the PDF object
             doc = SimpleDocTemplate(response, pagesize=landscape(letter))
             elements = []
             
             # Define table data
             data = [
                 ['Reader ID', 'Reader Name', 'Location', 'Reader Type',
                  'Asset ID', 'Asset Name', 'EPC ID', 'Timestamp',
                  'Is Vehicle', 'Vehicle Type']
             ]
             
             for scan in queryset:
                 data.append([
                     str(scan.reader.id),
                     scan.reader.name,
                     scan.reader.location.name if scan.reader.location else 'N/A',
                     scan.reader.reader_type,
                     scan.asset.asset_id,
                     scan.asset.name,
                     scan.epc_id,
                     scan.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                     'Yes' if scan.is_vehicle else 'No',
                     scan.vehicle_type or 'N/A'
                 ])
             
             # Create the table
             table = Table(data)
             table.setStyle(TableStyle([
                 ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                 ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                 ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                 ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                 ('FONTSIZE', (0, 0), (-1, 0), 12),
                 ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                 ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                 ('GRID', (0, 0), (-1, -1), 1, colors.black),
             ]))
             
             elements.append(table)
             doc.build(elements)
             
             return response
     ```
   - Add the URL pattern:
     ```python
     path('api/asset-scans/export/', AssetScanExportView.as_view(), name='asset-scan-export'),
     ```

### Business Logic

1. **Asset Scan Processing**
   - Implement logic to process and store asset scans:
     ```python
     def process_asset_scan(reader_id, epc_id, timestamp=None):
         """Process an asset scan from a reader."""
         try:
             reader = Reader.objects.get(id=reader_id)
             
             # Only process scans from Entry/Exit readers for reporting
             if reader.reader_type not in ['ENTRY', 'EXIT']:
                 return None
             
             if timestamp is None:
                 from django.utils import timezone
                 timestamp = timezone.now()
             
             # Find the asset by EPC ID
             try:
                 asset = Asset.objects.get(epc_id=epc_id)
                 
                 # Determine if this is a vehicle
                 is_vehicle = hasattr(asset, 'is_vehicle') and asset.is_vehicle
                 vehicle_type = getattr(asset, 'vehicle_type', None) if is_vehicle else None
                 
                 # Create the scan record
                 scan = AssetScan.objects.create(
                     reader=reader,
                     asset=asset,
                     epc_id=epc_id,
                     timestamp=timestamp,
                     is_vehicle=is_vehicle,
                     vehicle_type=vehicle_type
                 )
                 
                 return scan
             except Asset.DoesNotExist:
                 # Log unknown EPC ID
                 logger.warning(f"Unknown EPC ID: {epc_id} scanned by reader {reader.name}")
                 return None
         except Reader.DoesNotExist:
             logger.error(f"Unknown reader ID: {reader_id}")
             return None
     ```

2. **Real-time Data Processing**
   - Implement a signal handler to update scan data in real-time:
     ```python
     @receiver(post_save, sender=AssetScan)
     def update_real_time_data(sender, instance, created, **kwargs):
         """Update real-time data when a new scan is created."""
         if created:
             # Update last seen timestamp for the asset
             instance.asset.last_seen = instance.timestamp
             instance.asset.last_seen_reader = instance.reader
             instance.asset.save(update_fields=['last_seen', 'last_seen_reader'])
             
             # Update reader statistics cache if needed
             cache_key = f'reader_stats_{instance.reader.id}'
             cache.delete(cache_key)  # Invalidate cache
             
             # Notify connected clients via WebSocket if available
             try:
                 from channels.layers import get_channel_layer
                 from asgiref.sync import async_to_sync
                 
                 channel_layer = get_channel_layer()
                 async_to_sync(channel_layer.group_send)(
                     'asset_scans',
                     {
                         'type': 'scan_message',
                         'message': {
                             'scan_id': instance.id,
                             'reader_id': instance.reader.id,
                             'reader_name': instance.reader.name,
                             'asset_id': instance.asset.id,
                             'asset_name': instance.asset.name,
                             'timestamp': instance.timestamp.isoformat(),
                         }
                     }
                 )
             except ImportError:
                 # Channels not available
                 pass
     ```

3. **Data Aggregation for Reports**
   - Implement functions for data aggregation:
     ```python
     def get_reader_report_data(start_date=None, end_date=None, reader_ids=None, reader_type=None):
         """Get aggregated report data for readers."""
         from django.utils import timezone
         from django.db.models import Count
         
         # Set default date range if not provided
         if not start_date:
             start_date = timezone.now() - timezone.timedelta(days=30)
         if not end_date:
             end_date = timezone.now()
         
         # Build the queryset
         queryset = AssetScan.objects.filter(
             timestamp__gte=start_date,
             timestamp__lte=end_date
         )
         
         # Filter by reader IDs if provided
         if reader_ids:
             queryset = queryset.filter(reader_id__in=reader_ids)
         
         # Filter by reader type if provided
         if reader_type:
             queryset = queryset.filter(reader__reader_type=reader_type)
         else:
             # Default to Entry/Exit readers only
             queryset = queryset.filter(reader__reader_type__in=['ENTRY', 'EXIT'])
         
         # Aggregate by reader
         from django.db.models.functions import TruncDate
         reader_data = queryset.values(
             'reader', 'reader__name', 'reader__location__name', 'reader__reader_type'
         ).annotate(
             scan_count=Count('id'),
             asset_count=Count('asset', distinct=True),
             vehicle_count=Count('asset', filter=models.Q(is_vehicle=True), distinct=True)
         ).order_by('-scan_count')
         
         # Aggregate by day
         daily_data = queryset.annotate(
             day=TruncDate('timestamp')
         ).values('day').annotate(
             scan_count=Count('id'),
             asset_count=Count('asset', distinct=True),
             vehicle_count=Count('asset', filter=models.Q(is_vehicle=True), distinct=True)
         ).order_by('day')
         
         return {
             'reader_data': list(reader_data),
             'daily_data': list(daily_data),
             'total_scans': queryset.count(),
             'total_assets': queryset.values('asset').distinct().count(),
             'total_vehicles': queryset.filter(is_vehicle=True).values('asset').distinct().count(),
         }
     ```

### Admin Interface

1. **Asset Scan Admin**
   - Create an admin interface for asset scans:
     ```python
     @admin.register(AssetScan)
     class AssetScanAdmin(admin.ModelAdmin):
         list_display = ['reader', 'asset', 'epc_id', 'timestamp', 'is_vehicle', 'vehicle_type']
         list_filter = ['reader', 'is_vehicle', 'reader__reader_type', 'timestamp']
         search_fields = ['epc_id', 'asset__asset_id', 'asset__name', 'reader__name']
         date_hierarchy = 'timestamp'
         
         def get_queryset(self, request):
             return super().get_queryset(request).select_related('reader', 'asset')
     ```

2. **Reader Admin Enhancement**
   - Update the Reader admin to include scan statistics:
     ```python
     class AssetScanInline(admin.TabularInline):
         model = AssetScan
         fields = ['asset', 'epc_id', 'timestamp', 'is_vehicle', 'vehicle_type']
         readonly_fields = ['asset', 'epc_id', 'timestamp', 'is_vehicle', 'vehicle_type']
         extra = 0
         max_num = 10
         can_delete = False
         
         def has_add_permission(self, request, obj=None):
             return False
     
     @admin.register(Reader)
     class ReaderAdmin(admin.ModelAdmin):
         # Existing fields...
         inlines = [AssetScanInline]
         
         def scan_count(self, obj):
             return obj.asset_scans.count()
         scan_count.short_description = 'Scan Count'
         
         list_display = [
             # Existing fields...
             'scan_count',
         ]
     ```

### Testing

1. **Model Tests**
   - Write tests for the AssetScan model:
     ```python
     class AssetScanModelTest(TestCase):
         def setUp(self):
             self.location = Location.objects.create(name='Test Location')
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 location=self.location,
                 reader_type='ENTRY'
             )
             self.asset = Asset.objects.create(
                 name='Test Asset',
                 asset_id='ASSET-001',
                 epc_id='EPC-001'
             )
             self.scan = AssetScan.objects.create(
                 reader=self.reader,
                 asset=self.asset,
                 epc_id='EPC-001',
                 timestamp=timezone.now(),
                 is_vehicle=False
             )
         
         def test_asset_scan_creation(self):
             self.assertEqual(self.scan.reader, self.reader)
             self.assertEqual(self.scan.asset, self.asset)
             self.assertEqual(self.scan.epc_id, 'EPC-001')
             self.assertFalse(self.scan.is_vehicle)
             self.assertIsNone(self.scan.vehicle_type)
         
         def test_asset_scan_str(self):
             expected = f"{self.asset.name} scanned by {self.reader.name} at {self.scan.timestamp}"
             self.assertEqual(str(self.scan), expected)
     ```

2. **API Tests**
   - Write tests for the asset scan API endpoints:
     ```python
     class AssetScanAPITest(APITestCase):
         def setUp(self):
             self.user = User.objects.create_user(
                 username='testuser',
                 password='testpassword'
             )
             self.client.force_authenticate(user=self.user)
             
             self.location = Location.objects.create(name='Test Location')
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 location=self.location,
                 reader_type='ENTRY'
             )
             self.asset = Asset.objects.create(
                 name='Test Asset',
                 asset_id='ASSET-001',
                 epc_id='EPC-001'
             )
             
             # Create some scans
             for i in range(5):
                 AssetScan.objects.create(
                     reader=self.reader,
                     asset=self.asset,
                     epc_id='EPC-001',
                     timestamp=timezone.now() - timezone.timedelta(days=i),
                     is_vehicle=False
                 )
         
         def test_list_asset_scans(self):
             response = self.client.get('/api/asset-scans/')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertEqual(len(response.data), 5)
         
         def test_filter_by_date_range(self):
             start_date = (timezone.now() - timezone.timedelta(days=2)).isoformat()
             response = self.client.get(f'/api/asset-scans/?start_date={start_date}')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertEqual(len(response.data), 3)
         
         def test_filter_by_reader(self):
             response = self.client.get(f'/api/asset-scans/?reader={self.reader.id}')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertEqual(len(response.data), 5)
         
         def test_export_csv(self):
             response = self.client.get('/api/asset-scans/export/?format=csv')
             self.assertEqual(response.status_code, status.HTTP_200_OK)
             self.assertEqual(response['Content-Type'], 'text/csv')
             self.assertTrue('attachment; filename="asset_scans.csv"' in response['Content-Disposition'])
     ```

3. **Integration Tests**
   - Write integration tests for the asset scan processing:
     ```python
     class AssetScanProcessingTest(TestCase):
         def setUp(self):
             self.location = Location.objects.create(name='Test Location')
             self.reader = Reader.objects.create(
                 name='Test Reader',
                 device_id='TEST-001',
                 location=self.location,
                 reader_type='ENTRY'
             )
             self.asset = Asset.objects.create(
                 name='Test Asset',
                 asset_id='ASSET-001',
                 epc_id='EPC-001'
             )
         
         def test_process_asset_scan(self):
             # Test processing a valid scan
             scan = process_asset_scan(self.reader.id, 'EPC-001')
             self.assertIsNotNone(scan)
             self.assertEqual(scan.reader, self.reader)
             self.assertEqual(scan.asset, self.asset)
             self.assertEqual(scan.epc_id, 'EPC-001')
             
             # Test processing an unknown EPC ID
             scan = process_asset_scan(self.reader.id, 'UNKNOWN-EPC')
             self.assertIsNone(scan)
             
             # Test processing an unknown reader
             scan = process_asset_scan(999, 'EPC-001')
             self.assertIsNone(scan)
         
         def test_real_time_data_update(self):
             # Create a scan
             scan = AssetScan.objects.create(
                 reader=self.reader,
                 asset=self.asset,
                 epc_id='EPC-001',
                 timestamp=timezone.now(),
                 is_vehicle=False
             )
             
             # Check that the asset's last_seen was updated
             self.asset.refresh_from_db()
             self.assertEqual(self.asset.last_seen, scan.timestamp)
             self.assertEqual(self.asset.last_seen_reader, self.reader)
     ```

## Dependencies

- RFID reader infrastructure must be implemented
- Asset and Vehicle Master must be implemented
- RFID integration with asset transfers must be implemented
- Reporting framework must be implemented

## Assumptions

- The system has a Reader model with reader types (Entry/Exit/Other)
- The system has an Asset model with EPC ID
- The system has a Vehicle model or a way to identify vehicles
- The system has a Location model for reader locations

## Notes

- This report is focused on entry/exit readers and movement tracking
- The report helps verify that readers are functioning correctly
- The report can be used to analyze traffic patterns and optimize reader placement
- Real-time data updates can be implemented using WebSockets for live reporting