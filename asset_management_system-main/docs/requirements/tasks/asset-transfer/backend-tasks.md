# Asset Transfer Workflow Integration - Backend Tasks

## Overview
This document outlines the backend tasks required to integrate asset transfer with the workflow trigger process. The goal is to modify the current implementation so that when an asset transfer is created, it checks for workflow templates, and if found, creates a workflow transaction instead of directly creating the asset transfer. Once all approval levels are completed, the actual asset transfer will be created.

## Current Implementation Status
- Basic workflow infrastructure is in place (templates, transactions, approval levels)
- `WorkflowTriggerMiddleware` exists for intercepting entity creation/update/deletion
- `AssetTransferWorkflowTrigger` class exists for triggering workflows for asset transfers
- Currently, the workflow is triggered manually in the `submit` action of the `AssetTransferRequestViewSet`

## Implementation Gaps
- Asset transfer creation is not integrated with the workflow trigger middleware
- Asset transfers are created directly, then workflows are triggered afterward
- No mechanism to create asset transfers only after workflow completion
- No URL patterns for asset transfers in the workflow trigger middleware

## Backend Tasks

### 1. Update Workflow Trigger Middleware
- **Task**: Add URL patterns for asset transfer creation to the `WorkflowTriggerMiddleware`
- **Description**: Update the `url_patterns` in the `WorkflowTriggerMiddleware.__init__` method to include patterns for asset transfer creation.
- **Implementation Details**:
  ```python
  # Add these patterns to the url_patterns list in WorkflowTriggerMiddleware.__init__
  # Asset transfer patterns
  {'pattern': r'^/api/v1/assets/transfers/requests/$', 'entity_type': 'asset_transfer', 'event_type': EventType.CREATE, 'methods': ['POST']},
  {'pattern': r'^/api/v1/assets/transfers/bulk/$', 'entity_type': 'bulk_asset_transfer', 'event_type': EventType.CREATE, 'methods': ['POST']},
  ```
- **Acceptance Criteria**:
  - The middleware should intercept POST requests to asset transfer endpoints
  - The middleware should set the appropriate entity_type and event_type based on the URL pattern

### 2. Create Asset Transfer Entity Status Service
- **Task**: Implement a service to manage asset transfer entity status during workflow
- **Description**: Create a service that can retrieve, create, and update asset transfers based on workflow status.
- **Implementation Details**:
  ```python
  # Create a new file: apps/assets/transfers/services/entity_status_service.py
  
  class AssetTransferEntityStatusService:
      @classmethod
      def get_entity_by_reference(cls, entity_type, object_id):
          """
          Get an asset transfer entity by reference.
          
          Args:
              entity_type: The type of entity (asset_transfer, bulk_asset_transfer, etc.)
              object_id: The ID of the object
              
          Returns:
              AssetTransferRequest or None
          """
          from apps.assets.transfers.models import AssetTransferRequest
          
          try:
              return AssetTransferRequest.objects.get(id=object_id)
          except AssetTransferRequest.DoesNotExist:
              return None
      
      @classmethod
      def create_entity_from_workflow(cls, transaction, form_data):
          """
          Create an asset transfer from a completed workflow transaction.
          
          Args:
              transaction: The workflow transaction
              form_data: The form data from the workflow
              
          Returns:
              AssetTransferRequest: The created asset transfer
          """
          from apps.assets.transfers.models import AssetTransferRequest, TransferStatus
          from django.contrib.auth import get_user_model
          
          User = get_user_model()
          
          # Extract data from form_data
          assets = form_data.get('assets', [])
          reason = form_data.get('reason')
          from_location_id = form_data.get('from_location')
          to_location_id = form_data.get('to_location')
          current_custodian_id = form_data.get('current_custodian')
          target_custodian_id = form_data.get('target_custodian')
          current_department_id = form_data.get('current_department')
          target_department_id = form_data.get('target_department')
          transfer_cost = form_data.get('transfer_cost')
          comments = form_data.get('comments', '')
          created_by_id = form_data.get('created_by')
          
          # Create the transfer request
          transfer_request = AssetTransferRequest(
              reason=reason,
              from_location_id=from_location_id,
              to_location_id=to_location_id,
              current_custodian_id=current_custodian_id,
              target_custodian_id=target_custodian_id,
              current_department_id=current_department_id,
              target_department_id=target_department_id,
              transfer_cost=transfer_cost,
              comments=comments,
              status=TransferStatus.APPROVED,  # Set to approved since workflow is complete
              created_by_id=created_by_id,
              workflow_instance=transaction
          )
          transfer_request.save()
          
          # Add assets to the transfer request
          if assets:
              from apps.assets.models import Asset
              asset_objects = Asset.objects.filter(id__in=assets)
              transfer_request.assets.set(asset_objects)
          
          return transfer_request
  ```
