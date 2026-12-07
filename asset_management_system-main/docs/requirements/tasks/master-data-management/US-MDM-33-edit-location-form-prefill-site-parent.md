# US-MDM-33: Location Edit Form - Site and Parent Location Prefill

## Objective

Ensure that when editing an existing location:
- The `Site` dropdown should show the current site from the API response.
- The `Parent Location` dropdown should show the current parent location from the API response.
- All other fields should be prefilled correctly using the GET Location API.

---

## Reference API

- **GET Location by ID:**  
  `http://localhost:3000/api/v1/assets/locations/{location_id}`  
  Example:  
  `http://localhost:3000/api/v1/assets/locations/abf0ffec-06f6-41cd-ae9c-c9badbf14d9b/`

### Sample Response Extract:
```json
{"id":"abf0ffec-06f6-41cd-ae9c-c9badbf14d9b","name":"test","site":"33a79c51-76f3-4750-8624-e3fb78a0a0e0","site_detail":{"id":"33a79c51-76f3-4750-8624-e3fb78a0a0e0","name":"TestSite","company":"7b020e79-df64-4d08-ac12-8de0425a554a","company_detail":{"id":"7b020e79-df64-4d08-ac12-8de0425a554a","name":"Test Comp","description":"","industry":"f33194e9-5ef7-4a81-bb5a-adf27a34ef53","industry_detail":{"id":"f33194e9-5ef7-4a81-bb5a-adf27a34ef53","name":"Logistics Solutions","description":"","is_active":true,"created_at":"2025-05-26T11:57:59.216579Z","updated_at":"2025-05-26T11:57:59.216609Z"},"parent_company":null,"parent_company_detail":null,"is_active":true,"created_at":"2025-05-26T11:58:22.427473Z","updated_at":"2025-05-26T11:58:22.427499Z","child_count":0},"address_line1":"srsr","address_line2":"sadsad","city":"Mdu","zip_code":"625019","state":"a95a5c32-5687-48a5-bdf2-bd095c06f4e5","state_detail":{"id":"a95a5c32-5687-48a5-bdf2-bd095c06f4e5","name":"TamilNadu","code":"TN","country":"fd7af646-9e27-495e-aabe-be32d2822114","country_detail":{"id":"fd7af646-9e27-495e-aabe-be32d2822114","name":"India","code":"INR","is_active":true,"created_at":"2025-05-26T11:56:49.191524Z","updated_at":"2025-05-26T11:56:49.191711Z"},"is_active":true,"created_at":"2025-05-26T11:57:37.133430Z","updated_at":"2025-05-26T11:57:37.133452Z"},"country":"fd7af646-9e27-495e-aabe-be32d2822114","country_detail":{"id":"fd7af646-9e27-495e-aabe-be32d2822114","name":"India","code":"INR","is_active":true,"created_at":"2025-05-26T11:56:49.191524Z","updated_at":"2025-05-26T11:56:49.191711Z"},"is_active":true,"created_at":"2025-05-26T12:00:04.259793Z","updated_at":"2025-05-26T12:00:04.259824Z","location_count":4},"location_type":"Floor","description":"","parent_location":"e9e40210-7043-43f3-aeba-ac1700c24036","parent_location_detail":{"id":"e9e40210-7043-43f3-aeba-ac1700c24036","name":"test1","location_type":"Floor"},"location_hierarchy":"/e9e40210-7043-43f3-aeba-ac1700c24036/abf0ffec-06f6-41cd-ae9c-c9badbf14d9b/","is_active":true,"created_at":"2025-05-26T14:20:48.570500Z","updated_at":"2025-05-26T14:20:48.570525Z","child_count":0,"asset_count":0}
```

---

## Frontend File Location

```ts
/Users/machd/Documents/Developer/Projects/Agentic/asset_management_system/frontend/src/pages/LocationManagement/LocationEdit.tsx

/Users/machd/Documents/Developer/Projects/Agentic/asset_management_system/frontend/src/components/locations/LocationForm/LocationForm.tsx
```

---

## 🎯 Task Breakdown

### 1. Prefill Form with API Data
- [ ] Fetch location details on component mount using `useEffect`.
- [ ] Load full location object into form state via `react-hook-form` or equivalent.
- [ ] Ensure the following fields are correctly populated:
  - Location Name
  - Site (Dropdown – should reflect selected value from `site_detail`)
  - Parent Location (Dropdown – should reflect value from `parent_location_detail`)
  - Address fields (`address_line1`, `city`, `zip_code`, `state`, `country`)
  - Contact details
  - Description
  - Location Type

---

### 2. 🔄 Redux State Management Enhancements

#### Site Dropdown
- [ ] Ensure Redux slice is used to fetch and store site list (e.g., `siteSlice.ts`)
- [ ] On component mount, dispatch action to load site list (if not already loaded)
- [ ] Populate dropdown with data from Redux store
- [ ] Pre-select current site based on `site_detail.id` from API response

#### Parent Location Dropdown
- [ ] Ensure Redux slice is used to fetch and store locations (e.g., `locationSlice.ts`)
- [ ] On component mount, dispatch action to load location list
- [ ] Populate dropdown with data from Redux store
- [ ] Pre-select current parent location based on `parent_location_detail.id` from API response

#### Optional:
- [ ] Add loading and error state handling via Redux
- [ ] Memoize selector to avoid unnecessary re-renders
- [ ] Log Redux actions for debugging (use `redux-logger` or custom middleware)

---

## 🧪 Testing

### Unit
- [ ] Ensure dropdowns show selected values when form is initialized
- [ ] Mock Redux store and test dropdown population

### Integration
- [ ] Test edit flow end-to-end with pre-filled form values
- [ ] Validate correct pre-selection logic for site and parent location

---

## 🔚 Routing and Component Path

- File Path: `frontend/src/pages/LocationManagement/LocationEdit.tsx`
- Component: `LocationForm.tsx` or reused `LocationCreate.tsx` with mode prop
- Route: `/locations/:id/edit`

