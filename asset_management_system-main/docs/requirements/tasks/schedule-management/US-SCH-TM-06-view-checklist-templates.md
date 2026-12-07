# US-SCH-TM-06: View Checklist Templates - Task Breakdown

## User Story
**As an** admin user,  
**I want to** view a list of all checklist templates,  
**So that** I can see what checklist templates are available in the system.

## Acceptance Criteria
- Given I am logged in as an admin user
- When I navigate to the Checklist Template management screen
- Then I should see a list of all checklist templates
- And I should be able to view the details of each template including all checklist items
- And I should be able to sort and filter the list
- And I should be able to search for specific checklist templates

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve checklist templates:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/checklist-templates`
   - **Query Parameters**:
     ```
     search (optional): Search term for name
     sortBy (optional): Field to sort by
     sortOrder (optional): asc or desc
     page (optional): Page number for pagination
     pageSize (optional): Number of items per page
     ```
   - **Response Schema**:
     ```json
     {
       "totalCount": "integer",
       "page": "integer",
       "pageSize": "integer",
       "checklistTemplates": [
         {
           "checklistTemplateId": "uuid",
           "name": "string",
           "itemCount": "integer",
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
       ]
     }
     ```

2. Create an API endpoint to retrieve a specific checklist template:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/checklist-templates/{checklist_template_id}`
   - **Response Schema**:
     ```json
     {
       "checklistTemplateId": "uuid",
       "name": "string",
       "items": [
         {
           "checklistTemplateItemId": "uuid",
           "question": "string",
           "displayOrder": "integer"
         }
       ],
       "scheduleCount": "integer",
       "activityCount": "integer",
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

### Business Logic

1. Implement checklist template retrieval service:
   ```python
   def get_checklist_templates(company_id, query_params):
       # Build query conditions
       conditions = ["ct.companyId = %s"]
       params = [company_id]
       
       # Filter by search term
       if query_params.get('search'):
           search_term = f"%{query_params['search']}%"
           conditions.append("ct.name LIKE %s")
           params.append(search_term)
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM ChecklistTemplate ct
       WHERE {conditions_str}
       """
       
       count_result = db.execute_query(count_query, params)
       total_count = count_result[0]['total'] if count_result else 0
       
       # Pagination
       page = int(query_params.get('page', 1))
       page_size = int(query_params.get('pageSize', 10))
       offset = (page - 1) * page_size
       
       # Sorting
       sort_by = query_params.get('sortBy', 'name')
       sort_order = query_params.get('sortOrder', 'asc')
       
       valid_sort_fields = ['name', 'createdAt', 'updatedAt']
       if sort_by not in valid_sort_fields:
           sort_by = 'name'
       
       if sort_order.lower() not in ['asc', 'desc']:
           sort_order = 'asc'
       
       # Main query
       checklist_templates_query = f"""
       SELECT ct.checklistTemplateId, ct.name, 
              (SELECT COUNT(*) FROM ChecklistTemplateItem WHERE checklistTemplateId = ct.checklistTemplateId) as itemCount,
              ct.createdAt, ct.createdBy as createdByUserId, cu.name as createdByName,
              ct.updatedAt, ct.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM ChecklistTemplate ct
       LEFT JOIN User cu ON ct.createdBy = cu.userId
       LEFT JOIN User uu ON ct.updatedBy = uu.userId
       WHERE {conditions_str}
       ORDER BY {sort_by} {sort_order}
       LIMIT %s OFFSET %s
       """
       
       params.append(page_size)
       params.append(offset)
       
       checklist_templates = db.execute_query(checklist_templates_query, params)
       
       # Format the results
       formatted_checklist_templates = []
       for checklist_template in checklist_templates:
           formatted_checklist_template = {
               'checklistTemplateId': checklist_template['checklistTemplateId'],
               'name': checklist_template['name'],
               'itemCount': checklist_template['itemCount'],
               'createdAt': checklist_template['createdAt'],
               'updatedAt': checklist_template['updatedAt']
           }
           
           if checklist_template['createdByUserId']:
               formatted_checklist_template['createdBy'] = {
                   'userId': checklist_template['createdByUserId'],
                   'name': checklist_template['createdByName']
               }
           
           if checklist_template['updatedByUserId']:
               formatted_checklist_template['updatedBy'] = {
                   'userId': checklist_template['updatedByUserId'],
                   'name': checklist_template['updatedByName']
               }
           
           formatted_checklist_templates.append(formatted_checklist_template)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'checklistTemplates': formatted_checklist_templates
       }
   ```

2. Implement specific checklist template retrieval service:
   ```python
   def get_checklist_template_by_id(company_id, checklist_template_id):
       # Get checklist template details
       checklist_template_query = """
       SELECT ct.checklistTemplateId, ct.name, 
              ct.createdAt, ct.createdBy as createdByUserId, cu.name as createdByName,
              ct.updatedAt, ct.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM ChecklistTemplate ct
       LEFT JOIN User cu ON ct.createdBy = cu.userId
       LEFT JOIN User uu ON ct.updatedBy = uu.userId
       WHERE ct.checklistTemplateId = %s AND ct.companyId = %s
       """
       
       checklist_templates = db.execute_query(checklist_template_query, [checklist_template_id, company_id])
       
       if not checklist_templates:
           raise NotFoundError("Checklist template not found")
       
       checklist_template = checklist_templates[0]
       
       # Get checklist template items
       items_query = """
       SELECT checklistTemplateItemId, question, displayOrder
       FROM ChecklistTemplateItem
       WHERE checklistTemplateId = %s
       ORDER BY displayOrder
       """
       
       items = db.execute_query(items_query, [checklist_template_id])
       
       # Get schedule count
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM Schedule
       WHERE checklistTemplateId = %s
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [checklist_template_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Get activity count
       activity_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE checklistTemplateId = %s
       """
       
       activity_count_result = db.execute_query(activity_count_query, [checklist_template_id])
       activity_count = activity_count_result[0]['count'] if activity_count_result else 0
       
       # Format the result
       result = {
           'checklistTemplateId': checklist_template['checklistTemplateId'],
           'name': checklist_template['name'],
           'items': items,
           'scheduleCount': schedule_count,
           'activityCount': activity_count,
           'createdAt': checklist_template['createdAt'],
           'updatedAt': checklist_template['updatedAt']
       }
       
       if checklist_template['createdByUserId']:
           result['createdBy'] = {
               'userId': checklist_template['createdByUserId'],
               'name': checklist_template['createdByName']
           }
       
       if checklist_template['updatedByUserId']:
           result['updatedBy'] = {
               'userId': checklist_template['updatedByUserId'],
               'name': checklist_template['updatedByName']
           }
       
       return result
   ```

## Frontend Tasks

### UI Components

1. Create Checklist Template List component:
   - Implement a data table with columns for all required fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add item count indicators
   - Add action buttons for viewing details

2. Create Checklist Template Filters component:
   - Add search input for template name
   - Implement filter application and reset functionality

3. Create Checklist Template Detail component:
   - Implement a detailed view of a checklist template with all attributes
   - Show checklist items in order
   - Display usage statistics (number of schedules and activities)
   - Add action buttons for edit and delete (if user has permissions)

### API Integration

1. Implement service for fetching checklist templates:
   ```typescript
   async function getChecklistTemplates(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/checklist-templates?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching checklist templates:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching a specific checklist template:
   ```typescript
   async function getChecklistTemplateById(companyId, checklistTemplateId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/checklist-templates/${checklistTemplateId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching checklist template:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement checklist template list loading and pagination:
   ```typescript
   function ChecklistTemplateList() {
     const [checklistTemplates, setChecklistTemplates] = useState([]);
     const [loading, setLoading] = useState(false);
     const [error, setError] = useState(null);
     const [totalCount, setTotalCount] = useState(0);
     const [page, setPage] = useState(1);
     const [pageSize, setPageSize] = useState(10);
     const [sortBy, setSortBy] = useState('name');
     const [sortOrder, setSortOrder] = useState('asc');
     const [filters, setFilters] = useState({});
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadChecklistTemplates() {
         try {
           setLoading(true);
           setError(null);
           
           const queryParams = {
             page,
             pageSize,
             sortBy,
             sortOrder,
             ...filters
           };
           
           const result = await getChecklistTemplates(companyId, queryParams);
           
           setChecklistTemplates(result.checklistTemplates);
           setTotalCount(result.totalCount);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load checklist templates');
           console.error(error);
         }
       }
       
       loadChecklistTemplates();
     }, [companyId, page, pageSize, sortBy, sortOrder, filters]);
     
     const handlePageChange = (newPage) => {
       setPage(newPage);
     };
     
     const handlePageSizeChange = (newPageSize) => {
       setPageSize(newPageSize);
       setPage(1); // Reset to first page when changing page size
     };
     
     const handleSort = (column) => {
       if (sortBy === column) {
         // Toggle sort order if clicking the same column
         setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
       } else {
         // Default to ascending order for a new column
         setSortBy(column);
         setSortOrder('asc');
       }
     };
     
     const handleFilterChange = (newFilters) => {
       setFilters(newFilters);
       setPage(1); // Reset to first page when changing filters
     };
     
     const handleViewDetails = (checklistTemplateId) => {
       navigate(`/checklist-templates/${checklistTemplateId}`);
     };
     
     // Render the component...
   }
   ```

2. Implement checklist template detail view:
   ```typescript
   function ChecklistTemplateDetail() {
     const { checklistTemplateId } = useParams();
     const [checklistTemplate, setChecklistTemplate] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadChecklistTemplateDetails() {
         try {
           setLoading(true);
           setError(null);
           
           const result = await getChecklistTemplateById(companyId, checklistTemplateId);
           
           setChecklistTemplate(result);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load checklist template details');
           console.error(error);
         }
       }
       
       loadChecklistTemplateDetails();
     }, [companyId, checklistTemplateId]);
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!checklistTemplate) {
       return <NotFoundMessage message="Checklist template not found" />;
     }
     
     return (
       <div className="checklist-template-detail">
         <div className="checklist-template-header">
           <Typography variant="h4">{checklistTemplate.name}</Typography>
           <div className="checklist-template-actions">
             {hasEditPermission && (
               <Button 
                 variant="contained" 
                 color="primary" 
                 onClick={() => navigate(`/checklist-templates/${checklistTemplateId}/edit`)}
               >
                 Edit
               </Button>
             )}
             {hasDeletePermission && (
               <Button 
                 variant="contained" 
                 color="error" 
                 onClick={handleDeleteClick}
                 disabled={checklistTemplate.scheduleCount > 0 || checklistTemplate.activityCount > 0}
               >
                 Delete
               </Button>
             )}
           </div>
         </div>
         
         <Card>
           <CardContent>
             <Typography variant="h6">Checklist Items ({checklistTemplate.items.length})</Typography>
             <List>
               {checklistTemplate.items.map((item, index) => (
                 <ListItem key={item.checklistTemplateItemId}>
                   <ListItemIcon>
                     <Chip label={index + 1} />
                   </ListItemIcon>
                   <ListItemText primary={item.question} />
                 </ListItem>
               ))}
             </List>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Usage</Typography>
             <Grid container spacing={2}>
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Schedules</Typography>
                 <Typography>{checklistTemplate.scheduleCount}</Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Activities</Typography>
                 <Typography>{checklistTemplate.activityCount}</Typography>
               </Grid>
             </Grid>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Audit Information</Typography>
             <Grid container spacing={2}>
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Created By</Typography>
                 <Typography>
                   {checklistTemplate.createdBy ? checklistTemplate.createdBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(checklistTemplate.createdAt).toLocaleString()}
                 </Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Last Updated By</Typography>
                 <Typography>
                   {checklistTemplate.updatedBy ? checklistTemplate.updatedBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(checklistTemplate.updatedAt).toLocaleString()}
                 </Typography>
               </Grid>
             </Grid>
           </CardContent>
         </Card>
       </div>
     );
   }
   ```

3. Implement checklist template filters:
   ```typescript
   function ChecklistTemplateFilters({ onFilterChange }) {
     const [filters, setFilters] = useState({
       search: ''
     });
     
     const handleFilterChange = (field, value) => {
       const newFilters = {
         ...filters,
         [field]: value
       };
       
       setFilters(newFilters);
     };
     
     const handleApplyFilters = () => {
       // Remove empty filters
       const appliedFilters = Object.entries(filters)
         .filter(([_, value]) => value !== '')
         .reduce((obj, [key, value]) => {
           obj[key] = value;
           return obj;
         }, {});
       
       onFilterChange(appliedFilters);
     };
     
     const handleResetFilters = () => {
       setFilters({
         search: ''
       });
       
       onFilterChange({});
     };
     
     return (
       <div className="checklist-template-filters">
         <Grid container spacing={2}>
           <Grid item xs={12} md={6}>
             <TextField
               fullWidth
               label="Search"
               value={filters.search}
               onChange={(e) => handleFilterChange('search', e.target.value)}
               placeholder="Template Name"
             />
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Button 
               variant="contained" 
               color="primary" 
               onClick={handleApplyFilters}
               fullWidth
             >
               Apply Filters
             </Button>
             <Button 
               variant="outlined" 
               onClick={handleResetFilters}
               fullWidth
               sx={{ mt: 1 }}
             >
               Reset
             </Button>
           </Grid>
         </Grid>
       </div>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Checklist Template creation functionality must be implemented (US-SCH-TM-05)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to checklist templates

### Cross-team Dependencies
- UI/UX team must provide design mockups for the checklist template list and detail views
- Database team must ensure proper indexing for efficient checklist template queries