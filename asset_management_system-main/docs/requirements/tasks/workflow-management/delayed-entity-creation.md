# Delayed Entity Creation for Workflow Approval

This document provides a breakdown of tasks required to implement delayed entity creation for workflow approval, focusing initially on the Location entity.

## User Story

As a system administrator, I want entities (starting with Locations) to be created only after workflow approval is complete, so that we can enforce proper approval processes before data is added to the system.

## Acceptance Criteria

1. When a location is created, the system checks if there's a matching workflow template
2. If a matching template exists, a workflow transaction is created but the location is not created yet
3. Approval tasks are created based on approval levels in the workflow template
4. When all approval tasks are completed, the workflow transaction is marked as approved
5. Before marking the workflow transaction as closed, the system executes the action (create/update location) using the form_data stored in the transaction
6. If no matching workflow template exists, the location is created immediately (normal flow)

## Backend Tasks

### 1. Modify Location Creation Process

- Update `LocationListCreateView` to intercept location creation requests
- Add logic to check for matching workflow templates before creating the location
- If a matching template exists, store the form data and trigger workflow instead of creating the location
- If no matching template exists, proceed with normal location creation

```python
# Pseudocode for LocationListCreateView.create
def create(self, request, *args, **kwargs):
    # Get the serializer with the request data
    serializer = self.get_serializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    # Check if there's a matching workflow template
    from apps.workflows.models import WorkflowTemplate
    matching_template = WorkflowTemplate.objects.filter(
        entity_type='location',
        event_type='create',
        is_active=True
    ).exists()
    
    if matching_template:
        # Trigger workflow instead of creating location
        from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService
        result = WorkflowTriggerService.trigger_location_workflow(
            event_type='create',
            location_data=serializer.validated_data,
            user=request.user
        )
        
        if result.get('success'):
            return Response(result, status=status.HTTP_202_ACCEPTED)
        else:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
    else:
        # Proceed with normal location creation
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
```

### 2. Create Entity Action Service

- Create a new service class `EntityActionService` to handle entity creation/update actions
- Implement methods for creating and updating locations based on form_data
- Ensure proper error handling and transaction management

```python
# Pseudocode for EntityActionService
class EntityActionService:
    @classmethod
    @transaction.atomic
    def create_location(cls, form_data, user):
        """
        Create a location based on form_data.
        """
        # Create the location
        location = Location.objects.create(
            name=form_data.get('name'),
            site_id=form_data.get('site'),
            location_type=form_data.get('location_type'),
            description=form_data.get('description'),
            parent_location_id=form_data.get('parent_location'),
            is_active=True,  # Set as active since it's approved
            created_by=user,
            updated_by=user
        )
        
        # Set the location hierarchy
        location.location_hierarchy = cls._build_location_hierarchy(location)
        location.save(update_fields=["location_hierarchy"])
        
        return location
    
    @classmethod
    def _build_location_hierarchy(cls, location):
        # Logic to build location hierarchy (copied from LocationSerializer)
        pass
```

### 3. Update Workflow Transaction Completion Process

- Modify `ApprovalActionService._move_to_next_approval_level` to execute entity actions when workflow is approved
- Add logic to determine the entity type and action type from the workflow transaction
- Call the appropriate method in `EntityActionService` to perform the action

```python
# Pseudocode for modified _move_to_next_approval_level
@classmethod
def _move_to_next_approval_level(cls, workflow_transaction, current_approval_level):
    # Existing code to check for next approval level
    
    try:
        next_approval_level = ApprovalLevel.objects.get(
            workflow_template=workflow_transaction.workflow_template,
            level=next_level
        )
        
        # Update the workflow transaction
        workflow_transaction.current_approval_level = next_level
        workflow_transaction.save()
        
        # Create tasks for the next level
        cls._create_approval_tasks(workflow_transaction, next_approval_level)
        
    except ApprovalLevel.DoesNotExist:
        # No more approval levels, complete the workflow
        workflow_transaction.status = WorkflowStatus.APPROVED
        workflow_transaction.completion_date = timezone.now()
        
        # Execute the entity action based on the workflow transaction
        from apps.workflows.services.entity_action_service import EntityActionService
        
        entity_type = workflow_transaction.reference_object_type
        event_type = workflow_transaction.workflow_template.event_type
        form_data = workflow_transaction.form_data
        user = workflow_transaction.initiator
        
        try:
            if entity_type == 'location':
                if event_type == 'create':
                    location = EntityActionService.create_location(form_data, user)
                    # Update the reference_object_id with the created location's ID
                    workflow_transaction.reference_object_id = str(location.id)
                elif event_type == 'update':
                    location = EntityActionService.update_location(
                        workflow_transaction.reference_object_id, 
                        form_data, 
                        user
                    )
            
            # Add more entity types as needed
            
            # Save the workflow transaction with the updated reference_object_id
            workflow_transaction.save()
            
        except Exception as e:
            # Log the error
            logger.error(f"Error executing entity action: {str(e)}")
            # Create a history record for the error
            WorkflowTransactionHistory.objects.create(
                workflow_transaction=workflow_transaction,
                action_type="error",
                user=None,
                approval_level=current_approval_level.level,
                comments=f"Error executing entity action: {str(e)}",
                user_agent="",
                metadata={
                    "error": str(e),
                    "entity_type": entity_type,
                    "event_type": event_type
                }
            )
            
            # Mark the workflow as failed
            workflow_transaction.status = WorkflowStatus.FAILED
            workflow_transaction.save()
            return
        
        # Create a history record for workflow completion
        # Existing code for creating history record
```

