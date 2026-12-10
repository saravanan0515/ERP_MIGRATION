
from pathlib import Path
from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ==================================================
# REPORT CONFIGURATION
# ==================================================

REPORT_VERSION = "1.0"

MIGRATION_REPORT_COLUMNS = [
    "Migration ID",
    "Migration Name",
    "Migration Date",
    "Source ERP",
    "Destination ERP",
    "Module",
    "Source File",
    "Destination Template",
    "Output File",
    "Total Source Records",
    "Successful Records",
    "Failed Records",
    "Warning Count",
    "Duplicate Issues",
    "Mapping Errors",
    "Mapping Warnings",
    "Transformation Errors",
    "Final Status",
]

ERROR_REPORT_COLUMNS = [
    "Source Row",
    "Column",
    "Original Value",
    "Error Description",
    "Severity",
    "Suggested Correction",
    "Exported Status",
]


# ==================================================
# GENERAL HELPERS
# ==================================================

def safe_value(value):
    """Convert values into safe report-friendly values."""

    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    if isinstance(value, (dict, list, tuple)):
        return str(value)

    return value


def safe_filename(value):
    """Remove unsafe characters from a filename."""

    import re

    value = str(value).strip()

    value = re.sub(
        r'[<>:"/\\|?*\x00-\x1f]',
        "_",
        value,
    )

    value = value.strip(" .")

    return value or "Migration"


def create_migration_id():
    """Generate a unique migration identifier."""

    return datetime.now().strftime(
        "MIG-%Y%m%d-%H%M%S-%f"
    )


# ==================================================
# REPORT STYLING
# ==================================================

def style_worksheet(worksheet):

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78",
    )

    header_font = Font(
        bold=True,
        color="FFFFFF",
        size=10,
    )

    thin_border = Border(
        bottom=Side(
            style="thin",
            color="D9E2F3",
        )
    )

    for cell in worksheet[1]:

        cell.fill = header_fill
        cell.font = header_font

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

        cell.border = thin_border

    worksheet.freeze_panes = "A2"

    worksheet.auto_filter.ref = worksheet.dimensions

    worksheet.row_dimensions[1].height = 35

    for column_cells in worksheet.columns:

        column_letter = get_column_letter(
            column_cells[0].column
        )

        max_length = 0

        for cell in column_cells:

            value = safe_value(cell.value)

            length = len(str(value)) if value != "" else 0

            max_length = max(max_length, length)

        worksheet.column_dimensions[column_letter].width = min(
            max(max_length + 3, 14),
            45,
        )


# ==================================================
# DATAFRAME TO EXCEL
# ==================================================

def dataframe_to_excel_bytes(
    dataframe,
    sheet_name="Report",
):
    """Convert a DataFrame into a formatted Excel workbook in memory."""

    if not isinstance(dataframe, pd.DataFrame):
        raise ValueError(
            "Report data must be a pandas DataFrame."
        )

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl",
    ) as writer:

        dataframe.to_excel(
            writer,
            index=False,
            sheet_name=sheet_name[:31],
        )

        worksheet = writer.sheets[sheet_name[:31]]

        style_worksheet(worksheet)

    output.seek(0)

    return output


# ==================================================
# MIGRATION REPORT DATA
# ==================================================

def create_migration_report(
    migration_result,
    migration_details=None,
):
    """
    Create one-row migration summary report.

    migration_details example:

    {
        "migration_id": "MIG-001",
        "migration_name": "Employee Migration",
        "source_erp": "ePromise",
        "destination_erp": "ERPNext",
        "module": "Employees",
        "source_file": "employees.xlsx",
        "destination_template": "employee_template.xlsx",
        "output_file": "Migrated_Employees.xlsx"
    }
    """

    if not isinstance(migration_result, dict):
        raise ValueError(
            "Migration result must be a dictionary."
        )

    details = migration_details or {}

    summary = migration_result.get("summary", {})

    mapping_result = migration_result.get(
        "mapping_result",
        {},
    )

    report_data = {
        "Migration ID": details.get(
            "migration_id",
            create_migration_id(),
        ),

        "Migration Name": details.get(
            "migration_name",
            "ERP Data Migration",
        ),

        "Migration Date": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "Source ERP": details.get(
            "source_erp",
            "Not specified",
        ),

        "Destination ERP": details.get(
            "destination_erp",
            "Not specified",
        ),

        "Module": details.get(
            "module",
            "Not specified",
        ),

        "Source File": details.get(
            "source_file",
            "",
        ),

        "Destination Template": details.get(
            "destination_template",
            "",
        ),

        "Output File": details.get(
            "output_file",
            "",
        ),

        "Total Source Records": summary.get(
            "total_records",
            0,
        ),

        "Successful Records": summary.get(
            "successful_records",
            0,
        ),

        "Failed Records": summary.get(
            "failed_records",
            0,
        ),

        "Warning Count": summary.get(
            "warning_count",
            0,
        ),

        "Duplicate Issues": summary.get(
            "duplicate_issues",
            0,
        ),

        "Mapping Errors": summary.get(
            "mapping_errors",
            len(mapping_result.get("errors", [])),
        ),

        "Mapping Warnings": summary.get(
            "mapping_warnings",
            len(mapping_result.get("warnings", [])),
        ),

        "Transformation Errors": summary.get(
            "transformation_errors",
            0,
        ),

        "Final Status": migration_result.get(
            "status",
            "UNKNOWN",
        ),
    }

    return pd.DataFrame(
        [report_data],
        columns=MIGRATION_REPORT_COLUMNS,
    )


