# US-SCH-AM-12: Track Activity SLA - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** track SLA compliance for activities,  
**So that** I can ensure activities are completed within defined timeframes.

## Acceptance Criteria
- Given I am logged in as a schedule manager
- When I view an activity
- Then I should see the SLA status (on track, at risk, overdue)
- And I should see the SLA deadline
- And I should see the remaining time until the deadline
- And the system should automatically calculate SLA metrics
- And I should be able to view SLA metrics in reports
- And I should receive notifications when activities are approaching or exceeding SLA deadlines

## Backend Tasks

### Database Changes
1. Update the Schedule table to include SLA configuration:
   ```sql
   ALTER TABLE Schedule
   ADD COLUMN slaHours INT,
   ADD COLUMN slaBusinessHoursOnly BOOLEAN DEFAULT FALSE,
   ADD COLUMN slaWarningThresholdPercent INT DEFAULT 75;
   ```

2. Update the Activity table to include SLA tracking fields:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN slaDeadline TIMESTAMP,
   ADD COLUMN slaStatus VARCHAR(20),
   ADD COLUMN slaRemainingTime INT,
   ADD COLUMN slaPercentComplete INT;
   ```

3. Create a new table for business hours configuration:
   ```sql
   CREATE TABLE IF NOT EXISTS BusinessHoursConfig (
     configId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     dayOfWeek INT NOT NULL, -- 0 = Sunday, 1 = Monday, etc.
     startTime TIME NOT NULL,
     endTime TIME NOT NULL,
     isWorkingDay BOOLEAN DEFAULT TRUE,
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedBy UUID REFERENCES User(userId),
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(companyId, dayOfWeek)
   );
   ```

4. Create a new table for company holidays:
   ```sql
   CREATE TABLE IF NOT EXISTS CompanyHoliday (
     holidayId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     holidayDate DATE NOT NULL,
     description VARCHAR(100),
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(companyId, holidayDate)
   );
   ```

5. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_sla_deadline ON Activity(slaDeadline);
   CREATE INDEX idx_activity_sla_status ON Activity(slaStatus);
   CREATE INDEX idx_business_hours_config_company ON BusinessHoursConfig(companyId);
   CREATE INDEX idx_company_holiday_company ON CompanyHoliday(companyId);
   CREATE INDEX idx_company_holiday_date ON CompanyHoliday(holidayDate);
   ```

### API Endpoints

1. Create an API endpoint to configure SLA for a schedule:
   - **Endpoint**: `POST /api/schedule/schedules/{schedule_id}/sla-config`
   - **Request Schema**:
     ```json
     {
       "slaHours": "integer",
       "slaBusinessHoursOnly": "boolean",
       "slaWarningThresholdPercent": "integer"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "slaHours": "integer",
       "slaBusinessHoursOnly": "boolean",
       "slaWarningThresholdPercent": "integer",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime"
     }
     ```

2. Create an API endpoint to get activity SLA details:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/sla`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "slaDeadline": "datetime",
       "slaStatus": "string",
       "slaRemainingTime": "integer",
       "slaPercentComplete": "integer",
       "slaConfig": {
         "slaHours": "integer",
         "slaBusinessHoursOnly": "boolean",
         "slaWarningThresholdPercent": "integer"
       },
       "startTime": "datetime",
       "currentTime": "datetime",
       "businessHoursConfig": [
         {
           "dayOfWeek": "integer",
           "startTime": "time",
           "endTime": "time",
           "isWorkingDay": "boolean"
         }
       ]
     }
     ```