- **Acceptance Criteria**:
  - The service should be able to retrieve asset transfers by ID
  - The service should be able to create asset transfers from workflow transaction data
  - The service should properly set all fields on the asset transfer

### 3. Update Entity Status Service in Workflow Module
- **Task**: Update the `EntityStatusService` in the workflows module to handle asset transfers
- **Description**: Modify the `EntityStatusService` to delegate asset transfer entity management to the `AssetTransferEntityStatusService`.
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
      
      # Existing code for other entity types...
  ```
- **Acceptance Criteria**:
  - The `EntityStatusService` should delegate to `AssetTransferEntityStatusService` for asset transfer entity types
  - The service should handle all asset transfer entity types (asset_transfer, bulk_asset_transfer, high_value_asset_transfer)

### 4. Update Workflow Transaction Completion Handler
- **Task**: Update the workflow transaction completion handler to create asset transfers
- **Description**: Modify the workflow transaction completion handler to create asset transfers when workflows are completed.
- **Implementation Details**:
  ```python
  # Update apps/workflows/services/workflow_transaction_service.py
  
  @classmethod
  def complete_workflow_transaction(cls, transaction_id):
      """
      Complete a workflow transaction.
      
      Args:
          transaction_id: The ID of the transaction
          
      Returns:
          dict: A dictionary containing the result of the operation
      """
      # Existing code to get and validate the transaction...
      
      # Mark the transaction as completed
      transaction.status = WorkflowTransactionStatus.COMPLETED
      transaction.completed_at = timezone.now()
      transaction.save()
      
      # Create the entity if this is a creation workflow
      if transaction.event_type == EventType.CREATE:
          from apps.workflows.services.entity_status_service import EntityStatusService
          entity = EntityStatusService.create_entity_from_workflow(transaction)
          
          if entity:
              # Log the entity creation
              logger.info(f"Entity created from workflow: {entity}")
              
              # Return success with the created entity
              return {
                  'success': True,
                  'message': f"Workflow transaction completed and entity created",
                  'transaction': transaction,
                  'entity': entity
              }
      
      # Existing code for other event types...
  ```
- **Acceptance Criteria**:
  - When a workflow transaction is completed, the appropriate entity should be created
  - For asset transfers, the `AssetTransferEntityStatusService.create_entity_from_workflow` method should be called
  - The created entity should be returned in the response

### 5. Update Asset Transfer Views
- **Task**: Update the asset transfer views to handle workflow-triggered transfers
- **Description**: Modify the asset transfer views to check for workflow templates and prevent direct creation if workflows are required.
- **Implementation Details**:
  ```python
  # Update apps/assets/transfers/views.py
  
  def perform_create(self, serializer):
      """
      Create a new transfer request and set the created_by field.
      Check if a workflow should be triggered instead of direct creation.
      """
      # Check if workflow triggering is enabled for asset transfers
      from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
      
      # Get the form data from the serializer
      form_data = serializer.validated_data.copy()
      
      # Add the user ID to the form data
      form_data['created_by'] = str(self.request.user.id)
      
      # Check if a workflow should be triggered
      result = WorkflowTriggerService.should_trigger_workflow(
          entity_type='asset_transfer',
          event_type='create',
          form_data=form_data
      )
      
      if result.get('should_trigger', False):
          # If a workflow should be triggered, don't create the transfer request directly
          # The middleware will handle the workflow triggering
          return
      
      # If no workflow should be triggered, create the transfer request directly
      serializer.save(created_by=self.request.user)
  ```
- **Acceptance Criteria**:
  - The view should check if a workflow should be triggered before creating a transfer request
  - If a workflow should be triggered, the view should not create the transfer request directly
  - If no workflow should be triggered, the view should create the transfer request directly

### 6. Update Bulk Asset Transfer View
- **Task**: Update the bulk asset transfer view to handle workflow-triggered transfers
- **Description**: Modify the bulk asset transfer view to check for workflow templates and prevent direct creation if workflows are required.
- **Implementation Details**:
  ```python
  # Update apps/assets/transfers/views.py - BulkAssetTransferView.post method
  
  def post(self, request, *args, **kwargs):
      """
      Create a bulk asset transfer request.
      Check if a workflow should be triggered instead of direct creation.
      """
      # Existing validation code...
      
      # Check if workflow triggering is enabled for bulk asset transfers
      from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
      
      # Prepare the form data
      form_data = {
          'assets': assets,
          'reason': reason,
          'from_location': from_location_id,
          'to_location': to_location_id,
          'target_custodian': request.data.get('target_custodian'),
          'target_department': request.data.get('target_department'),
          'transfer_cost': float(request.data.get('transfer_cost')) if request.data.get('transfer_cost') is not None else None,
          'comments': request.data.get('comments', ''),
          'created_by': str(request.user.id)
      }
      
      # Check if a workflow should be triggered
      result = WorkflowTriggerService.should_trigger_workflow(
          entity_type='bulk_asset_transfer',
          event_type='create',
          form_data=form_data
      )
      
      if result.get('should_trigger', False):
          # If a workflow should be triggered, don't create the transfer request directly
          # The middleware will handle the workflow triggering
          return Response(
              {"detail": "Workflow triggered for bulk asset transfer."},
              status=status.HTTP_202_ACCEPTED
          )
      
      # Existing code to create the transfer request...
  ```
- **Acceptance Criteria**:
  - The view should check if a workflow should be triggered before creating a bulk transfer request
  - If a workflow should be triggered, the view should not create the transfer request directly
  - If no workflow should be triggered, the view should create the transfer request directly

### 7. Update Asset Transfer Workflow Trigger
- **Task**: Update the asset transfer workflow trigger to support middleware-triggered workflows
- **Description**: Modify the `AssetTransferWorkflowTrigger` class to work with the middleware-triggered workflows.
- **Implementation Details**:
  ```python
  # Update apps/assets/transfers/workflow_triggers.py
  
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
      from_location = request_data.get('from_location')
      to_location = request_data.get('to_location')
      current_custodian = request_data.get('current_custodian')
      target_custodian = request_data.get('target_custodian')
      current_department = request_data.get('current_department')
      target_department = request_data.get('target_department')
      transfer_cost = request_data.get('transfer_cost')
      comments = request_data.get('comments', '')
      
      # Prepare the form data
      form_data = {
          'assets': assets,
          'reason': reason,
          'from_location': from_location,
          'to_location': to_location,
          'current_custodian': current_custodian,
          'target_custodian': target_custodian,
          'current_department': current_department,
          'target_department': target_department,
          'transfer_cost': transfer_cost,
          'comments': comments,
          'asset_count': len(assets) if assets else 0,
          'created_by': str(user.id) if user else None,
      }
      
      return form_data
  ```
- **Acceptance Criteria**:
  - The `AssetTransferWorkflowTrigger` should be able to prepare form data from request data
  - The prepared form data should contain all necessary fields for workflow triggering

### 8. Create Workflow Trigger Service Method
- **Task**: Create a method in the `WorkflowTriggerService` to check if a workflow should be triggered
- **Description**: Add a method to the `WorkflowTriggerService` that checks if a workflow should be triggered for a given entity type and event type.
- **Implementation Details**:
  ```python
  # Update apps/workflows/services/workflow_trigger_service.py
  
  @classmethod
  def should_trigger_workflow(cls, entity_type, event_type, form_data):
      """
      Check if a workflow should be triggered for the given entity type and event type.
      
      Args:
          entity_type: The type of entity
          event_type: The type of event
          form_data: The form data
          
      Returns:
          dict: A dictionary containing the result of the check
      """
      try:
          # Check if workflow triggering is enabled for this entity type and event type
          from apps.workflows.models import WorkflowTriggerConfig
          
          configs = WorkflowTriggerConfig.objects.filter(
              entity_type=entity_type,
              is_active=True
          )
          
          for config in configs:
              # Check if this event type is in the list of enabled event types
              if event_type in config.event_types:
                  # Find matching templates
                  from apps.workflows.services.workflow_template_service import WorkflowTemplateService
                  
                  templates = WorkflowTemplateService.find_matching_templates(
                      entity_type=entity_type,
                      event_type=event_type,
                      form_data=form_data
                  )
                  
                  if templates:
                      return {
                          'should_trigger': True,
                          'templates': templates
                      }
          
          return {
              'should_trigger': False
          }
      
      except Exception as e:
          logger.error(f"Error checking if workflow should be triggered: {str(e)}")
          return {
              'should_trigger': False,
              'error': str(e)
          }
  ```
- **Acceptance Criteria**:
  - The method should check if workflow triggering is enabled for the given entity type and event type
  - The method should find matching templates based on the form data
  - The method should return a dictionary indicating if a workflow should be triggered

### 9. Update Workflow Transaction Model
- **Task**: Update the workflow transaction model to store reference to the original form data
- **Description**: Modify the `WorkflowTransaction` model to store the original form data that was used to trigger the workflow.
- **Implementation Details**:
  ```python
  # Update apps/workflows/models_transaction.py
  
  class WorkflowTransaction(models.Model):
      # Existing fields...
      
      # Add a field to store the original form data
      form_data = models.JSONField(blank=True, null=True)
      
      # Existing methods...
  ```
- **Acceptance Criteria**:
  - The `WorkflowTransaction` model should have a `form_data` field to store the original form data
  - The field should be a JSONField to store complex data structures

### 10. Create Database Migrations
- **Task**: Create database migrations for the updated models
- **Description**: Generate and apply migrations for the updated `WorkflowTransaction` model.
- **Implementation Details**:
  ```bash
  python manage.py makemigrations workflows
  python manage.py migrate workflows
  ```
- **Acceptance Criteria**:
  - Migrations should be created for the updated `WorkflowTransaction` model
  - Migrations should be applied successfully to the database

### 11. Update Asset Transfer Model
- **Task**: Update the asset transfer model to store reference to the workflow instance
- **Description**: Modify the `AssetTransferRequest` model to store a reference to the workflow instance that created it.
- **Implementation Details**:
  ```python
  # Update apps/assets/transfers/models.py
  
  class AssetTransferRequest(models.Model):
      # Existing fields...
      
      # Add a field to store the workflow instance
      workflow_instance = models.ForeignKey(
          'workflows.WorkflowTransaction',
          on_delete=models.SET_NULL,
          blank=True,
          null=True,
          related_name='asset_transfers'
      )
      
      # Existing methods...
  ```
- **Acceptance Criteria**:
  - The `AssetTransferRequest` model should have a `workflow_instance` field to store the workflow instance
  - The field should be a ForeignKey to the `WorkflowTransaction` model

### 12. Create Asset Transfer Migrations
- **Task**: Create database migrations for the updated asset transfer model
- **Description**: Generate and apply migrations for the updated `AssetTransferRequest` model.
- **Implementation Details**:
  ```bash
  python manage.py makemigrations assets
  python manage.py migrate assets
  ```
- **Acceptance Criteria**:
  - Migrations should be created for the updated `AssetTransferRequest` model
  - Migrations should be applied successfully to the database

## Dependencies
- Requires workflow template system
- Depends on condition builder
- Requires approval level configuration
- Depends on notification system
- Requires Celery integration for asynchronous processing