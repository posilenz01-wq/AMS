# Suppliers History View Page

This document outlines the specific tasks required to Implement the View History Page for Suppliers
## Task Covered
- VAMSG-856: FE- Implement the View History Page for Suppliers

### Frontend Tasks

- Show history data in view page in separate section right after view details for that respective supplier by fetching data from API endpoint: http://<base_url>/api/v1/suppliers/suppliers/history?id=<supplier_id> and the example response is as below:
    [
        {
            "id": "2",
            "history_date": "2026-01-07T13:35:14.670345Z",
            "history_type": "~",
            "changed_by": {
                "id": "f3edfb4a-8202-4b32-9452-ce731bda7a66",
                "username": "nr.admin@yopmail.com",
                "name": "NR Admin"
            },
            "change_reason": "update data",
            "field_changes": [
                {
                    "field_name": "comments",
                    "field_label": null,
                    "old_value": "comments",
                    "new_value": "New comments"
                }
            ]
        },
        {
            "id": "1",
            "history_date": "2026-01-07T13:31:24.716653Z",
            "history_type": "~",
            "changed_by": {
                "id": "f3edfb4a-8202-4b32-9452-ce731bda7a66",
                "username": "nr.admin@yopmail.com",
                "name": "NR Admin"
            },
            "change_reason": "adding comments ",
            "field_changes": []
        }
    ]

- Show history data in table view with fields "field name", "old value", "new value", "changed by" (from response changed_by->username), "change reason" and "date" (history_date from response) from the response where history_type='~'

- Show history data in appropriate Supplier View page with pagination similar to List page 

<!-- -Todo List
-------------
Add supplier history types to asset.types.ts
Add supplier history API endpoint to ApiUrls.ts
Create supplier history service function in assetService.ts
Create SupplierHistory component
Integrate SupplierHistory component into appropriate supplier view page -->
