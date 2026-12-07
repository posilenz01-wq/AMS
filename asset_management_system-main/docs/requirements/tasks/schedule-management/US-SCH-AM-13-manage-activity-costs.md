# US-SCH-AM-13: Manage Activity Costs - Task Breakdown

## User Story
**As a** field technician,  
**I want to** enter cost values during activity execution,  
**So that** I can track expenses associated with maintenance activities.

## Acceptance Criteria
- Given I am logged in as a field technician
- When I am executing an activity with a cost template
- Then I should be able to enter values for each cost item
- And I should be able to add notes for each cost item
- And the system should validate that all mandatory cost items have values
- And the system should calculate the total cost automatically
- And I should be able to save cost entries at any time
- And the cost data should be available for reporting

## Backend Tasks

### Database Changes
1. Update the ActivityCostEntry table to include additional fields:
   ```sql
   ALTER TABLE ActivityCostEntry
   ADD COLUMN currency VARCHAR(3) DEFAULT 'USD',
   ADD COLUMN exchangeRate DECIMAL(10,6) DEFAULT 1.0,
   ADD COLUMN valueInBaseCurrency DECIMAL(15,2) GENERATED ALWAYS AS (value * exchangeRate) STORED;
   ```

2. Create a new table for activity cost summaries:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityCostSummary (
     summaryId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     totalCost DECIMAL(15,2) NOT NULL,
     baseCurrency VARCHAR(3) NOT NULL DEFAULT 'USD',
     approvalStatus VARCHAR(20) DEFAULT 'PENDING',
     approvedBy UUID REFERENCES User(userId),
     approvedAt TIMESTAMP,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(activityId)
   );
   ```

3. Create a new table for company currency configuration:
   ```sql
   CREATE TABLE IF NOT EXISTS CompanyCurrencyConfig (
     configId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     baseCurrency VARCHAR(3) NOT NULL DEFAULT 'USD',
     allowedCurrencies JSONB NOT NULL DEFAULT '["USD"]',
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedBy UUID REFERENCES User(userId),
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(companyId)
   );
   ```

4. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_cost_entry_value ON ActivityCostEntry(value);
   CREATE INDEX idx_activity_cost_entry_currency ON ActivityCostEntry(currency);
   CREATE INDEX idx_activity_cost_summary_activity ON ActivityCostSummary(activityId);
   CREATE INDEX idx_activity_cost_summary_approval ON ActivityCostSummary(approvalStatus);
   CREATE INDEX idx_company_currency_config_company ON CompanyCurrencyConfig(companyId);
   ```

### API Endpoints

1. Create an API endpoint to update activity cost entries:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/costs`
   - **Request Schema**:
     ```json
     {
       "entries": [
         {
           "costTemplateItemId": "uuid",
           "value": "decimal",
           "currency": "string",
           "notes": "string"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "totalCost": "decimal",
       "baseCurrency": "string",
       "entries": [
         {
           "costEntryId": "uuid",
           "costTemplateItemId": "uuid",
           "label": "string",
           "value": "decimal",
           "currency": "string",
           "valueInBaseCurrency": "decimal",
           "notes": "string",
           "enteredBy": {
             "userId": "uuid",
             "name": "string"
           },
           "enteredAt": "datetime"
         }
       ]
     }
     ```

2. Create an API endpoint to get activity cost details:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/costs`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "totalCost": "decimal",
       "baseCurrency": "string",
       "approvalStatus": "string",
       "approvedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "approvedAt": "datetime",
       "entries": [
         {
           "costEntryId": "uuid",
           "costTemplateItemId": "uuid",
           "label": "string",
           "isMandatory": "boolean",
           "value": "decimal",
           "currency": "string",
           "valueInBaseCurrency": "decimal",
           "notes": "string",
           "enteredBy": {
             "userId": "uuid",
             "name": "string"
           },
           "enteredAt": "datetime"
         }
       ],
       "costTemplate": {
         "costTemplateId": "uuid",
         "name": "string"
       }
     }
     ```

3. Create an API endpoint to approve activity costs:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/costs/approve`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "totalCost": "decimal",
       "baseCurrency": "string",
       "approvalStatus": "string",
       "approvedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "approvedAt": "datetime"
     }
     ```

4. Create an API endpoint to configure company currencies:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/currency-config`
   - **Request Schema**:
     ```json
     {
       "baseCurrency": "string",
       "allowedCurrencies": ["string"]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "configId": "uuid",
       "companyId": "uuid",
       "baseCurrency": "string",
       "allowedCurrencies": ["string"],
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime"
     }
     ```