### 4. Update Workflow Trigger Service

- Modify `WorkflowTriggerService.trigger_workflow` to handle delayed entity creation
- Update the response to indicate that the entity creation is pending workflow approval

```python
# Pseudocode for modified trigger_workflow
@classmethod
def trigger_workflow(cls, entity_type, event_type, form_data, user, reference_object_id=None):
    # Existing code to find workflow template and create transaction
    
    # Update the response to indicate pending entity creation
    return {
        'success': True,
        'transaction': {
            'id': workflow_transaction.id,
            'transaction_id': workflow_transaction.transaction_id,
            'workflow_template': {
                'id': template.id,
                'name': template.name
            },
            'status': workflow_transaction.status,
            'current_approval_level': workflow_transaction.current_approval_level,
            'submission_date': workflow_transaction.submission_date,
            'estimated_completion_date': workflow_transaction.estimated_completion_date,
            'entity_creation_status': 'pending'  # Indicate that entity creation is pending
        }
    }
```

### 5. Update Location Serializer

- Remove the workflow template check from `LocationSerializer.create`
- Let the view handle the workflow triggering logic

```python
# Pseudocode for modified LocationSerializer.create
def create(self, validated_data):
    """
    Create and return a new Location instance, given the validated data.
    """
    user = self.context["request"].user
    
    # Only set created_by and updated_by if user is authenticated
    if user and user.is_authenticated:
        validated_data["created_by"] = user
        validated_data["updated_by"] = user
    
    # Create the location instance
    location = super().create(validated_data)
    
    # Set the location hierarchy
    location.location_hierarchy = self._build_location_hierarchy(location)
    location.save(update_fields=["location_hierarchy"])
    
    return location
```

## Frontend Tasks

### 1. Update Location Creation Flow

- Modify the location creation process to handle pending workflow approval
- Show appropriate messages to users when a location creation is pending approval
- Update the UI to reflect the pending status

```typescript
// Pseudocode for modified onSubmit in LocationForm
const onSubmit = async (data: Partial<LocationFormData>) => {
  try {
    if (!data.name || !data.site || !data.locationType) {
      console.error('Missing required fields');
      return;
    }

    const locationData: LocationInput = {
      name: data.name,
      site: data.site.id || '',
      location_type: data.locationType,
      description: data.description,
      parent_location: data.parentLocation?.id || null,
      is_active: data.is_active !== undefined ? data.is_active : true,
    };

    if (isEdit && locationId) {
      const result = await updateLocation({
        id: locationId,
        location: locationData,
      }).unwrap();
      
      // Check if the update is pending workflow approval
      if (result.entity_creation_status === 'pending') {
        toast.info('Location update is pending workflow approval.');
      }
    } else {
      const result = await createLocation(locationData).unwrap();
      
      // Check if the creation is pending workflow approval
      if (result.entity_creation_status === 'pending') {
        toast.info('Location creation is pending workflow approval.');
      }
    }

    navigate('/locations');
  } catch (error) {
    console.error('Failed to save location', error);
  }
};
```

### 2. Update Location List to Show Pending Status

- Modify the location list to show pending workflow approval status
- Add visual indicators for locations pending approval

```typescript
// Pseudocode for LocationList component
const renderStatus = (location) => {
  if (location.pending_workflow_approval) {
    return (
      <Chip
        label="Pending Approval"
        color="warning"
        size="small"
        icon={<PendingIcon />}
      />
    );
  } else if (location.is_active) {
    return (
      <Chip
        label="Active"
        color="success"
        size="small"
        icon={<CheckCircleIcon />}
      />
    );
  } else {
    return (
      <Chip
        label="Inactive"
        color="error"
        size="small"
        icon={<CancelIcon />}
      />
    );
  }
};
```

## Testing Tasks

### 1. Unit Tests for Entity Action Service

- Create unit tests for the `EntityActionService` class
- Test location creation and update methods
- Test error handling and edge cases

### 2. Integration Tests for Workflow Approval Process

- Create integration tests for the complete workflow approval process
- Test the delayed entity creation functionality
- Test various approval scenarios (approval, rejection, etc.)

### 3. End-to-End Tests for Location Creation with Workflow

- Create end-to-end tests for location creation with workflow approval
- Test the complete flow from frontend to backend
- Verify that locations are only created after workflow approval

## Dependencies & Assumptions

### Prerequisites

- Existing workflow template system
- Existing approval level configuration
- Existing workflow transaction model
- Existing approval task model

### Cross-team Needs

- Frontend team needs to update the location creation and list components
- Backend team needs to implement the entity action service and update the workflow process
- QA team needs to test the complete workflow approval process

## Success Criteria

1. When a location is created and a matching workflow template exists, the location is not created immediately
2. A workflow transaction is created with the location data
3. Approval tasks are created based on the workflow template
4. When all approval tasks are completed, the location is created automatically
5. The location is created with the correct data from the workflow transaction
6. The location is marked as active since it's approved
7. If no matching workflow template exists, the location is created immediately