# US-SCH-TM-01: Create Cost Template - Task Breakdown

## User Story
**As an** admin user,  
**I want to** create cost templates with custom cost labels,  
**So that** I can standardize cost tracking for scheduled activities.

## Acceptance Criteria
- Given I am logged in as an admin user
- When I navigate to the Cost Template management screen
- Then I should be able to create a new cost template with the following fields:
  - Template Name (mandatory)
  - Cost Labels (dynamic fields that can be added as needed)
  - Mandatory Flag for each cost label (yes/no)
- And I should be able to add as many cost placeholders/labels as needed
- And I should be able to specify which cost fields are mandatory for data entry
- And the system should validate that all required fields are completed
- And the new cost template should be saved to the system

## Backend Tasks

### Database Changes
1. Create the `CostTemplate` table for template headers:
   ```sql
   CREATE TABLE IF NOT EXISTS CostTemplate (
     costTemplateId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId),
     UNIQUE(companyId, name)
   );
   ```

2. Create the `CostTemplateItem` table for template items:
   ```sql
   CREATE TABLE IF NOT EXISTS CostTemplateItem (
     costTemplateItemId UUID PRIMARY KEY,
     costTemplateId UUID REFERENCES CostTemplate(costTemplateId) ON DELETE CASCADE,
     label VARCHAR(100) NOT NULL,
     isMandatory BOOLEAN NOT NULL DEFAULT FALSE,
     displayOrder INT NOT NULL,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(costTemplateId, label)
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_cost_template_company ON CostTemplate(companyId);
   CREATE INDEX idx_cost_template_name ON CostTemplate(name);
   CREATE INDEX idx_cost_template_item_template ON CostTemplateItem(costTemplateId);
   ```

### API Endpoints

1. Create a new API endpoint for cost template creation:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/cost-templates`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "items": [
         {
           "label": "string",
           "isMandatory": "boolean",
           "displayOrder": "integer"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "costTemplateId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "items": [
         {
           "costTemplateItemId": "uuid",
           "label": "string",
           "isMandatory": "boolean",
           "displayOrder": "integer"
         }
       ],
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

### Business Logic

1. Implement cost template creation service:
   ```python
   def create_cost_template(company_id, template_data, current_user):
       # Validate required fields
       validate_required_fields(template_data)
       
       # Check for duplicate name within the company
       if db.exists('CostTemplate', {'companyId': company_id, 'name': template_data['name']}):
           raise ValidationError("Cost template name must be unique within the company")
       
       # Start transaction
       with db.transaction():
           # Generate unique template ID
           template_id = generate_uuid()
           
           # Set audit fields
           template = {
               'costTemplateId': template_id,
               'companyId': company_id,
               'name': template_data['name'],
               'createdBy': current_user.id,
               'updatedBy': current_user.id
           }
           
           # Insert template
           db.insert('CostTemplate', template)
           
           # Insert template items
           for item in template_data['items']:
               item_id = generate_uuid()
               db.insert('CostTemplateItem', {
                   'costTemplateItemId': item_id,
                   'costTemplateId': template_id,
                   'label': item['label'],
                   'isMandatory': item['isMandatory'],
                   'displayOrder': item['displayOrder']
               })
       
       # Retrieve complete template record with items
       return get_cost_template_by_id(company_id, template_id)
   ```

2. Implement validation logic:
   ```python
   def validate_required_fields(template_data):
       # Validate template name
       if 'name' not in template_data or not template_data['name']:
           raise ValidationError("Template name is required")
       
       # Validate items
       if 'items' not in template_data or not template_data['items'] or len(template_data['items']) == 0:
           raise ValidationError("At least one cost item is required")
       
       # Validate each item
       labels = set()
       for i, item in enumerate(template_data['items']):
           if 'label' not in item or not item['label']:
               raise ValidationError(f"Label is required for item {i+1}")
           
           if item['label'] in labels:
               raise ValidationError(f"Duplicate label '{item['label']}' found")
           
           labels.add(item['label'])
           
           if 'isMandatory' not in item:
               item['isMandatory'] = False
           
           if 'displayOrder' not in item:
               item['displayOrder'] = i
   ```

## Frontend Tasks

### UI Components

1. Create Cost Template Form component:
   - Create a form with field for template name
   - Implement dynamic form fields for cost items
   - Add ability to add/remove cost items
   - Add toggle for mandatory flag for each cost item
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications

2. Create Cost Template Management page:
   - Create a page with a list of existing cost templates
   - Add a button to create a new cost template
   - Implement a modal or separate page for the cost template form

3. Create Dynamic Cost Items component:
   - Implement a component that allows adding multiple cost items
   - Include fields for label and mandatory flag
   - Add buttons to add and remove items
   - Implement drag-and-drop reordering of items

### API Integration

1. Implement service for creating cost template:
   ```typescript
   async function createCostTemplate(companyId, templateData) {
     try {
       const response = await api.post(`/api/schedule/companies/${companyId}/cost-templates`, templateData);
       return response.data;
     } catch (error) {
       console.error('Error creating cost template:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement dynamic cost items management:
   ```typescript
   function addCostItem() {
     const newItems = [...costItems, {
       label: '',
       isMandatory: false,
       displayOrder: costItems.length
     }];
     setCostItems(newItems);
   }
   
   function removeCostItem(index) {
     const newItems = costItems.filter((_, i) => i !== index);
     // Update display order
     newItems.forEach((item, i) => {
       item.displayOrder = i;
     });
     setCostItems(newItems);
   }
   
   function updateCostItem(index, field, value) {
     const newItems = [...costItems];
     newItems[index] = {
       ...newItems[index],
       [field]: value
     };
     setCostItems(newItems);
   }
   
   function reorderCostItems(startIndex, endIndex) {
     const result = Array.from(costItems);
     const [removed] = result.splice(startIndex, 1);
     result.splice(endIndex, 0, removed);
     
     // Update display order
     result.forEach((item, i) => {
       item.displayOrder = i;
     });
     
     setCostItems(result);
   }
   ```

2. Implement form submission flow:
   ```typescript
   async function handleSubmit(formData) {
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       // Prepare data for API
       const templateData = {
         name: formData.name,
         items: costItems
       };
       
       const result = await createCostTemplate(companyId, templateData);
       setSubmitting(false);
       showSuccessNotification('Cost template created successfully');
       refreshCostTemplateList();
       closeModal();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create cost template', error.message);
     }
   }
   ```

3. Implement form validation:
   ```typescript
   function validateForm(formData, costItems) {
     const errors = {};
     
     if (!formData.name) {
       errors.name = 'Template name is required';
     }
     
     if (!costItems || costItems.length === 0) {
       errors.items = 'At least one cost item is required';
     } else {
       const itemErrors = [];
       const labels = new Set();
       
       costItems.forEach((item, index) => {
         const itemError = {};
         
         if (!item.label) {
           itemError.label = 'Label is required';
         } else if (labels.has(item.label)) {
           itemError.label = 'Duplicate label';
         } else {
           labels.add(item.label);
         }
         
         if (Object.keys(itemError).length > 0) {
           itemErrors[index] = itemError;
         }
       });
       
       if (itemErrors.length > 0) {
         errors.itemErrors = itemErrors;
       }
     }
     
     return errors;
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- API framework must support validation and error handling
- Company context must be implemented and available in the frontend

### Cross-team Dependencies
- UI/UX team must provide design mockups for the cost template creation form
- Database team must create the necessary tables and relationships