# ==================================================
# ERROR REPORT
# ==================================================

def create_error_report(
    migration_result,
):
    """
    Combine validation, transformation and duplicate
    issues into one error report.
    """

    if not isinstance(migration_result, dict):
        raise ValueError(
            "Migration result must be a dictionary."
        )

    error_rows = []

    validation_issues = migration_result.get(
        "validation_issues"
    )

    if isinstance(validation_issues, pd.DataFrame):

        for _, row in validation_issues.iterrows():

            severity = str(
                row.get("Severity", "ERROR")
            ).upper()

            error_rows.append({
                "Source Row": row.get("Record", "-"),
                "Column": row.get("Column", "-"),
                "Original Value": safe_value(
                    row.get("Value")
                ),
                "Error Description": row.get(
                    "Issue",
                    "Validation issue",
                ),
                "Severity": severity,
                "Suggested Correction": row.get(
                    "Suggested Correction",
                    "Review this value.",
                ),
                "Exported Status": (
                    "Not exported"
                    if severity == "ERROR"
                    else "Requires review"
                ),
            })

    # Include duplicate issues.

    duplicate_report = migration_result.get(
        "duplicate_report"
    )

    if isinstance(duplicate_report, pd.DataFrame):

        for _, row in duplicate_report.iterrows():

            severity = str(
                row.get("Severity", "WARNING")
            ).upper()

            error_rows.append({
                "Source Row": row.get("Record", "-"),
                "Column": row.get("Column", "-"),
                "Original Value": safe_value(
                    row.get("Value")
                ),
                "Error Description": (
                    "Duplicate detected: "
                    + str(row.get("Duplicate Type", "Duplicate"))
                    + ". Matching record: "
                    + str(row.get("Duplicate Record", "-"))
                ),
                "Severity": severity,
                "Suggested Correction": row.get(
                    "Suggested Action",
                    "Review the duplicate record.",
                ),
                "Exported Status": (
                    "Not exported"
                    if severity == "ERROR"
                    else "Requires review"
                ),
            })

    return pd.DataFrame(
        error_rows,
        columns=ERROR_REPORT_COLUMNS,
    )


# ==================================================
# TEXT SUMMARY REPORT
# ==================================================

def create_summary_text(
    migration_result,
    migration_details=None,
):
    """Generate a readable migration summary in TXT format."""

    details = migration_details or {}

    summary = migration_result.get(
        "summary",
        {},
    )

    mapping_result = migration_result.get(
        "mapping_result",
        {},
    )

    lines = [
        "=" * 60,
        "ERP DATA MIGRATION SUMMARY",
        "=" * 60,
        "",
        f"Migration ID: {details.get('migration_id', 'Not specified')}",
        f"Migration Name: {details.get('migration_name', 'ERP Data Migration')}",
        f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Source ERP: {details.get('source_erp', 'Not specified')}",
        f"Destination ERP: {details.get('destination_erp', 'Not specified')}",
        f"Module: {details.get('module', 'Not specified')}",
        "",
        "-" * 60,
        "INPUT AND OUTPUT FILES",
        "-" * 60,
        f"Source File: {details.get('source_file', 'Not specified')}",
        f"Destination Template: {details.get('destination_template', 'Not specified')}",
        f"Output File: {details.get('output_file', 'Not generated')}",
        "",
        "-" * 60,
        "RECORD SUMMARY",
        "-" * 60,
        f"Total Records: {summary.get('total_records', 0)}",
        f"Successful Records: {summary.get('successful_records', 0)}",
        f"Failed Records: {summary.get('failed_records', 0)}",
        f"Warnings: {summary.get('warning_count', 0)}",
        f"Duplicate Issues: {summary.get('duplicate_issues', 0)}",
        "",
        "-" * 60,
        "MAPPING SUMMARY",
        "-" * 60,
        f"Mapping Errors: {summary.get('mapping_errors', len(mapping_result.get('errors', [])))}",
        f"Mapping Warnings: {summary.get('mapping_warnings', len(mapping_result.get('warnings', [])))}",
        f"Transformation Errors: {summary.get('transformation_errors', 0)}",
        "",
        "-" * 60,
        "FINAL STATUS",
        "-" * 60,
        str(migration_result.get('status', 'UNKNOWN')),
        "",
        "Note: This report describes migration preparation and validation.",
        "It does not independently confirm that records were imported",
        "into the destination ERP.",
        "",
        "=" * 60,
    ]

    return "\n".join(lines)


