# Asset Disposal Workflow Integration - Backend Tasks

## Overview
This document outlines the backend tasks required to integrate asset disposal with the workflow trigger process. The goal is to modify the current implementation so that when an asset disposal is created, it checks for workflow templates, and if found, creates a workflow transaction instead of directly creating the asset disposal. Once all approval levels are completed, the actual asset disposal will be created.

## Current Implementation Status
- Basic workflow infrastructure is in place (templates, transactions, approval levels)
- `WorkflowTriggerMiddleware` exists for intercepting entity creation/update/deletion
- `AssetTransferWorkflowTrigger` class exists for triggering workflows for asset transfers
- Currently, the workflow is triggered manually in the `submit` action of the `AssetTransferRequestViewSet`
- Similar pattern can be reused for asset disposal workflow triggering

## Implementation Gaps
- Asset disposal creation is not integrated with the workflow trigger middleware
- No `AssetDisposalWorkflowTrigger` class exists for triggering workflows for asset disposals
- Asset disposals are created directly, without workflow integration
- No mechanism to create asset disposals only after workflow completion
- No URL patterns for asset disposals in the workflow trigger middleware

## Backend Tasks

### 1. Update Workflow Trigger Middleware
- **Task**: Add URL patterns for asset disposal creation to the `WorkflowTriggerMiddleware`
- **Description**: Update the `url_patterns` in the `WorkflowTriggerMiddleware.__init__` method to include patterns for asset disposal creation.
- **Implementation Details**:
  ```python
  # Add these patterns to the url_patterns list in WorkflowTriggerMiddleware.__init__
  # Asset disposal patterns
  {'pattern': r'^/api/v1/assets/disposals/requests/$', 'entity_type': 'asset_disposal', 'event_type': EventType.CREATE, 'methods': ['POST']},
  {'pattern': r'^/api/v1/assets/disposals/bulk/$', 'entity_type': 'bulk_asset_disposal', 'event_type': EventType.CREATE, 'methods': ['POST']},
  ```
- **Acceptance Criteria**:
  - The middleware should intercept POST requests to asset disposal endpoints
  - The middleware should set the appropriate entity_type and event_type based on the URL pattern

### 2. Create Asset Disposal Entity Status Service
- **Task**: Implement a service to manage asset disposal entity status during workflow
- **Description**: Create a service that can retrieve, create, and update asset disposals based on workflow status.
- **Implementation Details**:
  ```python
  # Create a new file: apps/assets/disposals/services/entity_status_service.py
  
  class AssetDisposalEntityStatusService:
      @classmethod
      def get_entity_by_reference(cls, entity_type, object_id):
          """
          Get an asset disposal entity by reference.
          
          Args:
              entity_type: The type of entity (asset_disposal, bulk_asset_disposal, etc.)
              object_id: The ID of the object
              
          Returns:
              AssetDisposalRequest or None
          """
          from apps.assets.disposals.models import AssetDisposalRequest
          
          try:
              return AssetDisposalRequest.objects.get(id=object_id)
          except AssetDisposalRequest.DoesNotExist:
              return None
      
      @classmethod
      def create_entity_from_workflow(cls, transaction, form_data):
          """
          Create an asset disposal from a completed workflow transaction.
          
          Args:
              transaction: The workflow transaction
              form_data: The form data from the workflow
              
          Returns:
              AssetDisposalRequest: The created asset disposal
          """
          from apps.assets.disposals.models import AssetDisposalRequest, DisposalStatus
          from django.contrib.auth import get_user_model
          
          User = get_user_model()
          
          # Extract data from form_data
          assets = form_data.get('assets', [])
          reason = form_data.get('reason')
          disposal_date = form_data.get('disposal_date')
          sold_value = form_data.get('sold_value')
          comments = form_data.get('comments', '')
          created_by_id = form_data.get('created_by')
          
          # Create the disposal request
          disposal_request = AssetDisposalRequest(
              reason=reason,
              disposal_date=disposal_date,
              sold_value=sold_value,
              comments=comments,
              status=DisposalStatus.APPROVED,  # Set to approved since workflow is complete
              created_by_id=created_by_id,
              workflow_instance=transaction
          )
          disposal_request.save()
          
          # Add assets to the disposal request
          if assets:
              from apps.assets.models import Asset
              asset_objects = Asset.objects.filter(id__in=assets)
              disposal_request.assets.set(asset_objects)
          
          return disposal_request
  ```
