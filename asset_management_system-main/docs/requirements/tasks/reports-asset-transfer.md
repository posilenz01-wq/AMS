# Asset Transfer Reports

This document outlines the specific tasks required to implement Reports for Asset Transfer
s
## Task Covered
- VAMSG-885: Asset Transfer Report Recreation (as per requirement) and Optimization


### Backend Task
For the report with report_type_id = "transfer_data" in asset_transfer_report_service.py file, write a query using ORM to fetch data from the AssetTransferRequest and AssetTransferRequestDetail models, along with all related master tables referenced through Foreign Keys. The query must return the following columns:
- Sno → id
- Asset Id → Assets_asset.id
- Asset Name → Assets_asset.asset_name
- Asset Category → categories_assetcategory.name
- Requestor → username from users_user via transfers_assettransferrequest.created_by_id
- Request Date → transfers_assettransferrequest.created_at
- Source Location → location name from master_location via transfers_assettransferrequestdetail.from_location_id
- Source Custodian → username from users_user via transfers_assettransferrequestdetail.current_custodian_id
- Destination Location → location name from master_location via transfers_assettransferrequestdetail.to_location_id
- Destination Custodian → username from users_user via transfers_assettransferrequestdetail.target_custodian_id
- Status During Transfer → status name from master_assetstatus via assets_asset.asset_status_id
- Comments → transfers_assettransferrequest.comments

- Also Please use Django Serializer to serializer data for the reports instead of building the scratch dict for AssetTransferReport 