### Business Logic

1. Implement service to update activity cost entries:
   ```python
   def update_activity_cost_entries(activity_id, entries_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Get company currency configuration
       company_id = activity['companyId']
       currency_config = get_company_currency_config(company_id)
       base_currency = currency_config['baseCurrency']
       allowed_currencies = currency_config['allowedCurrencies']
       
       # Get cost template to validate entries
       cost_template = None
       if activity.get('costTemplateId'):
           cost_template = get_cost_template_by_id(activity['costTemplateId'])
       elif activity.get('customizedCostTemplateId'):
           cost_template = get_customized_cost_template(activity['customizedCostTemplateId'])
       
       if not cost_template:
           raise ValidationError("Activity does not have a cost template")
       
       # Create a lookup of valid template items
       valid_items = {item['costTemplateItemId']: item for item in cost_template['items']}
       
       # Validate all entries reference valid template items
       for entry in entries_data['entries']:
           if entry['costTemplateItemId'] not in valid_items:
               raise ValidationError(f"Invalid cost template item: {entry['costTemplateItemId']}")
           
           # Validate currency
           if 'currency' in entry and entry['currency'] not in allowed_currencies:
               raise ValidationError(f"Currency not allowed: {entry['currency']}")
       
       # Start transaction
       with db.transaction():
           updated_entries = []
           total_cost = 0
           
           for entry_data in entries_data['entries']:
               # Get exchange rate for currency
               currency = entry_data.get('currency', base_currency)
               exchange_rate = get_exchange_rate(currency, base_currency)
               
               # Check if entry already exists
               existing_entry = db.get_one(
                   'ActivityCostEntry', 
                   {
                       'activityId': activity_id,
                       'costTemplateItemId': entry_data['costTemplateItemId']
                   }
               )
               
               if existing_entry:
                   # Update existing entry
                   db.update(
                       'ActivityCostEntry',
                       {'costEntryId': existing_entry['costEntryId']},
                       {
                           'value': entry_data.get('value'),
                           'currency': currency,
                           'exchangeRate': exchange_rate,
                           'notes': entry_data.get('notes'),
                           'updatedBy': current_user.id,
                           'updatedAt': datetime.now()
                       }
                   )
                   entry_id = existing_entry['costEntryId']
               else:
                   # Create new entry
                   entry_id = generate_uuid()
                   db.insert('ActivityCostEntry', {
                       'costEntryId': entry_id,
                       'activityId': activity_id,
                       'costTemplateItemId': entry_data['costTemplateItemId'],
                       'value': entry_data.get('value'),
                       'currency': currency,
                       'exchangeRate': exchange_rate,
                       'notes': entry_data.get('notes'),
                       'enteredBy': current_user.id,
                       'updatedBy': current_user.id
                   })
               
               # Get the updated entry
               updated_entry = db.get_one('ActivityCostEntry', {'costEntryId': entry_id})
               
               # Add template item information
               template_item = valid_items[entry_data['costTemplateItemId']]
               updated_entry['label'] = template_item['label']
               updated_entry['isMandatory'] = template_item['isMandatory']
               
               # Add user information
               updated_entry['enteredBy'] = {
                   'userId': updated_entry['enteredBy'],
                   'name': get_user_name(updated_entry['enteredBy'])
               }
               
               updated_entries.append(updated_entry)
               
               # Add to total cost if value is provided
               if updated_entry.get('valueInBaseCurrency'):
                   total_cost += updated_entry['valueInBaseCurrency']
           
           # Update or create cost summary
           existing_summary = db.get_one('ActivityCostSummary', {'activityId': activity_id})
           
           if existing_summary:
               db.update(
                   'ActivityCostSummary',
                   {'summaryId': existing_summary['summaryId']},
                   {
                       'totalCost': total_cost,
                       'baseCurrency': base_currency,
                       'updatedAt': datetime.now()
                   }
               )
               summary_id = existing_summary['summaryId']
           else:
               summary_id = generate_uuid()
               db.insert('ActivityCostSummary', {
                   'summaryId': summary_id,
                   'activityId': activity_id,
                   'totalCost': total_cost,
                   'baseCurrency': base_currency
               })
       
       # Return updated entries with total cost
       return {
           'activityId': activity_id,
           'totalCost': total_cost,
           'baseCurrency': base_currency,
           'entries': updated_entries
       }
   ```

