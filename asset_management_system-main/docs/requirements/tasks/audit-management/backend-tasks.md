# Audit Management - Backend Tasks

## Overview
This document outlines the backend tasks required to implement the Audit Management module. The implementation will support creating, configuring, executing, and managing asset audits with both self-audit and aided audit capabilities.

## API Endpoints

### 1. Audit Request Endpoints
- **Task**: Implement Audit Request API endpoints
- **Description**: Create API endpoints for managing audit requests
- **Implementation Details**:
  ```python
  # AuditRequestViewSet in views.py
  class AuditRequestViewSet(viewsets.ModelViewSet):
      queryset = AuditRequest.objects.all()
      serializer_class = AuditRequestSerializer
      permission_classes = [permissions.IsAuthenticated, HasAuditPermission]
      # Additional implementation details
  ```
- **Endpoints**:
  - GET `/api/v1/audits/audit-requests/` - List all audit requests
  - GET `/api/v1/audits/audit-requests/:id/` - Get audit request details
  - POST `/api/v1/audits/audit-requests/` - Create a new audit request
  - PUT `/api/v1/audits/audit-requests/:id/` - Update an audit request
  - DELETE `/api/v1/audits/audit-requests/:id/` - Delete an audit request
- **User Stories**: US-ARM-01, US-ARM-04, US-ARM-05, US-ARM-06, US-ARM-07, US-ARM-08

### 2. Detailed Audit Configuration Endpoints
- **Task**: Implement Detailed Audit Configuration API endpoints
- **Description**: Create API endpoints for managing detailed audit configurations
- **Implementation Details**:
  ```python
  # DetailedAuditConfigViewSet in views.py
  class DetailedAuditConfigViewSet(viewsets.ModelViewSet):
      queryset = DetailedAuditConfig.objects.all()
      serializer_class = DetailedAuditConfigSerializer
      permission_classes = [permissions.IsAuthenticated, HasAuditPermission]
      # Additional implementation details
  ```
- **Endpoints**:
  - GET `/api/v1/audits/detailed-audit-configs/:auditRequestId/` - Get detailed audit configuration
  - POST `/api/v1/audits/detailed-audit-configs/` - Create a detailed audit configuration
  - PUT `/api/v1/audits/detailed-audit-configs/:id/` - Update a detailed audit configuration
- **User Stories**: US-ARM-02

### 3. Specific Asset Audit Configuration Endpoints
- **Task**: Implement Specific Asset Audit Configuration API endpoints
- **Description**: Create API endpoints for managing specific asset audit configurations
- **Implementation Details**:
  ```python
  # SpecificAssetAuditConfigViewSet in views.py
  class SpecificAssetAuditConfigViewSet(viewsets.ModelViewSet):
      queryset = SpecificAssetAuditConfig.objects.all()
      serializer_class = SpecificAssetAuditConfigSerializer
      permission_classes = [permissions.IsAuthenticated, HasAuditPermission]
      # Additional implementation details
  ```
- **Endpoints**:
  - GET `/api/v1/audits/specific-audit-configs/:auditRequestId/` - Get specific asset audit configuration
  - POST `/api/v1/audits/specific-audit-configs/` - Create a specific asset audit configuration
  - PUT `/api/v1/audits/specific-audit-configs/:id/` - Update a specific asset audit configuration
- **User Stories**: US-ARM-03

### 4. Audit Asset Endpoints
- **Task**: Implement Audit Asset API endpoints
- **Description**: Create API endpoints for managing audit assets
- **Implementation Details**:
  ```python
  # AuditAssetViewSet in views.py
  class AuditAssetViewSet(viewsets.ModelViewSet):
      queryset = AuditAsset.objects.all()
      serializer_class = AuditAssetSerializer
      permission_classes = [permissions.IsAuthenticated, HasAuditPermission]
      # Additional implementation details
  ```
- **Endpoints**:
  - GET `/api/v1/audits/audit-assets/` - List all audit assets
  - GET `/api/v1/audits/audit-assets/?audit_request=:id` - List assets for a specific audit
  - GET `/api/v1/audits/audit-assets/?audit_request=:id&status=present,not_present` - List verified assets
  - GET `/api/v1/audits/audit-assets/?audit_request=:id&status=no_action` - List unverified assets
  - POST `/api/v1/audits/audit-assets/:id/present/` - Mark an asset as present
  - POST `/api/v1/audits/audit-assets/:id/not-present/` - Mark an asset as not present
