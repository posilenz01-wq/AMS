# US-SCH-DC-13/14: Edit/Delete Schedules - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** edit and delete existing schedules,  
**So that** I can update schedule configurations or remove schedules that are no longer needed.

## Acceptance Criteria

### Edit Schedule
- Given I am logged in as a schedule manager
- When I select an existing schedule to edit
- Then I should be able to modify all attributes of the schedule
- And I should be able to update the frequency configuration
- And I should be able to change the assigned user group
- And I should be able to modify execution periods
- And I should be able to add, remove, or change associated templates
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated schedule should be reflected in all relevant parts of the system

### Delete Schedule
- Given I am logged in as a schedule manager
- When I select an existing schedule to delete
- Then the system should check if the schedule has active or pending activities
- And if the schedule has no active or pending activities, I should be able to delete it
- And if the schedule has active or pending activities, the system should prevent deletion and display an appropriate message
- And deleted schedules should no longer appear in the system
- And no new activities should be generated for deleted schedules

## Backend Tasks

### API Endpoints

1. Create an API endpoint to update a schedule:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/schedules/{schedule_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "activityTypeId": "uuid",
       "userGroupId": "uuid",
       "frequency": {
         "type": "string",
         "interval": "integer",
         "daysOfWeek": ["string"],
         "daysOfMonth": ["integer"],
         "months": ["string"]
       },
       "executionPeriods": [
         {
           "id": "uuid",
           "startDate": "date",
           "endDate": "date",
           "startTime": "time",
           "endTime": "time"
         }
       ],
       "templates": [
         {
           "templateId": "uuid",
           "templateType": "string"
         }
       ],
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "description": "string",
       "activityType": {
         "activityTypeId": "uuid",
         "name": "string"
       },
       "userGroup": {
         "userGroupId": "uuid",
         "name": "string"
       },
       "frequency": {
         "type": "string",
         "interval": "integer",
         "daysOfWeek": ["string"],
         "daysOfMonth": ["integer"],
         "months": ["string"],
         "displayText": "string"
       },
       "executionPeriods": [
         {
           "id": "uuid",
           "startDate": "date",
           "endDate": "date",
           "startTime": "time",
           "endTime": "time"
         }
       ],
       "templates": [
         {
           "templateId": "uuid",
           "templateType": "string",
           "name": "string"
         }
       ],
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to delete a schedule:
   - **Endpoint**: `DELETE /api/schedule/companies/{company_id}/schedules/{schedule_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

3. Create an API endpoint to check if a schedule can be deleted:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/schedules/{schedule_id}/can-delete`
   - **Response Schema**:
     ```json
     {
       "canDelete": "boolean",
       "reason": "string",
       "activityCount": {
         "active": "integer",
         "pending": "integer",
         "completed": "integer"
       }
     }
     ```

### Business Logic

1. Implement schedule update service:
   ```python
   def update_schedule(company_id, schedule_id, schedule_data, current_user):
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Validate required fields
       if 'name' not in schedule_data or not schedule_data['name']:
           raise ValidationError("Name is required")
       
       if 'activityTypeId' not in schedule_data or not schedule_data['activityTypeId']:
           raise ValidationError("Activity type is required")
       
       if 'userGroupId' not in schedule_data or not schedule_data['userGroupId']:
           raise ValidationError("User group is required")
       
       if 'frequency' not in schedule_data or not schedule_data['frequency']:
           raise ValidationError("Frequency configuration is required")
       
       if 'executionPeriods' not in schedule_data or not schedule_data['executionPeriods']:
           raise ValidationError("At least one execution period is required")
       
       # Check if activity type exists
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': schedule_data['activityTypeId'],
           'companyId': company_id
       })
       
       if not activity_type:
           raise ValidationError("Activity type not found")
       
       # Check if user group exists
       user_group = db.get_one('UserGroup', {
           'userGroupId': schedule_data['userGroupId'],
           'companyId': company_id
       })
       
       if not user_group:
           raise ValidationError("User group not found")
       
       # Validate frequency configuration
       validate_frequency_configuration(schedule_data['frequency'])
       
       # Validate execution periods
       for period in schedule_data['executionPeriods']:
           if 'startDate' not in period or not period['startDate']:
               raise ValidationError("Start date is required for execution period")
           
           if 'endDate' not in period or not period['endDate']:
               raise ValidationError("End date is required for execution period")
           
           start_date = datetime.strptime(period['startDate'], '%Y-%m-%d').date()
           end_date = datetime.strptime(period['endDate'], '%Y-%m-%d').date()
           
           if start_date > end_date:
               raise ValidationError("End date must be after start date")
       
       # Validate templates
       if 'templates' in schedule_data and schedule_data['templates']:
           for template in schedule_data['templates']:
               if 'templateId' not in template or not template['templateId']:
                   raise ValidationError("Template ID is required")
               
               if 'templateType' not in template or not template['templateType']:
                   raise ValidationError("Template type is required")
               
               # Check if template exists
               if template['templateType'] == 'cost':
                   template_exists = db.get_one('CostTemplate', {
                       'templateId': template['templateId'],
                       'companyId': company_id
                   })
               elif template['templateType'] == 'checklist':
                   template_exists = db.get_one('ChecklistTemplate', {
                       'templateId': template['templateId'],
                       'companyId': company_id
                   })
               else:
                   raise ValidationError(f"Invalid template type: {template['templateType']}")
               
               if not template_exists:
                   raise ValidationError(f"{template['templateType'].capitalize()} template not found")
       
       # Start transaction
       with db.transaction():
           # Update schedule
           update_data = {
               'name': schedule_data['name'],
               'description': schedule_data.get('description', ''),
               'activityTypeId': schedule_data['activityTypeId'],
               'userGroupId': schedule_data['userGroupId'],
               'isActive': schedule_data.get('isActive', True),
               'updatedAt': datetime.now(),
               'updatedBy': current_user.id
           }
           
           db.update('Schedule', {'scheduleId': schedule_id}, update_data)
           
           # Update frequency configuration
           db.delete('ScheduleFrequency', {'scheduleId': schedule_id})
           
           frequency_data = {
               'scheduleFrequencyId': generate_uuid(),
               'scheduleId': schedule_id,
               'type': schedule_data['frequency']['type'],
               'interval': schedule_data['frequency'].get('interval', 1)
           }
           
           db.insert('ScheduleFrequency', frequency_data)
           
           # Add frequency details based on type
           if schedule_data['frequency']['type'] == 'weekly' and 'daysOfWeek' in schedule_data['frequency']:
               for day in schedule_data['frequency']['daysOfWeek']:
                   db.insert('ScheduleFrequencyDay', {
                       'scheduleFrequencyDayId': generate_uuid(),
                       'scheduleFrequencyId': frequency_data['scheduleFrequencyId'],
                       'dayOfWeek': day
                   })
           elif schedule_data['frequency']['type'] == 'monthly' and 'daysOfMonth' in schedule_data['frequency']:
               for day in schedule_data['frequency']['daysOfMonth']:
                   db.insert('ScheduleFrequencyDay', {
                       'scheduleFrequencyDayId': generate_uuid(),
                       'scheduleFrequencyId': frequency_data['scheduleFrequencyId'],
                       'dayOfMonth': day
                   })
           elif schedule_data['frequency']['type'] == 'yearly' and 'months' in schedule_data['frequency']:
               for month in schedule_data['frequency']['months']:
                   db.insert('ScheduleFrequencyMonth', {
                       'scheduleFrequencyMonthId': generate_uuid(),
                       'scheduleFrequencyId': frequency_data['scheduleFrequencyId'],
                       'month': month
                   })
           
           # Update execution periods
           db.delete('ScheduleExecutionPeriod', {'scheduleId': schedule_id})
           
           for period in schedule_data['executionPeriods']:
               period_id = period.get('id') or generate_uuid()
               
               db.insert('ScheduleExecutionPeriod', {
                   'executionPeriodId': period_id,
                   'scheduleId': schedule_id,
                   'startDate': period['startDate'],
                   'endDate': period['endDate'],
                   'startTime': period.get('startTime'),
                   'endTime': period.get('endTime')
               })
           
           # Update templates
           db.delete('ScheduleTemplate', {'scheduleId': schedule_id})
           
           if 'templates' in schedule_data and schedule_data['templates']:
               for template in schedule_data['templates']:
                   db.insert('ScheduleTemplate', {
                       'scheduleTemplateId': generate_uuid(),
                       'scheduleId': schedule_id,
                       'templateId': template['templateId'],
                       'templateType': template['templateType']
                   })
       
       # Regenerate pending activities if schedule is active
       if schedule_data.get('isActive', True):
           regenerate_pending_activities(schedule_id)
       
       # Get updated schedule with all details
       return get_schedule_by_id(company_id, schedule_id)
   ```

2. Implement schedule deletion service:
   ```python
   def delete_schedule(company_id, schedule_id):
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Check if schedule can be deleted
       can_delete_result = can_delete_schedule(company_id, schedule_id)
       
       if not can_delete_result['canDelete']:
           raise ValidationError(can_delete_result['reason'])
       
       # Start transaction
       with db.transaction():
           # Delete schedule templates
           db.delete('ScheduleTemplate', {'scheduleId': schedule_id})
           
           # Delete schedule execution periods
           db.delete('ScheduleExecutionPeriod', {'scheduleId': schedule_id})
           
           # Delete schedule frequency days/months
           frequency = db.get_one('ScheduleFrequency', {'scheduleId': schedule_id})
           
           if frequency:
               db.delete('ScheduleFrequencyDay', {'scheduleFrequencyId': frequency['scheduleFrequencyId']})
               db.delete('ScheduleFrequencyMonth', {'scheduleFrequencyId': frequency['scheduleFrequencyId']})
               db.delete('ScheduleFrequency', {'scheduleFrequencyId': frequency['scheduleFrequencyId']})
           
           # Delete completed activities
           db.delete('Activity', {
               'scheduleId': schedule_id,
               'status': 'completed'
           })
           
           # Delete schedule
           db.delete('Schedule', {'scheduleId': schedule_id})
       
       return {
           'success': True,
           'message': "Schedule deleted successfully"
       }
   ```

3. Implement check if schedule can be deleted:
   ```python
   def can_delete_schedule(company_id, schedule_id):
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           return {
               'canDelete': False,
               'reason': "Schedule not found"
           }
       
       # Count active activities
       active_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE scheduleId = %s AND status IN ('in_progress', 'paused')
       """
       
       active_count_result = db.execute_query(active_count_query, [schedule_id])
       active_count = active_count_result[0]['count'] if active_count_result else 0
       
       # Count pending activities
       pending_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE scheduleId = %s AND status = 'pending'
       """
       
       pending_count_result = db.execute_query(pending_count_query, [schedule_id])
       pending_count = pending_count_result[0]['count'] if pending_count_result else 0
       
       # Count completed activities
       completed_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE scheduleId = %s AND status = 'completed'
       """
       
       completed_count_result = db.execute_query(completed_count_query, [schedule_id])
       completed_count = completed_count_result[0]['count'] if completed_count_result else 0
       
       # Determine if schedule can be deleted
       can_delete = active_count == 0 and pending_count == 0
       
       if can_delete:
           return {
               'canDelete': True,
               'reason': "",
               'activityCount': {
                   'active': active_count,
                   'pending': pending_count,
                   'completed': completed_count
               }
           }
       else:
           return {
               'canDelete': False,
               'reason': "Schedule has active or pending activities and cannot be deleted",
               'activityCount': {
                   'active': active_count,
                   'pending': pending_count,
                   'completed': completed_count
               }
           }
   ```

4. Implement helper function to validate frequency configuration:
   ```python
   def validate_frequency_configuration(frequency):
       if 'type' not in frequency or not frequency['type']:
           raise ValidationError("Frequency type is required")
       
       valid_types = ['daily', 'weekly', 'monthly', 'yearly']
       if frequency['type'] not in valid_types:
           raise ValidationError(f"Invalid frequency type. Valid types are: {', '.join(valid_types)}")
       
       if 'interval' in frequency and (not isinstance(frequency['interval'], int) or frequency['interval'] < 1):
           raise ValidationError("Interval must be a positive integer")
       
       if frequency['type'] == 'weekly' and ('daysOfWeek' not in frequency or not frequency['daysOfWeek']):
           raise ValidationError("Days of week are required for weekly frequency")
       
       if frequency['type'] == 'monthly' and ('daysOfMonth' not in frequency or not frequency['daysOfMonth']):
           raise ValidationError("Days of month are required for monthly frequency")
       
       if frequency['type'] == 'yearly' and ('months' not in frequency or not frequency['months']):
           raise ValidationError("Months are required for yearly frequency")
       
       # Validate days of week
       if frequency['type'] == 'weekly' and 'daysOfWeek' in frequency:
           valid_days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
           for day in frequency['daysOfWeek']:
               if day.lower() not in valid_days:
                   raise ValidationError(f"Invalid day of week: {day}. Valid days are: {', '.join(valid_days)}")
       
       # Validate days of month
       if frequency['type'] == 'monthly' and 'daysOfMonth' in frequency:
           for day in frequency['daysOfMonth']:
               if not isinstance(day, int) or day < 1 or day > 31:
                   raise ValidationError(f"Invalid day of month: {day}. Must be between 1 and 31")
       
       # Validate months
       if frequency['type'] == 'yearly' and 'months' in frequency:
           valid_months = ['january', 'february', 'march', 'april', 'may', 'june', 
                          'july', 'august', 'september', 'october', 'november', 'december']
           for month in frequency['months']:
               if month.lower() not in valid_months:
                   raise ValidationError(f"Invalid month: {month}. Valid months are: {', '.join(valid_months)}")
   ```

5. Implement helper function to regenerate pending activities:
   ```python
   def regenerate_pending_activities(schedule_id):
       # Delete existing pending activities
       db.delete('Activity', {
           'scheduleId': schedule_id,
           'status': 'pending'
       })
       
       # Get schedule details
       schedule = get_schedule_by_id_internal(schedule_id)
       
       if not schedule or not schedule['isActive']:
           return
       
       # Generate new pending activities based on updated schedule
       generate_pending_activities(schedule)
   ```

## Frontend Tasks

### UI Components

1. Create Schedule Edit Form component:
   - Implement a form with fields for all schedule attributes
   - Add activity type selection
   - Add user group selection
   - Implement frequency configuration with different options based on type
   - Add dynamic execution period management (add, edit, remove)
   - Implement template selection for cost and checklist templates
   - Add validation for required fields
   - Include success/error notifications
   - Add confirmation dialog for saving changes

2. Create Schedule Delete component:
   - Implement a delete button with confirmation dialog
   - Add error handling for cases where deletion is not allowed
   - Include success/error notifications

3. Update Schedule Detail component:
   - Add edit and delete buttons
   - Implement navigation to edit form
   - Add delete confirmation dialog

### API Integration

1. Implement service for updating a schedule:
   ```typescript
   async function updateSchedule(companyId, scheduleId, scheduleData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}`,
         scheduleData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating schedule:', error);
       throw error;
     }
   }
   ```

2. Implement service for deleting a schedule:
   ```typescript
   async function deleteSchedule(companyId, scheduleId) {
     try {
       const response = await api.delete(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting schedule:', error);
       throw error;
     }
   }
   ```

3. Implement service for checking if a schedule can be deleted:
   ```typescript
   async function canDeleteSchedule(companyId, scheduleId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/can-delete`
       );
       return response.data;
     } catch (error) {
       console.error('Error checking if schedule can be deleted:', error);
       throw error;
     }
   }
   ```

4. Implement service for fetching activity types:
   ```typescript
   async function getActivityTypes(companyId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activity-types`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching activity types:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching user groups:
   ```typescript
   async function getUserGroups(companyId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/user-groups`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching user groups:', error);
       throw error;
     }
   }
   ```

6. Implement service for fetching templates:
   ```typescript
   async function getTemplates(companyId, templateType) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/${templateType}-templates`
       );
       return response.data;
     } catch (error) {
       console.error(`Error fetching ${templateType} templates:`, error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement schedule edit form:
   ```typescript
   function ScheduleEditForm() {
     const { scheduleId } = useParams();
     const [schedule, setSchedule] = useState(null);
     const [activityTypes, setActivityTypes] = useState([]);
     const [userGroups, setUserGroups] = useState([]);
     const [costTemplates, setCostTemplates] = useState([]);
     const [checklistTemplates, setChecklistTemplates] = useState([]);
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [formData, setFormData] = useState({
       name: '',
       description: '',
       activityTypeId: '',
       userGroupId: '',
       frequency: {
         type: 'daily',
         interval: 1,
         daysOfWeek: [],
         daysOfMonth: [],
         months: []
       },
       executionPeriods: [],
       templates: [],
       isActive: true
     });
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadData() {
         try {
           setLoading(true);
           setError(null);
           
           // Load schedule, activity types, user groups, and templates in parallel
           const [
             scheduleResult,
             activityTypesResult,
             userGroupsResult,
             costTemplatesResult,
             checklistTemplatesResult
           ] = await Promise.all([
             getScheduleById(companyId, scheduleId),
             getActivityTypes(companyId),
             getUserGroups(companyId),
             getTemplates(companyId, 'cost'),
             getTemplates(companyId, 'checklist')
           ]);
           
           setSchedule(scheduleResult);
           setActivityTypes(activityTypesResult);
           setUserGroups(userGroupsResult);
           setCostTemplates(costTemplatesResult);
           setChecklistTemplates(checklistTemplatesResult);
           
           // Initialize form data
           const frequencyData = {
             type: scheduleResult.frequency.type,
             interval: scheduleResult.frequency.interval || 1,
             daysOfWeek: [],
             daysOfMonth: [],
             months: []
           };
           
           // Set frequency details based on type
           if (scheduleResult.frequency.type === 'weekly' && scheduleResult.frequency.daysOfWeek) {
             frequencyData.daysOfWeek = scheduleResult.frequency.daysOfWeek;
           } else if (scheduleResult.frequency.type === 'monthly' && scheduleResult.frequency.daysOfMonth) {
             frequencyData.daysOfMonth = scheduleResult.frequency.daysOfMonth;
           } else if (scheduleResult.frequency.type === 'yearly' && scheduleResult.frequency.months) {
             frequencyData.months = scheduleResult.frequency.months;
           }
           
           setFormData({
             name: scheduleResult.name,
             description: scheduleResult.description || '',
             activityTypeId: scheduleResult.activityType.activityTypeId,
             userGroupId: scheduleResult.userGroup.userGroupId,
             frequency: frequencyData,
             executionPeriods: scheduleResult.executionPeriods.map(period => ({
               id: period.id,
               startDate: period.startDate,
               endDate: period.endDate,
               startTime: period.startTime || '',
               endTime: period.endTime || ''
             })),
             templates: scheduleResult.templates.map(template => ({
               templateId: template.templateId,
               templateType: template.templateType
             })),
             isActive: scheduleResult.isActive
           });
           
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load data');
           console.error(error);
         }
       }
       
       loadData();
     }, [companyId, scheduleId]);
     
     const handleInputChange = (field, value) => {
       setFormData({
         ...formData,
         [field]: value
       });
     };
     
     const handleFrequencyTypeChange = (type) => {
       // Reset frequency details when type changes
       const updatedFrequency = {
         ...formData.frequency,
         type,
         daysOfWeek: type === 'weekly' ? ['monday'] : [],
         daysOfMonth: type === 'monthly' ? [1] : [],
         months: type === 'yearly' ? ['january'] : []
       };
       
       setFormData({
         ...formData,
         frequency: updatedFrequency
       });
     };
     
     const handleFrequencyDetailChange = (field, value) => {
       setFormData({
         ...formData,
         frequency: {
           ...formData.frequency,
           [field]: value
         }
       });
     };
     
     const handleAddExecutionPeriod = () => {
       // Set default dates (today to one month from today)
       const today = new Date();
       const oneMonthLater = new Date();
       oneMonthLater.setMonth(oneMonthLater.getMonth() + 1);
       
       const formatDate = (date) => {
         return date.toISOString().split('T')[0];
       };
       
       const newPeriod = {
         id: uuidv4(),
         startDate: formatDate(today),
         endDate: formatDate(oneMonthLater),
         startTime: '',
         endTime: ''
       };
       
       setFormData({
         ...formData,
         executionPeriods: [...formData.executionPeriods, newPeriod]
       });
     };
     
     const handleRemoveExecutionPeriod = (periodId) => {
       setFormData({
         ...formData,
         executionPeriods: formData.executionPeriods.filter(period => period.id !== periodId)
       });
     };
     
     const handleExecutionPeriodChange = (periodId, field, value) => {
       setFormData({
         ...formData,
         executionPeriods: formData.executionPeriods.map(period => {
           if (period.id === periodId) {
             return { ...period, [field]: value };
           }
           
           return period;
         })
       });
     };
     
     const handleTemplateChange = (selectedTemplates, templateType) => {
       // Keep templates of other types
       const otherTemplates = formData.templates.filter(template => template.templateType !== templateType);
       
       // Add selected templates of current type
       const newTemplates = [
         ...otherTemplates,
         ...selectedTemplates.map(template => ({
           templateId: template.templateId,
           templateType
         }))
       ];
       
       setFormData({
         ...formData,
         templates: newTemplates
       });
     };
     
     const validateForm = () => {
       if (!formData.name) {
         showErrorNotification('Validation Error', 'Name is required');
         return false;
       }
       
       if (!formData.activityTypeId) {
         showErrorNotification('Validation Error', 'Activity type is required');
         return false;
       }
       
       if (!formData.userGroupId) {
         showErrorNotification('Validation Error', 'User group is required');
         return false;
       }
       
       if (formData.executionPeriods.length === 0) {
         showErrorNotification('Validation Error', 'At least one execution period is required');
         return false;
       }
       
       for (const period of formData.executionPeriods) {
         if (!period.startDate) {
           showErrorNotification('Validation Error', 'Start date is required for execution period');
           return false;
         }
         
         if (!period.endDate) {
           showErrorNotification('Validation Error', 'End date is required for execution period');
           return false;
         }
         
         const startDate = new Date(period.startDate);
         const endDate = new Date(period.endDate);
         
         if (startDate > endDate) {
           showErrorNotification('Validation Error', 'End date must be after start date');
           return false;
         }
       }
       
       // Validate frequency based on type
       if (formData.frequency.type === 'weekly' && formData.frequency.daysOfWeek.length === 0) {
         showErrorNotification('Validation Error', 'At least one day of week must be selected');
         return false;
       }
       
       if (formData.frequency.type === 'monthly' && formData.frequency.daysOfMonth.length === 0) {
         showErrorNotification('Validation Error', 'At least one day of month must be selected');
         return false;
       }
       
       if (formData.frequency.type === 'yearly' && formData.frequency.months.length === 0) {
         showErrorNotification('Validation Error', 'At least one month must be selected');