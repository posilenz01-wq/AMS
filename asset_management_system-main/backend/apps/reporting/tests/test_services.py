"""
Tests for the reporting services.

Removed: AssetTransferReportService (apps/reporting/services/asset_transfer_report_service.py)
no longer exists, and DataAggregationService (apps/reporting/services/data_aggregation_service.py)
is fully commented out there - both were superseded by the generic table-config-based report
framework (apps/table_config/configs/reports.py, apps/reporting/api/generic_views.py,
apps/reporting/generic_tasks.py, apps/reporting/report_registry.py, apps/reporting/services/data_mapper.py).
"""
