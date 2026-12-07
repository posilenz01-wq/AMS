"""
Service for exporting reports.
"""

import csv
import io
import itertools
import json
import logging
import tempfile
import os
from typing import Dict, Iterable, List, Any, Optional
from datetime import date

from apps.core.company_context import company_context, get_current_company_id
from apps.documents.models import Document
from apps.documents.service import DocumentService
from apps.core.storage.manager import get_storage_manager
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database

# xlsxwriter (used only by export_excel) and reportlab (used only by export_pdf)
# are imported inside those methods instead of here: this module is loaded via
# apps.reporting.report_serializers on the eager views->serializers chain, so a
# module-level import would pay for both libraries on every Django process
# start even though most requests never call either export path.

from django.contrib.auth import get_user_model

from decimal import Decimal
from datetime import datetime, date, time
from uuid import UUID

from django.core.serializers.json import DjangoJSONEncoder

from django.utils import timezone

User = get_user_model()

logger = logging.getLogger(__name__)


class CSVDataFlattener:
    """
    Handles conversion of complex data structures to CSV-compatible strings.
    
    This class uses Django's DjangoJSONEncoder for robust serialization of
    Django-specific types (QuerySets, Models, datetime objects, Decimals, UUIDs, etc.).
    """
    
    def __init__(self, indent: Optional[int] = None, sort_keys: bool = False):
        """
        Initialize the flattener with JSON serialization options.
        
        Args:
            indent: Number of spaces for JSON indentation (None for compact output)
            sort_keys: Whether to sort dictionary keys in output
        """
        self.indent = indent
        self.sort_keys = sort_keys
    
    def flatten_value(self, value: Any) -> str:
        """
        Convert complex data structures to string representation for CSV.
        
        Args:
            value: Any Python object (primitive, list, dict, Django model, etc.)
        
        Returns:
            String representation suitable for CSV serialization
        
        Examples:
            >>> flattener = CSVDataFlattener()
            >>> flattener.flatten_value(None)
            ''
            >>> flattener.flatten_value([1, 2, 3])
            '[1, 2, 3]'
            >>> flattener.flatten_value({'key': 'value'})
            '{"key": "value"}'
        """
        # Handle None explicitly
        if value is None:
            return ""
        
        # Handle empty collections
        if isinstance(value, (list, dict)) and not value:
            return json.dumps(value)
        
        # Handle complex data structures
        if isinstance(value, (list, dict)):
            try:
                return json.dumps(
                    value,
                    cls=DjangoJSONEncoder,
                    ensure_ascii=False,
                    indent=self.indent,
                    sort_keys=self.sort_keys
                )
            except (TypeError, ValueError) as e:
                logger.warning(
                    "Failed to serialize complex value using DjangoJSONEncoder: %s. "
                    "Falling back to string representation.",
                    e,
                    exc_info=True,
                    extra={'value_type': type(value).__name__}
                )
                return self._safe_str_conversion(value)
        
        # Handle primitive types
        return self._convert_primitive(value)
    
    def _convert_primitive(self, value: Any) -> str:
        """
        Convert primitive types to their string representation.
        
        Args:
            value: A primitive value (str, int, float, bool, datetime, etc.)
        
        Returns:
            String representation of the value
        """
        # Handle datetime objects explicitly for consistent formatting
        if isinstance(value, datetime):
            return value.isoformat()
        elif isinstance(value, date):
            return value.isoformat()
        elif isinstance(value, time):
            return value.isoformat()
        elif isinstance(value, Decimal):
            return str(value)
        elif isinstance(value, UUID):
            return str(value)
        elif isinstance(value, bool):
            # Convert to lowercase for JSON compatibility
            return str(value).lower()
        else:
            return str(value)
    
    def _safe_str_conversion(self, value: Any) -> str:
        """
        Safely convert any value to string as a last resort.
        
        Args:
            value: Any Python object
        
        Returns:
            String representation, using repr() if str() fails
        """
        try:
            return str(value)
        except Exception as e:
            logger.error(
                "Failed to convert value to string: %s. Using repr() instead.",
                e,
                exc_info=True,
                extra={'value_type': type(value).__name__}
            )
            try:
                return repr(value)
            except Exception as repr_error:
                logger.critical(
                    "Failed to convert value using both str() and repr(): %s",
                    repr_error,
                    exc_info=True
                )
                return "<unconvertible value>"


# Convenience function for backward compatibility
_default_flattener = CSVDataFlattener()



