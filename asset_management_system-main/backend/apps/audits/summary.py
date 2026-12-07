"""
Audit Summary Service for Audit Management.

This module provides services for generating audit summary reports.
"""

import io

from django.db.models import Count, Q
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from apps.audits.models import AuditAsset, AuditAssetStatus, AuditRequest
from apps.master.models import Location


class AuditSummaryService:
    """
    Service to generate audit summary reports.
    """
    
    @classmethod
    def generate_summary(cls, audit_request):
        """
        Generate a summary report for an audit request.
        
        Args:
            audit_request: The AuditRequest instance
            
        Returns:
            dict: A dictionary containing the summary report
        """
        # Get counts of assets by status
        asset_counts = AuditAsset.objects.filter(audit_request=audit_request).values(
            'status'
        ).annotate(
            count=Count('id')
        )
        
        # Convert to a dictionary for easier access
        status_counts = {
            AuditAssetStatus.NO_ACTION: 0,
            AuditAssetStatus.PRESENT: 0,
            AuditAssetStatus.NOT_PRESENT: 0,
            AuditAssetStatus.INVALID: 0,
            AuditAssetStatus.EXTRA: 0
        }
        
        for item in asset_counts:
            status_counts[item['status']] = item['count']
        
        # Calculate total and verified counts
        total_assets = sum(status_counts.values())
        # Only count assets with PRESENT or NOT_PRESENT status as verified
        verified_assets = status_counts.get(AuditAssetStatus.PRESENT, 0) + status_counts.get(AuditAssetStatus.NOT_PRESENT, 0)
        verification_percentage = (verified_assets / total_assets * 100) if total_assets > 0 else 0
        
        # Get extra assets
        extra_assets_count = AuditAsset.objects.filter(
            audit_request=audit_request,
            status=AuditAssetStatus.EXTRA
        ).count()
        
        # Prepare the summary data
        summary = {
            'id': audit_request.id,
            'name': audit_request.name,
            'status': audit_request.status,
            'start_date': audit_request.start_date,
            'end_date': audit_request.end_date,
            'assigned_auditor': audit_request.assigned_auditor.get_full_name() if audit_request.assigned_auditor else None,
            're_verifier': audit_request.re_verifier.get_full_name() if audit_request.re_verifier else None,
            'total_assets': total_assets,
            'verified_assets': verified_assets,
            'verification_percentage': verification_percentage,
            'status_counts': status_counts,
            'extra_assets_count': extra_assets_count,
        }
        
        return summary
    
    @classmethod
    def export_summary(cls, audit_request, format='json'):
        """
        Export a summary report for an audit request.
        
        Args:
            audit_request: The AuditRequest instance
            format: The format to export the summary in (json, csv, pdf)
            
        Returns:
            str or bytes: The exported summary report
        """
        summary = cls.generate_summary(audit_request)
        
        if format == 'json':
            import json
            return json.dumps(summary, default=str, indent=4)
        elif format == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(['Audit Summary Report'])
            writer.writerow([f"Audit: {summary['name']}"])
            writer.writerow([f"Status: {summary['status']}"])
            writer.writerow([f"Period: {summary['start_date']} to {summary['end_date']}"])
            writer.writerow([f"Assigned Auditor: {summary['assigned_auditor']}"])
            writer.writerow([f"Re-verifier: {summary['re_verifier']}"])
            writer.writerow([])
            
            # Write overall counts
            writer.writerow(['Overall Counts'])
            writer.writerow(['Total Assets', 'Verified Assets', 'Verification %', 'Present', 'Not Present', 'Invalid', 'No Action', 'Extra'])
            writer.writerow([
                summary['total_assets'],
                summary['verified_assets'],
                f"{summary['verification_percentage']:.2f}%",
                summary['status_counts'][AuditAssetStatus.PRESENT],
                summary['status_counts'][AuditAssetStatus.NOT_PRESENT],
                summary['status_counts'][AuditAssetStatus.INVALID],
                summary['status_counts'][AuditAssetStatus.NO_ACTION],
                summary['extra_assets_count']
            ])
            writer.writerow([])
            
            return output.getvalue()
        elif format == 'pdf':
            # In a real implementation, this would generate a PDF
            # For now, we'll just return a message
            return "PDF export not implemented yet"
        else:
            raise ValueError(f"Unsupported format: {format}")

    @classmethod
    def build_audit_excel_bytes(cls, audit_request) -> bytes:
        """
        Build the two-sheet Excel workbook for the audit report and return raw bytes.

        Sheet 1 — "Audit Details": audit metadata as key-value rows.
        Sheet 2 — "Audit Assets": one row per AuditAsset (matches listing columns).

        Caller must fetch audit_request with select_related('created_by',
        'assigned_auditor', 're_verifier') to avoid extra queries.
        """
        summary = cls.generate_summary(audit_request)
        status_counts = summary['status_counts']

        wb = Workbook()
        BOLD = Font(bold=True)
        CENTER = Alignment(horizontal='center')

        # ── Sheet 1: Audit Details ────────────────────────────────────────
        ws1 = wb.active
        ws1.title = "Audit Details"

        ws1.cell(row=1, column=1, value="Field").font = BOLD
        ws1.cell(row=1, column=2, value="Value").font = BOLD

        detail_rows = [
            ("Audit Name",       audit_request.name),
            ("Audit Type",       audit_request.get_audit_type_display()),
            ("Audit Scope",      audit_request.get_audit_scope_display()),
            ("Status",           audit_request.get_status_display()),
            ("Start Date",       str(audit_request.start_date) if audit_request.start_date else ''),
            ("End Date",         str(audit_request.end_date) if audit_request.end_date else ''),
            ("Assigned Auditor", summary['assigned_auditor'] or ''),
            ("Re-Verifier",      summary['re_verifier'] or ''),
            ("Created By",       audit_request.created_by.get_full_name() if audit_request.created_by else ''),
            ("Created At",       audit_request.created_at.strftime('%Y-%m-%d %H:%M:%S') if audit_request.created_at else ''),
            ("Total Assets",     summary['total_assets']),
            ("Verified Assets",  summary['verified_assets']),
            ("Pending",          status_counts.get(AuditAssetStatus.NO_ACTION, 0)),
            ("Present",          status_counts.get(AuditAssetStatus.PRESENT, 0)),
            ("Not Present",      status_counts.get(AuditAssetStatus.NOT_PRESENT, 0)),
            ("Invalid",          status_counts.get(AuditAssetStatus.INVALID, 0)),
            ("Extra Assets",     summary['extra_assets_count']),
        ]

        for row_num, (label, value) in enumerate(detail_rows, start=2):
            ws1.cell(row=row_num, column=1, value=label).font = BOLD
            ws1.cell(row=row_num, column=2, value=value)

        for col in ws1.columns:
            max_len = max((len(str(cell.value or '')) for cell in col), default=0)
            ws1.column_dimensions[col[0].column_letter].width = (max_len + 2) * 1.2

        # ── Sheet 2: Audit Assets ─────────────────────────────────────────
        ws2 = wb.create_sheet(title="Audit Assets")

        headers = [
            "S.No", "Asset Tag", "Asset Name", "Category", "Department",
            "Location", "Status", "Verified By", "Verified At",
            "Reverified By", "Reverified At", "Remarks",
            "Reverification Remarks",
            "Scanned Tag", "Scan Type", "Scanned Location",
            "Scanned Latitude", "Scanned Longitude",
        ]
        for col_num, header in enumerate(headers, start=1):
            cell = ws2.cell(row=1, column=col_num, value=header)
            cell.font = BOLD
            cell.alignment = CENTER

        STATUS_DISPLAY = {
            'no_action':   'Pending',
            'present':     'Present',
            'not_present': 'Not Present',
            'invalid':     'Invalid',
            'extra':       'Extra',
        }

        audit_assets = (
            AuditAsset.objects
            .filter(audit_request=audit_request)
            .select_related(
                'asset', 'asset__asset_category', 'asset__department',
                'asset__location', 'verified_by', 'reverified_by',
                'scanned_location',
            )
            .order_by('asset__asset_tag')
        )

        def _user_name(user):
            if not user:
                return ''
            return f"{user.first_name} {user.last_name}".strip() or user.username

        for row_num, aa in enumerate(audit_assets, start=2):
            row_values = [
                row_num - 1,
                str(aa.asset.asset_tag) if aa.asset else '',
                aa.asset.asset_name if aa.asset else '',
                aa.asset.asset_category.name if aa.asset and aa.asset.asset_category else '',
                aa.asset.department.name if aa.asset and aa.asset.department else '',
                aa.asset.location.name if aa.asset and aa.asset.location else '',
                STATUS_DISPLAY.get(aa.status, aa.status),
                _user_name(aa.verified_by),
                aa.verified_at.strftime('%Y-%m-%d %H:%M:%S') if aa.verified_at else '',
                _user_name(aa.reverified_by),
                aa.reverified_at.strftime('%Y-%m-%d %H:%M:%S') if aa.reverified_at else '',
                aa.remarks or '',
                aa.reverification_remarks or '',
                aa.scanned_tag or '',
                aa.scan_type or '',
                aa.scanned_location.location_hierarchy if aa.scanned_location else '',
                str(aa.scanned_latitude) if aa.scanned_latitude is not None else '',
                str(aa.scanned_longitude) if aa.scanned_longitude is not None else '',
            ]
            for col_num, val in enumerate(row_values, start=1):
                ws2.cell(row=row_num, column=col_num, value=val)

        for col in ws2.columns:
            max_len = max((len(str(cell.value or '')) for cell in col), default=0)
            ws2.column_dimensions[col[0].column_letter].width = (max_len + 2) * 1.2

        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()