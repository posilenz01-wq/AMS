# US-SCH-DC-09: Associate Templates with Schedule - Task Breakdown

## User Story
**As a** user,  
**I want to** associate cost and checklist templates with schedules,  
**So that** standardized processes are followed for all activities.

## Acceptance Criteria
- Given I am creating or editing a schedule
- When I configure the template settings
- Then I should be able to select from the following fields:
  - Cost Template (dropdown from Cost Template master, conditional based on activity type)
  - Checklist Template (dropdown from Checklist Template master, conditional based on activity type)
- And if the activity type requires payment, a cost template must be selected
- And if the activity type requires a checklist, a checklist template must be selected
- And the system should validate that appropriate templates are selected based on activity type requirements
- And the selected templates should be saved with the schedule

## Backend Tasks

### Database Changes
1. Update the `Schedule` table to include template associations:
   ```sql
   ALTER TABLE Schedule
   ADD COLUMN costTemplateId UUID REFERENCES CostTemplate(costTemplateId),
   ADD COLUMN checklistTemplateId UUID REFERENCES ChecklistTemplate(checklistTemplateId);
   ```

2. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_schedule_cost_template ON Schedule(costTemplateId);
   CREATE INDEX idx_schedule_checklist_template ON Schedule(checklistTemplateId);
   ```

### API Endpoints

1. Create an API endpoint to associate templates with a schedule:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/schedules/{schedule_id}/templates`
   - **Request Schema**:
     ```json
     {
       "costTemplateId": "uuid|null",
       "checklistTemplateId": "uuid|null"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "activityTypeId": "uuid",
       "activityType": {
         "activityTypeId": "uuid",
         "name": "string",
         "requiresPayment": "boolean",
         "requiresChecklist": "boolean"
       },
       "costTemplateId": "uuid|null",
       "costTemplate": {
         "costTemplateId": "uuid",
         "name": "string"
       },
       "checklistTemplateId": "uuid|null",
       "checklistTemplate": {
         "checklistTemplateId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to get eligible templates for a schedule:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/schedules/{schedule_id}/eligible-templates`
   - **Response Schema**:
     ```json
     {
       "costTemplates": [
         {
           "costTemplateId": "uuid",
           "name": "string",
           "itemCount": "integer"
         }
       ],
       "checklistTemplates": [
         {
           "checklistTemplateId": "uuid",
           "name": "string",
           "itemCount": "integer"
         }
       ],
       "activityTypeRequirements": {
         "requiresPayment": "boolean",
         "requiresChecklist": "boolean"
       }
     }
     ```

### Business Logic

1. Implement template association service:
   ```python
   def associate_templates_with_schedule(company_id, schedule_id, template_data, current_user):
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Get activity type requirements
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': schedule['activityTypeId']
       })
       
       if not activity_type:
           raise NotFoundError("Activity type not found")
       
       # Validate template selections against activity type requirements
       validate_template_selections(template_data, activity_type)
       
       # Validate that templates exist and belong to the company
       if template_data.get('costTemplateId'):
           cost_template = db.get_one('CostTemplate', {
               'costTemplateId': template_data['costTemplateId'],
               'companyId': company_id
           })
           
           if not cost_template:
               raise ValidationError("Invalid cost template")
       
       if template_data.get('checklistTemplateId'):
           checklist_template = db.get_one('ChecklistTemplate', {
               'checklistTemplateId': template_data['checklistTemplateId'],
               'companyId': company_id
           })
           
           if not checklist_template:
               raise ValidationError("Invalid checklist template")
       
       # Update schedule with template associations
       update_data = {
           'costTemplateId': template_data.get('costTemplateId'),
           'checklistTemplateId': template_data.get('checklistTemplateId'),
           'updatedBy': current_user.id,
           'updatedAt': datetime.now()
       }
       
       db.update('Schedule', {'scheduleId': schedule_id}, update_data)
       
       # Return updated schedule
       return get_schedule_by_id(company_id, schedule_id)
   ```