- **User Stories**: US-ATE-02, US-ATE-03, US-ATE-04, US-ATE-05, US-ATE-06

### 5. Extra Asset Endpoints
- **Task**: Implement Extra Asset API endpoints
- **Description**: Create API endpoints for adding extra assets to an audit
- **Implementation Details**:
  ```python
  # Add to AuditRequestViewSet in views.py
  @action(detail=True, methods=['post'])
  def add_extra_asset(self, request, pk=None):
      # Implementation details
  ```
- **Endpoints**:
  - POST `/api/v1/audits/audit-requests/:id/add_extra_asset/` - Add an extra asset to an audit
- **User Stories**: US-ATE-07

### 6. Audit Summary Endpoints
- **Task**: Implement Audit Summary API endpoints
- **Description**: Create API endpoints for retrieving audit summaries
- **Implementation Details**:
  ```python
  # Add to AuditRequestViewSet in views.py
  @action(detail=True, methods=['get'])
  def summary(self, request, pk=None):
      # Implementation details
  ```
- **Endpoints**:
  - GET `/api/v1/audits/audit-requests/:id/summary/` - Get audit summary
- **User Stories**: US-ALM-05

### 7. Audit Re-verification Endpoints
- **Task**: Implement Audit Re-verification API endpoints
- **Description**: Create API endpoints for re-verifying audit results
- **Implementation Details**:
  ```python
  # Add to AuditRequestViewSet in views.py
  @action(detail=True, methods=['post'])
  def approve(self, request, pk=None):
      # Implementation details
      
  @action(detail=True, methods=['post'])
  def decline(self, request, pk=None):
      # Implementation details
  ```
- **Endpoints**:
  - POST `/api/v1/audits/audit-requests/:id/approve/` - Approve audit results
  - POST `/api/v1/audits/audit-requests/:id/decline/` - Decline audit results
- **User Stories**: US-ALM-03

### 8. RFID Integration Endpoints
- **Task**: Implement RFID Integration API endpoints
- **Description**: Create API endpoints for integrating with RFID scanners
- **Implementation Details**:
  ```python
  # Add to AuditRequestViewSet in views.py
  @action(detail=True, methods=['post'])
  def process_rfid_scan(self, request, pk=None):
      # Implementation details
  ```
- **Endpoints**:
  - POST `/api/v1/audits/audit-requests/:id/process_rfid_scan/` - Process RFID scan data
- **User Stories**: F-AUD-09

## Services

### 9. Audit Status Service
- **Task**: Implement Audit Status Service
- **Description**: Create a service for managing audit status transitions
- **Implementation Details**:
  ```python
  # AuditStatusService in services.py
  class AuditStatusService:
      @staticmethod
      def update_status_based_on_verification(audit_request, user):
          # Implementation details
  ```
- **User Stories**: US-ALM-02, US-ALM-04

### 10. Asset Filter Service
- **Task**: Implement Asset Filter Service
- **Description**: Create a service for filtering assets based on audit configuration
- **Implementation Details**:
  ```python
  # AssetFilterService in services.py
  class AssetFilterService:
      @staticmethod
      def create_audit_assets(audit_request):
          # Implementation details
  ```
- **User Stories**: US-ARM-02

### 11. RFID Scan Service
- **Task**: Implement RFID Scan Service
- **Description**: Create a service for processing RFID scan data
- **Implementation Details**:
  ```python
  # RFIDScanService in rfid.py
  class RFIDScanService:
      @staticmethod
      def process_scan_data(audit_request_id, scanned_rfid_tags, user):
          # Implementation details
  ```
- **User Stories**: F-AUD-09

### 12. Audit Summary Service
- **Task**: Implement Audit Summary Service
- **Description**: Create a service for generating audit summaries
- **Implementation Details**:
  ```python
  # AuditSummaryService in summary.py
  class AuditSummaryService:
      @staticmethod
      def generate_summary(audit_request):
          # Implementation details
          
      @staticmethod
      def export_summary(audit_request, format):
          # Implementation details
  ```
- **User Stories**: US-ALM-05

## Models

