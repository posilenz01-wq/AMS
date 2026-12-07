<!-- ### Frontend Tasks

## Floor plan tasks

- Analyze in detail how the Site List page is displayed, and apply the same structure to the Floorplan List page with pagination. Replace the 'Create New Site' button with 'Upload Floor Plan', keeping the upload functionality unchanged. Ensure the Floorplan List page includes a floorplan search bar with no functionality changes, and that the Actions section consists of Edit, View and Delete options which redirects to its appropriate pages. where the API integrated for this list page is : http://localhost:8000/api/v1/floor-plans/list/?page=1&limit=12&ordering=-created_at whose response is as follows with pagination:

{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "7abbce46-6728-4efb-8b9f-f7546e9271a5",
      "name": "Office_desk_1_edited",
      "description": "PNG cubical floor plan upload testing",
      "file_name": "Office_desk_1_edited.png",
      "file_size_mb": 2.72,
      "file_format": "image",
      "mime_type": "image/png",
      "width": 2133,
      "height": 1200,
      "location": "1e5cb1c7-ab63-415c-80d8-7e32565ad5dd",
      "location_name": "test location",
      "preview_url": "/api/v1/floor-plans/7abbce46-6728-4efb-8b9f-f7546e9271a5/preview?size=thumbnail",
      "is_active": true,
      "created_at": "2026-01-30T07:58:13.784547Z",
      "created_by_name": "NR Admin"
    },
    {
      "id": "31d7331a-9265-4b38-a60b-37652bbdd516",
      "name": "fp1236-1427",
      "description": "testing PDF file upload and building plan v",
      "file_name": "fp1236-1427.pdf",
      "file_size_mb": 0.54,
      "file_format": "pdf",
      "mime_type": "application/pdf",
      "width": 810,
      "height": 1012,
      "location": "b593e61f-eb8d-4bf8-871f-2abcc39b906d",
      "location_name": "Metha Nagar",
      "preview_url": "/api/v1/floor-plans/31d7331a-9265-4b38-a60b-37652bbdd516/preview?size=thumbnail",
      "is_active": true,
      "created_at": "2026-01-30T07:50:26.100659Z",
      "created_by_name": "NR Admin"
    },
    {
      "id": "8be430d3-d57f-4721-815a-93630d64114a",
      "name": "MCESD_WMM_OWW_Sample Floor Plan_10.25_202601151228297249",
      "description": "",
      "file_name": "Floor_Plan_2.jpg",
      "file_size_mb": 0.14,
      "file_format": "image",
      "mime_type": "image/jpeg",
      "width": 1554,
      "height": 1254,
      "location": "465f745c-5b01-4fcc-ac1e-450d597ec336",
      "location_name": "B Guidy - West -00344",
      "preview_url": "/api/v1/floor-plans/8be430d3-d57f-4721-815a-93630d64114a/preview?size=thumbnail",
      "is_active": true,
      "created_at": "2026-01-30T07:02:36.579502Z",
      "created_by_name": "NR Admin"
    }
  ]
}

- In the floor plan view page, display the respective fields from database schema floor plan table in the following order, with the floor plan name as the header, consistent with the Site view page under the Master menu:
- Name
- Description
- File name
- File size
- File format
- MIME type
- Width
- Height
- Metadata
- Associated location name
- Status (Active or Inactive)
- Created by (username)
- Created date
- Updated date
- Updated by (username)
- Preview of the file with a download optio

- In the edit page, display the floor plan fields: name, description, associated location (selected from the dropdown values shown in the upload floor plan page), and status (Active or Inactive using a checkbox similar to the Site edit page). Populate the associated field data from the respective floor plan table 

 ## Floorplan repair tasks

- remove breadcrum in floor plan list 
-  -->