2. Implement validation logic:
   ```python
   def validate_template_selections(template_data, activity_type):
       # Validate cost template selection
       if activity_type['requiresPayment'] and not template_data.get('costTemplateId'):
           raise ValidationError("Cost template is required for this activity type")
       
       # Validate checklist template selection
       if activity_type['requiresChecklist'] and not template_data.get('checklistTemplateId'):
           raise ValidationError("Checklist template is required for this activity type")
   ```

3. Implement logic to get eligible templates:
   ```python
   def get_eligible_templates(company_id, schedule_id):
       # Get schedule details
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Get activity type requirements
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': schedule['activityTypeId']
       })
       
       if not activity_type:
           raise NotFoundError("Activity type not found")
       
       # Get cost templates
       cost_templates_query = """
       SELECT ct.costTemplateId, ct.name, 
              (SELECT COUNT(*) FROM CostTemplateItem WHERE costTemplateId = ct.costTemplateId) as itemCount
       FROM CostTemplate ct
       WHERE ct.companyId = %s
       ORDER BY ct.name
       """
       
       cost_templates = db.execute_query(cost_templates_query, [company_id])
       
       # Get checklist templates
       checklist_templates_query = """
       SELECT ct.checklistTemplateId, ct.name, 
              (SELECT COUNT(*) FROM ChecklistTemplateItem WHERE checklistTemplateId = ct.checklistTemplateId) as itemCount
       FROM ChecklistTemplate ct
       WHERE ct.companyId = %s
       ORDER BY ct.name
       """
       
       checklist_templates = db.execute_query(checklist_templates_query, [company_id])
       
       return {
           'costTemplates': cost_templates,
           'checklistTemplates': checklist_templates,
           'activityTypeRequirements': {
               'requiresPayment': activity_type['requiresPayment'],
               'requiresChecklist': activity_type['requiresChecklist']
           }
       }
   ```

## Frontend Tasks

### UI Components

1. Create Template Association component:
   - Create a form section with dropdowns for cost and checklist templates
   - Implement conditional rendering based on activity type requirements
   - Add validation for required selections
   - Display helpful messages if no templates are available
   - Include template preview functionality

2. Update Schedule Creation/Edit page:
   - Integrate the template association component into the schedule form
   - Ensure proper validation before form submission
   - Add clear visual feedback for validation errors

### API Integration

