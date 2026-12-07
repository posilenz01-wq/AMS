# Asset Disposal Reports

This document outlines the specific tasks required to implement Reports for Asset Disposals
## Task Covered
- VAMSG-886: Asset Disposal Report Recreation (as per requirement) and Optimization


### Backend Task
For the report with report_type_id = "disposal_data" in asset_disposal_report_service.py file, write a query using ORM to fetch data from the disposals_assetdisposalrequest and disposals_assetdisposalrequestdetail tables, along with all related master tables referenced through Foreign Keys. The query must return the following columns:
- Sno → id
- Asset Id → Assets_asset.id
- Asset Name → Assets_asset.asset_name
- Asset Category → categories_assetcategory.name
- Disposal Requestor → username from users_user via disposals_assetdisposalrequest.created_by_id
- Purchase Value → purchase_value from assets_asset via disposals_assetdisposalrequestdetail.asset_id
- Sold Value → disposals_assetdisposalrequestdetail.sold_value
- Accumulative Depreciation Value -> disposals_assetdisposalrequestdetail.calculated_depreciation_value
- Difference -> disposals_assetdisposalrequestdetail.calculated_depreciation_value - disposals_assetdisposalrequestdetail.sold_value
- Date of Disposal → disposals_assetdisposalrequestdetail.disposal_dt
- Comments → disposals_assetdisposalrequestdetail.comments

- Also Please use Django Serializer to serializer data for the reports instead of building the scratch dict
- And if respective filter values are passed from UI filter the report data based on location and department for asset
