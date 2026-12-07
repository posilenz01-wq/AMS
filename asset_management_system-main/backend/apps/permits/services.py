# apps/permits/services.py

import logging
import tempfile
import os
from django.db import transaction
from django.utils import timezone
from reportlab.lib import styles

from apps.permits.models import Permit
from apps.permits.serializers import (
    TransferPermitDetailsSerializer, 
    DisposalPermitDetailsSerializer, 
    ActivityPermitDetailsSerializer
)

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

from apps.core.company_context import get_current_company_id

from apps.documents.service import DocumentService
from apps.multi_tenancy.models import ClientOrganization
from apps.core.storage.manager import get_storage_manager
from django.contrib.auth import get_user_model

styles = getSampleStyleSheet()

User = get_user_model()
PermitType = Permit.PermitType
logger = logging.getLogger(__name__)

class PermitService:
    @staticmethod
    def generate_permit_number(permit_type: str) -> str:
        year = timezone.now().year

        company_id = get_current_company_id()
        company = ClientOrganization.objects.get(id=company_id)
        company_code = company.name

        sequence = (
            Permit.objects.filter(
                permit_type=permit_type,
                created_at__year=year,
            ).count() + 1
        )

        return f"{company_code}-PER-{permit_type}-{year}-{sequence:06d}"

    @classmethod
    def generate_permit(
        cls,
        permit_type: str,
        user,
        transfer_request=None,
        disposal_request=None,
        activity=None,
    ):
        company_id = get_current_company_id()
        db_alias = f"tenant_{company_id}"

        permit = Permit.objects.using(db_alias).create(
            permit_number=cls.generate_permit_number(permit_type),
            permit_type=permit_type,
            created_by=user,
        )

        if transfer_request:
            transfer_request.permit = permit
            transfer_request.save(update_fields=["permit"])

        if disposal_request:
            disposal_request.permit = permit
            disposal_request.save(update_fields=["permit"])

        if activity:
            activity.permit = permit
            activity.save(update_fields=["permit"])

        transaction.on_commit(
            lambda: trigger_permit_pdf_task(
                permit.id,
                user.id,
                company_id,
            ),
            using=db_alias,
        )

        return permit

    @classmethod
    def get_permit_data(cls, permit):
        if permit.permit_type == Permit.PermitType.ASSET_TRANSFER:
            transfer = next(iter(permit.asset_transfer_requests.all()), None)
            return (
                TransferPermitDetailsSerializer(transfer).data
                if transfer else {}
            )

        elif permit.permit_type == Permit.PermitType.ASSET_DISPOSAL:
            disposal = next(iter(permit.asset_disposal_requests.all()), None)
            return (
                DisposalPermitDetailsSerializer(disposal).data
                if disposal else {}
            )

        elif permit.permit_type == Permit.PermitType.ACTIVITY:
            activity = next(iter(permit.activities.all()), None)
            return (
                ActivityPermitDetailsSerializer(activity).data
                if activity else {}
            )

        return {}


    @classmethod
    def generate_pdf(cls, permit, user):  

        if permit is None:
            raise ValueError("Permit object is None")
        
        permit_data = cls.get_permit_data(permit)        

        rows = cls._get_pdf_rows(
            permit=permit,
            permit_data=permit_data,
            user=user,
        )

        return cls._create_pdf(
            title=f"{permit.get_permit_type_display() if permit else ''} Permit",
            rows=rows,
            permit=permit,
            user=user,
            permit_data=permit_data,
        )

    @classmethod
    def _get_pdf_rows(
        cls,
        permit,
        permit_data,
        user,
    ):
        details = permit_data or {}
        
        rows = [
            ["Section", "Field Name", "Description / Value"],
            ["Header", "Organization Name",  getattr(user.company, "name", "")],
            ["", "Permit Title", permit.get_permit_type_display()],
            ["", "Permit Number", permit.permit_number],
        ]

        asset_names = "<br/>".join(
            asset.get("asset_name", "")
            for asset in details.get("assets") or []
            if asset
        )

        asset_ids = "<br/>".join(
            asset.get("asset_tag", "")
            for asset in details.get("assets") or []
            if asset
        )

        source_locations = "<br/>".join(
            asset.get("asset_location", "")
            for asset in details.get("assets") or []
            if asset
        )

        source_departments = "<br/>".join(
            asset.get("asset_department", "")
            for asset in details.get("assets") or []
            if asset
        )

        assigned_to_users = "<br/>".join(
            asset.get("assigned_to", "")
            for asset in details.get("assets") or []
            if asset
        )
        
        if permit.permit_type == PermitType.ASSET_TRANSFER:

            rows.extend([
                ["Request Details", "Request ID", details.get("request_id")],
                ["", "Raised Date", details.get("raised_date")],
                ["", "Approved Date", details.get("approved_on")],

                [
                    "Asset Details",
                    "Asset Name",
                    Paragraph(asset_names, styles["BodyText"]),
                ],
                [
                    "",
                    "Asset ID",
                    Paragraph(asset_ids, styles["BodyText"]),
                ],

                [
                    "Transfer Details",
                    "Source Location",
                    Paragraph(source_locations, styles["BodyText"]),
                ],
                [
                    "",
                    "Source Department",
                    Paragraph(source_departments, styles["BodyText"]),
                ],

                ["", "Destination Location",
                details.get("destination_location")],

                ["", "Destination Department",
                Paragraph(details.get("destination_department", ""), styles["BodyText"])],

                ["", "Assigned User",
                Paragraph(assigned_to_users, styles["BodyText"])],

                ["Justification", "Reason",
                details.get("reason")],

                ["", "Comments",
                details.get("comments")],

                ["Authorization", "Requestor Name",
                details.get("requestor_name")],

                ["", "Requestor Role",
                details.get("requestor_role")],

                ["", "Approvers",
                details.get("approver_names")],

                ["", "Approver Role",
                details.get("approver_roles")],
            ])

        elif permit.permit_type == PermitType.ASSET_DISPOSAL:

            rows.extend([
                [
                    "",
                    "Asset ID",
                    Paragraph(asset_ids, styles["BodyText"]),
                ],
                [
                    "",
                    "Location",
                    Paragraph(source_locations, styles["BodyText"]),
                ],
                [
                    "",
                    "Department",
                    Paragraph(source_departments, styles["BodyText"]),
                ],

                ["", "Disposal Request Date",
                details.get("disposal_request_date")],

                ["Approver Details", "Approved On",
                details.get("approved_on")],
                 
                ["", "Requestor Role",
                details.get("requestor_role")],

                ["", "Approvers",
                details.get("approver_names")],

                ["", "Approver Role",
                details.get("approver_roles")],
            ])

        elif permit.permit_type == PermitType.ACTIVITY:

            rows.extend([
                ["Activity Details", "Task ID",
                details.get("task_id")],

                ["", "Schedule Name",
                details.get("schedule_name")],

                ["", "Activity Type",
                details.get("activity_type")],

                ["", "Due Date",
                details.get("due_date")],

                ["", "Asset ID",
                Paragraph(asset_ids, styles["BodyText"])],

                ["", "Asset Name",
                Paragraph(asset_names, styles["BodyText"])],

                ["User Group", "Users",
                ", ".join(
                    str(u.get("user_name", "")) for u in details.get("users") or []
                )],
            ])

        return rows
    
 
    @classmethod
    def _create_pdf(cls, title: str, rows: list, permit, user, permit_data):
        """
        Create permit PDF and upload as document.
        """

        try:
            buffer = BytesIO()

            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=20,
                leftMargin=20,
                topMargin=20,
                bottomMargin=20,
            )

            elements = []

            # Organization Name
            elements.append(
                Paragraph(
                    f"<b>{getattr(user.company, 'name', '')}</b>",
                    styles["Title"],
                )
            )

            elements.append(Spacer(1, 1))

            # Title
            elements.append(
                Paragraph(
                    title,
                    styles["Title"],
                )
            )

            elements.append(Spacer(1, 8))

            # Permit Number
            elements.append(
                Paragraph(
                    f"<b>Permit ID:</b> {permit.permit_number}",
                    styles["BodyText"],
                )
            )

            elements.append(Spacer(1, 3))

            assets = permit_data.get("assets", [])

            asset_ids = []
            asset_names = []
            #asset_locations = []
            #asset_departments = []
            
            # First pass: extract asset ids and names
            for section, field, value in rows:

                if field == "Asset ID" and isinstance(value, Paragraph):
                    asset_ids = [
                        x.strip()
                        for x in value.text.split("<br/>")
                        if x.strip()
                    ]
        
                if field == "Asset Name" and isinstance(value, Paragraph):
                    asset_names = [
                        x.strip()
                        for x in value.text.split("<br/>")
                        if x.strip()
                    ]
                '''
                if field == "Location" and isinstance(value, Paragraph):
                    asset_locations = [
                        x.strip()
                        for x in value.text.split("<br/>")
                        if x.strip()
                    ]

                if field == "Department" and isinstance(value, Paragraph):
                    asset_departments = [
                        x.strip()
                        for x in value.text.split("<br/>")
                        if x.strip()
                    ]
                '''
            asset_rows = [["Asset ID", "Asset Name"]]
            activity_asset_rows = [[
                Paragraph("<b>Asset ID</b>", styles["BodyText"]),
                Paragraph("<b>Asset Name</b>", styles["BodyText"]),
            ]]

            for asset_id, asset_name in zip(asset_ids, asset_names):
                activity_asset_rows.append([
                    Paragraph(asset_id, styles["BodyText"]),
                    Paragraph(asset_name, styles["BodyText"]),
                ])


            if asset_ids and asset_names:
                asset_rows.extend(
                    [
                        [asset_id, asset_name]
                        for asset_id, asset_name in zip(asset_ids, asset_names)
                    ]
                )

            disposal_rows = [[
                Paragraph("<b>Asset ID</b>", styles["BodyText"]),
                Paragraph("<b>Asset Name</b>", styles["BodyText"]),
                Paragraph("<b>Location</b>", styles["BodyText"]),
                Paragraph("<b>Department</b>", styles["BodyText"]),
            ]]

            '''
            for asset_id, asset_name, location, department in zip(
                asset_ids,
                asset_names,
                asset_locations,
                asset_departments,
            ):
                disposal_rows.append([
                    Paragraph(asset_id, styles["BodyText"]),
                    Paragraph(asset_name, styles["BodyText"]),
                    Paragraph(location, styles["BodyText"]),
                    Paragraph(department, styles["BodyText"]),
                ])
            '''
            # =========================
            # DISPOSAL TABLE (FIXED)
            # =========================
            if permit.permit_type == PermitType.ASSET_DISPOSAL:

                disposal_rows = [[
                    Paragraph("<b>Asset ID</b>", styles["BodyText"]),
                    Paragraph("<b>Asset Name</b>", styles["BodyText"]),
                    Paragraph("<b>Location</b>", styles["BodyText"]),
                    Paragraph("<b>Department</b>", styles["BodyText"]),
                ]]

                for asset in assets:
                    disposal_rows.append([
                        Paragraph(asset.get("asset_tag") or "-", styles["BodyText"]),
                        Paragraph(asset.get("asset_name") or "-", styles["BodyText"]),
                        Paragraph(asset.get("asset_location") or "-", styles["BodyText"]),
                        Paragraph(asset.get("asset_department") or "-", styles["BodyText"]),
                    ])

                elements.append(Spacer(1, 12))
                elements.append(Paragraph("Assets Permitted for Disposal", styles["Heading3"]))

                disposal_table = Table(
                    disposal_rows,
                    repeatRows=1,
                    colWidths=[120, 100, 120, 100],
                )

                disposal_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BOX", (0, 0), (-1, -1), 1, colors.black),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]))

                elements.append(disposal_table)
                elements.append(Spacer(1, 5))


            # SECOND PASS STARTS HERE
            current_section = None

            for section, field, value in rows:

                if section in ["Section", "Header"]:
                    continue

                if field in ["Organization Name", "Permit Title", "Permit Number"]:
                    continue

                if isinstance(value, Paragraph):
                    value = value.text.replace("<br/>", ", ")

                value = value or "-"

                if section and section != current_section:
                    current_section = section

                    # Skip normal Asset Details heading
                    if section != "Asset Details":
                        elements.append(Spacer(1, 12))
                        elements.append(
                            Paragraph(
                                section,
                                styles["Heading3"],
                            )
                        )

                # Asset table
                if section == "Asset Details" and field == "Asset Name":

                    elements.append(Spacer(1, 12))
                    elements.append(
                        Paragraph(
                            "Assets Permitted in this Transfer",
                            styles["Heading3"],
                        )
                    )

                    asset_table = Table(
                        asset_rows,
                        colWidths=[150, 300],
                    )

                    asset_table.hAlign = "LEFT"

                    asset_table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("BOX", (0, 0), (-1, -1), 1, colors.black),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]))

                    elements.append(asset_table)
                    elements.append(Spacer(1, 10))
                    continue

                # Transfer table
                if section == "Transfer Details" and field == "Source Location":

                    transfer_fields = [
                        "Source Location",
                        "Source Department",
                        "Destination Location",
                        "Destination Department",
                        "Assigned User",
                    ]

                    transfer_dict = {
                        f: (
                            v.text.replace("<br/>", ", ")
                            if isinstance(v, Paragraph)
                            else (v or "-")
                        )
                        for s, f, v in rows
                        if f in transfer_fields
                    }

                    transfer_rows = [[
                        Paragraph("<b>Source Location</b>", styles["BodyText"]),
                        Paragraph("<b>Source Department</b>", styles["BodyText"]),
                        Paragraph("<b>Destination Location</b>", styles["BodyText"]),
                        Paragraph("<b>Destination Department</b>", styles["BodyText"]),
                        Paragraph("<b>Assigned User</b>", styles["BodyText"]),
                    ]]

                    source_locations = transfer_dict.get(
                        "Source Location", "-"
                    ).split(", ")

                    source_departments = transfer_dict.get(
                        "Source Department", "-"
                    ).split(", ")

                    assigned_users = transfer_dict.get(
                        "Assigned User", "-"
                    ).split(", ")

                    destination_location = transfer_dict.get(
                        "Destination Location", "-"
                    )

                    destination_department = transfer_dict.get(
                        "Destination Department", "-"
                    )

                    for source_location, source_department, assigned_user in zip(
                        source_locations,
                        source_departments,
                        assigned_users,
                    ):
                        transfer_rows.append([
                            Paragraph(source_location, styles["BodyText"]),
                            Paragraph(source_department, styles["BodyText"]),
                            Paragraph(destination_location, styles["BodyText"]),
                            Paragraph(destination_department, styles["BodyText"]),
                            Paragraph(assigned_user, styles["BodyText"]),
                        ])

                    transfer_table = Table(
                        transfer_rows,
                        repeatRows=1,
                        colWidths=[95, 95, 105, 105, 90],
                    )

                    transfer_table.hAlign = "LEFT"

                    transfer_table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("BOX", (0, 0), (-1, -1), 1, colors.black),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]))

                    elements.append(transfer_table)
                    elements.append(Spacer(1, 10))
                    continue

                # Skip remaining transfer rows because they are already shown in the table
                if field in [
                    "Source Location",
                    "Source Department",
                    "Destination Location",
                    "Destination Department",
                    "Assigned User",
                ]:
                    continue
                    disposal_rows = [[
                        Paragraph("<b>Asset ID</b>", styles["BodyText"]),
                        Paragraph("<b>Asset Name</b>", styles["BodyText"]),
                        Paragraph("<b>Location</b>", styles["BodyText"]),
                        Paragraph("<b>Department</b>", styles["BodyText"]),
                    ]]

                    max_len = max(
                        len(disposal_data["Asset ID"]),
                        len(disposal_data["Asset Name"]),
                        len(disposal_data["Location"]),
                        len(disposal_data["Department"]),
                    )

                    for i in range(max_len):
                        disposal_rows.append([
                            Paragraph(disposal_data["Asset ID"][i] if i < len(disposal_data["Asset ID"]) else "-", styles["BodyText"]),
                            Paragraph(disposal_data["Asset Name"][i] if i < len(disposal_data["Asset Name"]) else "-", styles["BodyText"]),
                            Paragraph(disposal_data["Location"][i] if i < len(disposal_data["Location"]) else "-", styles["BodyText"]),
                            Paragraph(disposal_data["Department"][i] if i < len(disposal_data["Department"]) else "-", styles["BodyText"]),
                        ])

                    elements.append(Spacer(1, 12))
                    elements.append(Paragraph("Assets Permitted for Disposal", styles["Heading3"]))

                    disposal_table = Table(disposal_rows, repeatRows=1, colWidths=[120, 100, 120, 100])

                    disposal_table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("BOX", (0, 0), (-1, -1), 1, colors.black),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]))

                    elements.append(disposal_table)
                    
                # Activity Asset table
                if permit.permit_type == PermitType.ACTIVITY:

                    if field == "Asset ID":
                        elements.append(Spacer(1, 12))
                        elements.append(
                            Paragraph(
                                "Assets Included in this Activity",
                                styles["Heading3"],
                            )
                        )

                        activity_table = Table(
                            activity_asset_rows,
                            repeatRows=1,
                            colWidths=[150, 300],
                        )

                        activity_table.hAlign = "LEFT"

                        activity_table.setStyle(TableStyle([
                            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                            ("BOX", (0, 0), (-1, -1), 1, colors.black),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("PADDING", (0, 0), (-1, -1), 5),
                        ]))

                        elements.append(activity_table)
                        elements.append(Spacer(1, 10))

                    if field in ["Asset ID", "Asset Name"]:
                        continue


                # Skip Asset rows because they are already shown in the asset table
                if permit.permit_type in [
                    PermitType.ASSET_TRANSFER,
                    PermitType.ACTIVITY,
                    PermitType.ASSET_DISPOSAL,
                ] and field in [
                    "Asset ID",
                    "Asset Name",
                    "Location",
                    "Department",
                ]:
                    continue

                elements.append(
                    Paragraph(
                        f"<b>{field}:</b> {value}",
                        styles["BodyText"],
                    )
                )

                elements.append(Spacer(1, 4))    
                
            
            # Build PDF into memory
            doc.build(elements)

            pdf_bytes = buffer.getvalue()
            buffer.close()

            # Create filename
            filename = f"permit-{permit.id}-{timezone.now().strftime('%Y%m%d-%H%M%S')}.pdf"
            company_id = get_current_company_id()

            # Write to temp file (FIXED)
            with tempfile.TemporaryDirectory() as temp_dir:
                file_path = os.path.join(temp_dir, filename)

                with open(file_path, "wb") as f:
                    f.write(pdf_bytes)

                manager = get_storage_manager(str(company_id))

                document = DocumentService.upload_document_from_path(
                    manager=manager,
                    file_path=file_path,
                    uploaded_by=user,
                    raise_exception=True,
                    async_mode=False,
                )

                permit.document_id = document.id
                permit.save(update_fields=["document"])

            return document

        except Exception as e:
            logger.error("_create_pdf failed: %s", e, exc_info=True)
            raise

def trigger_permit_pdf_task(permit_id, user_id, company_id):
    from apps.permits.tasks import generate_permit_pdf_task  # ✅ lazy import (IMPORTANT)

    generate_permit_pdf_task.delay(
        permit_id=str(permit_id),
        user_id=str(user_id),
        company_id=str(company_id),
    )