- **Acceptance Criteria**:
  - The service should be able to retrieve asset disposals by ID
  - The service should be able to create asset disposals from workflow transaction data
  - The service should properly set all fields on the asset disposal

### 3. Update Entity Status Service in Workflow Module
- **Task**: Update the `EntityStatusService` in the workflows module to handle asset disposals
- **Description**: Modify the `EntityStatusService` to delegate asset disposal entity management to the `AssetDisposalEntityStatusService`.
- **Implementation Details**:
  ```python
  # Update apps/workflows/services/entity_status_service.py
  
  @classmethod
  def get_entity_by_reference(cls, entity_type, object_id):
      """
      Get an entity by reference.
      
      Args:
          entity_type: The type of entity
          object_id: The ID of the object
          
      Returns:
          The entity or None
      """
      if entity_type in ['asset_transfer', 'bulk_asset_transfer', 'high_value_asset_transfer']:
          from apps.assets.transfers.services.entity_status_service import AssetTransferEntityStatusService
          return AssetTransferEntityStatusService.get_entity_by_reference(entity_type, object_id)
      
      if entity_type in ['asset_disposal', 'bulk_asset_disposal', 'high_value_asset_disposal']:
          from apps.assets.disposals.services.entity_status_service import AssetDisposalEntityStatusService
          return AssetDisposalEntityStatusService.get_entity_by_reference(entity_type, object_id)
      
      # Existing code for other entity types...
  
  @classmethod
  def create_entity_from_workflow(cls, transaction):
      """
      Create an entity from a completed workflow transaction.
      
      Args:
          transaction: The workflow transaction
          
      Returns:
          The created entity
      """
      entity_type = transaction.entity_type
      form_data = transaction.form_data
      
      if entity_type in ['asset_transfer', 'bulk_asset_transfer', 'high_value_asset_transfer']:
          from apps.assets.transfers.services.entity_status_service import AssetTransferEntityStatusService
          return AssetTransferEntityStatusService.create_entity_from_workflow(transaction, form_data)
      
      if entity_type in ['asset_disposal', 'bulk_asset_disposal', 'high_value_asset_disposal']:
          from apps.assets.disposals.services.entity_status_service import AssetDisposalEntityStatusService
          return AssetDisposalEntityStatusService.create_entity_from_workflow(transaction, form_data)
      
      # Existing code for other entity types...
  ```
- **Acceptance Criteria**:
  - The `EntityStatusService` should delegate to `AssetDisposalEntityStatusService` for asset disposal entity types
  - The service should handle all asset disposal entity types (asset_disposal, bulk_asset_disposal, high_value_asset_disposal)

### 4. Create Asset Disposal Workflow Trigger
- **Task**: Create a workflow trigger for asset disposals
- **Description**: Implement a class that handles triggering workflows for asset disposals.
- **Implementation Details**:
  ```python
  # Create a new file: apps/assets/disposals/workflow_triggers.py
  
  from apps.workflows.services.workflow_trigger_service import BaseWorkflowTrigger
  
  class AssetDisposalWorkflowTrigger(BaseWorkflowTrigger):
      """
      Workflow trigger for asset disposals.
      """
      
      @classmethod
      def prepare_form_data(cls, request_data, user):
          """
          Prepare form data for workflow triggering from request data.
          
          Args:
              request_data: The request data
              user: The user triggering the workflow
              
          Returns:
              dict: The prepared form data
          """
          # Extract data from request_data
          assets = request_data.get('assets', [])
          reason = request_data.get('reason')
          disposal_date = request_data.get('disposal_date')
          sold_value = request_data.get('sold_value')
          comments = request_data.get('comments', '')
          
          # Prepare the form data
          form_data = {
              'assets': assets,
              'reason': reason,
              'disposal_date': disposal_date,
              'sold_value': sold_value,
              'comments': comments,
              'asset_count': len(assets) if assets else 0,
              'created_by': str(user.id) if user else None,
          }
          
          return form_data
  ```
