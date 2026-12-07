# US-API-10-AssetCreate-Steps

## 🧾 Description

Implement a multi-step UI form for asset creation with data collection only in the **first three steps**. The remaining steps are placeholders but should visually remain to preserve the stepper experience. The final step should include a "Save" button that submits all collected data to the backend API.

---

## 📁 File Structure

- **Main UI Component**:  
  `frontend/src/pages/AssetManagement/AssetCreate/AssetCreate.tsx`

- **Step Components Folder**:  
  `frontend/src/pages/AssetManagement/AssetCreate/AddAssetSteps/`

---

## ✅ Step-wise Breakdown

### Step 1: Asset Details

📍 Fields:
- `asset_name`
- `asset_category`
- `asset_type`
- `asset_condition`
- `parent_asset`
- `asset_status`
- `images` (array of image UUIDs)

Validation:
- All fields are required except `parent_asset` and `images`.
- Use Yup for UUID validation on dropdown fields.

---

### Step 2: Purchase Details

📍 Fields:
- `purchase_value`
- `current_value`
- `expense`
- `expense_type`
- `expense_category`
- `purchase_date`

Validation:
- All fields required.
- Numbers must be positive. Use Yup `.number().positive().required()`
- Date must be valid and not in the future.

---

### Step 3: Location

📍 Fields:
- `location`
- `department`
- `assigned_to`
- `assigned_to_email`

Validation:
- All fields required.
- `assigned_to_email` must be a valid email.

---

### Step 4–6: Placeholder Steps

📍 Titles:
- Step 4: `Other Information`
- Step 5: `Integration`
- Step 6: `Documents`

⛔ No fields required at this time.  
🔁 Just include navigation buttons (Back / Next) and allow traversing between steps.

---

### Final Step (Step 6): Submission

- Button Text: **"Finish"** or **"Save"**
- On submit:
  - Gather values from Redux store.
  - Call API: `POST /api/v1/assets/`
  - On success: Reset state and optionally navigate to asset list or success screen.
  - On error: Show toast/snackbar with failure message.

---

## 🧠 State Management

- Use **Redux Toolkit** with a slice named `assetCreateSlice`.
- Each step updates part of the form state.
- Form state structure can mirror the backend payload.

```ts
interface AssetFormState {
  asset_name: string;
  asset_category: string;
  asset_type: string;
  asset_condition: string;
  parent_asset?: string;
  asset_status: string;
  images: string[];

  purchase_value: string;
  current_value: string;
  expense: string;
  expense_type: string;
  expense_category: string;
  purchase_date: string;

  location: string;
  department: string;
  assigned_to: string;
  assigned_to_email: string;

  // Placeholder values for future expansion
  far_reference?: string;
  eam_reference?: string;
  is_active?: boolean;
  documents?: string[];
  tag_ids?: string[];
}
```

---

## 🔒 Validation Rules Summary

- Use **Yup** schema per step.
- Validate UUIDs using `.uuid().required()`.
- Validate email with `.email().required()`.
- Use `.number().positive().required()` for numeric fields.

---

## 🧪 Acceptance Criteria

- User can move back and forth between steps.
- Form data persists during navigation.
- Validation shows on blur/submit.
- API is called only on the final "Save".
- Loader/spinner during save.
- All UI matches design style guide.

---

## 📌 Tags

`Stepper UI` `Redux` `Yup Validation` `Asset Management` `Asset Creation`