# ==================================================
# SAVE REPORT FILES
# ==================================================

def save_migration_reports(
    migration_result,
    output_directory,
    migration_details=None,
):
    """
    Save three migration report files:

        Migration_Report.xlsx
        Error_Report.xlsx
        Migration_Summary.txt

    A dedicated migration folder is created.
    Existing report files are never overwritten.
    """

    output_directory = Path(output_directory)

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    details = migration_details or {}

    migration_id = details.get(
        "migration_id",
        create_migration_id(),
    )

    migration_name = safe_filename(
        details.get(
            "migration_name",
            "ERP_Migration",
        )
    )

    folder_name = safe_filename(
        f"{migration_id}_{migration_name}"
    )

    migration_folder = output_directory / folder_name

    # Avoid overwriting a previous migration folder.
    if migration_folder.exists():
        raise FileExistsError(
            f"Migration report folder already exists: {migration_folder}"
        )

    migration_folder.mkdir(
        parents=True,
        exist_ok=False,
    )

    try:

        migration_report = create_migration_report(
            migration_result,
            details,
        )

        error_report = create_error_report(
            migration_result,
        )

        summary_text = create_summary_text(
            migration_result,
            details,
        )

        migration_report_path = (
            migration_folder / "Migration_Report.xlsx"
        )

        error_report_path = (
            migration_folder / "Error_Report.xlsx"
        )

        summary_path = (
            migration_folder / "Migration_Summary.txt"
        )

        migration_report.to_excel(
            migration_report_path,
            index=False,
            engine="openpyxl",
        )

        error_report.to_excel(
            error_report_path,
            index=False,
            engine="openpyxl",
        )

        # Apply formatting to the Excel reports.
        from openpyxl import load_workbook

        for report_path in [
            migration_report_path,
            error_report_path,
        ]:

            workbook = load_workbook(report_path)

            try:
                for worksheet in workbook.worksheets:
                    style_worksheet(worksheet)

                workbook.save(report_path)

            finally:
                workbook.close()

        summary_path.write_text(
            summary_text,
            encoding="utf-8",
        )

        return {
            "success": True,
            "migration_folder": str(
                migration_folder.resolve()
            ),
            "migration_report": str(
                migration_report_path.resolve()
            ),
            "error_report": str(
                error_report_path.resolve()
            ),
            "summary_report": str(
                summary_path.resolve()
            ),
            "total_error_rows": len(error_report),
            "message": "Migration reports generated successfully.",
        }

    except Exception:
        # Remove the incomplete report folder.
        import shutil

        shutil.rmtree(
            migration_folder,
            ignore_errors=True,
        )

        raise


# ==================================================
# REPORTS FOR STREAMLIT DOWNLOADS
# ==================================================

def generate_report_downloads(
    migration_result,
    migration_details=None,
):
    """Prepare all three reports for Streamlit download buttons."""

    migration_report = create_migration_report(
        migration_result,
        migration_details,
    )

    error_report = create_error_report(
        migration_result,
    )

    summary_text = create_summary_text(
        migration_result,
        migration_details,
    )

    return {
        "migration_report": dataframe_to_excel_bytes(
            migration_report,
            "Migration Report",
        ),

        "error_report": dataframe_to_excel_bytes(
            error_report,
            "Error Report",
        ),

        "summary_report": summary_text.encode("utf-8"),
    }
