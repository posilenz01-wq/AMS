"""
Configuration for the reporting app.
"""

from typing import Dict, List, Any


class ReportCategory:
    """
    Class representing a report category.
    """
    def __init__(self, id: str, name: str, description: str, icon: str):
        self.id = id
        self.name = name
        self.description = description
        self.icon = icon

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the category to a dictionary.

        Returns:
            Dict[str, Any]: The category as a dictionary.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "icon": self.icon,
        }


# Define report categories
REPORT_CATEGORIES = [
    ReportCategory(
        id="report_asset_live",
        name="Asset Live Report",
        description="Reports showing all live assets in the system with detailed information",
        icon="inventory",
    ),
    ReportCategory(
        id="report_asset_transfer",
        name="Asset Transfer Report",
        description="Reports related to asset transfers between locations, departments, and users",
        icon="transfer",
    ),
    ReportCategory(
        id="report_asset_disposal",
        name="Asset Disposal Report",
        description="Reports related to asset disposals and write-offs",
        icon="delete",
    ),
    ReportCategory(
        id="report_asset_utilization",
        name="Asset Utilization Report",
        description="Report showing asset utilization metrics based on status history",
        icon="assessment",
    ),
    ReportCategory(
        id="report_asset_valuation",
        name="Asset Valuation Report",
        description="Report showing asset valuation and depreciation details",
        icon="monetization_on",
    ),
    ReportCategory(
        id="report_asset_tagging",
        name="Asset Tagging Report",
        description="Report showing asset tagging details including RFID EPC IDs",
        icon="assessment",
    ),
    ReportCategory(
        id="report_audit_asset_v1",
        name="Audit Asset Report",
        description="Report showing all assets under audit requests including extra assets captured during audit",
        icon="assignment",
    ),
    ReportCategory(
        id="report_audit_request",
        name="Audit Request Report",
        description="Report showing all audit requests and their statuses",
        icon="assignment",
    ),
    ReportCategory(
        id="report_activity_cost",
        name="Activity Cost Report",
        description="Report showing costs incurred at activity level with schedule and asset details",
        icon="monetization_on",
    ),
    ReportCategory(
        id="report_activity_sla",
        name="Activity SLA Compliance Report",
        description="Report showing SLA compliance for activities based on scheduled end dates and execution dates",
        icon="schedule",
    ),
    ReportCategory(
        id="report_asset_location_mismatch",
        name="Asset Location Mismatch Report",
        description="Report showing assets scanned at a location that does not match their expected location",
        icon="location_mismatch",
    ),
    ReportCategory(
        id="report_reader_wise_asset",
        name="Reader-wise Asset Report - Entry and Exit",
        description="Report showing all vehicles and assets scanned by each Entry/Exit reader",
        icon="assessment",
    ),
    ReportCategory(
        id="report_unregistered_asset_movement",
        name="Unregistered Asset Movement Report",
        description="Report showing assets scanned at Entry/Exit readers without an associated open transfer or activity",
        icon="assessment",
    ),
]


def get_report_categories() -> List[Dict[str, Any]]:
    """
    Get all report categories.

    Returns:
        List[Dict[str, Any]]: A list of report categories as dictionaries.
    """
    return [category.to_dict() for category in REPORT_CATEGORIES]


def get_report_category(category_id: str) -> Dict[str, Any]:
    """
    Get a report category by ID.

    Args:
        category_id: The ID of the category to get.

    Returns:
        Dict[str, Any]: The category as a dictionary.
    """
    for category in REPORT_CATEGORIES:
        if category.id == category_id:
            return category.to_dict()
    return None