1. Implement service for fetching eligible templates:
   ```typescript
   async function getEligibleTemplates(companyId, scheduleId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/eligible-templates`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching eligible templates:', error);
       throw error;
     }
   }
   ```

2. Implement service for associating templates with schedule:
   ```typescript
   async function associateTemplatesWithSchedule(companyId, scheduleId, templateData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/templates`,
         templateData
       );
       return response.data;
     } catch (error) {
       console.error('Error associating templates with schedule:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement template selection handling:
   ```typescript
   function handleCostTemplateChange(costTemplateId) {
     setSelectedTemplates({
       ...selectedTemplates,
       costTemplateId: costTemplateId || null
     });
     
     // Clear any previous errors
     if (errors.costTemplate) {
       setErrors({
         ...errors,
         costTemplate: null
       });
     }
   }
   
   function handleChecklistTemplateChange(checklistTemplateId) {
     setSelectedTemplates({
       ...selectedTemplates,
       checklistTemplateId: checklistTemplateId || null
     });
     
     // Clear any previous errors
     if (errors.checklistTemplate) {
       setErrors({
         ...errors,
         checklistTemplate: null
       });
     }
   }
   ```

2. Implement loading of eligible templates:
   ```typescript
   useEffect(() => {
     async function loadEligibleTemplates() {
       if (!scheduleId) {
         return;
       }
       
       try {
         setLoading(true);
         const { companyId } = useCompany();
         const templates = await getEligibleTemplates(companyId, scheduleId);
         
         setCostTemplates(templates.costTemplates);
         setChecklistTemplates(templates.checklistTemplates);
         setActivityTypeRequirements(templates.activityTypeRequirements);
         setLoading(false);
         
         // If there's only one template of each type, select them automatically
         if (templates.costTemplates.length === 1) {
           setSelectedTemplates(prev => ({
             ...prev,
             costTemplateId: templates.costTemplates[0].costTemplateId
           }));
         }
         
         if (templates.checklistTemplates.length === 1) {
           setSelectedTemplates(prev => ({
             ...prev,
             checklistTemplateId: templates.checklistTemplates[0].checklistTemplateId
           }));
         }
         
         // Show messages if no templates are available
         if (templates.activityTypeRequirements.requiresPayment && templates.costTemplates.length === 0) {
           setNoCostTemplatesMessage('No cost templates found. Please create a cost template first.');
         }
         
         if (templates.activityTypeRequirements.requiresChecklist && templates.checklistTemplates.length === 0) {
           setNoChecklistTemplatesMessage('No checklist templates found. Please create a checklist template first.');
         }
       } catch (error) {
         setLoading(false);
         setError('Failed to load eligible templates');
         console.error(error);
       }
     }
     
     loadEligibleTemplates();
   }, [scheduleId]);
   ```

3. Implement form validation:
   ```typescript
   function validateTemplateSelections() {
     const errors = {};
     
     if (activityTypeRequirements.requiresPayment && !selectedTemplates.costTemplateId) {
       errors.costTemplate = 'Cost template is required for this activity type';
     }
     
     if (activityTypeRequirements.requiresChecklist && !selectedTemplates.checklistTemplateId) {
       errors.checklistTemplate = 'Checklist template is required for this activity type';
     }
     
     return errors;
   }
   ```

4. Implement form submission:
   ```typescript
   async function handleSubmit() {
     // Validate form data
     const validationErrors = validateTemplateSelections();
     
     if (Object.keys(validationErrors).length > 0) {
       setErrors(validationErrors);
       return;
     }
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       await associateTemplatesWithSchedule(companyId, scheduleId, selectedTemplates);
       
       setSubmitting(false);
       showSuccessNotification('Templates associated successfully');
       
       // Navigate to next configuration step or schedule details
       navigateToNextStep();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to associate templates', error.message);
     }
   }
   ```

5. Implement template preview functionality:
   ```typescript
   function handlePreviewCostTemplate(costTemplateId) {
     if (!costTemplateId) return;
     
     try {
       setPreviewLoading(true);
       const { companyId } = useCompany();
       
       api.get(`/api/schedule/companies/${companyId}/cost-templates/${costTemplateId}`)
         .then(response => {
           setCostTemplatePreview(response.data);
           setShowCostTemplatePreview(true);
           setPreviewLoading(false);
         })
         .catch(error => {
           setPreviewLoading(false);
           showErrorNotification('Failed to load cost template preview', error.message);
         });
     } catch (error) {
       setPreviewLoading(false);
       console.error(error);
     }
   }
   
   function handlePreviewChecklistTemplate(checklistTemplateId) {
     if (!checklistTemplateId) return;
     
     try {
       setPreviewLoading(true);
       const { companyId } = useCompany();
       
       api.get(`/api/schedule/companies/${companyId}/checklist-templates/${checklistTemplateId}`)
         .then(response => {
           setChecklistTemplatePreview(response.data);
           setShowChecklistTemplatePreview(true);
           setPreviewLoading(false);
         })
         .catch(error => {
           setPreviewLoading(false);
           showErrorNotification('Failed to load checklist template preview', error.message);
         });
     } catch (error) {
       setPreviewLoading(false);
       console.error(error);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Schedule creation functionality must be implemented (US-SCH-DC-01)
- Cost Template creation functionality must be implemented (US-SCH-TM-01)
- Checklist Template creation functionality must be implemented (US-SCH-TM-05)
- Activity Type management must be in place with payment and checklist requirements
- User authentication and authorization system must be in place

### Cross-team Dependencies
- UI/UX team must provide design mockups for the template association form
- Database team must update the Schedule table schema
- Integration with activity generation system to apply templates to generated activities