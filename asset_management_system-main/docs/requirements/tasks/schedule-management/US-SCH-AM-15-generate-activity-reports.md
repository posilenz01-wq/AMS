# US-SCH-AM-15: Generate Activity Reports - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** generate reports on activity data,  
**So that** I can analyze performance, costs, and compliance.

## Acceptance Criteria
- Given I am logged in as a schedule manager
- When I navigate to the reporting section
- Then I should be able to generate reports on activity data
- And I should be able to filter reports by date range, activity type, status, and other criteria
- And I should be able to view reports on time tracking, SLA compliance, costs, and checklist completion
- And I should be able to export reports in various formats (PDF, Excel, CSV)
- And the reports should include visualizations such as charts and graphs

## Backend Tasks

### Database Changes
1. Create a new table for report configurations:
   ```sql
   CREATE TABLE IF NOT EXISTS ReportConfiguration (
     configId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     description TEXT,
     reportType VARCHAR(50) NOT NULL,
     filterCriteria JSONB NOT NULL,
     displayColumns JSONB NOT NULL,
     sortOrder JSONB,
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedBy UUID REFERENCES User(userId),
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(companyId, name)
   );
   ```

2. Create a new table for saved reports:
   ```sql
   CREATE TABLE IF NOT EXISTS SavedReport (
     reportId UUID PRIMARY KEY,
     configId UUID NOT NULL REFERENCES ReportConfiguration(configId),
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     description TEXT,
     reportData JSONB NOT NULL,
     generatedBy UUID REFERENCES User(userId),
     generatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(companyId, name)
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_report_configuration_company ON ReportConfiguration(companyId);
   CREATE INDEX idx_report_configuration_type ON ReportConfiguration(reportType);
   CREATE INDEX idx_saved_report_company ON SavedReport(companyId);
   CREATE INDEX idx_saved_report_config ON SavedReport(configId);
   CREATE INDEX idx_saved_report_generated ON SavedReport(generatedAt);
   ```

### API Endpoints

1. Create an API endpoint to generate activity reports:
   - **Endpoint**: `POST /api/schedule/reports/generate`
   - **Request Schema**:
     ```json
     {
       "reportType": "string",
       "dateRange": {
         "startDate": "date",
         "endDate": "date"
       },
       "filters": {
         "activityTypes": ["uuid"],
         "statuses": ["string"],
         "scheduleIds": ["uuid"],
         "userGroups": ["uuid"],
         "assets": ["uuid"],
         "locations": ["uuid"]
       },
       "groupBy": ["string"],
       "sortBy": {
         "field": "string",
         "direction": "string"
       },
       "limit": "integer",
       "saveReport": "boolean",
       "reportName": "string",
       "reportDescription": "string"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "reportId": "uuid",
       "reportType": "string",
       "generatedAt": "datetime",
       "filters": {
         "dateRange": {
           "startDate": "date",
           "endDate": "date"
         },
         "activityTypes": [
           {
             "activityTypeId": "uuid",
             "name": "string"
           }
         ],
         "statuses": ["string"],
         "schedules": [
           {
             "scheduleId": "uuid",
             "name": "string"
           }
         ]
       },
       "summary": {
         "totalActivities": "integer",
         "completedActivities": "integer",
         "overdueActivities": "integer",
         "averageCompletionTime": "integer",
         "slaComplianceRate": "decimal",
         "totalCost": "decimal"
       },
       "data": [
         {
           "activityId": "uuid",
           "title": "string",
           "status": "string",
           "dueDate": "datetime",
           "startedAt": "datetime",
           "completedAt": "datetime",
           "totalTime": "integer",
           "slaStatus": "string",
           "totalCost": "decimal",
           "checklistCompletionPercentage": "integer"
         }
       ],
       "charts": [
         {
           "chartType": "string",
           "title": "string",
           "data": {}
         }
       ]
     }
     ```