- **Acceptance Criteria**:
  - The `AssetDisposalWorkflowTrigger` should be able to prepare form data from request data
  - The prepared form data should contain all necessary fields for workflow triggering

### 5. Update Asset Disposal Views
- **Task**: Update the asset disposal views to handle workflow-triggered disposals
- **Description**: Modify the asset disposal views to check for workflow templates and prevent direct creation if workflows are required.
- **Implementation Details**:
  ```python
  # Update apps/assets/disposals/views.py
  
  def perform_create(self, serializer):
      """
      Create a new disposal request and set the created_by field.
      Check if a workflow should be triggered instead of direct creation.
      """
      # Check if workflow triggering is enabled for asset disposals
      from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
      
      # Get the form data from the serializer
      form_data = serializer.validated_data.copy()
      
      # Add the user ID to the form data
      form_data['created_by'] = str(self.request.user.id)
      
      # Check if a workflow should be triggered
      result = WorkflowTriggerService.should_trigger_workflow(
          entity_type='asset_disposal',
          event_type='create',
          form_data=form_data
      )
      
      if result.get('should_trigger', False):
          # If a workflow should be triggered, don't create the disposal request directly
          # The middleware will handle the workflow triggering
          return
      
      # If no workflow should be triggered, create the disposal request directly
      serializer.save(created_by=self.request.user)
  ```
- **Acceptance Criteria**:
  - The view should check if a workflow should be triggered before creating a disposal request
  - If a workflow should be triggered, the view should not create the disposal request directly
  - If no workflow should be triggered, the view should create the disposal request directly

### 6. Update Bulk Asset Disposal View
- **Task**: Update the bulk asset disposal view to handle workflow-triggered disposals
- **Description**: Modify the bulk asset disposal view to check for workflow templates and prevent direct creation if workflows are required.
- **Implementation Details**:
  ```python
  # Update apps/assets/disposals/views.py - BulkAssetDisposalView.post method
  
  def post(self, request, *args, **kwargs):
      """
      Create a bulk asset disposal request.
      Check if a workflow should be triggered instead of direct creation.
      """
      # Existing validation code...
      
      # Check if workflow triggering is enabled for bulk asset disposals
      from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
      
      # Prepare the form data
      form_data = {
          'assets': assets,
          'reason': reason,
          'disposal_date': request.data.get('disposal_date'),
          'sold_value': float(request.data.get('sold_value')) if request.data.get('sold_value') is not None else None,
          'comments': request.data.get('comments', ''),
          'created_by': str(request.user.id)
      }
      
      # Check if a workflow should be triggered
      result = WorkflowTriggerService.should_trigger_workflow(
          entity_type='bulk_asset_disposal',
          event_type='create',
          form_data=form_data
      )
      
      if result.get('should_trigger', False):
          # If a workflow should be triggered, don't create the disposal request directly
          # The middleware will handle the workflow triggering
          return Response(
              {"detail": "Workflow triggered for bulk asset disposal."},
              status=status.HTTP_202_ACCEPTED
          )
      
      # Existing code to create the disposal request...
  ```
- **Acceptance Criteria**:
  - The view should check if a workflow should be triggered before creating a bulk disposal request
  - If a workflow should be triggered, the view should not create the disposal request directly
  - If no workflow should be triggered, the view should create the disposal request directly

### 7. Register Workflow Trigger in Workflow Module
- **Task**: Register the asset disposal workflow trigger in the workflow module
- **Description**: Update the workflow trigger registry to include the asset disposal workflow trigger.
- **Implementation Details**:
  ```python
  # Update apps/workflows/services/workflow_trigger_service.py
  
  # In the WorkflowTriggerService class
  @classmethod
  def get_trigger_class(cls, entity_type):
      """
      Get the workflow trigger class for the given entity type.
      
      Args:
          entity_type: The type of entity
          
      Returns:
          The workflow trigger class
      """
      # Existing code...
      
      if entity_type in ['asset_disposal', 'bulk_asset_disposal', 'high_value_asset_disposal']:
          from apps.assets.disposals.workflow_triggers import AssetDisposalWorkflowTrigger
          return AssetDisposalWorkflowTrigger
      
      # Existing code...
  ```