2. Implement service to get activity cost details:
   ```python
   def get_activity_cost_details(activity_id):
       # Validate activity exists
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get cost template
       cost_template = None
       if activity.get('costTemplateId'):
           cost_template = get_cost_template_by_id(activity['costTemplateId'])
       elif activity.get('customizedCostTemplateId'):
           cost_template = get_customized_cost_template(activity['customizedCostTemplateId'])
       
       if not cost_template:
           return {
               'activityId': activity_id,
               'totalCost': 0,
               'baseCurrency': 'USD',
               'entries': [],
               'costTemplate': None
           }
       
       # Get cost entries
       cost_entries = db.query(
           """
           SELECT 
               ce.costEntryId,
               ce.costTemplateItemId,
               ce.value,
               ce.currency,
               ce.valueInBaseCurrency,
               ce.notes,
               ce.enteredBy,
               ce.enteredAt,
               u.name as enteredByName
           FROM 
               ActivityCostEntry ce
           LEFT JOIN 
               User u ON ce.enteredBy = u.userId
           WHERE 
               ce.activityId = %s
           """,
           [activity_id]
       )
       
       # Get cost summary
       cost_summary = db.get_one('ActivityCostSummary', {'activityId': activity_id})
       
       # Create a lookup for cost entries
       entry_map = {entry['costTemplateItemId']: entry for entry in cost_entries}
       
       # Prepare entries with template information
       entries = []
       for item in cost_template['items']:
           entry = entry_map.get(item['costTemplateItemId'])
           if entry:
               # Add template item information
               entry['label'] = item['label']
               entry['isMandatory'] = item['isMandatory']
               
               # Format user information
               entry['enteredBy'] = {
                   'userId': entry['enteredBy'],
                   'name': entry['enteredByName']
               }
               
               entries.append(entry)
           else:
               # Create empty entry for template item
               entries.append({
                   'costEntryId': None,
                   'costTemplateItemId': item['costTemplateItemId'],
                   'label': item['label'],
                   'isMandatory': item['isMandatory'],
                   'value': None,
                   'currency': None,
                   'valueInBaseCurrency': None,
                   'notes': None,
                   'enteredBy': None,
                   'enteredAt': None
               })
       
       # Prepare response
       result = {
           'activityId': activity_id,
           'totalCost': cost_summary['totalCost'] if cost_summary else 0,
           'baseCurrency': cost_summary['baseCurrency'] if cost_summary else 'USD',
           'entries': entries,
           'costTemplate': {
               'costTemplateId': cost_template['costTemplateId'],
               'name': cost_template['name']
           }
       }
       
       # Add approval information if available
       if cost_summary and cost_summary.get('approvalStatus'):
           result['approvalStatus'] = cost_summary['approvalStatus']
           
           if cost_summary.get('approvedBy'):
               result['approvedBy'] = {
                   'userId': cost_summary['approvedBy'],
                   'name': get_user_name(cost_summary['approvedBy'])
               }
               result['approvedAt'] = cost_summary['approvedAt']
       
       return result
   ```

