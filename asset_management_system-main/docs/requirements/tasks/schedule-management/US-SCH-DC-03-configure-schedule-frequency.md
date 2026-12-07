# US-SCH-DC-03: Configure Schedule Frequency - Task Breakdown

## User Story
**As a** user,  
**I want to** define schedule frequencies and date ranges,  
**So that** activities occur at regular intervals during a specified period.

## Acceptance Criteria
- Given I am creating or editing a schedule
- When I configure the timing settings
- Then I should be able to set the following fields:
  - Schedule Start Date (date picker, mandatory)
  - Schedule Frequency (numeric input for number of days, mandatory)
  - Schedule End Date (date picker, mandatory)
  - Active Status (toggle, mandatory)
- And the system should validate that the end date is after the start date
- And the system should validate that the frequency is a positive number
- And the schedule should only be active between the start date and end date
- And the system should provide clear visual indication of the schedule's active status

## Backend Tasks

### Database Changes
1. Update the `Schedule` table to include frequency and date range fields:
   ```sql
   ALTER TABLE Schedule
   ADD COLUMN startDate DATE NOT NULL,
   ADD COLUMN frequency INT NOT NULL,
   ADD COLUMN endDate DATE NOT NULL,
   ADD COLUMN isActive BOOLEAN NOT NULL DEFAULT TRUE;
   ```

2. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_schedule_date_range ON Schedule(startDate, endDate);
   CREATE INDEX idx_schedule_active ON Schedule(isActive);
   ```

### API Endpoints

1. Update the schedule creation/update API endpoint to include frequency configuration:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/schedules/{schedule_id}/frequency`
   - **Request Schema**:
     ```json
     {
       "startDate": "date",
       "frequency": "integer",
       "endDate": "date",
       "isActive": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "description": "string",
       "activityTypeId": "uuid",
       "assetId": "uuid",
       "locationId": "uuid",
       "startDate": "date",
       "frequency": "integer",
       "endDate": "date",
       "isActive": "boolean",
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

### Business Logic

1. Implement schedule frequency configuration service:
   ```python
   def configure_schedule_frequency(company_id, schedule_id, frequency_data, current_user):
       # Validate required fields
       validate_frequency_data(frequency_data)
       
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Update schedule with frequency data
       update_data = {
           'startDate': frequency_data['startDate'],
           'frequency': frequency_data['frequency'],
           'endDate': frequency_data['endDate'],
           'isActive': frequency_data['isActive'],
           'updatedBy': current_user.id,
           'updatedAt': datetime.now()
       }
       
       db.update('Schedule', {'scheduleId': schedule_id}, update_data)
       
       # Return updated schedule
       return get_schedule_by_id(company_id, schedule_id)
   ```

2. Implement validation logic:
   ```python
   def validate_frequency_data(frequency_data):
       # Validate start date
       if 'startDate' not in frequency_data:
           raise ValidationError("Start date is required")
       
       # Validate frequency
       if 'frequency' not in frequency_data:
           raise ValidationError("Frequency is required")
       
       if frequency_data['frequency'] <= 0:
           raise ValidationError("Frequency must be a positive number")
       
       # Validate end date
       if 'endDate' not in frequency_data:
           raise ValidationError("End date is required")
       
       # Validate date range
       start_date = datetime.strptime(frequency_data['startDate'], '%Y-%m-%d').date()
       end_date = datetime.strptime(frequency_data['endDate'], '%Y-%m-%d').date()
       
       if end_date <= start_date:
           raise ValidationError("End date must be after start date")
       
       # Validate active status
       if 'isActive' not in frequency_data:
           frequency_data['isActive'] = True
   ```

3. Implement logic to determine if a schedule is active based on current date:
   ```python
   def is_schedule_active(schedule):
       today = datetime.now().date()
       return (
           schedule['isActive'] and
           schedule['startDate'] <= today and
           schedule['endDate'] >= today
       )
   ```

## Frontend Tasks

### UI Components

1. Create Schedule Frequency Configuration component:
   - Create a form section with fields for start date, frequency, end date, and active status
   - Implement date pickers for start and end dates
   - Implement numeric input for frequency with validation
   - Implement toggle switch for active status
   - Add visual indicators for active/inactive status
   - Implement form validation with error messages

2. Update Schedule Creation/Edit page:
   - Integrate the frequency configuration component into the schedule form
   - Ensure proper validation before form submission
   - Add clear visual feedback for validation errors

### API Integration

1. Implement service for configuring schedule frequency:
   ```typescript
   async function configureScheduleFrequency(companyId, scheduleId, frequencyData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/frequency`,
         frequencyData
       );
       return response.data;
     } catch (error) {
       console.error('Error configuring schedule frequency:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement frequency configuration form handling:
   ```typescript
   function handleFrequencyChange(field, value) {
     setFrequencyData({
       ...frequencyData,
       [field]: value
     });
     
     // Clear any previous errors for this field
     if (errors[field]) {
       setErrors({
         ...errors,
         [field]: null
       });
     }
   }
   ```

2. Implement form validation:
   ```typescript
   function validateFrequencyData(data) {
     const errors = {};
     
     if (!data.startDate) {
       errors.startDate = 'Start date is required';
     }
     
     if (!data.frequency) {
       errors.frequency = 'Frequency is required';
     } else if (data.frequency <= 0) {
       errors.frequency = 'Frequency must be a positive number';
     }
     
     if (!data.endDate) {
       errors.endDate = 'End date is required';
     } else if (data.startDate && data.endDate && new Date(data.endDate) <= new Date(data.startDate)) {
       errors.endDate = 'End date must be after start date';
     }
     
     return errors;
   }
   ```

3. Implement form submission:
   ```typescript
   async function handleSubmit() {
     // Validate form data
     const validationErrors = validateFrequencyData(frequencyData);
     
     if (Object.keys(validationErrors).length > 0) {
       setErrors(validationErrors);
       return;
     }
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       await configureScheduleFrequency(companyId, scheduleId, frequencyData);
       
       setSubmitting(false);
       showSuccessNotification('Schedule frequency configured successfully');
       
       // Navigate to next configuration step or schedule details
       navigateToNextStep();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to configure schedule frequency', error.message);
     }
   }
   ```

4. Implement active status visualization:
   ```typescript
   function getScheduleStatusLabel(schedule) {
     const today = new Date();
     const startDate = new Date(schedule.startDate);
     const endDate = new Date(schedule.endDate);
     
     if (!schedule.isActive) {
       return { label: 'Inactive', color: 'gray' };
     } else if (today < startDate) {
       return { label: 'Pending', color: 'orange' };
     } else if (today > endDate) {
       return { label: 'Expired', color: 'red' };
     } else {
       return { label: 'Active', color: 'green' };
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Schedule creation functionality must be implemented (US-SCH-DC-01)
- User authentication and authorization system must be in place
- Date handling libraries must be available in both frontend and backend

### Cross-team Dependencies
- UI/UX team must provide design mockups for the frequency configuration form
- Database team must update the Schedule table schema
- Integration with activity generation system to respect frequency settings