2. Create an API endpoint to save report configurations:
   - **Endpoint**: `POST /api/schedule/reports/configurations`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "reportType": "string",
       "filterCriteria": {},
       "displayColumns": ["string"],
       "sortOrder": {
         "field": "string",
         "direction": "string"
       }
     }
     ```
   - **Response Schema**:
     ```json
     {
       "configId": "uuid",
       "name": "string",
       "description": "string",
       "reportType": "string",
       "filterCriteria": {},
       "displayColumns": ["string"],
       "sortOrder": {
         "field": "string",
         "direction": "string"
       },
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "createdAt": "datetime"
     }
     ```

3. Create an API endpoint to get saved reports:
   - **Endpoint**: `GET /api/schedule/reports/saved`
   - **Response Schema**:
     ```json
     {
       "reports": [
         {
           "reportId": "uuid",
           "name": "string",
           "description": "string",
           "reportType": "string",
           "generatedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "generatedAt": "datetime"
         }
       ]
     }
     ```

4. Create an API endpoint to export reports:
   - **Endpoint**: `GET /api/schedule/reports/{report_id}/export`
   - **Query Parameters**:
     - `format`: The export format (pdf, excel, csv)
   - **Response**: File download

### Business Logic

1. Implement service to generate activity reports:
   ```python
   def generate_activity_report(report_params, current_user):
       # Validate parameters
       validate_report_parameters(report_params)
       
       # Get company ID from user context
       company_id = current_user.company_id
       
       # Extract parameters
       report_type = report_params['reportType']
       date_range = report_params.get('dateRange', {})
       filters = report_params.get('filters', {})
       group_by = report_params.get('groupBy', [])
       sort_by = report_params.get('sortBy', {})
       limit = report_params.get('limit', 1000)
       
       # Build query based on report type and filters
       if report_type == 'ACTIVITY_SUMMARY':
           report_data = generate_activity_summary_report(company_id, date_range, filters, group_by, sort_by, limit)
       elif report_type == 'TIME_TRACKING':
           report_data = generate_time_tracking_report(company_id, date_range, filters, group_by, sort_by, limit)
       elif report_type == 'SLA_COMPLIANCE':
           report_data = generate_sla_compliance_report(company_id, date_range, filters, group_by, sort_by, limit)
       elif report_type == 'COST_ANALYSIS':
           report_data = generate_cost_analysis_report(company_id, date_range, filters, group_by, sort_by, limit)
       elif report_type == 'CHECKLIST_COMPLIANCE':
           report_data = generate_checklist_compliance_report(company_id, date_range, filters, group_by, sort_by, limit)
       else:
           raise ValidationError(f"Unsupported report type: {report_type}")
       
       # Generate charts based on report data
       charts = generate_report_charts(report_type, report_data)
       
       # Prepare report result
       report_result = {
           'reportType': report_type,
           'generatedAt': datetime.now(),
           'filters': {
               'dateRange': date_range,
               'activityTypes': get_activity_type_details(filters.get('activityTypes', [])),
               'statuses': filters.get('statuses', []),
               'schedules': get_schedule_details(filters.get('scheduleIds', []))
           },
           'summary': report_data['summary'],
           'data': report_data['data'],
           'charts': charts
       }
       
       # Save report if requested
       if report_params.get('saveReport'):
           report_name = report_params.get('reportName')
           report_description = report_params.get('reportDescription')
           
           if not report_name:
               report_name = f"{report_type} Report - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
           
           saved_report = save_report(
               company_id,
               report_name,
               report_description,
               report_type,
               report_result,
               current_user
           )
           
           report_result['reportId'] = saved_report['reportId']
       
       return report_result
   ```

2. Implement service to generate activity summary report:
   ```python
   def generate_activity_summary_report(company_id, date_range, filters, group_by, sort_by, limit):
       # Build query conditions
       conditions = ["a.companyId = %s"]
       params = [company_id]
       
       # Add date range conditions
       if date_range.get('startDate'):
           conditions.append("a.createdAt >= %s")
           params.append(date_range['startDate'])
       
       if date_range.get('endDate'):
           conditions.append("a.createdAt <= %s")
           params.append(date_range['endDate'])
       
       # Add filter conditions
       if filters.get('activityTypes'):
           placeholders = ', '.join(['%s'] * len(filters['activityTypes']))
           conditions.append(f"a.activityTypeId IN ({placeholders})")
           params.extend(filters['activityTypes'])
       
       if filters.get('statuses'):
           placeholders = ', '.join(['%s'] * len(filters['statuses']))
           conditions.append(f"a.status IN ({placeholders})")
           params.extend(filters['statuses'])
       
       if filters.get('scheduleIds'):
           placeholders = ', '.join(['%s'] * len(filters['scheduleIds']))
           conditions.append(f"a.scheduleId IN ({placeholders})")
           params.extend(filters['scheduleIds'])
       
       # Build WHERE clause
       where_clause = " AND ".join(conditions)
       
       # Build GROUP BY clause
       group_clause = ""
       if group_by:
           group_fields = []
           for field in group_by:
               if field == 'activityType':
                   group_fields.append("at.name")
               elif field == 'status':
                   group_fields.append("a.status")
               elif field == 'schedule':
                   group_fields.append("s.name")
               elif field == 'month':
                   group_fields.append("DATE_TRUNC('month', a.createdAt)")
               elif field == 'week':
                   group_fields.append("DATE_TRUNC('week', a.createdAt)")
           
           if group_fields:
               group_clause = "GROUP BY " + ", ".join(group_fields)
       
       # Build ORDER BY clause
       order_clause = ""
       if sort_by.get('field'):
           direction = "ASC" if sort_by.get('direction', '').upper() == 'ASC' else "DESC"
           order_clause = f"ORDER BY {sort_by['field']} {direction}"
       else:
           order_clause = "ORDER BY a.createdAt DESC"
       
       # Build LIMIT clause
       limit_clause = f"LIMIT {limit}"
       
       # Execute query
       activities = db.query(
           f"""
           SELECT 
               a.activityId,
               a.title,
               a.description,
               a.status,
               a.dueDate,
               a.startedAt,
               a.completedAt,
               a.slaStatus,
               at.name as activityTypeName,
               s.name as scheduleName,
               acs.totalCost,
               achs.completionPercentage as checklistCompletionPercentage,
               att.totalActiveTime,
               att.totalPausedTime,
               (att.totalActiveTime + att.totalPausedTime) as totalTime
           FROM 
               Activity a
           LEFT JOIN 
               ActivityType at ON a.activityTypeId = at.activityTypeId
           LEFT JOIN 
               Schedule s ON a.scheduleId = s.scheduleId
           LEFT JOIN 
               ActivityCostSummary acs ON a.activityId = acs.activityId
           LEFT JOIN 
               ActivityChecklistSummary achs ON a.activityId = achs.activityId
           LEFT JOIN 
               (
                   SELECT 
                       activityId,
                       SUM(CASE WHEN status = 'ACTIVE' THEN 
                           EXTRACT(EPOCH FROM (COALESCE(endTime, NOW()) - startTime)) 
                           ELSE 0 
                       END) as totalActiveTime,
                       SUM(CASE WHEN status = 'PAUSED' THEN 
                           EXTRACT(EPOCH FROM (COALESCE(endTime, NOW()) - startTime)) 
                           ELSE 0 
                       END) as totalPausedTime
                   FROM 
                       ActivityTimeTracking
                   GROUP BY 
                       activityId
               ) att ON a.activityId = att.activityId
           WHERE 
               {where_clause}
           {group_clause}
           {order_clause}
           {limit_clause}
           """,
           params
       )
       
       # Calculate summary metrics
       total_activities = len(activities)
       completed_activities = sum(1 for a in activities if a['status'] == 'COMPLETED')
       overdue_activities = sum(1 for a in activities if a['slaStatus'] == 'OVERDUE')
       
       total_time = sum((a['totalTime'] or 0) for a in activities if a['totalTime'] is not None)
       average_time = total_time / completed_activities if completed_activities > 0 else 0
       
       sla_compliant = sum(1 for a in activities if a['status'] == 'COMPLETED' and a['slaStatus'] != 'OVERDUE')
       sla_compliance_rate = sla_compliant / completed_activities if completed_activities > 0 else 0
       
       total_cost = sum((a['totalCost'] or 0) for a in activities if a['totalCost'] is not None)
       
       # Prepare summary
       summary = {
           'totalActivities': total_activities,
           'completedActivities': completed_activities,
           'overdueActivities': overdue_activities,
           'averageCompletionTime': int(average_time),
           'slaComplianceRate': round(sla_compliance_rate, 2),
           'totalCost': round(total_cost, 2)
       }
       
       return {
           'summary': summary,
           'data': activities
       }
   ```

3. Implement service to generate report charts:
   ```python
   def generate_report_charts(report_type, report_data):
       charts = []
       
       if report_type == 'ACTIVITY_SUMMARY':
           # Status distribution chart
           status_counts = {}
           for activity in report_data['data']:
               status = activity['status']
               status_counts[status] = status_counts.get(status, 0) + 1
           
           charts.append({
               'chartType': 'PIE',
               'title': 'Activity Status Distribution',
               'data': {
                   'labels': list(status_counts.keys()),
                   'datasets': [{
                       'data': list(status_counts.values())
                   }]
               }
           })
           
           # SLA compliance chart
           sla_counts = {
               'Compliant': sum(1 for a in report_data['data'] if a['slaStatus'] != 'OVERDUE'),
               'Non-Compliant': sum(1 for a in report_data['data'] if a['slaStatus'] == 'OVERDUE')
           }
           
           charts.append({
               'chartType': 'PIE',
               'title': 'SLA Compliance',
               'data': {
                   'labels': list(sla_counts.keys()),
                   'datasets': [{
                       'data': list(sla_counts.values())
                   }]
               }
           })
       
       elif report_type == 'TIME_TRACKING':
           # Time distribution chart
           charts.append({
               'chartType': 'BAR',
               'title': 'Time Distribution by Activity',
               'data': {
                   'labels': [a['title'] for a in report_data['data'][:10]],
                   'datasets': [
                       {
                           'label': 'Active Time',
                           'data': [a['totalActiveTime'] / 3600 for a in report_data['data'][:10]]
                       },
                       {
                           'label': 'Paused Time',
                           'data': [a['totalPausedTime'] / 3600 for a in report_data['data'][:10]]
                       }
                   ]
               }
           })
       
       elif report_type == 'COST_ANALYSIS':
           # Cost by activity type chart
           cost_by_type = {}
           for activity in report_data['data']:
               activity_type = activity['activityTypeName']
               cost = activity['totalCost'] or 0
               cost_by_type[activity_type] = cost_by_type.get(activity_type, 0) + cost
           
           charts.append({
               'chartType': 'BAR',
               'title': 'Cost by Activity Type',
               'data': {
                   'labels': list(cost_by_type.keys()),
                   'datasets': [{
                       'data': list(cost_by_type.values())
                   }]
               }
           })
       
       return charts
   ```

4. Implement service to export reports:
   ```python
   def export_report(report_id, export_format, current_user):
       # Get saved report
       saved_report = db.get_one('SavedReport', {'reportId': report_id})
       if not saved_report:
           raise NotFoundError("Report not found")
       
       # Validate user has permission to access this report
       if saved_report['companyId'] != current_user.company_id:
           raise PermissionError("You don't have permission to access this report")
       
       # Get report data
       report_data = json.loads(saved_report['reportData'])
       
       if export_format == 'pdf':
           return generate_pdf_report(saved_report['name'], report_data)
       elif export_format == 'excel':
           return generate_excel_report(saved_report['name'], report_data)
       elif export_format == 'csv':
           return generate_csv_report(saved_report['name'], report_data)
       else:
           raise ValidationError(f"Unsupported export format: {export_format}")
   ```

## Frontend Tasks

### UI Components

1. Create Report Generator component:
   - Create a form with report type selection
   - Implement date range picker
   - Add filter options for activity types, statuses, etc.
   - Include grouping and sorting options
   - Add report name and description fields
   - Implement form validation

2. Create Report Viewer component:
   - Display report summary metrics
   - Show data table with pagination
   - Implement sorting and filtering
   - Add charts and visualizations
   - Include export options
   - Add print functionality

3. Create Report Chart component:
   - Implement various chart types (bar, line, pie)
   - Add interactive features (tooltips, zooming)
   - Include legend and axis labels
   - Support responsive design
   - Add theming options

4. Create Saved Reports component:
   - Display list of saved reports
   - Add search and filtering
   - Implement report loading
   - Include delete functionality
   - Add export options

5. Create Report Dashboard component:
   - Display multiple reports in a dashboard layout
   - Add customizable layout
   - Implement refresh functionality
   - Include date range selector
   - Add sharing options

### API Integration

1. Implement service to generate reports:
   ```typescript
   async function generateReport(reportParams) {
     try {
       const response = await api.post('/api/schedule/reports/generate', reportParams);
       return response.data;
     } catch (error) {
       console.error('Error generating report:', error);
       throw error;
     }
   }
   ```

2. Implement service to save report configurations:
   ```typescript
   async function saveReportConfiguration(configData) {
     try {
       const response = await api.post('/api/schedule/reports/configurations', configData);
       return response.data;
     } catch (error) {
       console.error('Error saving report configuration:', error);
       throw error;
     }
   }
   ```

3. Implement service to get saved reports:
   ```typescript
   async function getSavedReports() {
     try {
       const response = await api.get('/api/schedule/reports/saved');
       return response.data;
     } catch (error) {
       console.error('Error fetching saved reports:', error);
       throw error;
     }
   }
   ```

4. Implement service to export reports:
   ```typescript
   function exportReport(reportId, format) {
     try {
       window.open(`/api/schedule/reports/${reportId}/export?format=${format}`, '_blank');
     } catch (error) {
       console.error('Error exporting report:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement report generator form:
   ```typescript
   function ReportGeneratorForm({ onReportGenerated }) {
     const [reportType, setReportType] = useState('ACTIVITY_SUMMARY');
     const [dateRange, setDateRange] = useState({
       startDate: new Date(new Date().setMonth(new Date().getMonth() - 1)),
       endDate: new Date()
     });
     const [filters, setFilters] = useState({
       activityTypes: [],
       statuses: [],
       scheduleIds: [],
       userGroups: [],
       assets: [],
       locations: []
     });
     const [groupBy, setGroupBy] = useState([]);
     const [sortBy, setSortBy] = useState({
       field: 'createdAt',
       direction: 'DESC'
     });
     const [saveReport, setSaveReport] = useState(false);
     const [reportName, setReportName] = useState('');
     const [reportDescription, setReportDescription] = useState('');
     const [loading, setLoading] = useState(false);
     const [error, setError] = useState(null);
     
     // Load reference data
     const [activityTypes, setActivityTypes] = useState([]);
     const [schedules, setSchedules] = useState([]);
     
     useEffect(() => {
       // Load activity types
       const loadActivityTypes = async () => {
         const types = await getActivityTypes();
         setActivityTypes(types);
       };
       
       // Load schedules
       const loadSchedules = async () => {
         const scheduleList = await getSchedules();
         setSchedules(scheduleList);
       };
       
       loadActivityTypes();
       loadSchedules();
     }, []);
     
     const handleFilterChange = (filterType, value) => {
       setFilters(prev => ({
         ...prev,
         [filterType]: value
       }));
     };
     
     const handleGroupByChange = (event) => {
       const value = event.target.value;
       setGroupBy(typeof value === 'string' ? value.split(',') : value);
     };
     
     const handleSortByChange = (field, direction) => {
       setSortBy({
         field,
         direction
       });
     };
     
     const handleSubmit = async (e) => {
       e.preventDefault();
       
       try {
         setLoading(true);
         setError(null);
         
         const reportParams = {
           reportType,
           dateRange,
           filters,
           groupBy,
           sortBy,
           saveReport,
           reportName: saveReport ? reportName : undefined,
           reportDescription: saveReport ? reportDescription : undefined
         };
         
         const report = await generateReport(reportParams);
         
         setLoading(false);
         
         if (onReportGenerated) {
           onReportGenerated(report);
         }
       } catch (err) {
         setLoading(false);
         setError(err.message || 'Failed to generate report');
       }
     };
     
     return (
       <form onSubmit={handleSubmit}>
         <Typography variant="h6" gutterBottom>
           Generate Report
         </Typography>
         
         {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
         
         <Grid container spacing={2}>
           <Grid item xs={12} sm={6}>
             <FormControl fullWidth margin="normal">
               <InputLabel>Report Type</InputLabel>
               <Select
                 value={reportType}
                 onChange={(e) => setReportType(e.target.value)}
               >
                 <MenuItem value="ACTIVITY_SUMMARY">Activity Summary</MenuItem>
                 <MenuItem value="TIME_TRACKING">Time Tracking</MenuItem>
                 <MenuItem value="SLA_COMPLIANCE">SLA Compliance</MenuItem>
                 <MenuItem value="COST_ANALYSIS">Cost Analysis</MenuItem>
                 <MenuItem value="CHECKLIST_COMPLIANCE">Checklist Compliance</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} sm={6}>
             <DateRangePicker
               startDate={dateRange.startDate}
               endDate={dateRange.endDate}
               onChange={(start, end) => setDateRange({ startDate: start, endDate: end })}
               fullWidth
               margin="normal"
             />
           </Grid>
           
           <Grid item xs={12} sm={6}>
             <FormControl fullWidth margin="normal">
               <InputLabel>Activity Types</InputLabel>
               <Select
                 multiple
                 value={filters.activityTypes}
                 onChange={(e) => handleFilterChange('activityTypes', e.target.value)}
                 renderValue={(selected) => selected.map(id => 
                   activityTypes.find(t => t.activityTypeId === id)?.name
                 ).join(', ')}
               >
                 {activityTypes.map(type => (
                   <MenuItem key={type.activityTypeId} value={type.activityTypeId}>
                     <Checkbox checked={filters.activityTypes.indexOf(type.activityTypeId) > -1} />
                     <ListItemText primary={type.name} />
                   </MenuItem>
                 ))}
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} sm={6}>
             <FormControl fullWidth margin="normal">
               <InputLabel>Statuses</InputLabel>
               <Select
                 multiple
                 value={filters.statuses}
                 onChange={(e) => handleFilterChange('statuses', e.target.value)}
                 renderValue={(selected) => selected.join(', ')}
               >
                 <MenuItem value="PENDING">Pending</MenuItem>
                 <MenuItem value="ACTIVE">Active</MenuItem>
                 <MenuItem value="PAUSED">Paused</MenuItem>
                 <MenuItem value="COMPLETED">Completed</MenuItem>
                 <MenuItem value="CANCELLED">Cancelled</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} sm={6}>
             <FormControl fullWidth margin="normal">
               <InputLabel>Schedules</InputLabel>
               <Select
                 multiple
                 value={filters.scheduleIds}
                 onChange={(e) => handleFilterChange('scheduleIds', e.target.value)}
                 renderValue={(selected) => selected.map(id => 
                   schedules.find(s => s.scheduleId === id)?.name
                 ).join(', ')}
               >
                 {schedules.map(schedule => (
                   <MenuItem key={schedule.scheduleId} value={schedule.scheduleId}>
                     <Checkbox checked={filters.scheduleIds.indexOf(schedule.scheduleId) > -1} />
                     <ListItemText primary={schedule.name} />
                   </MenuItem>
                 ))}
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} sm={6}>
             <FormControl fullWidth margin="normal">
               <InputLabel>Group By</InputLabel>
               <Select
                 multiple
                 value={groupBy}
                 onChange={handleGroupByChange}
                 renderValue={(selected) => selected.join(', ')}
               >
                 <MenuItem value="activityType">Activity Type</MenuItem>
                 <MenuItem value="status">Status</MenuItem>
                 <MenuItem value="schedule">Schedule</MenuItem>
                 <MenuItem value="month">Month</MenuItem>
                 <MenuItem value="week">Week</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12}>
             <FormControlLabel
               control={
                 <Switch
                   checked={saveReport}
                   onChange={(e) => setSaveReport(e.target.checked)}
                 />
               }
               label="Save this report"
             />
           </Grid>
           
           {saveReport && (
             <>
               <Grid item xs={12} sm={6}>
                 <TextField
                   label="Report Name"
                   fullWidth
                   value={reportName}
                   onChange={(e) => setReportName(e.target.value)}
                   required={saveReport}
                 />
               </Grid>
               
               <Grid item xs={12} sm={6}>
                 <TextField
                   label="Report Description"
                   fullWidth
                   value={reportDescription}
                   onChange={(e) => setReportDescription(e.target.value)}
                   multiline
                   rows={2}
                 />
               </Grid>
             </>
           )}
           
           <Grid item xs={12}>
             <Button
               type="submit"
               variant="contained"
               color="primary"
               disabled={loading}
               startIcon={loading ? <CircularProgress size={20} /> : <AssessmentIcon />}
             >
               Generate Report
             </Button>
           </Grid>
         </Grid>
       </form>
     );
   }
   ```

2. Implement report viewer:
   ```typescript
   function ReportViewer({ report }) {
     if (!report) {
       return <Alert severity="info">No report data to display</Alert>;
     }
     
     const handleExport = (format) => {
       if (report.reportId) {
         exportReport(report.reportId, format