class ReportExportService:
    """
    Service for exporting reports in different formats.
    """

    @staticmethod
    def _upload_document(filepath:str, user=None) -> Document:
        """
        Uploads a file at filepath to storage under the current company context.
        Args:
            filepath: Path to the file to upload.
        Returns:
            document: The Document record created after upload.
        user_id = None
        """
        company_id = get_current_company_id()
        if not company_id:
            raise ValueError("No company context set for uploading document.")

        # ---------- 3) Setup tenant ----------
        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        # ---------- 4) Upload to storage ----------
        with company_context(company_id):
            sm = get_storage_manager(company_id)

            document = DocumentService.upload_document_from_path(
                manager=sm,
                file_path=filepath,
                uploaded_by=user,
                raise_exception=True,
                async_mode=False,
            )

            return document
    
    @staticmethod
    def export_csv(report_data: Iterable[dict], user=None, report_type: Any = None) -> Document:
        """
        Export a report as a CSV file.

        Args:
            report_data: The report rows to export. May be any one-pass
                iterable (e.g. a generator) — rows are written to the file
                as they are consumed instead of being buffered in memory
                first, so 30k-40k row exports don't hold the whole result
                set (and a duplicate in-memory copy of the file) at once.

        Returns:
            Document: The Document record created after upload.
        """
        try:
            row_iter = iter(report_data)
            filename = f"{report_type.id if report_type else "report"}-{timezone.now().strftime('%Y%m%d-%H%M%S')}.csv"

            with tempfile.TemporaryDirectory() as temp_dir:
                local_path = os.path.join(temp_dir, filename)

                first_row = next(row_iter, None)
                with open(local_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    if first_row is not None:
                        headers = list(first_row.keys())
                        writer.writerow(headers)
                        for row in itertools.chain((first_row,), row_iter):
                            writer.writerow(
                                [_default_flattener.flatten_value(row.get(header)) for header in headers]
                            )

                logger.info("CSV written to temp path: %s", local_path)
                document = ReportExportService._upload_document(local_path, user)

                return document

        except Exception as e:
            logger.error("export_csv failed: %s", e, exc_info=True)
            raise

    @staticmethod
    def export_excel(report_data: Iterable[dict], user=None, report_type: Any = None) -> Document:
        """
        Generate Excel, save temporarily, upload to storage, and return document info.

        Args:
            report_data: The report rows to export. May be any one-pass
                iterable (e.g. a generator). The workbook is opened in
                xlsxwriter's ``constant_memory`` mode and written straight
                to disk, so each row is flushed to the temp file as soon as
                it's written instead of the whole worksheet (and a
                duplicate BytesIO copy of the finished file) being held in
                memory at once — required for 30k-40k row exports to stay
                within the worker's memory budget (VAMSG-1616).

        Returns:
            Document: The Document record created after upload.
        """
        import xlsxwriter

        try:
            row_iter = iter(report_data)
            filename = f"{report_type.id if report_type else "report"}-{timezone.now().strftime('%Y%m%d-%H%M%S')}.xlsx"

            with tempfile.TemporaryDirectory() as temp_dir:
                local_path = os.path.join(temp_dir, filename)

                workbook = xlsxwriter.Workbook(local_path, {"constant_memory": True})
                worksheet = workbook.add_worksheet()
                bold = workbook.add_format({"bold": True})

                first_row = next(row_iter, None)
                if first_row is not None:
                    headers = list(first_row.keys())
                    for col, header in enumerate(headers):
                        worksheet.write(0, col, header, bold)
                    for row_idx, row in enumerate(itertools.chain((first_row,), row_iter), start=1):
                        worksheet.write_row(
                            row_idx, 0,
                            [_default_flattener.flatten_value(row.get(header)) for header in headers],
                        )

                workbook.close()

                logger.info("Excel written to temp path: %s", local_path)
                document = ReportExportService._upload_document(local_path, user)

                return document

        except Exception as e:
            logger.error("export_excel failed: %s", e, exc_info=True)
            raise

    @staticmethod
    def export_pdf(report_data: Iterable[dict], user=None, report_type: Any = None) -> Document:
        """
        Export a report as a PDF file.

        Args:
            report_data: The report rows to export. May be any one-pass
                iterable (e.g. a generator) — rows are pulled in
                ``ROWS_PER_CHUNK``-sized batches via lookahead instead of
                requiring the caller to materialise the full row count
                upfront with ``len()``. Note reportlab's Platypus layout
                still needs every ``Table``/``Paragraph`` flowable resident
                in memory before ``doc.build()``, so this bounds *how* rows
                reach that stage but not the PDF's own memory footprint —
                PDF export of very large (30k+ row) reports is expected to
                use noticeably more memory than CSV/Excel/JSON.
        """
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, PageBreak, Spacer
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        try:
            row_iter = iter(report_data)
            output = io.BytesIO()

            doc = SimpleDocTemplate(
                output,
                pagesize=landscape(A4),
                leftMargin=20,
                rightMargin=20,
                topMargin=20,
                bottomMargin=20,
            )

            styles = getSampleStyleSheet()
            elements = []

            title = report_type.name if report_type else "Report"
            elements.append(Paragraph(title, styles["Title"]))
            elements.append(Spacer(1, 12))

            first_row = next(row_iter, None)
            if first_row is None:
                elements.append(Paragraph("No data available", styles["Normal"]))
            else:
                headers = list(first_row.keys())
                page_width, _ = landscape(A4)
                usable_width = page_width - 40
                col_widths = [usable_width / len(headers)] * len(headers)

                cell_style = ParagraphStyle(
                    name="CellStyle",
                    fontSize=6,
                    leading=8,
                    wordWrap="CJK",
                )

                header_style = ParagraphStyle(
                    name="HeaderStyle",
                    fontSize=7,
                    leading=9,
                    textColor=colors.black,
                )

                header_row = [
                    Paragraph(h.replace("_", " ").title(), header_style)
                    for h in headers
                ]

                ROWS_PER_CHUNK = 1000

                def _chunks(iterable, size):
                    it = iter(iterable)
                    while True:
                        batch = list(itertools.islice(it, size))
                        if not batch:
                            return
                        yield batch

                chunk_iter = _chunks(itertools.chain((first_row,), row_iter), ROWS_PER_CHUNK)
                current_chunk = next(chunk_iter, None)
                while current_chunk is not None:
                    next_chunk = next(chunk_iter, None)
                    rows = [header_row]

                    for row in current_chunk:
                        rows.append([
                            Paragraph("" if row[h] is None else str(row[h]), cell_style)
                            for h in headers
                        ])

                    table = Table(rows, colWidths=col_widths, repeatRows=1)
                    table.setStyle(TableStyle([
                        ("GRID", (0, 0), (-1, -1), 0.25, colors.black),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ]))

                    elements.append(table)
                    if next_chunk is not None:
                        elements.append(PageBreak())
                    current_chunk = next_chunk

            doc.build(elements)

            pdf_bytes = output.getvalue()
            output.close()

            filename = f"{report_type.id if report_type else 'report'}-{timezone.now().strftime('%Y%m%d-%H%M%S')}.pdf"

            # ---------- 2) Write Excel to temp dir with given name ----------
            with tempfile.TemporaryDirectory() as temp_dir:
                local_path = os.path.join(temp_dir, filename)

                # Open the local file in binary write mode ('wb')
                with open(local_path, 'wb') as f:
                    f.write(pdf_bytes)
                
                logger.info("PDF written to temp path: %s", local_path)
                document = ReportExportService._upload_document(local_path, user)

                return document
            
        except Exception as e:
            logger.error("export_pdf failed: %s", e, exc_info=True)
            raise

    @staticmethod
    def export_json(report_data: Iterable[dict], user=None, report_type: Any = None) -> Document:
        """
        Export a report as a JSON file.

        Args:
            report_data: The report rows to export. May be any one-pass
                iterable (e.g. a generator). The JSON envelope is written
                to disk row-by-row rather than building the full ``data``
                list (and its serialised string) in memory first — required
                for 30k-40k row exports to stay within the worker's memory
                budget (VAMSG-1616).
            user: User performing the export.
            report_type: Type of report being exported.

        Returns:
            Document: The Document record created after upload.
        """
        try:
            row_iter = iter(report_data)
            filename = f"{report_type.id if report_type else 'report'}-{timezone.now().strftime('%Y%m%d-%H%M%S')}.json"

            with tempfile.TemporaryDirectory() as temp_dir:
                local_path = os.path.join(temp_dir, filename)

                with open(local_path, 'w', encoding='utf-8') as f:
                    f.write("{\n")
                    f.write(f"  \"report_type\": {json.dumps(report_type.name if report_type else 'report')},\n")
                    f.write(f"  \"generated_at\": {json.dumps(timezone.now().isoformat())},\n")
                    f.write("  \"data\": [\n")
                    for i, row in enumerate(row_iter):
                        prefix = ",\n" if i > 0 else ""
                        f.write(prefix + "    " + json.dumps(row, cls=DjangoJSONEncoder, ensure_ascii=False))
                    f.write("\n  ]\n}")

                logger.info("JSON written to temp path: %s", local_path)
                document = ReportExportService._upload_document(local_path, user)

                return document

        except Exception as e:
            logger.error("export_json failed: %s", e, exc_info=True)
            raise
    
