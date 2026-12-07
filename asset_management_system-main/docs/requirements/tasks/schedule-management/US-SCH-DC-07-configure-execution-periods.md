# US-SCH-DC-07: Configure Execution Periods - Task Breakdown

## User Story
**As a** user,  
**I want to** configure execution and reminder periods for schedules,  
**So that** teams have sufficient notice of upcoming activities and clear deadlines.

## Acceptance Criteria
- Given I am creating or editing a schedule
- When I configure the execution and reminder settings
- Then I should be able to set the following fields:
  - Execution Before (number of days, mandatory) - defines the period within which the activity must be completed
  - Reminder Before (number of days, mandatory) - defines when notifications should be sent before the activity due date
- And the system should validate that both values are positive numbers
- And the settings should be saved with the schedule

## Backend Tasks

### Database Changes
1. Update the `Schedule` table to include execution and reminder period fields:
   ```sql
   ALTER TABLE Schedule
   ADD COLUMN executionBeforeDays INT NOT NULL DEFAULT 7,
   ADD COLUMN reminderBeforeDays INT NOT NULL DEFAULT 2;
   ```

### API Endpoints

1. Create an API endpoint to configure execution periods for a schedule:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/schedules/{schedule_id}/execution-periods`
   - **Request Schema**:
     ```json
     {
       "executionBeforeDays": "integer",
       "reminderBeforeDays": "integer"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "executionBeforeDays": "integer",
       "reminderBeforeDays": "integer",
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

### Business Logic

1. Implement execution period configuration service:
   ```python
   def configure_execution_periods(company_id, schedule_id, period_data, current_user):
       # Validate required fields
       validate_period_data(period_data)
       
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Update schedule with execution period data
       update_data = {
           'executionBeforeDays': period_data['executionBeforeDays'],
           'reminderBeforeDays': period_data['reminderBeforeDays'],
           'updatedBy': current_user.id,
           'updatedAt': datetime.now()
       }
       
       db.update('Schedule', {'scheduleId': schedule_id}, update_data)
       
       # Return updated schedule
       return get_schedule_by_id(company_id, schedule_id)
   ```

2. Implement validation logic:
   ```python
   def validate_period_data(period_data):
       # Validate execution before days
       if 'executionBeforeDays' not in period_data:
           raise ValidationError("Execution before days is required")
       
       if not isinstance(period_data['executionBeforeDays'], int) or period_data['executionBeforeDays'] <= 0:
           raise ValidationError("Execution before days must be a positive number")
       
       # Validate reminder before days
       if 'reminderBeforeDays' not in period_data:
           raise ValidationError("Reminder before days is required")
       
       if not isinstance(period_data['reminderBeforeDays'], int) or period_data['reminderBeforeDays'] <= 0:
           raise ValidationError("Reminder before days must be a positive number")
       
       # Validate that reminder is not after execution period
       if period_data['reminderBeforeDays'] > period_data['executionBeforeDays']:
           raise ValidationError("Reminder before days cannot be greater than execution before days")
   ```

3. Implement due date calculation logic:
   ```python
   def calculate_due_date(activity_date, execution_before_days):
       """
       Calculate the due date for an activity based on the activity date and execution period.
       
       Args:
           activity_date: The date the activity is generated
           execution_before_days: Number of days before which the activity must be completed
           
       Returns:
           The calculated due date
       """
       return activity_date + timedelta(days=execution_before_days)
   ```

4. Implement reminder date calculation logic:
   ```python
   def calculate_reminder_date(due_date, reminder_before_days):
       """
       Calculate the reminder date for an activity based on the due date and reminder period.
       
       Args:
           due_date: The due date of the activity
           reminder_before_days: Number of days before the due date to send a reminder
           
       Returns:
           The calculated reminder date
       """
       return due_date - timedelta(days=reminder_before_days)
   ```

## Frontend Tasks

### UI Components

1. Create Execution Period Configuration component:
   - Create a form section with numeric inputs for execution and reminder periods
   - Add validation for positive numbers
   - Include tooltips or help text explaining the purpose of each field
   - Add visual representation of how due dates will be calculated
   - Implement form validation with error messages

2. Update Schedule Creation/Edit page:
   - Integrate the execution period configuration component into the schedule form
   - Ensure proper validation before form submission
   - Add clear visual feedback for validation errors

### API Integration

1. Implement service for configuring execution periods:
   ```typescript
   async function configureExecutionPeriods(companyId, scheduleId, periodData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/execution-periods`,
         periodData
       );
       return response.data;
     } catch (error) {
       console.error('Error configuring execution periods:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement period input handling:
   ```typescript
   function handlePeriodChange(field, value) {
     // Convert string input to number
     const numValue = parseInt(value, 10);
     
     setPeriodData({
       ...periodData,
       [field]: isNaN(numValue) ? '' : numValue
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
   function validatePeriodData(data) {
     const errors = {};
     
     if (!data.executionBeforeDays) {
       errors.executionBeforeDays = 'Execution before days is required';
     } else if (data.executionBeforeDays <= 0) {
       errors.executionBeforeDays = 'Execution before days must be a positive number';
     }
     
     if (!data.reminderBeforeDays) {
       errors.reminderBeforeDays = 'Reminder before days is required';
     } else if (data.reminderBeforeDays <= 0) {
       errors.reminderBeforeDays = 'Reminder before days must be a positive number';
     } else if (data.reminderBeforeDays > data.executionBeforeDays) {
       errors.reminderBeforeDays = 'Reminder before days cannot be greater than execution before days';
     }
     
     return errors;
   }
   ```

3. Implement form submission:
   ```typescript
   async function handleSubmit() {
     // Validate form data
     const validationErrors = validatePeriodData(periodData);
     
     if (Object.keys(validationErrors).length > 0) {
       setErrors(validationErrors);
       return;
     }
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       await configureExecutionPeriods(companyId, scheduleId, periodData);
       
       setSubmitting(false);
       showSuccessNotification('Execution periods configured successfully');
       
       // Navigate to next configuration step or schedule details
       navigateToNextStep();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to configure execution periods', error.message);
     }
   }
   ```

4. Implement due date calculation preview:
   ```typescript
   function calculateDueDatePreview() {
     if (!periodData.executionBeforeDays) {
       return null;
     }
     
     const today = new Date();
     const dueDate = new Date(today);
     dueDate.setDate(today.getDate() + periodData.executionBeforeDays);
     
     return dueDate.toLocaleDateString();
   }
   
   function calculateReminderDatePreview() {
     if (!periodData.executionBeforeDays || !periodData.reminderBeforeDays) {
       return null;
     }
     
     const today = new Date();
     const dueDate = new Date(today);
     dueDate.setDate(today.getDate() + periodData.executionBeforeDays);
     
     const reminderDate = new Date(dueDate);
     reminderDate.setDate(dueDate.getDate() - periodData.reminderBeforeDays);
     
     return reminderDate.toLocaleDateString();
   }
   ```

5. Implement visual explanation component:
   ```typescript
   function DueDateExplanation({ executionDays, reminderDays }) {
     if (!executionDays) {
       return null;
     }
     
     const today = new Date();
     const dueDate = new Date(today);
     dueDate.setDate(today.getDate() + executionDays);
     
     let reminderDate = null;
     if (reminderDays) {
       reminderDate = new Date(dueDate);
       reminderDate.setDate(dueDate.getDate() - reminderDays);
     }
     
     return (
       <div className="due-date-explanation">
         <h4>How due dates are calculated:</h4>
         <div className="timeline">
           <div className="timeline-item">
             <div className="timeline-point today"></div>
             <div className="timeline-label">Today</div>
           </div>
           
           {reminderDate && (
             <div className="timeline-item">
               <div className="timeline-point reminder"></div>
               <div className="timeline-label">
                 Reminder sent ({reminderDays} days before due date)
               </div>
             </div>
           )}
           
           <div className="timeline-item">
             <div className="timeline-point due"></div>
             <div className="timeline-label">
               Due date ({executionDays} days from activity creation)
             </div>
           </div>
         </div>
         <p className="example">
           Example: If an activity is created today ({today.toLocaleDateString()}), 
           {reminderDate && ` a reminder will be sent on ${reminderDate.toLocaleDateString()} and`}
           {` it will be due on ${dueDate.toLocaleDateString()}.`}
         </p>
       </div>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Schedule creation functionality must be implemented (US-SCH-DC-01)
- User authentication and authorization system must be in place
- Notification system must be in place to send reminders based on configured periods

### Cross-team Dependencies
- UI/UX team must provide design mockups for the execution period configuration form
- Database team must update the Schedule table schema
- Integration with activity generation system to calculate due dates based on execution periods
- Integration with notification system to schedule reminders based on reminder periods