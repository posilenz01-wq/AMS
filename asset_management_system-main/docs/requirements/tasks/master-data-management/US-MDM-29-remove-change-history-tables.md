# US-MDM-29: Remove Change History Tables - Task Breakdown

## User Story
**As a** System Administrator,  
**I want to** remove all change history tables from the system,  
**So that** I can simplify the database schema and improve system performance.

## Acceptance Criteria
- Remove AssetCategoryChangeHistory table and model
- Remove CompanyChangeHistory table and model
- Remove CountryChangeHistory table and model
- Remove DepartmentChangeHistory table and model
- Remove IndustryChangeHistory table and model
- Remove LocationChangeHistory table and model
- Remove ModelChangeHistory table and model
- Remove SiteChangeHistory table and model
- Remove ManufacturerChangeHistory table and model
- Update all related code that references these tables
- Ensure the system functions correctly without these tables

## Backend Tasks

### Database Changes

1. Create a database migration to remove the following tables:
   ```python
   # Create a new migration file
   class Migration(migrations.Migration):
       dependencies = [
           ('assets', 'previous_migration'),
       ]

       operations = [
           migrations.DeleteModel(
               name='AssetCategoryChangeHistory',
           ),
           migrations.DeleteModel(
               name='CompanyChangeHistory',
           ),
           migrations.DeleteModel(
               name='CountryChangeHistory',
           ),
           migrations.DeleteModel(
               name='DepartmentChangeHistory',
           ),
           migrations.DeleteModel(
               name='IndustryChangeHistory',
           ),
           migrations.DeleteModel(
               name='LocationChangeHistory',
           ),
           migrations.DeleteModel(
               name='ModelChangeHistory',
           ),
           migrations.DeleteModel(
               name='SiteChangeHistory',
           ),
           migrations.DeleteModel(
               name='ManufacturerChangeHistory',
           ),
       ]
   ```

2. Remove the model definitions from `models.py`:
   - Remove `AssetCategoryChangeHistory` class
   - Remove `CompanyChangeHistory` class
   - Remove `CountryChangeHistory` class
   - Remove `DepartmentChangeHistory` class
   - Remove `IndustryChangeHistory` class
   - Remove `LocationChangeHistory` class
   - Remove `ModelChangeHistory` class
   - Remove `SiteChangeHistory` class
   - Remove `ManufacturerChangeHistory` class

### API Endpoints

1. Remove the following API endpoints:
   - `GET /api/master/asset-categories/{categoryId}/history`
   - `GET /api/master/companies/{companyId}/history`
   - `GET /api/master/countries/{countryId}/history`
   - `GET /api/master/departments/{departmentId}/history`
   - `GET /api/master/industries/{industryId}/history`
   - `GET /api/master/locations/{locationId}/history`
   - `GET /api/master/models/{modelId}/history`
   - `GET /api/master/sites/{siteId}/history`
   - `GET /api/master/manufacturers/{manufacturerId}/history`

2. Remove the corresponding view classes and URL patterns:
   ```python
   # Remove these view classes
   class AssetCategoryHistoryView(APIView):
       # ...
   
   class CompanyHistoryView(APIView):
       # ...
   
   class CountryHistoryView(APIView):
       # ...
   
   class DepartmentHistoryView(APIView):
       # ...
   
   class IndustryHistoryView(APIView):
       # ...
   
   class LocationHistoryView(APIView):
       # ...
   
   class ModelHistoryView(APIView):
       # ...
   
   class SiteHistoryView(APIView):
       # ...
   
   class ManufacturerHistoryView(APIView):
       # ...
   
   # Remove these URL patterns
   urlpatterns = [
       # ... other patterns ...
       # Remove these patterns:
       path('asset-categories/<uuid:category_id>/history/', AssetCategoryHistoryView.as_view()),
       path('companies/<uuid:company_id>/history/', CompanyHistoryView.as_view()),
       path('countries/<uuid:country_id>/history/', CountryHistoryView.as_view()),
       path('departments/<uuid:department_id>/history/', DepartmentHistoryView.as_view()),
       path('industries/<uuid:industry_id>/history/', IndustryHistoryView.as_view()),
       path('locations/<uuid:location_id>/history/', LocationHistoryView.as_view()),
       path('models/<uuid:model_id>/history/', ModelHistoryView.as_view()),
       path('sites/<uuid:site_id>/history/', SiteHistoryView.as_view()),
       path('manufacturers/<uuid:manufacturer_id>/history/', ManufacturerHistoryView.as_view()),
   ]
   ```

### Business Logic

1. Update the entity update services to remove history tracking:
   ```python
   # For example, update the company update service:
   def update_company(company_id, update_data, current_user, change_reason=None):
       # Retrieve current company data
       current_company = get_company_by_id(company_id)
       if not current_company:
           raise NotFoundError("Company not found")
       
       # Check for duplicate name if name is being changed
       if 'name' in update_data and update_data['name'] != current_company['name']:
           name = update_data['name']
           if db.exists('Company', {'name__iexact': name, 'companyId__ne': company_id}):
               raise ValidationError(f"Company with name '{name}' already exists")
       
       # Validate parent company if being changed
       if 'parentCompanyId' in update_data and update_data['parentCompanyId'] != current_company.get('parentCompanyId'):
           parent_company_id = update_data['parentCompanyId']
           
           # Cannot set self as parent
           if parent_company_id == company_id:
               raise ValidationError("Company cannot be its own parent")
           
           if parent_company_id:
               parent_company = db.get('Company', {'companyId': parent_company_id})
               if not parent_company:
                   raise ValidationError("Parent company not found")
               
               # Check for circular reference
               if is_circular_reference(company_id, parent_company_id, []):
                   raise ValidationError("Circular reference detected in company hierarchy")
       
       # Validate industry if being changed
       if 'industryId' in update_data and update_data['industryId'] != current_company.get('industryId'):
           industry_id = update_data['industryId']
           if industry_id:
               industry = db.get('Industry', {'industryId': industry_id})
               if not industry:
                   raise ValidationError("Industry not found")
       
       # Set audit fields
       update_data['updatedBy'] = current_user.id
       update_data['updatedAt'] = datetime.now()
       
       # Update company record
       db.update('Company', {'companyId': company_id}, update_data)
       
       # Return updated company
       return get_company_by_id(company_id)
   ```