3. Implement service to approve activity costs:
   ```python
   def approve_activity_costs(activity_id, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to approve costs
       validate_user_approval_permission(current_user, activity)
       
       # Get cost summary
       cost_summary = db.get_one('ActivityCostSummary', {'activityId': activity_id})
       if not cost_summary:
           raise ValidationError("No cost data found for this activity")
       
       # Validate all mandatory cost items have values
       validate_mandatory_cost_items(activity_id)
       
       # Update cost summary with approval
       db.update(
           'ActivityCostSummary',
           {'summaryId': cost_summary['summaryId']},
           {
               'approvalStatus': 'APPROVED',
               'approvedBy': current_user.id,
               'approvedAt': datetime.now(),
               'updatedAt': datetime.now()
           }
       )
       
       # Get updated summary
       updated_summary = db.get_one('ActivityCostSummary', {'summaryId': cost_summary['summaryId']})
       
       # Format response
       return {
           'activityId': activity_id,
           'totalCost': updated_summary['totalCost'],
           'baseCurrency': updated_summary['baseCurrency'],
           'approvalStatus': updated_summary['approvalStatus'],
           'approvedBy': {
               'userId': updated_summary['approvedBy'],
               'name': get_user_name(updated_summary['approvedBy'])
           },
           'approvedAt': updated_summary['approvedAt']
       }
   ```

4. Implement validation for mandatory cost items:
   ```python
   def validate_mandatory_cost_items(activity_id):
       # Get activity details
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get cost template
       cost_template = None
       if activity.get('costTemplateId'):
           cost_template = get_cost_template_by_id(activity['costTemplateId'])
       elif activity.get('customizedCostTemplateId'):
           cost_template = get_customized_cost_template(activity['customizedCostTemplateId'])
       
       if not cost_template:
           return True
       
       # Get cost entries
       cost_entries = db.query(
           """
           SELECT 
               costTemplateItemId,
               value
           FROM 
               ActivityCostEntry
           WHERE 
               activityId = %s
           """,
           [activity_id]
       )
       
       # Create a lookup for cost entries
       entry_map = {entry['costTemplateItemId']: entry for entry in cost_entries}
       
       # Check mandatory items
       missing_items = []
       for item in cost_template['items']:
           if item['isMandatory']:
               entry = entry_map.get(item['costTemplateItemId'])
               if not entry or entry['value'] is None:
                   missing_items.append(item['label'])
       
       if missing_items:
           raise ValidationError(f"Missing values for mandatory cost items: {', '.join(missing_items)}")
       
       return True
   ```

## Frontend Tasks

### UI Components

1. Create Activity Cost Entry Form component:
   - Create a form with fields for each cost item
   - Implement currency selection dropdown
   - Add validation for mandatory fields
   - Include total cost calculation and display
   - Add success/error notifications
   - Implement auto-save functionality

2. Create Cost Item Entry component:
   - Create a form field for cost value input
   - Add currency selector
   - Implement notes field
   - Add validation for required fields
   - Include visual indicators for mandatory items

3. Create Cost Summary component:
   - Display total cost with currency
   - Show breakdown of costs by category
   - Add approval status indicator
   - Include approval action button for managers
   - Display approval history

4. Create Currency Configuration component:
   - Create a form for configuring base currency
   - Add multi-select for allowed currencies
   - Implement validation
   - Include success/error notifications

5. Update Activity Detail page:
   - Add a dedicated tab for costs
   - Display cost entry form
   - Show cost summary
   - Include approval workflow for managers

### API Integration

