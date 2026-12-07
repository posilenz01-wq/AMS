# =============================================================================
# DEPRECATED
# This file contains old per-report-type report type configuration that has been superseded by
# the new generic table-config-based report framework.
#
# New implementation references:
#   - apps/table_config/configs/reports.py      (Table Config definitions per report type)
#   - apps/reporting/api/generic_views.py        (GenericReportDataView, GenericReportExportView)
#   - apps/reporting/generic_tasks.py            (generic_report_export_task)
#   - apps/reporting/report_registry.py          (ReportConfig registry)
#   - apps/reporting/services/data_mapper.py     (Generic data mapping for exports)
#
# This file is kept for reference only. Do NOT use in production.
# =============================================================================
# """
# Configuration for asset disposal reports.
# """
#
# from typing import Dict, List, Any
#
#
# class ReportType:
#     """
#     Class representing a report type.
#     """
#     def __init__(
#         self,
#         id: str,
#         name: str,
#         description: str,
#         category: str,
#         chart_type: str,
#         fields: List[str],
#         query_template: str|None = None,
#     ):
#         self.id = id
#         self.name = name
#         self.description = description
#         self.category = category
#         self.chart_type = chart_type
#         self.fields = fields
#         self.query_template = query_template
#
#     def to_dict(self) -> Dict[str, Any]:
#         """
#         Convert the report type to a dictionary.
#
#         Returns:
#             Dict[str, Any]: The report type as a dictionary.
#         """
#         return {
#             "id": self.id,
#             "name": self.name,
#             "description": self.description,
#             "category": self.category,
#             "chart_type": self.chart_type,
#             "fields": self.fields,
#         }
#
#
# def get_report_types(reports) -> List[Dict[str, Any]]:
#     """
#     Get all asset disposal report types.
#
#     Returns:
#         List[Dict[str, Any]]: A list of report types as dictionaries.
#     """
#     return [report_type.to_dict() for report_type in reports]
#
#
# def get_report_type(reports, report_type_id: str) -> Any|None:
#     """
#     Get an asset disposal report type by ID.
#
#     Args:
#         report_type_id: The ID of the report type to get.
#
#     Returns:
#         Any|None: The report type object or None if not found.
#     """
#     for report_type in reports:
#         if report_type.id == report_type_id:
#             return report_type
#     return None
#
#
# def get_report_query_template(reports, report_type_id: str) -> str|None:
#     """
#     Get the query template for an asset disposal report type.
#
#     Args:
#         report_type_id: The ID of the report type to get the query template for.
#
#     Returns:
#         str|None: The query template.
#     """
#     for report_type in reports:
#         if report_type.id == report_type_id:
#             return report_type.query_template
#     return None
#
#
# # Define asset disposal report types
# ASSET_DISPOSAL_REPORT_TYPES = [
#     ReportType(
#     id="disposal_data",
#     name="Asset Disposal Report",
#     description="List of all asset disposals in the system",
#     category="asset_disposal",
#     chart_type="table",
#     fields=[
#         'sno',
#         'asset_tag',
#         'asset_name',
#         'asset_category',
#         'asset_location',
#         'asset_department',
#         'disposal_requestor',
#         'purchase_value',
#         'sold_value',
#         'accumulative_depreciation_value',
#         'difference',
#         'date_of_disposal',
#         'comments'
#         ]
#     ),
# ]
#
# # Define asset live report types
# ASSET_LIVE_REPORT_TYPES = [
#     ReportType(
#         id="live_assets",
#         name="Live Assets Report",
#         description="List of all live assets in the system",
#         category="asset_live",
#         chart_type="table",
#         fields=[
#             "asset_tag",
#             "asset_name",
#             "asset_description",
#             "asset_category",
#             "asset_department",
#             "asset_location",
#             "parent_asset_id",
#             "parent_asset_name",
#             "asset_status",
#             "manufacturer",
#             "model",
#             "custodian",
#             "creation_date",
#             "created_by"
#         ],
#     ),
# ]
#
# # Define asset tagging report types
# ASSET_TAGGING_REPORT_TYPES = [
#     ReportType(
#         id="asset_tagging",
#         name="Asset Tagging Report",
#         description="List of all tagged assets in the system",
#         category="asset_tagging",
#         chart_type="table",
#         fields=[
#             "asset_tag",
#             "asset_name",
#             "asset_description",
#             "asset_category",
#             "asset_location",
#             "rfid_epc_id",
#             "creation_date",
#             "created_by"
#         ],
#     ),
# ]
#
# # Define asset transfer report types
# ASSET_TRANSFER_REPORT_TYPES = [
#     ReportType(
#         id="transfer_data",
#         name="Asset Transfer Report",
#         description="List of all asset transfers in the system",
#         category="asset_transfer",
#         chart_type="table",
#         fields=[
#             "id",
#             "asset_tag",
#             "asset_name",
#             "asset_category",
#             "requestor",
#             "request_date",
#             "source_location",
#             "source_custodian",
#             'source_department',
#             "destination_location",
#             "destination_custodian",
#             'destination_department',
#             "status_during_transfer",
#             "comments"
#         ]
#     ),
# ]
#
# # Define asset live report types
# ASSET_UTILIZATION_REPORT_TYPES = [
#     ReportType(
#         id="asset_utilization",
#         name="Asset Utilization Report",
#         description="Report showing asset utilization metrics based on status history",
#         category="asset_utilization",
#         chart_type="table",
#         fields=[
#             "asset_id",
#             "asset_name",
#             "asset_description",
#             "asset_category",
#             "asset_location",
#             "asset_department",
#             "creation_date",
#             "utilization_percentage"
#         ],
#     ),
# ]
#
# # Define asset valuation report types
# ASSET_VALUATION_REPORT_TYPES = [
#     ReportType(
#         id="asset_valuation",
#         name="Asset Valuation Report",
#         description="List of all valuation assets in the system",
#         category="asset_valuation",
#         chart_type="table",
#         fields=[
#             "asset_tag",
#             "asset_name",
#             "asset_description",
#             "asset_category",
#             "asset_location",
#             "asset_valuation",
#             "creation_date",
#             "created_by"
#         ],
#     ),
# ]
#
#
# ACTIVITY_COST_REPORT_TYPES = [
#     ReportType(
#         id="activity_cost_report",
#         name="Activity Cost Report",
#         description="Report showing costs incurred at activity level",
#         category="activity_cost",
#         chart_type="table",
#         fields=[
#             "schedule_id",
#             "schedule_name",
#             "activity_id",
#             "activity_type",
#             "asset_id",
#             "asset_name",
#             "date_of_completion",
#             "total_cost",
#         ],
#     ),
# ]
#
#
# ACTIVITY_SLA_REPORT_TYPES = [
#     ReportType(
#         id="activity_sla_report",
#         name="Activity SLA Report",
#         description="Report showing SLA compliance at activity level",
#         category="activity_sla",
#         chart_type="table",
#         fields=[
#             "schedule_id",
#             "schedule_name",
#             "activity_id",
#             "asset_id",
#             "asset_name",
#             "activity_type",
#             "due_date",
#             "executed_on",
#             "sla_compliance",
#         ],
#     ),
# ]
#
#
# AUDIT_REPORT_TYPES = [
#     ReportType(
#         id="audit_asset_report",
#         name="Audit Asset Report",
#         description="Report showing all assets under audit requests including extra assets captured during audit",
#         category="audit_asset",
#         chart_type="table",
#         fields=[
#             "audit_id",
#             "audit_name",
#             "audit_type",
#             "audited_by",
#             "audited_date_start",
#             "audited_date_end",
#             "asset_code",
#             "asset_name",
#             "category_id",
#             "location_id",
#             "outcome",
#         ],
#     ),
#     ReportType(
#         id="audit_request_report",
#         name="Audit Request Report",
#         description="Report showing the outcome of audit requests as a whole",
#         category="audit_request",
#         chart_type="table",
#         fields=[
#             "audit_id",
#             "audit_name",
#             "audit_type",
#             "audit_user",
#             "reverifier",
#             "outcome",
#             "start_date",
#             "end_date",
#         ],
#     ),
# ]
