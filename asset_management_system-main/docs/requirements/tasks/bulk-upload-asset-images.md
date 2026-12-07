# Asset Images Bulk Upload

This document outlines the specific tasks required to implement Bulk Upload feature for Asset Images

## Task Covered
- VAMSG-873: FE- Asset Image Bulk Upload

### Frontend Tasks

- Add the Menu "Asset Images" under 'Bulk Upload' after 'Assets'

- View Screen Layout & Component are same as 'Bulk Upload' -> 'assets' page for this new menu added .

- Download Template Button not needed.

- On click of "Asset Images" menu, get data from API "http://localhost:8000/api/v1/bulk-uploads/uploads/?entity_type=asset_images" where entity_type param is "asset_images"

- Asset Images page contained "Upload" button same as 'Bulk upload' -> 'assets' 

- on click of Upload button, it must allow to upload a Zip file rather than .xls or .csv files etc (Exclusively only for Asset images) and on hit of submit button it must call API "<base_url>/api/v1/bulk-uploads/generic-entity-file-upload/" with body as form-data includes following keys and values: 

1) file as key ( with file type)  and value contains uploaded zip file 

2) upload_type as key (with test type) and value set to 'asset_images' 

 
