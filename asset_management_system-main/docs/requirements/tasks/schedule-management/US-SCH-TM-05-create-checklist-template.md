# US-SCH-TM-05: Create Checklist Template - Task Breakdown

## User Story
**As an** admin user,  
**I want to** create checklist templates with custom checklist items,  
**So that** I can standardize procedures for scheduled activities.

## Acceptance Criteria
- Given I am logged in as an admin user
- When I navigate to the Checklist Template management screen
- Then I should be able to create a new checklist template with the following fields:
  - Template Name (mandatory)
  - Checklist Questions/Items (dynamic fields that can be added as needed)
- And I should be able to add as many checklist questions/items as needed
- And the system should validate that all required fields are completed
- And the new checklist template should be saved to the system

## Backend Tasks

### Database Changes
1. Create the `ChecklistTemplate` table for template headers:
   ```sql
   CREATE TABLE IF NOT EXISTS ChecklistTemplate (
     checklistTemplateId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId),
     UNIQUE(companyId, name)
   );
   ```

2. Create the `ChecklistTemplateItem` table for template items:
   ```sql
   CREATE TABLE IF NOT EXISTS ChecklistTemplateItem (
     checklistTemplateItemId UUID PRIMARY KEY,
     checklistTemplateId UUID REFERENCES ChecklistTemplate(checklistTemplateId) ON DELETE CASCADE,
     question VARCHAR(255) NOT NULL,
     displayOrder INT NOT NULL,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(checklistTemplateId, question)
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_checklist_template_company ON ChecklistTemplate(companyId);
   CREATE INDEX idx_checklist_template_name ON ChecklistTemplate(name);
   CREATE INDEX idx_checklist_template_item_template ON ChecklistTemplateItem(checklistTemplateId);
   ```

### API Endpoints

1. Create a new API endpoint for checklist template creation:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/checklist-templates`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "items": [
         {
           "question": "string",
           "displayOrder": "integer"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "checklistTemplateId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "items": [
         {
           "checklistTemplateItemId": "uuid",
           "question": "string",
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

1. Implement checklist template creation service:
   ```python
   def create_checklist_template(company_id, template_data, current_user):
       # Validate required fields
       validate_required_fields(template_data)
       
       # Check for duplicate name within the company
       if db.exists('ChecklistTemplate', {'companyId': company_id, 'name': template_data['name']}):
           raise ValidationError("Checklist template name must be unique within the company")
       
       # Start transaction
       with db.transaction():
           # Generate unique template ID
           template_id = generate_uuid()
           
           # Set audit fields
           template = {
               'checklistTemplateId': template_id,
               'companyId': company_id,
               'name': template_data['name'],
               'createdBy': current_user.id,
               'updatedBy': current_user.id
           }
           
           # Insert template
           db.insert('ChecklistTemplate', template)
           
           # Insert template items
           for item in template_data['items']:
               item_id = generate_uuid()
               db.insert('ChecklistTemplateItem', {
                   'checklistTemplateItemId': item_id,
                   'checklistTemplateId': template_id,
                   'question': item['question'],
                   'displayOrder': item['displayOrder']
               })
       
       # Retrieve complete template record with items
       return get_checklist_template_by_id(company_id, template_id)
   ```

2. Implement validation logic:
   ```python
   def validate_required_fields(template_data):
       # Validate template name
       if 'name' not in template_data or not template_data['name']:
           raise ValidationError("Template name is required")
       
       # Validate items
       if 'items' not in template_data or not template_data['items'] or len(template_data['items']) == 0:
           raise ValidationError("At least one checklist item is required")
       
       # Validate each item
       questions = set()
       for i, item in enumerate(template_data['items']):
           if 'question' not in item or not item['question']:
               raise ValidationError(f"Question is required for item {i+1}")
           
           if item['question'] in questions:
               raise ValidationError(f"Duplicate question '{item['question']}' found")
           
           questions.add(item['question'])
           
           if 'displayOrder' not in item:
               item['displayOrder'] = i
   ```

## Frontend Tasks

### UI Components

1. Create Checklist Template Form component:
   - Create a form with field for template name
   - Implement dynamic form fields for checklist items
   - Add ability to add/remove checklist items
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications

2. Create Checklist Template Management page:
   - Create a page with a list of existing checklist templates
   - Add a button to create a new checklist template
   - Implement a modal or separate page for the checklist template form

3. Create Dynamic Checklist Items component:
   - Implement a component that allows adding multiple checklist items
   - Include fields for question text
   - Add buttons to add and remove items
   - Implement drag-and-drop reordering of items

### API Integration

1. Implement service for creating checklist template:
   ```typescript
   async function createChecklistTemplate(companyId, templateData) {
     try {
       const response = await api.post(`/api/schedule/companies/${companyId}/checklist-templates`, templateData);
       return response.data;
     } catch (error) {
       console.error('Error creating checklist template:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement dynamic checklist items management:
   ```typescript
   function addChecklistItem() {
     const newItems = [...checklistItems, {
       question: '',
       displayOrder: checklistItems.length
     }];
     setChecklistItems(newItems);
   }
   
   function removeChecklistItem(index) {
     const newItems = checklistItems.filter((_, i) => i !== index);
     // Update display order
     newItems.forEach((item, i) => {
       item.displayOrder = i;
     });
     setChecklistItems(newItems);
   }
   
   function updateChecklistItem(index, field, value) {
     const newItems = [...checklistItems];
     newItems[index] = {
       ...newItems[index],
       [field]: value
     };
     setChecklistItems(newItems);
   }
   
   function reorderChecklistItems(startIndex, endIndex) {
     const result = Array.from(checklistItems);
     const [removed] = result.splice(startIndex, 1);
     result.splice(endIndex, 0, removed);
     
     // Update display order
     result.forEach((item, i) => {
       item.displayOrder = i;
     });
     
     setChecklistItems(result);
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
         items: checklistItems
       };
       
       const result = await createChecklistTemplate(companyId, templateData);
       setSubmitting(false);
       showSuccessNotification('Checklist template created successfully');
       refreshChecklistTemplateList();
       closeModal();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create checklist template', error.message);
     }
   }
   ```

3. Implement form validation:
   ```typescript
   function validateForm(formData, checklistItems) {
     const errors = {};
     
     if (!formData.name) {
       errors.name = 'Template name is required';
     }
     
     if (!checklistItems || checklistItems.length === 0) {
       errors.items = 'At least one checklist item is required';
     } else {
       const itemErrors = [];
       const questions = new Set();
       
       checklistItems.forEach((item, index) => {
         const itemError = {};
         
         if (!item.question) {
           itemError.question = 'Question is required';
         } else if (questions.has(item.question)) {
           itemError.question = 'Duplicate question';
         } else {
           questions.add(item.question);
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
- UI/UX team must provide design mockups for the checklist template creation form
- Database team must create the necessary tables and relationships