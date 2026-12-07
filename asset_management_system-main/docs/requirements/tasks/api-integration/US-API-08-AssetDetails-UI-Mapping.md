
# US-API-08 Asset Details UI Mapping

**API Endpoint**:  
`GET http://ams.tunnel.myfount.ai:8000/api/v1/assets/{asset_id}`

## API Sample Response Reference

```json
{"id":"714dfa87-0c81-4ea6-9f2b-cf58bcca86ef","asset_tag":"laptop","asset_name":"NR006-Laptop","description":"string","asset_type":null,"asset_type_detail":null,"asset_category":"a420fe07-421e-406f-9e4a-993a6a2b6b6f","asset_category_detail":{"id":"a420fe07-421e-406f-9e4a-993a6a2b6b6f","name":"Laptops"},"asset_status":null,"asset_status_detail":null,"asset_condition":null,"asset_condition_detail":null,"parent_asset":null,"parent_asset_detail":null,"manufacturer":"b38ae267-c34a-4099-aa8a-b94966e053a4","manufacturer_detail":{"id":"b38ae267-c34a-4099-aa8a-b94966e053a4","name":"DELL"},"model":"7be6e059-28f9-4a54-944c-7aacab787092","model_detail":{"id":"7be6e059-28f9-4a54-944c-7aacab787092","name":"Latitude 4950"},"serial_number":"123456","purchase_value":"123456.00","current_value":"122233.00","expense":null,"expense_type":"97deaa11-8ac1-48bd-9989-943b8910ab0f","expense_type_detail":{"id":"97deaa11-8ac1-48bd-9989-943b8910ab0f","name":"CAPEX"},"expense_category":"7f74c75f-9f2c-4f17-ba1d-eb98352a95dc","expense_category_detail":{"id":"7f74c75f-9f2c-4f17-ba1d-eb98352a95dc","name":"Services"},"purchase_date":"2025-06-03","location":"d5e3cd42-0623-407c-8880-c3401df37ba9","location_detail":{"id":"d5e3cd42-0623-407c-8880-c3401df37ba9","name":"Meeting Room 1"},"department":"75002f61-590b-4972-86e9-2231ab610f1c","department_detail":{"id":"75002f61-590b-4972-86e9-2231ab610f1c","name":"Agentic AI"},"assigned_to":"3927efb0-1668-4881-a442-bc4aa248ed63","assigned_to_detail":{"id":"3927efb0-1668-4881-a442-bc4aa248ed63","name":"Admin User","email":"admin@example.com"},"assigned_to_email":"admin@example.com","documents":[],"images":[],"tags":[],"total_expense":123456,"far_reference":null,"eam_reference":null,"is_active":true,"created_at":"2025-06-03T07:12:52.237115Z","updated_at":"2025-06-03T07:12:52.237128Z"}
```

**File Path**:  
`frontend/src/pages/AssetManagement/AssetDetails/AssetDetails.tsx`

---

## 🖥️ Basic Asset Info

| UI Label         | API Key            | Notes                                 |
|------------------|--------------------|----------------------------------------|
| Asset Tag        | `asset_tag`        | e.g., `"laptop"`                       |
| Asset Name       | `asset_name`       | e.g., `"NR006-Laptop"`                 |
| Description      | `description`      | e.g., `"string"`                       |
| Serial Number    | `serial_number`    | e.g., `"123456"`                       |
| Is Active        | `is_active`        | Boolean                                |
| Created At       | `created_at`       | ISO date                               |
| Updated At       | `updated_at`       | ISO date                               |

---

## 🗂️ Asset Classification

| UI Label              | API Key                  | Notes                          |
|-----------------------|--------------------------|---------------------------------|
| Asset Type            | `asset_type_detail.name` | Currently `null` in response    |
| Asset Category        | `asset_category_detail.name` | e.g., `"Laptops"`           |
| Asset Status          | `asset_status_detail.name` | Currently `null` in response  |
| Asset Condition       | `asset_condition_detail.name` | Currently `null` in response |

---

## 🏢 Location & Assignment

| UI Label          | API Key                        | Notes                       |
|-------------------|--------------------------------|------------------------------|
| Location          | `location_detail.name`         | e.g., `"Meeting Room 1"`     |
| Department        | `department_detail.name`       | e.g., `"Agentic AI"`         |
| Assigned To       | `assigned_to_detail.name`      | e.g., `"Admin User"`         |
| Assigned To Email | `assigned_to_detail.email`     | or `assigned_to_email`       |

---

## 🏭 Manufacturer & Model

| UI Label      | API Key                 | Notes                      |
|---------------|-------------------------|-----------------------------|
| Manufacturer  | `manufacturer_detail.name` | e.g., `"DELL"`            |
| Model         | `model_detail.name`     | e.g., `"Latitude 4950"`     |

---

## 💰 Financials

| UI Label              | API Key                        | Notes                             |
|-----------------------|--------------------------------|------------------------------------|
| Purchase Value        | `purchase_value`               | e.g., `"123456.00"`                |
| Current Value         | `current_value`                | e.g., `"122233.00"`                |
| Total Expense         | `total_expense`                | e.g., `123456`                     |
| Expense Type          | `expense_type_detail.name`     | e.g., `"CAPEX"`                    |
| Expense Category      | `expense_category_detail.name` | e.g., `"Services"`                 |

---

## 🛍️ Purchase Info

| UI Label                 | API Key            | Notes                            |
|--------------------------|--------------------|----------------------------------|
| Purchase Date            | `purchase_date`    | e.g., `"2025-06-03"`             |

---

## 🔗 Relations (Parent, EAM, FAR)

| UI Label             | API Key            | Notes                            |
|----------------------|--------------------|----------------------------------|
| Parent Asset         | `parent_asset_detail.name` | `null` currently              |
| EAM Reference        | `eam_reference`    | Currently `null`                 |
| FAR Reference        | `far_reference`    | Currently `null`                 |

---

## 📎 Attachments

| UI Label    | API Key     | Notes                      |
|-------------|-------------|-----------------------------|
| Documents   | `documents` | Currently an empty array    |
| Images      | `images`    | Currently an empty array    |

---

## 🏷️ Tags

| UI Label | API Key | Notes                      |
|----------|---------|-----------------------------|
| Tags     | `tags`  | Currently an empty array    |

---

## 🔧 Notes

- Values like `asset_type`, `asset_status`, and `asset_condition` are `null` — ensure UI handles null safely.
- `assigned_to_detail.email` is preferred over `assigned_to_email` when available.

---

## ✅ UI Integration Checklist

- [ ] Replace hardcoded or placeholder values with mapped API keys above.
- [ ] Use conditional rendering for any nullable values (like status, type, etc.).
- [ ] Confirm data formatting (e.g., currency, date).
- [ ] Ensure mappings reflect UI section layout in `AssetDetails.tsx`.
- [ ] Keep the dummy elements/value of that api response is empty.

