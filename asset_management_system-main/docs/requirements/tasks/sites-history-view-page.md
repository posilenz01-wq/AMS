# Sites History View Page

This document outlines the specific tasks required to Implement the View History Page for Sites
## Task Covered
- VAMSG-416: FE- Implement the View History Page for Sites

### Frontend Tasks

- Show history data in view page in separate section right after view details for that respective Site by fetching data from API endpoint: http://<base_url>/api/v1//master/sites/history?id=<site_id> and the example response is as below:
    [
        {
            "id": "bad8e65f-ae44-42f9-9bf5-658fab1f3eee",
            "history_id": "3",
            "history_date": "2026-01-19T09:16:43.484872Z",
            "history_type": "~",
            "changed_by": {
                "id": "f3edfb4a-8202-4b32-9452-ce731bda7a66",
                "username": "nr.admin@yopmail.com",
                "name": "NR Admin"
            },
            "change_reason": null,
            "field_changes": [
                {
                    "field_name": "city",
                    "field_label": null,
                    "old_value": "Beverly Hills",
                    "new_value": "Beverly Hillss"
                }
            ]
        },
        {
            "id": "bad8e65f-ae44-42f9-9bf5-658fab1f3eee",
            "history_id": "2",
            "history_date": "2026-01-07T13:39:43.245135Z",
            "history_type": "~",
            "changed_by": {
                "id": "f3edfb4a-8202-4b32-9452-ce731bda7a66",
                "username": "nr.admin@yopmail.com",
                "name": "NR Admin"
            },
            "change_reason": null,
            "field_changes": []
        },
        {
            "id": "93c819b7-9250-425f-980b-8578a1071545",
            "history_id": "1",
            "history_date": "2025-12-15T12:21:57.882283Z",
            "history_type": "~",
            "changed_by": {
                "id": "f3edfb4a-8202-4b32-9452-ce731bda7a66",
                "username": "nr.admin@yopmail.com",
                "name": "NR Admin"
            },
            "change_reason": null,
            "field_changes": []
        }
    ]

- Show history data in table view with fields "field name", "old value", "new value", "changed by" (from response changed_by->username), "change reason" and "date" (history_date from response) from the response where history_type='~'

- Show history data in appropriate Site View page with pagination similar to List page 

<!-- -Todo List
-------------
Add Site history types to asset.types.ts
Add Site history API endpoint to ApiUrls.ts
Create Site history service function in assetService.ts
Create SiteHistory component
Integrate SiteHistory component into appropriate Site view page -->
