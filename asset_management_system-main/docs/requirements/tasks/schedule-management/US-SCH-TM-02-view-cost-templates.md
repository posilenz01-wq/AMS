# US-SCH-TM-02: View Cost Templates - Task Breakdown

## User Story
**As an** admin user,  
**I want to** view a list of all cost templates,  
**So that** I can see what cost templates are available in the system.

## Acceptance Criteria
- Given I am logged in as an admin user
- When I navigate to the Cost Template management screen
- Then I should see a list of all cost templates
- And I should be able to view the details of each template including all cost labels
- And I should be able to sort and filter the list
- And I should be able to search for specific cost templates

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve cost templates:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/cost-templates`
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
       "costTemplates": [
         {
           "costTemplateId": "uuid",
           "name": "string",
           "itemCount": "integer",
           "mandatoryItemCount": "integer",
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

2. Create an API endpoint to retrieve a specific cost template:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/cost-templates/{cost_template_id}`
   - **Response Schema**:
     ```json
     {
       "costTemplateId": "uuid",
       "name": "string",
       "items": [
         {
           "costTemplateItemId": "uuid",
           "label": "string",
           "isMandatory": "boolean",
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

1. Implement cost template retrieval service:
   ```python
   def get_cost_templates(company_id, query_params):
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
       FROM CostTemplate ct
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
       cost_templates_query = f"""
       SELECT ct.costTemplateId, ct.name, 
              (SELECT COUNT(*) FROM CostTemplateItem WHERE costTemplateId = ct.costTemplateId) as itemCount,
              (SELECT COUNT(*) FROM CostTemplateItem WHERE costTemplateId = ct.costTemplateId AND isMandatory = 1) as mandatoryItemCount,
              ct.createdAt, ct.createdBy as createdByUserId, cu.name as createdByName,
              ct.updatedAt, ct.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM CostTemplate ct
       LEFT JOIN User cu ON ct.createdBy = cu.userId
       LEFT JOIN User uu ON ct.updatedBy = uu.userId
       WHERE {conditions_str}
       ORDER BY {sort_by} {sort_order}
       LIMIT %s OFFSET %s
       """
       
       params.append(page_size)
       params.append(offset)
       
       cost_templates = db.execute_query(cost_templates_query, params)
       
       # Format the results
       formatted_cost_templates = []
       for cost_template in cost_templates:
           formatted_cost_template = {
               'costTemplateId': cost_template['costTemplateId'],
               'name': cost_template['name'],
               'itemCount': cost_template['itemCount'],
               'mandatoryItemCount': cost_template['mandatoryItemCount'],
               'createdAt': cost_template['createdAt'],
               'updatedAt': cost_template['updatedAt']
           }
           
           if cost_template['createdByUserId']:
               formatted_cost_template['createdBy'] = {
                   'userId': cost_template['createdByUserId'],
                   'name': cost_template['createdByName']
               }
           
           if cost_template['updatedByUserId']:
               formatted_cost_template['updatedBy'] = {
                   'userId': cost_template['updatedByUserId'],
                   'name': cost_template['updatedByName']
               }
           
           formatted_cost_templates.append(formatted_cost_template)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'costTemplates': formatted_cost_templates
       }
   ```

2. Implement specific cost template retrieval service:
   ```python
   def get_cost_template_by_id(company_id, cost_template_id):
       # Get cost template details
       cost_template_query = """
       SELECT ct.costTemplateId, ct.name, 
              ct.createdAt, ct.createdBy as createdByUserId, cu.name as createdByName,
              ct.updatedAt, ct.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM CostTemplate ct
       LEFT JOIN User cu ON ct.createdBy = cu.userId
       LEFT JOIN User uu ON ct.updatedBy = uu.userId
       WHERE ct.costTemplateId = %s AND ct.companyId = %s
       """
       
       cost_templates = db.execute_query(cost_template_query, [cost_template_id, company_id])
       
       if not cost_templates:
           raise NotFoundError("Cost template not found")
       
       cost_template = cost_templates[0]
       
       # Get cost template items
       items_query = """
       SELECT costTemplateItemId, label, isMandatory, displayOrder
       FROM CostTemplateItem
       WHERE costTemplateId = %s
       ORDER BY displayOrder
       """
       
       items = db.execute_query(items_query, [cost_template_id])
       
       # Get schedule count
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM Schedule
       WHERE costTemplateId = %s
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [cost_template_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Get activity count
       activity_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE costTemplateId = %s
       """
       
       activity_count_result = db.execute_query(activity_count_query, [cost_template_id])
       activity_count = activity_count_result[0]['count'] if activity_count_result else 0
       
       # Format the result
       result = {
           'costTemplateId': cost_template['costTemplateId'],
           'name': cost_template['name'],
           'items': items,
           'scheduleCount': schedule_count,
           'activityCount': activity_count,
           'createdAt': cost_template['createdAt'],
           'updatedAt': cost_template['updatedAt']
       }
       
       if cost_template['createdByUserId']:
           result['createdBy'] = {
               'userId': cost_template['createdByUserId'],
               'name': cost_template['createdByName']
           }
       
       if cost_template['updatedByUserId']:
           result['updatedBy'] = {
               'userId': cost_template['updatedByUserId'],
               'name': cost_template['updatedByName']
           }
       
       return result
   ```

## Frontend Tasks

### UI Components

1. Create Cost Template List component:
   - Implement a data table with columns for all required fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add item count indicators
   - Add action buttons for viewing details

2. Create Cost Template Filters component:
   - Add search input for template name
   - Implement filter application and reset functionality

3. Create Cost Template Detail component:
   - Implement a detailed view of a cost template with all attributes
   - Show cost items with mandatory indicators
   - Display usage statistics (number of schedules and activities)
   - Add action buttons for edit and delete (if user has permissions)

### API Integration

1. Implement service for fetching cost templates:
   ```typescript
   async function getCostTemplates(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/cost-templates?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching cost templates:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching a specific cost template:
   ```typescript
   async function getCostTemplateById(companyId, costTemplateId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/cost-templates/${costTemplateId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching cost template:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement cost template list loading and pagination:
   ```typescript
   function CostTemplateList() {
     const [costTemplates, setCostTemplates] = useState([]);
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
       async function loadCostTemplates() {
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
           
           const result = await getCostTemplates(companyId, queryParams);
           
           setCostTemplates(result.costTemplates);
           setTotalCount(result.totalCount);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load cost templates');
           console.error(error);
         }
       }
       
       loadCostTemplates();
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
     
     const handleViewDetails = (costTemplateId) => {
       navigate(`/cost-templates/${costTemplateId}`);
     };
     
     // Render the component...
   }
   ```

2. Implement cost template detail view:
   ```typescript
   function CostTemplateDetail() {
     const { costTemplateId } = useParams();
     const [costTemplate, setCostTemplate] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadCostTemplateDetails() {
         try {
           setLoading(true);
           setError(null);
           
           const result = await getCostTemplateById(companyId, costTemplateId);
           
           setCostTemplate(result);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load cost template details');
           console.error(error);
         }
       }
       
       loadCostTemplateDetails();
     }, [companyId, costTemplateId]);
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!costTemplate) {
       return <NotFoundMessage message="Cost template not found" />;
     }
     
     return (
       <div className="cost-template-detail">
         <div className="cost-template-header">
           <Typography variant="h4">{costTemplate.name}</Typography>
           <div className="cost-template-actions">
             {hasEditPermission && (
               <Button 
                 variant="contained" 
                 color="primary" 
                 onClick={() => navigate(`/cost-templates/${costTemplateId}/edit`)}
               >
                 Edit
               </Button>
             )}
             {hasDeletePermission && (
               <Button 
                 variant="contained" 
                 color="error" 
                 onClick={handleDeleteClick}
                 disabled={costTemplate.scheduleCount > 0 || costTemplate.activityCount > 0}
               >
                 Delete
               </Button>
             )}
           </div>
         </div>
         
         <Card>
           <CardContent>
             <Typography variant="h6">Cost Items ({costTemplate.items.length})</Typography>
             <TableContainer>
               <Table>
                 <TableHead>
                   <TableRow>
                     <TableCell>Label</TableCell>
                     <TableCell>Mandatory</TableCell>
                     <TableCell>Display Order</TableCell>
                   </TableRow>
                 </TableHead>
                 <TableBody>
                   {costTemplate.items.map(item => (
                     <TableRow key={item.costTemplateItemId}>
                       <TableCell>{item.label}</TableCell>
                       <TableCell>
                         {item.isMandatory ? (
                           <Chip label="Required" color="primary" size="small" />
                         ) : (
                           <Chip label="Optional" size="small" />
                         )}
                       </TableCell>
                       <TableCell>{item.displayOrder + 1}</TableCell>
                     </TableRow>
                   ))}
                 </TableBody>
               </Table>
             </TableContainer>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Usage</Typography>
             <Grid container spacing={2}>
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Schedules</Typography>
                 <Typography>{costTemplate.scheduleCount}</Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Activities</Typography>
                 <Typography>{costTemplate.activityCount}</Typography>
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
                   {costTemplate.createdBy ? costTemplate.createdBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(costTemplate.createdAt).toLocaleString()}
                 </Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Last Updated By</Typography>
                 <Typography>
                   {costTemplate.updatedBy ? costTemplate.updatedBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(costTemplate.updatedAt).toLocaleString()}
                 </Typography>
               </Grid>
             </Grid>
           </CardContent>
         </Card>
       </div>
     );
   }
   ```

3. Implement cost template filters:
   ```typescript
   function CostTemplateFilters({ onFilterChange }) {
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
       <div className="cost-template-filters">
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
- Cost Template creation functionality must be implemented (US-SCH-TM-01)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to cost templates

### Cross-team Dependencies
- UI/UX team must provide design mockups for the cost template list and detail views
- Database team must ensure proper indexing for efficient cost template queries