# US-API-07: Map Asset List API Fields to UI Table

## Status
Ready for Frontend Development task

## Goal
Replace dummy values in the existing Asset List Table UI(/src/pages/AssetManagement/AssetList/AssetList.tsx) with live data from the Asset List API. Ensure that the mapping retains the same structure, style guide, and CSS already applied in the current implementation.

## Description
The current asset list screen displays hardcoded dummy data. This task is to connect the list view with live data from the following API endpoint:

**API Endpoint:**  
`GET http://ams.tunnel.myfount.ai:8000/api/v1/assets/`

The frontend should map all relevant fields from the API response while maintaining the existing table structure and styling conventions.

## Acceptance Criteria

- Connect list view to `GET /api/v1/assets/` API.
- Ensure the list loads live data without altering layout or styling.
- Replace dummy values with the following mapped fields from the API:
  - `asset_tag`
  - `asset_name`
  - `description`
  - `asset_category_detail.name`
  - `manufacturer_detail.name`
  - `model_detail.name`
  - `serial_number`
  - `purchase_value`
  - `current_value`
  - `expense_type_detail.name`
  - `expense_category_detail.name`
  - `purchase_date`
  - `location_detail.name`
  - `department_detail.name`
  - `assigned_to_detail.name`
  - `total_expense`
- Gracefully handle `null` or missing data without crashing the UI.
- Ensure all fields are rendered using the current CSS classes and table structure already in use.
- No changes to layout, column headers, or additional styling.

## API Sample Response Reference

```json
{"count":1,"next":null,"previous":null,"results":[{"id":"714dfa87-0c81-4ea6-9f2b-cf58bcca86ef","asset_tag":"laptop","asset_name":"NR006-Laptop","description":"string","asset_type":null,"asset_type_detail":null,"asset_category":"a420fe07-421e-406f-9e4a-993a6a2b6b6f","asset_category_detail":{"id":"a420fe07-421e-406f-9e4a-993a6a2b6b6f","name":"Laptops"},"asset_status":null,"asset_status_detail":null,"asset_condition":null,"asset_condition_detail":null,"parent_asset":null,"parent_asset_detail":null,"manufacturer":"b38ae267-c34a-4099-aa8a-b94966e053a4","manufacturer_detail":{"id":"b38ae267-c34a-4099-aa8a-b94966e053a4","name":"DELL"},"model":"7be6e059-28f9-4a54-944c-7aacab787092","model_detail":{"id":"7be6e059-28f9-4a54-944c-7aacab787092","name":"Latitude 4950"},"serial_number":"123456","purchase_value":"123456.00","current_value":"122233.00","expense":null,"expense_type":"97deaa11-8ac1-48bd-9989-943b8910ab0f","expense_type_detail":{"id":"97deaa11-8ac1-48bd-9989-943b8910ab0f","name":"CAPEX"},"expense_category":"7f74c75f-9f2c-4f17-ba1d-eb98352a95dc","expense_category_detail":{"id":"7f74c75f-9f2c-4f17-ba1d-eb98352a95dc","name":"Services"},"purchase_date":"2025-06-03","location":"d5e3cd42-0623-407c-8880-c3401df37ba9","location_detail":{"id":"d5e3cd42-0623-407c-8880-c3401df37ba9","name":"Meeting Room 1"},"department":"75002f61-590b-4972-86e9-2231ab610f1c","department_detail":{"id":"75002f61-590b-4972-86e9-2231ab610f1c","name":"Agentic AI"},"assigned_to":"3927efb0-1668-4881-a442-bc4aa248ed63","assigned_to_detail":{"id":"3927efb0-1668-4881-a442-bc4aa248ed63","name":"Admin User","email":"admin@example.com"},"assigned_to_email":"admin@example.com","documents":[],"images":[],"tags":[],"total_expense":123456,"far_reference":null,"eam_reference":null,"is_active":true,"created_at":"2025-06-03T07:12:52.237115Z","updated_at":"2025-06-03T07:12:52.237128Z"}]}
```

## Notes for Roo Code Agent

- Use only the `.name` property from any nested `*_detail` fields.
- The frontend is already wired with dummy rows; replace only data bindings.
- All current CSS/structure must remain untouched.
- Support pagination or data limits if API response includes more entries.
- Ensure loading state and error handling are intact.

## Dependencies

- Asset List Table UI must be present and functioning.
- Endpoint must return valid data (check backend availability).

## Priority
High