1. Implement service to update activity costs:
   ```typescript
   async function updateActivityCosts(activityId, entriesData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/costs`, entriesData);
       return response.data;
     } catch (error) {
       console.error('Error updating activity costs:', error);
       throw error;
     }
   }
   ```

2. Implement service to get activity cost details:
   ```typescript
   async function getActivityCostDetails(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/costs`);
       return response.data;
     } catch (error) {
       console.error('Error fetching activity costs:', error);
       throw error;
     }
   }
   ```

3. Implement service to approve activity costs:
   ```typescript
   async function approveActivityCosts(activityId) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/costs/approve`);
       return response.data;
     } catch (error) {
       console.error('Error approving activity costs:', error);
       throw error;
     }
   }
   ```

4. Implement service to configure company currencies:
   ```typescript
   async function configureCompanyCurrencies(companyId, currencyConfig) {
     try {
       const response = await api.post(`/api/schedule/companies/${companyId}/currency-config`, currencyConfig);
       return response.data;
     } catch (error) {
       console.error('Error configuring company currencies:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement cost entry form:
   ```typescript
   function ActivityCostEntryForm({ activityId }) {
     const [costData, setCostData] = useState(null);
     const [formValues, setFormValues] = useState({});
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [saveTimeout, setSaveTimeout] = useState(null);
     
     // Load cost data
     const loadCostData = async () => {
       try {
         setLoading(true);
         const data = await getActivityCostDetails(activityId);
         setCostData(data);
         
         // Initialize form values
         const initialValues = {};
         data.entries.forEach(entry => {
           initialValues[entry.costTemplateItemId] = {
             value: entry.value || '',
             currency: entry.currency || data.baseCurrency,
             notes: entry.notes || ''
           };
         });
         
         setFormValues(initialValues);
         setLoading(false);
       } catch (err) {
         setError('Failed to load cost data');
         setLoading(false);
       }
     };
     
     useEffect(() => {
       loadCostData();
       
       // Clean up timeout on unmount
       return () => {
         if (saveTimeout) {
           clearTimeout(saveTimeout);
         }
       };
     }, [activityId]);
     
     const handleValueChange = (itemId, field, value) => {
       setFormValues(prev => ({
         ...prev,
         [itemId]: {
           ...prev[itemId],
           [field]: value
         }
       }));
       
       // Schedule auto-save
       if (saveTimeout) {
         clearTimeout(saveTimeout);
       }
       
       const timeout = setTimeout(() => {
         handleSave();
       }, 2000); // Auto-save after 2 seconds of inactivity
       
       setSaveTimeout(timeout);
     };
     
     const handleSave = async () => {
       try {
         setSaving(true);
         setError(null);
         
         // Format data for API
         const entries = Object.entries(formValues).map(([costTemplateItemId, data]) => ({
           costTemplateItemId,
           value: data.value === '' ? null : parseFloat(data.value),
           currency: data.currency,
           notes: data.notes
         }));
         
         const result = await updateActivityCosts(activityId, { entries });
         
         // Update local state with result
         setCostData(prev => ({
           ...prev,
           totalCost: result.totalCost,
           entries: result.entries
         }));
         
         setSaving(false);
       } catch (err) {
         setSaving(false);
         setError(err.message || 'Failed to save cost entries');
       }
     };
     
     const handleApprove = async () => {
       try {
         setSaving(true);
         setError(null);
         
         const result = await approveActivityCosts(activityId);
         
         // Update local state with result
         setCostData(prev => ({
           ...prev,
           approvalStatus: result.approvalStatus,
           approvedBy: result.approvedBy,
           approvedAt: result.approvedAt
         }));
         
         setSaving(false);
         showSuccessNotification('Costs approved successfully');
       } catch (err) {
         setSaving(false);
         setError(err.message || 'Failed to approve costs');
       }
     };
     
     if (loading) {
       return <Skeleton height={400} />;
     }
     
     if (error) {
       return <Alert severity="error">{error}</Alert>;
     }
     
     if (!costData || !costData.costTemplate) {
       return <Alert severity="info">No cost template associated with this activity</Alert>;
     }
     
     // Check if user can edit (not approved yet)
     const canEdit = !costData.approvalStatus || costData.approvalStatus !== 'APPROVED';
     
     // Check if user can approve (has permission and not approved yet)
     const canApprove = hasApprovalPermission() && (!costData.approvalStatus || costData.approvalStatus !== 'APPROVED');
     
     return (
       <Box>
         <Typography variant="h6" gutterBottom>
           {costData.costTemplate.name}
         </Typography>
         
         <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
           <Typography variant="subtitle1" sx={{ flexGrow: 1 }}>
             Total Cost: {formatCurrency(costData.totalCost, costData.baseCurrency)}
           </Typography>
           
           {costData.approvalStatus && (
             <Chip 
               label={costData.approvalStatus}
               color={costData.approvalStatus === 'APPROVED' ? 'success' : 'default'}
               sx={{ mr: 1 }}
             />
           )}
           
           {canApprove && (
             <Button
               variant="contained"
               color="primary"
               onClick={handleApprove}
               disabled={saving}
               startIcon={saving ? <CircularProgress size={20} /> : <CheckCircleIcon />}
             >
               Approve Costs
             </Button>
           )}
         </Box>
         
         {costData.approvalStatus === 'APPROVED' && costData.approvedBy && (
           <Alert severity="info" sx={{ mb: 3 }}>
             Approved by {costData.approvedBy.name} on {formatDate(costData.approvedAt)}
           </Alert>
         )}
         
         {costData.entries.map(entry => (
           <Paper 
             key={entry.costTemplateItemId} 
             sx={{ 
               p: 2, 
               mb: 2, 
               borderLeft: entry.isMandatory ? '4px solid red' : 'none'
             }}
           >
             <Grid container spacing={2}>
               <Grid item xs={12} sm={6}>
                 <TextField
                   label={entry.label}
                   type="number"
                   fullWidth
                   value={formValues[entry.costTemplateItemId]?.value || ''}
                   onChange={(e) => handleValueChange(entry.costTemplateItemId, 'value', e.target.value)}
                   required={entry.isMandatory}
                   disabled={!canEdit}
                   InputProps={{
                     startAdornment: (
                       <InputAdornment position="start">
                         <Select
                           value={formValues[entry.costTemplateItemId]?.currency || costData.baseCurrency}
                           onChange={(e) => handleValueChange(entry.costTemplateItemId, 'currency', e.target.value)}
                           disabled={!canEdit}
                           sx={{ width: 80 }}
                         >
                           {getAllowedCurrencies().map(currency => (
                             <MenuItem key={currency} value={currency}>
                               {currency}
                             </MenuItem>
                           ))}
                         </Select>
                       </InputAdornment>
                     ),
                   }}
                 />
               </Grid>
               <Grid item xs={12} sm={6}>
                 <TextField
                   label="Notes"
                   fullWidth
                   multiline
                   rows={2}
                   value={formValues[entry.costTemplateItemId]?.notes || ''}
                   onChange={(e) => handleValueChange(entry.costTemplateItemId, 'notes', e.target.value)}
                   disabled={!canEdit}
                 />
               </Grid>
             </Grid>
           </Paper>
         ))}
         
         {saving && <LinearProgress sx={{ mt: 2 }} />}
         
         <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 3 }}>
           <Button
             variant="contained"
             color="primary"
             onClick={handleSave}
             disabled={saving || !canEdit}
             startIcon={saving ? <CircularProgress size={20} /> : <SaveIcon />}
           >
             Save Cost Entries
           </Button>
         </Box>
       </Box>
     );
   }
   ```

2. Implement currency configuration form:
   ```typescript
   function CurrencyConfigurationForm({ companyId }) {
     const [baseCurrency, setBaseCurrency] = useState('USD');
     const [allowedCurrencies, setAllowedCurrencies] = useState(['USD']);
     const [loading, setLoading] = useState(true);
     const [submitting, setSubmitting] = useState(false);
     const [error, setError] = useState(null);
     
     // Available currencies
     const availableCurrencies = [
       { code: 'USD', name: 'US Dollar' },
       { code: 'EUR', name: 'Euro' },
       { code: 'GBP', name: 'British Pound' },
       { code: 'JPY', name: 'Japanese Yen' },
       { code: 'CAD', name: 'Canadian Dollar' },
       { code: 'AUD', name: 'Australian Dollar' },
       { code: 'CHF', name: 'Swiss Franc' },
       { code: 'CNY', name: 'Chinese Yuan' },
       { code: 'INR', name: 'Indian Rupee' },
       { code: 'BRL', name: 'Brazilian Real' }
     ];
     
     // Load current configuration
     useEffect(() => {
       const loadConfig = async () => {
         try {
           setLoading(true);
           
           // Get company currency configuration
           const response = await api.get(`/api/schedule/companies/${companyId}/currency-config`);
           const config = response.data;
           
           setBaseCurrency(config.baseCurrency);
           setAllowedCurrencies(config.allowedCurrencies);
           
           setLoading(false);
         } catch (err) {
           // If configuration doesn't exist, use defaults
           setLoading(