### 13. Audit Request Model
- **Task**: Implement Audit Request Model
- **Description**: Create a model for storing audit request data
- **Implementation Details**:
  ```python
  # AuditRequest in models.py
  class AuditRequest(models.Model):
      name = models.CharField(max_length=255)
      code = models.CharField(max_length=50, unique=True)
      audit_type = models.CharField(max_length=50, choices=AUDIT_TYPE_CHOICES)
      audit_scope = models.CharField(max_length=50, choices=AUDIT_SCOPE_CHOICES)
      start_date = models.DateField()
      end_date = models.DateField()
      status = models.CharField(max_length=50, choices=AUDIT_STATUS_CHOICES, default='pending')
      visible_fields = models.JSONField(default=list)
      created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_audits')
      assigned_auditor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_audits')
      re_verifier = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='reverifier_audits')
      created_at = models.DateTimeField(auto_now_add=True)
      updated_at = models.DateTimeField(auto_now=True)
  ```
- **User Stories**: US-ARM-01, US-ARM-04, US-ARM-07

### 14. Detailed Audit Config Model
- **Task**: Implement Detailed Audit Config Model
- **Description**: Create a model for storing detailed audit configuration data
- **Implementation Details**:
  ```python
  # DetailedAuditConfig in models.py
  class DetailedAuditConfig(models.Model):
      audit_request = models.OneToOneField(AuditRequest, on_delete=models.CASCADE, related_name='detailed_config')
      categories = models.JSONField(default=list)
      locations = models.JSONField(default=list)
      departments = models.JSONField(default=list)
      statuses = models.JSONField(default=list)
      conditions = models.JSONField(default=list)
  ```
- **User Stories**: US-ARM-02

### 15. Specific Asset Audit Config Model
- **Task**: Implement Specific Asset Audit Config Model
- **Description**: Create a model for storing specific asset audit configuration data
- **Implementation Details**:
  ```python
  # SpecificAssetAuditConfig in models.py
  class SpecificAssetAuditConfig(models.Model):
      audit_request = models.OneToOneField(AuditRequest, on_delete=models.CASCADE, related_name='specific_asset_config')
      assets = models.JSONField(default=list)
  ```
- **User Stories**: US-ARM-03

### 16. Audit Asset Model
- **Task**: Implement Audit Asset Model
- **Description**: Create a model for storing audit asset data
- **Implementation Details**:
  ```python
  # AuditAsset in models.py
  class AuditAsset(models.Model):
      audit_request = models.ForeignKey(AuditRequest, on_delete=models.CASCADE, related_name='assets')
      asset = models.ForeignKey('assets.Asset', on_delete=models.CASCADE)
      status = models.CharField(max_length=50, choices=ASSET_STATUS_CHOICES, default='no_action')
      verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='verified_assets')
      verified_at = models.DateTimeField(null=True, blank=True)
      reverified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='reverified_assets')
      reverified_at = models.DateTimeField(null=True, blank=True)
      remarks = models.TextField(blank=True)
      reverification_remarks = models.TextField(blank=True)
      is_extra_asset = models.BooleanField(default=False)
  ```
- **User Stories**: US-ATE-02, US-ATE-03, US-ATE-04, US-ATE-05, US-ATE-06, US-ATE-07

### 17. Audit Status History Model
- **Task**: Implement Audit Status History Model
- **Description**: Create a model for storing audit status history
- **Implementation Details**:
  ```python
  # AuditStatusHistory in models.py
  class AuditStatusHistory(models.Model):
      audit_request = models.ForeignKey(AuditRequest, on_delete=models.CASCADE, related_name='status_history')
      status = models.CharField(max_length=50, choices=AUDIT_STATUS_CHOICES)
      changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
      changed_at = models.DateTimeField(auto_now_add=True)
      comments = models.TextField(blank=True)
  ```
- **User Stories**: US-ALM-02, US-ALM-04

## Serializers

### 18. Audit Request Serializer
- **Task**: Implement Audit Request Serializer
- **Description**: Create a serializer for audit request data
- **Implementation Details**:
  ```python
  # AuditRequestSerializer in serializers.py
  class AuditRequestSerializer(serializers.ModelSerializer):
      class Meta:
          model = AuditRequest
          fields = '__all__'
          read_only_fields = ('code', 'created_by', 'created_at', 'updated_at')
          
      def create(self, validated_data):
          # Add logic to generate audit code and set created_by
  ```
- **User Stories**: US-ARM-01, US-ARM-04, US-ARM-05, US-ARM-06, US-ARM-07, US-ARM-08