- **Acceptance Criteria**:
  - The `WorkflowTriggerService` should return the `AssetDisposalWorkflowTrigger` for asset disposal entity types

### 8. Update Asset Disposal Model
- **Task**: Update the asset disposal model to store reference to the workflow instance
- **Description**: Modify the `AssetDisposalRequest` model to store a reference to the workflow instance that created it.
- **Implementation Details**:
  ```python
  # Update apps/assets/disposals/models.py
  
  class AssetDisposalRequest(models.Model):
      # Existing fields...
      
      # Add a field to store the workflow instance
      workflow_instance = models.ForeignKey(
          'workflows.WorkflowTransaction',
          on_delete=models.SET_NULL,
          blank=True,
          null=True,
          related_name='asset_disposals'
      )
      
      # Existing methods...
  ```
- **Acceptance Criteria**:
  - The `AssetDisposalRequest` model should have a `workflow_instance` field to store the workflow instance
  - The field should be a ForeignKey to the `WorkflowTransaction` model

### 9. Create Asset Disposal Migrations
- **Task**: Create database migrations for the updated asset disposal model
- **Description**: Generate and apply migrations for the updated `AssetDisposalRequest` model.
- **Implementation Details**:
  ```bash
  python manage.py makemigrations assets
  python manage.py migrate assets
  ```
- **Acceptance Criteria**:
  - Migrations should be created for the updated `AssetDisposalRequest` model
  - Migrations should be applied successfully to the database

### 10. Create Workflow Template for Asset Disposal
- **Task**: Create a default workflow template for asset disposals
- **Description**: Implement a management command or data migration to create a default workflow template for asset disposals.
- **Implementation Details**:
  ```python
  # Create a new file: apps/assets/disposals/management/commands/create_disposal_workflow_template.py
  
  from django.core.management.base import BaseCommand
  from apps.workflows.models import WorkflowTemplate, WorkflowApprovalLevel, WorkflowTriggerConfig
  from apps.workflows.constants import EventType
  
  class Command(BaseCommand):
      help = 'Create a default workflow template for asset disposals'
      
      def handle(self, *args, **options):
          # Create the workflow template
          template, created = WorkflowTemplate.objects.get_or_create(
              name='Asset Disposal Approval',
              entity_type='asset_disposal',
              defaults={
                  'description': 'Default workflow template for asset disposals',
                  'is_active': True
              }
          )
          
          if created:
              self.stdout.write(self.style.SUCCESS(f'Created workflow template: {template.name}'))
          else:
              self.stdout.write(self.style.WARNING(f'Workflow template already exists: {template.name}'))
              return
          
          # Create approval levels
          level1 = WorkflowApprovalLevel.objects.create(
              template=template,
              level=1,
              name='Department Manager Approval',
              description='Approval by the department manager',
              approver_type='role',
              approver_value='department_manager'
          )
          
          level2 = WorkflowApprovalLevel.objects.create(
              template=template,
              level=2,
              name='Finance Approval',
              description='Approval by the finance department',
              approver_type='role',
              approver_value='finance_manager'
          )
          
          # Create trigger config
          trigger_config, created = WorkflowTriggerConfig.objects.get_or_create(
              entity_type='asset_disposal',
              defaults={
                  'is_active': True,
                  'event_types': [EventType.CREATE]
              }
          )
          
          if created:
              self.stdout.write(self.style.SUCCESS(f'Created workflow trigger config for: {trigger_config.entity_type}'))
          else:
              self.stdout.write(self.style.WARNING(f'Workflow trigger config already exists for: {trigger_config.entity_type}'))
  ```
- **Acceptance Criteria**:
  - The command should create a default workflow template for asset disposals
  - The template should have appropriate approval levels
  - A workflow trigger config should be created for asset disposals

## Dependencies
- Requires workflow template system
- Depends on condition builder
- Requires approval level configuration
- Depends on notification system
- Requires Celery integration for asynchronous processing