2. Remove any imports or references to the change history models:
   ```python
   # Remove imports like:
   from .models import (
       AssetCategoryChangeHistory,
       CompanyChangeHistory,
       CountryChangeHistory,
       DepartmentChangeHistory,
       IndustryChangeHistory,
       LocationChangeHistory,
       ModelChangeHistory,
       SiteChangeHistory,
       ManufacturerChangeHistory,
   )
   ```

3. Update any serializers that reference the change history models:
   ```python
   # Remove serializers like:
   class AssetCategoryHistorySerializer(serializers.ModelSerializer):
       class Meta:
           model = AssetCategoryChangeHistory
           fields = ['historyId', 'fieldName', 'oldValue', 'newValue', 'changedAt', 'changedBy', 'changeReason']
   
   # And similar serializers for other change history models
   ```

## Frontend Tasks

### UI Components

1. Remove the following history components:
   - `AssetCategoryHistory` component
   - `CompanyHistory` component
   - `CountryHistory` component
   - `DepartmentHistory` component
   - `IndustryHistory` component
   - `LocationHistory` component
   - `ModelHistory` component
   - `SiteHistory` component
   - `ManufacturerHistory` component

2. Update detail components to remove history tabs:
   - Update `AssetCategoryDetail` to remove history tab
   - Update `CompanyDetail` to remove history tab
   - Update `CountryDetail` to remove history tab
   - Update `DepartmentDetail` to remove history tab
   - Update `IndustryDetail` to remove history tab
   - Update `LocationDetail` to remove history tab
   - Update `ModelDetail` to remove history tab
   - Update `SiteDetail` to remove history tab
   - Update `ManufacturerDetail` to remove history tab

3. Remove history-related UI elements:
   - Remove history buttons/links from list views
   - Remove history tabs from detail views
   - Remove change reason fields from edit forms

### API Integration

1. Remove the following API service functions:
   ```typescript
   // Remove these functions
   async function getAssetCategoryHistory(categoryId) {
     try {
       const response = await api.get(`/api/master/asset-categories/${categoryId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching asset category history:', error);
       throw error;
     }
   }
   
   async function getCompanyHistory(companyId) {
     try {
       const response = await api.get(`/api/master/companies/${companyId}/history`);
       return response.data;
     } catch (error) {
       console.error('Error fetching company history:', error);
       throw error;
     }
   }
   
   // ... similar functions for other entities
   ```

2. Update entity update functions to remove change reason parameter:
   ```typescript
   // Update these functions
   async function updateCompany(companyId, companyData) {
     try {
       // Remove change reason from companyData if it exists
       const { changeReason, ...data } = companyData;
       const response = await api.put(`/api/master/companies/${companyId}`, data);
       return response.data;
     } catch (error) {
       console.error('Error updating company:', error);
       throw error;
     }
   }
   
   // ... similar updates for other entity update functions
   ```

3. Remove history-related imports:
   ```typescript
   // Remove imports like:
   import { CompanyHistory } from '../components/companies/CompanyHistory';
   import { DepartmentHistory } from '../components/departments/DepartmentHistory';
   // ... and similar imports
   ```

### User Flows

1. Update entity detail pages to remove history tabs:
   ```typescript
   // For example, in CompanyDetail.tsx:
   const CompanyDetail = ({ companyId }) => {
     const [activeTab, setActiveTab] = useState('details');
     
     return (
       <div>
         <Tabs value={activeTab} onChange={(e, newValue) => setActiveTab(newValue)}>
           <Tab value="details" label="Details" />
           <Tab value="children" label="Child Companies" />
           {/* Remove the history tab */}
         </Tabs>
         
         {activeTab === 'details' && <CompanyDetailsTab company={company} />}
         {activeTab === 'children' && <CompanyChildrenTab companyId={companyId} />}
         {/* Remove the history tab content */}
       </div>
     );
   };
   ```

2. Update entity edit forms to remove change reason field:
   ```typescript
   // For example, in CompanyForm.tsx:
   const CompanyForm = ({ company, onSubmit }) => {
     // ... form state and validation logic
     
     return (
       <form onSubmit={handleSubmit}>
         <TextField
           label="Name"
           value={formData.name}
           onChange={(e) => setFormData({ ...formData, name: e.target.value })}
           required
         />
         {/* Other form fields */}
         
         {/* Remove the change reason field */}
         
         <Button type="submit">Save</Button>
         <Button onClick={onCancel}>Cancel</Button>
       </form>
     );
   };
   ```

## Dependencies & Assumptions

### Prerequisites
- Access to the database schema to create migration
- Understanding of all code that references the change history tables
- Ability to test the system thoroughly after changes

### Assumptions
- No external systems depend on the change history data
- The system will not require historical change tracking in the future
- If audit trail is needed, it will be implemented through a different mechanism
- Removing these tables will not affect the core functionality of the system

### Risks
- Data loss: All historical change data will be permanently deleted
- Potential for breaking changes if any code relies on these tables
- May need to update documentation that references change history functionality