### 19. Detailed Audit Config Serializer
- **Task**: Implement Detailed Audit Config Serializer
- **Description**: Create a serializer for detailed audit configuration data
- **Implementation Details**:
  ```python
  # DetailedAuditConfigSerializer in serializers.py
  class DetailedAuditConfigSerializer(serializers.ModelSerializer):
      class Meta:
          model = DetailedAuditConfig
          fields = '__all__'
  ```
- **User Stories**: US-ARM-02

### 20. Specific Asset Audit Config Serializer
- **Task**: Implement Specific Asset Audit Config Serializer
- **Description**: Create a serializer for specific asset audit configuration data
- **Implementation Details**:
  ```python
  # SpecificAssetAuditConfigSerializer in serializers.py
  class SpecificAssetAuditConfigSerializer(serializers.ModelSerializer):
      class Meta:
          model = SpecificAssetAuditConfig
          fields = '__all__'
  ```
- **User Stories**: US-ARM-03

### 21. Audit Asset Serializer
- **Task**: Implement Audit Asset Serializer
- **Description**: Create a serializer for audit asset data
- **Implementation Details**:
  ```python
  # AuditAssetSerializer in serializers.py
  class AuditAssetSerializer(serializers.ModelSerializer):
      asset_name = serializers.CharField(source='asset.name', read_only=True)
      asset_category = serializers.CharField(source='asset.category.name', read_only=True)
      asset_location = serializers.CharField(source='asset.location.name', read_only=True)
      asset_department = serializers.CharField(source='asset.department.name', read_only=True)
      
      class Meta:
          model = AuditAsset
          fields = '__all__'
          read_only_fields = ('verified_by', 'verified_at', 'reverified_by', 'reverified_at')
  ```
- **User Stories**: US-ATE-02, US-ATE-03, US-ATE-04, US-ATE-05, US-ATE-06, US-ATE-07

### 22. Audit Status History Serializer
- **Task**: Implement Audit Status History Serializer
- **Description**: Create a serializer for audit status history data
- **Implementation Details**:
  ```python
  # AuditStatusHistorySerializer in serializers.py
  class AuditStatusHistorySerializer(serializers.ModelSerializer):
      class Meta:
          model = AuditStatusHistory
          fields = '__all__'
          read_only_fields = ('changed_by', 'changed_at')
  ```
- **User Stories**: US-ALM-02, US-ALM-04

## Permissions

### 23. Audit Permission Classes
- **Task**: Implement Audit Permission Classes
- **Description**: Create permission classes for audit management
- **Implementation Details**:
  ```python
  # HasAuditPermission in permissions.py
  class HasAuditPermission(permissions.BasePermission):
      def has_permission(self, request, view):
          # Implementation details
          
  # IsAuditorOrAssetManager in permissions.py
  class IsAuditorOrAssetManager(permissions.BasePermission):
      def has_permission(self, request, view):
          # Implementation details
          
  # CanAccessAuditSummary in permissions.py
  class CanAccessAuditSummary(permissions.BasePermission):
      def has_permission(self, request, view):
          # Implementation details
  ```
- **User Stories**: All user stories

## Testing

### 24. Unit Tests for Models
- **Task**: Write unit tests for audit management models
- **Description**: Implement tests to verify the behavior of audit management models
- **Acceptance Criteria**:
  - Tests should cover all models
  - Tests should verify model validation
  - Tests should verify model relationships
  - Tests should verify model methods

### 25. Unit Tests for Serializers
- **Task**: Write unit tests for audit management serializers
- **Description**: Implement tests to verify the behavior of audit management serializers
- **Acceptance Criteria**:
  - Tests should cover all serializers
  - Tests should verify serialization
  - Tests should verify deserialization
  - Tests should verify validation

### 26. Unit Tests for Views
- **Task**: Write unit tests for audit management views
- **Description**: Implement tests to verify the behavior of audit management views
- **Acceptance Criteria**:
  - Tests should cover all views
  - Tests should verify API responses
  - Tests should verify permissions
  - Tests should verify error handling

### 27. Integration Tests
- **Task**: Write integration tests for audit management
- **Description**: Implement tests to verify the integration of audit management components
- **Acceptance Criteria**:
  - Tests should cover key user flows
  - Tests should verify data flow between components
  - Tests should verify business logic
  - Tests should verify error handling