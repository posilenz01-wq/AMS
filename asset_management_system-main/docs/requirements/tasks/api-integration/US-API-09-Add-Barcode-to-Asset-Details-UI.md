
# US-API-09 Add-Barcode-to-Asset-Details-UI.md
## Description

Add a barcode to the **Asset Details** screen that represents the asset's `id` using the existing barcode rendering logic.

---

## Location

`frontend/src/pages/AssetManagement/AssetDetails/AssetDetails.tsx`

---

## Requirements

1. **Component Placement**

   - Insert the barcode component in the same section where the asset name (`asset_id`) and asset tag (`asset_tag`) are shown.
   - The barcode should be **right-aligned**, displayed beside the asset tag and name, similar to the sample UI.

2. **Barcode Value**

   - Use the asset's `id` property from the API response as the barcode value.

3. **Barcode Component**

   - Reuse the barcode rendering logic from:

     `frontend/src/pages/BarcodeExamples/BarcodeExamplesPage.tsx`

   - The barcode should be in the same format used there (preferably `CODE128`).

4. **Styling**

   - The asset tag and name should be on the left side.
   - The barcode should appear right-aligned next to the text.
   - Ensure consistent padding, spacing, and alignment with existing UI.

## Sample Integration Snippet (for reference)

```tsx
import { Barcode, QRCode } from '../../components/barcodes';

 <Paper elevation={1} sx={{ p: 2, display: 'flex', justifyContent: 'center' }}>
                    <Barcode
                      value={barcodeValue}
                      format={barcodeFormat}
                      width={barcodeWidth}
                      height={barcodeHeight}
                      displayValue={barcodeDisplayValue}
                    />
                  </Paper>