3. Create API endpoints to manage business hours configuration:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/business-hours`
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/business-hours`
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/business-hours/{day_of_week}`

4. Create API endpoints to manage company holidays:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/holidays`
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/holidays`
   - **Endpoint**: `DELETE /api/schedule/companies/{company_id}/holidays/{holiday_id}`

### Business Logic

1. Implement SLA configuration service:
   ```python
   def configure_schedule_sla(schedule_id, sla_config, current_user):
       # Validate schedule exists
       schedule = get_schedule_by_id(schedule_id)
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Validate user has permission to modify this schedule
       validate_user_permission(current_user, schedule)
       
       # Validate SLA configuration
       if 'slaHours' in sla_config and sla_config['slaHours'] is not None:
           if sla_config['slaHours'] <= 0:
               raise ValidationError("SLA hours must be greater than zero")
       
       if 'slaWarningThresholdPercent' in sla_config:
           if sla_config['slaWarningThresholdPercent'] < 0 or sla_config['slaWarningThresholdPercent'] > 100:
               raise ValidationError("SLA warning threshold must be between 0 and 100")
       
       # Update schedule with SLA configuration
       update_data = {}
       if 'slaHours' in sla_config:
           update_data['slaHours'] = sla_config['slaHours']
       if 'slaBusinessHoursOnly' in sla_config:
           update_data['slaBusinessHoursOnly'] = sla_config['slaBusinessHoursOnly']
       if 'slaWarningThresholdPercent' in sla_config:
           update_data['slaWarningThresholdPercent'] = sla_config['slaWarningThresholdPercent']
       
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       db.update('Schedule', {'scheduleId': schedule_id}, update_data)
       
       # Return updated schedule
       updated_schedule = get_schedule_by_id(schedule_id)
       
       # Format response
       return {
           'scheduleId': updated_schedule['scheduleId'],
           'slaHours': updated_schedule.get('slaHours'),
           'slaBusinessHoursOnly': updated_schedule.get('slaBusinessHoursOnly', False),
           'slaWarningThresholdPercent': updated_schedule.get('slaWarningThresholdPercent', 75),
           'updatedBy': {
               'userId': updated_schedule['updatedBy'],
               'name': get_user_name(updated_schedule['updatedBy'])
           },
           'updatedAt': updated_schedule['updatedAt']
       }
   ```

2. Implement SLA calculation service:
   ```python
   def calculate_activity_sla(activity_id):
       # Get activity details
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get schedule details
       schedule = get_schedule_by_id(activity['scheduleId'])
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # If no SLA hours defined, return null SLA
       if not schedule.get('slaHours'):
           return {
               'activityId': activity_id,
               'slaDeadline': None,
               'slaStatus': None,
               'slaRemainingTime': None,
               'slaPercentComplete': None,
               'slaConfig': {
                   'slaHours': None,
                   'slaBusinessHoursOnly': schedule.get('slaBusinessHoursOnly', False),
                   'slaWarningThresholdPercent': schedule.get('slaWarningThresholdPercent', 75)
               },
               'startTime': activity.get('startedAt'),
               'currentTime': datetime.now()
           }
       
       # Get activity start time
       start_time = activity.get('startedAt')
       if not start_time:
           # If activity hasn't started, use current time as reference
           start_time = datetime.now()
       
       current_time = datetime.now()
       
       # Calculate SLA deadline
       if schedule.get('slaBusinessHoursOnly', False):
           # Get business hours configuration
           company_id = schedule['companyId']
           business_hours = get_business_hours_config(company_id)
           holidays = get_company_holidays(company_id)
           
           # Calculate deadline using business hours
           sla_deadline = calculate_business_hours_deadline(
               start_time, 
               schedule['slaHours'], 
               business_hours, 
               holidays
           )
       else:
           # Simple calculation: start time + SLA hours
           sla_deadline = start_time + timedelta(hours=schedule['slaHours'])
       
       # Calculate remaining time
       if current_time >= sla_deadline:
           remaining_time = 0
           sla_status = 'OVERDUE'
           percent_complete = 100
       else:
           if schedule.get('slaBusinessHoursOnly', False):
               # Calculate remaining business hours
               remaining_time = calculate_remaining_business_hours(
                   current_time, 
                   sla_deadline, 
                   business_hours, 
                   holidays
               )
           else:
               # Simple calculation
               remaining_time = (sla_deadline - current_time).total_seconds() / 3600
           
           # Calculate percent complete
           total_sla_hours = schedule['slaHours']
           elapsed_hours = total_sla_hours - remaining_time
           percent_complete = min(100, max(0, (elapsed_hours / total_sla_hours) * 100))
           
           # Determine SLA status
           warning_threshold = schedule.get('slaWarningThresholdPercent', 75)
           if percent_complete < warning_threshold:
               sla_status = 'ON_TRACK'
           else:
               sla_status = 'AT_RISK'
       
       # Update activity with SLA information
       db.update(
           'Activity',
           {'activityId': activity_id},
           {
               'slaDeadline': sla_deadline,
               'slaStatus': sla_status,
               'slaRemainingTime': int(remaining_time * 60),  # Convert to minutes
               'slaPercentComplete': int(percent_complete)
           }
       )
       
       # Return SLA information
       return {
           'activityId': activity_id,
           'slaDeadline': sla_deadline,
           'slaStatus': sla_status,
           'slaRemainingTime': int(remaining_time * 60),  # Convert to minutes
           'slaPercentComplete': int(percent_complete),
           'slaConfig': {
               'slaHours': schedule['slaHours'],
               'slaBusinessHoursOnly': schedule.get('slaBusinessHoursOnly', False),
               'slaWarningThresholdPercent': schedule.get('slaWarningThresholdPercent', 75)
           },
           'startTime': activity.get('startedAt'),
           'currentTime': current_time,
           'businessHoursConfig': business_hours if schedule.get('slaBusinessHoursOnly', False) else None
       }
   ```

3. Implement business hours calculation utilities:
   ```python
   def calculate_business_hours_deadline(start_time, sla_hours, business_hours, holidays):
       """
       Calculate the deadline based on business hours.
       
       Args:
           start_time: The starting datetime
           sla_hours: The number of SLA hours
           business_hours: Business hours configuration
           holidays: List of company holidays
           
       Returns:
           The deadline datetime
       """
       # Convert business hours to a more usable format
       working_hours = {}
       for config in business_hours:
           day = config['dayOfWeek']
           if config['isWorkingDay']:
               working_hours[day] = {
                   'start': config['startTime'],
                   'end': config['endTime']
               }
       
       # Convert holidays to a set of dates for quick lookup
       holiday_dates = {holiday['holidayDate'] for holiday in holidays}
       
       # Initialize variables
       remaining_hours = sla_hours
       current_datetime = start_time
       
       # Adjust start time if it's outside business hours
       current_day = current_datetime.weekday()
       current_time = current_datetime.time()
       
       # If current day is not a working day, move to next working day
       while current_day not in working_hours or current_datetime.date() in holiday_dates:
           current_datetime = current_datetime.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
           current_day = current_datetime.weekday()
       
       # If current time is before business hours, move to start of business hours
       if current_time < working_hours[current_day]['start']:
           current_datetime = datetime.combine(
               current_datetime.date(),
               working_hours[current_day]['start']
           )
       
       # If current time is after business hours, move to next working day
       elif current_time > working_hours[current_day]['end']:
           current_datetime = datetime.combine(
               (current_datetime + timedelta(days=1)).date(),
               working_hours[current_day]['start']
           )
           current_day = current_datetime.weekday()
           
           # If next day is not a working day, find next working day
           while current_day not in working_hours or current_datetime.date() in holiday_dates:
               current_datetime = datetime.combine(
                   (current_datetime + timedelta(days=1)).date(),
                   working_hours[current_day]['start'] if current_day in working_hours else time(0, 0)
               )
               current_day = current_datetime.weekday()
       
       # Calculate deadline by adding business hours
       while remaining_hours > 0:
           current_day = current_datetime.weekday()
           current_date = current_datetime.date()
           
           # Skip non-working days and holidays
           if current_day not in working_hours or current_date in holiday_dates:
               current_datetime = datetime.combine(
                   (current_datetime + timedelta(days=1)).date(),
                   working_hours[current_day]['start'] if current_day in working_hours else time(0, 0)
               )
               continue
           
           # Get working hours for current day
           day_start = working_hours[current_day]['start']
           day_end = working_hours[current_day]['end']
           
           # Calculate working hours for current day
           current_time = current_datetime.time()
           
           if current_time < day_start:
               current_datetime = datetime.combine(current_date, day_start)
               current_time = current_datetime.time()
           
           # Calculate hours until end of business day
           end_of_day = datetime.combine(current_date, day_end)
           hours_today = (end_of_day - current_datetime).total_seconds() / 3600
           
           if hours_today >= remaining_hours:
               # We can complete within today's business hours
               current_datetime = current_datetime + timedelta(hours=remaining_hours)
               remaining_hours = 0
           else:
               # Use all of today's remaining hours and continue to next day
               current_datetime = end_of_day
               remaining_hours -= hours_today
               
               # Move to start of next working day
               next_day = current_datetime + timedelta(days=1)
               next_day_of_week = next_day.weekday()
               
               # Find next working day
               while next_day_of_week not in working_hours or next_day.date() in holiday_dates:
                   next_day = next_day + timedelta(days=1)
                   next_day_of_week = next_day.weekday()
               
               current_datetime = datetime.combine(
                   next_day.date(),
                   working_hours[next_day_of_week]['start']
               )
       
       return current_datetime
   ```

4. Implement SLA notification service:
   ```python
   def check_activities_for_sla_notifications():
       """
       Check activities for SLA notifications.
       This function is meant to be run as a scheduled job.
       """
       # Get all active activities
       active_activities = db.query(
           """
           SELECT 
               a.activityId,
               a.title,
               a.slaDeadline,
               a.slaStatus,
               a.slaRemainingTime,
               a.assignedTo,
               s.slaWarningThresholdPercent
           FROM 
               Activity a
           JOIN 
               Schedule s ON a.scheduleId = s.scheduleId
           WHERE 
               a.status IN ('ACTIVE', 'PAUSED')
               AND a.slaDeadline IS NOT NULL
           """
       )
       
       current_time = datetime.now()
       
       for activity in active_activities:
           # Skip activities without SLA deadline
           if not activity['slaDeadline']:
               continue
           
           # Calculate time until deadline
           time_until_deadline = (activity['slaDeadline'] - current_time).total_seconds() / 60  # in minutes
           
           # Determine if notification is needed
           notification_needed = False
           notification_type = None
           
           if time_until_deadline <= 0 and activity['slaStatus'] != 'OVERDUE':
               # Activity is overdue
               notification_needed = True
               notification_type = 'OVERDUE'
               
               # Update activity status
               db.update(
                   'Activity',
                   {'activityId': activity['activityId']},
                   {'slaStatus': 'OVERDUE'}
               )
           
           elif time_until_deadline > 0 and time_until_deadline <= 60 and activity['slaStatus'] == 'ON_TRACK':
               # Activity is approaching deadline (within 1 hour)
               notification_needed = True
               notification_type = 'APPROACHING_DEADLINE'
               
               # Update activity status
               db.update(
                   'Activity',
                   {'activityId': activity['activityId']},
                   {'slaStatus': 'AT_RISK'}
               )
           
           # Send notification if needed
           if notification_needed:
               send_sla_notification(activity, notification_type)
   ```

## Frontend Tasks

### UI Components

1. Create SLA Configuration component:
   - Create a form with fields for SLA hours
   - Add toggle for business hours only
   - Add slider for warning threshold percentage
   - Implement form validation
   - Include success/error notifications

2. Create SLA Status Display component:
   - Display SLA deadline with countdown
   - Show SLA status with appropriate color coding
   - Display progress bar for SLA completion
   - Add visual indicators for different statuses
   - Implement auto-refresh for active activities

3. Create Business Hours Configuration component:
   - Create a form for configuring business hours for each day of the week
   - Add ability to mark days as non-working days
   - Implement time picker for start and end times
   - Add validation for business hours
   - Include success/error notifications

4. Create Company Holidays Management component:
   - Create a form for adding company holidays
   - Display a list of configured holidays
   - Add ability to delete holidays
   - Implement date picker for holiday dates
   - Include success/error notifications

5. Update Activity Detail page:
   - Add a section for SLA information
   - Display SLA status prominently
   - Include countdown to deadline
   - Show SLA configuration details
   - Add visual indicators for SLA status

### API Integration

1. Implement service to configure schedule SLA:
   ```typescript
   async function configureScheduleSla(scheduleId, slaConfig) {
     try {
       const response = await api.post(`/api/schedule/schedules/${scheduleId}/sla-config`, slaConfig);
       return response.data;
     } catch (error) {
       console.error('Error configuring SLA:', error);
       throw error;
     }
   }
   ```

2. Implement service to get activity SLA details:
   ```typescript
   async function getActivitySla(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/sla`);
       return response.data;
     } catch (error) {
       console.error('Error fetching activity SLA:', error);
       throw error;
     }
   }
   ```

3. Implement services for business hours management:
   ```typescript
   async function getBusinessHours(companyId) {
     try {
       const response = await api.get(`/api/schedule/companies/${companyId}/business-hours`);
       return response.data;
     } catch (error) {
       console.error('Error fetching business hours:', error);
       throw error;
     }
   }
   
   async function updateBusinessHours(companyId, businessHours) {
     try {
       const response = await api.post(`/api/schedule/companies/${companyId}/business-hours`, businessHours);
       return response.data;
     } catch (error) {
       console.error('Error updating business hours:', error);
       throw error;
     }
   }
   ```

4. Implement services for company holidays management:
   ```typescript
   async function getCompanyHolidays(companyId) {
     try {
       const response = await api.get(`/api/schedule/companies/${companyId}/holidays`);
       return response.data;
     } catch (error) {
       console.error('Error fetching company holidays:', error);
       throw error;
     }
   }
   
   async function addCompanyHoliday(companyId, holidayData) {
     try {
       const response = await api.post(`/api/schedule/companies/${companyId}/holidays`, holidayData);
       return response.data;
     } catch (error) {
       console.error('Error adding company holiday:', error);
       throw error;
     }
   }
   
   async function deleteCompanyHoliday(companyId, holidayId) {
     try {
       const response = await api.delete(`/api/schedule/companies/${companyId}/holidays/${holidayId}`);
       return response.data;
     } catch (error) {
       console.error('Error deleting company holiday:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement SLA configuration form:
   ```typescript
   function SlaConfigurationForm({ scheduleId, initialConfig, onSave }) {
     const [slaHours, setSlaHours] = useState(initialConfig?.slaHours || null);
     const [businessHoursOnly, setBusinessHoursOnly] = useState(initialConfig?.slaBusinessHoursOnly || false);
     const [warningThreshold, setWarningThreshold] = useState(initialConfig?.slaWarningThresholdPercent || 75);
     const [submitting, setSubmitting] = useState(false);
     const [error, setError] = useState(null);
     
     const handleSubmit = async (e) => {
       e.preventDefault();
       
       try {
         setSubmitting(true);
         setError(null);
         
         const slaConfig = {
           slaHours: slaHours,
           slaBusinessHoursOnly: businessHoursOnly,
           slaWarningThresholdPercent: warningThreshold
         };
         
         const result = await configureScheduleSla(scheduleId, slaConfig);
         
         setSubmitting(false);
         showSuccessNotification('SLA configuration saved successfully');
         
         if (onSave) {
           onSave(result);
         }
       } catch (err) {
         setSubmitting(false);
         setError(err.message || 'Failed to save SLA configuration');
       }
     };
     
     return (
       <form onSubmit={handleSubmit}>
         <Typography variant="h6" gutterBottom>
           SLA Configuration
         </Typography>
         
         {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
         
         <TextField
           label="SLA Hours"
           type="number"
           fullWidth
           value={slaHours || ''}
           onChange={(e) => setSlaHours(e.target.value ? parseInt(e.target.value) : null)}
           helperText="Leave empty for no SLA tracking"
           margin="normal"
           InputProps={{
             inputProps: { min: 1 }
           }}
         />
         
         <FormControlLabel
           control={
             <Switch
               checked={businessHoursOnly}
               onChange={(e) => setBusinessHoursOnly(e.target.checked)}
               disabled={!slaHours}
             />
           }
           label="Calculate using business hours only"
           sx={{ mt: 2, mb: 2, display: 'block' }}
         />
         
         <Typography gutterBottom>
           Warning Threshold: {warningThreshold}%
         </Typography>
         <Slider
           value={warningThreshold}
           onChange={(e, newValue) => setWarningThreshold(newValue)}
           disabled={!slaHours}
           min={0}
           max={100}
           step={5}
           marks={[
             { value: 0, label: '0%' },
             { value: 50, label: '50%' },
             { value: 75, label: '75%' },
             { value: 100, label: '100%' }
           ]}
           sx={{ mb: 3 }}
         />
         
         <Button
           type="submit"
           variant="contained"
           color="primary"
           disabled={submitting}
           startIcon={submitting ? <CircularProgress size={20} /> : null}
         >
           Save SLA Configuration
         </Button>
       </form>
     );
   }
   ```

2. Implement SLA status display:
   ```typescript
   function SlaStatusDisplay({ activityId }) {
     const [slaData, setSlaData] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [refreshInterval, setRefreshInterval] = useState(null);
     
     const loadSlaData = async () => {
       try {
         setLoading(true);
         const data = await getActivitySla(activityId);
         setSlaData(data);
         setLoading(false);
       } catch (err) {
         setError('Failed to load SLA data');
         setLoading(false);
       }
     };
     
     useEffect(() => {
       loadSlaData();
       
       // Clean up interval on unmount
       return () => {
         if (refreshInterval) {
           clearInterval(refreshInterval);
         }
       };
     }, [activityId]);
     
     useEffect(() => {
       // Set up auto-refresh for active activities
       if (slaData && slaData.slaDeadline) {
         const interval = setInterval(loadSlaData, 60000); // Refresh every minute
         setRefreshInterval(interval);
         
         return () => clearInterval(interval);
       } else if (refreshInterval) {
         clearInterval(refreshInterval);
         setRefreshInterval(null);
       }
     }, [slaData]);
     
     if (loading) {
       return <Skeleton height={100} />;
     }
     
     if (error) {
       return <Alert severity="error">{error}</Alert>;
     }
     
     if (!slaData || !slaData.slaDeadline) {
       return <Alert severity="info">No SLA configured for this activity</Alert>;
     }
     
     // Format deadline for display
     const formatDeadline = (deadline) => {
       return new Date(deadline).toLocaleString();
     };
     
     // Format remaining time for display
     const formatRemainingTime = (minutes) => {
       if (minutes <= 0) {
         return 'Overdue';
       }
       
       const hours = Math.floor(minutes / 60);
       const mins = minutes % 60;
       
       if (hours > 0) {
         return `${hours}h ${mins}m remaining`;
       } else {
         return `${mins}m remaining`;
       }
     };
     
     // Get color for SLA status
     const getStatusColor = (status) => {
       switch (status) {
         case 'ON_TRACK':
           return 'success.main';
         case 'AT_RISK':
           return 'warning.main';
         case 'OVERDUE':
           return 'error.main';
         default:
           return 'grey.500';
       }
     };
     
     // Get icon for SLA status
     const getStatusIcon = (status) => {
       switch (status) {
         case 'ON_TRACK':
           return <CheckCircleIcon />;
         case 'AT_RISK':
           return <WarningIcon />;
         case 'OVERDUE':
           return <ErrorIcon />;
         default:
           return <HourglassEmptyIcon />;
       }
     };
     
     return (
       <Card variant="outlined">
         <CardHeader 
           title="SLA Status" 
           avatar={
             <Avatar sx={{ bgcolor: getStatusColor(slaData.slaStatus) }}>
               {getStatusIcon(slaData.slaStatus)}
             </Avatar>
           }
         />
         <CardContent>
           <Grid container spacing={2}>
             <Grid item xs={6}>
               <Typography variant="body2" color="text.secondary">
                 Deadline
               </Typography>
               <Typography variant="body1">
                 {formatDeadline(slaData.slaDeadline)}
               </Typography>
             </Grid>
             <Grid item xs={6}>
               <Typography variant="body2" color="text.secondary">
                 Status
               </Typography>
               <Typography 
                 variant="body1"
                 sx={{ color: getStatusColor(slaData.slaStatus) }}
               >
                 {slaData.slaStatus.replace('_', ' ')}
               </Typography>
             </Grid>
             <Grid item xs={12}>
               <Typography variant="body2" color="text.secondary">
                 Time Remaining
               </Typography>
               <Typography variant="body1">
                 {formatRemainingTime(slaData.slaRemainingTime)}
               </Typography>
             </Grid>
             <Grid item xs={12}>
               <Box sx={{ display