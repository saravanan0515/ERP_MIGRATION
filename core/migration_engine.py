
import pandas as pd

from core.mapping_engine import (
    validate_mapping,
    create_mapped_preview,
)

from core.transformation import (
    transform_dataframe,
)

from core.validator import (
    validate_data,
)

from core.duplicate_detector import (
    detect_duplicates,
)


# ==================================================
# RESULT HELPERS
# ==================================================

def create_empty_issues():

    return pd.DataFrame(
        columns=[
            "Record",
            "Column",
            "Value",
            "Issue",
            "Severity",
            "Suggested Correction",
        ]
    )


def create_empty_duplicate_report():

    return pd.DataFrame(
        columns=[
            "Record",
            "Duplicate Record",
            "Column",
            "Value",
            "Duplicate Type",
            "Severity",
            "Suggested Action",
        ]
    )


def add_issue(
    issues,
    record,
    column,
    value,
    message,
    severity="ERROR",
    suggestion="Review this value.",
):

    issues.append({
        "Record": record,
        "Column": column,
        "Value": value,
        "Issue": message,
        "Severity": severity,
        "Suggested Correction": suggestion,
    })


# ==================================================
# RECORD STATUS
# ==================================================

def calculate_record_status(
    total_records,
    issues,
    duplicate_report,
    source_row_numbers=None,
):
    """
    Calculate record-level migration statuses.

    A record with an ERROR is failed.
    A record with only warnings can remain successful,
    but its warning is retained in the report.
    Duplicate records marked ERROR are failed.
    """

    statuses = {}

    if source_row_numbers is None:
        source_row_numbers = list(
            range(1, total_records + 1)
        )

    for row_number in source_row_numbers:
        statuses[row_number] = "SUCCESS"

    for issue in issues:

        record = issue.get("Record")

        if record not in statuses:
            continue

        severity = str(
            issue.get("Severity", "")
        ).upper()

        if severity == "ERROR":
            statuses[record] = "FAILED"

    if not duplicate_report.empty:

        for _, duplicate in duplicate_report.iterrows():

            record = duplicate["Record"]

            if record not in statuses:
                continue

            severity = str(
                duplicate["Severity"]
            ).upper()

            if severity == "ERROR":
                statuses[record] = "FAILED"

    return statuses


# ==================================================
# VALIDATION ISSUE CONVERSION
# ==================================================

def convert_validation_issues(validation_result):

    converted = []

    issue_df = validation_result.get("issues")

    if not isinstance(issue_df, pd.DataFrame):
        return converted

    for _, row in issue_df.iterrows():

        severity = str(
            row.get("Severity", "ERROR")
        ).upper()

        converted.append({
            "Record": row.get("Record", "-"),
            "Column": row.get("Column", "-"),
            "Value": row.get("Value"),
            "Issue": row.get("Issue", "Validation issue"),
            "Severity": severity,
            "Suggested Correction": row.get(
                "Suggested Correction",
                "Review and correct this value.",
            ),
        })

    return converted


# ==================================================
# MAIN MIGRATION ENGINE
# ==================================================

def run_migration(
    source_df,
    destination_df,
    mapping_df,
    transformation_rules=None,
    required_columns=None,
    field_rules=None,
    unique_columns=None,
    combination_columns=None,
    source_row_numbers=None,
    stop_on_warnings=False,
):
    """
    Execute a complete migration preparation workflow.

    Parameters:
        source_df:
            Original source ERP data.

        destination_df:
            Destination ERP template data.

        mapping_df:
            User mapping workbook data.

        transformation_rules:
            Optional transformation configuration.

        required_columns:
            Destination columns that must have values.

        field_rules:
            Destination field validation rules.

        unique_columns:
            Columns that must not contain duplicates.

        combination_columns:
            Groups of columns to check for duplicates.

        source_row_numbers:
            Original Excel row numbers for source records.

        stop_on_warnings:
            If True, warnings prevent final approval.

    Returns:
        Migration result containing mapped data,
        validation issues, duplicate reports,
        record statuses and summary.
    """

    # --------------------------------------------------
    # STEP 1: INPUT CHECKS
    # --------------------------------------------------

    if not isinstance(source_df, pd.DataFrame):
        raise ValueError(
            "Source data must be a pandas DataFrame."
        )

    if not isinstance(destination_df, pd.DataFrame):
        raise ValueError(
            "Destination template must be a pandas DataFrame."
        )

    if not isinstance(mapping_df, pd.DataFrame):
        raise ValueError(
            "Mapping data must be a pandas DataFrame."
        )

    if source_row_numbers is not None:

        if len(source_row_numbers) != len(source_df):
            raise ValueError(
                "Source row numbers do not match source record count."
            )

    total_records = len(source_df)

    if total_records == 0:
        raise ValueError(
            "Source file contains no records to migrate."
        )

    transformation_rules = transformation_rules or {}
    required_columns = required_columns or []
    field_rules = field_rules or {}
    unique_columns = unique_columns or []
    combination_columns = combination_columns or []

    if source_row_numbers is None:

        source_row_numbers = list(
            range(1, total_records + 1)
        )

    # --------------------------------------------------
    # STEP 2: VALIDATE MAPPING
    # --------------------------------------------------

    mapping_result = validate_mapping(
        source_df,
        destination_df,
        mapping_df,
    )

    if not mapping_result.get("valid"):

        return {
            "success": False,
            "status": "MAPPING_FAILED",
            "mapped_data": None,
            "validation_issues": create_empty_issues(),
            "duplicate_report": create_empty_duplicate_report(),
            "record_statuses": {},
            "mapping_result": mapping_result,
            "transformation_errors": pd.DataFrame(),
            "summary": {
                "total_records": total_records,
                "successful_records": 0,
                "failed_records": 0,
                "warning_count": 0,
                "duplicate_issues": 0,
                "mapping_errors": len(
                    mapping_result.get("errors", [])
                ),
            },
        }

    # --------------------------------------------------
    # STEP 3: CREATE MAPPED DATA
    # --------------------------------------------------

    mapped_df = create_mapped_preview(
        source_df,
        destination_df,
        mapping_df,
    )

    if not isinstance(mapped_df, pd.DataFrame):
        raise ValueError(
            "Unable to create mapped migration data."
        )

    # --------------------------------------------------
    # STEP 4: APPLY TRANSFORMATIONS
    # --------------------------------------------------

    transformation_result = transform_dataframe(
        mapped_df,
        transformation_rules,
    )

    mapped_df = transformation_result["data"]

    transformation_errors = transformation_result["errors"]

    # --------------------------------------------------
    # STEP 5: VALIDATE MIGRATED DATA
    # --------------------------------------------------

    validation_result = validate_data(
        mapped_df,
        required_columns=required_columns,
        field_rules=field_rules,
        unique_columns=None,
        source_row_numbers=source_row_numbers,
    )

    issues = convert_validation_issues(
        validation_result
    )

    # Add transformation errors to the main issue list.

    if not transformation_errors.empty:

        for _, row in transformation_errors.iterrows():

            position = int(row["Record"]) - 1

            original_record = (
                source_row_numbers[position]
                if 0 <= position < len(source_row_numbers)
                else row["Record"]
            )

            add_issue(
                issues,
                original_record,
                row["Column"],
                row["Value"],
                row["Error"],
                severity="ERROR",
                suggestion=(
                    "Correct the source value or update "
                    "the transformation rule."
                ),
            )

    # --------------------------------------------------
    # STEP 6: DETECT DUPLICATES
    # --------------------------------------------------

    duplicate_result = detect_duplicates(
        mapped_df,
        unique_columns=unique_columns,
        combination_columns=combination_columns,
        source_row_numbers=source_row_numbers,
    )

    duplicate_report = duplicate_result["duplicates"]

    # --------------------------------------------------
    # STEP 7: CALCULATE RECORD STATUSES
    # --------------------------------------------------

    record_statuses = calculate_record_status(
        total_records,
        issues,
        duplicate_report,
        source_row_numbers,
    )

    successful_records = sum(
        1
        for status in record_statuses.values()
        if status == "SUCCESS"
    )

    failed_records = sum(
        1
        for status in record_statuses.values()
        if status == "FAILED"
    )

    warning_count = sum(
        1
        for issue in issues
        if str(issue["Severity"]).upper() == "WARNING"
    )

    warning_count += sum(
        1
        for _, row in duplicate_report.iterrows()
        if str(row["Severity"]).upper() == "WARNING"
    )

    duplicate_issues = len(duplicate_report)

    # --------------------------------------------------
    # STEP 8: FINAL STATUS
    # --------------------------------------------------

    has_mapping_warnings = bool(
        mapping_result.get("warnings")
    )

    if failed_records > 0:

        final_status = "VALIDATION_FAILED"

    elif stop_on_warnings and (
        warning_count > 0 or has_mapping_warnings
    ):

        final_status = "REVIEW_REQUIRED"

    else:

        final_status = "READY_FOR_REVIEW"

    return {
        "success": failed_records == 0,
        "status": final_status,

        "mapped_data": mapped_df,

        "validation_issues": pd.DataFrame(
            issues,
            columns=[
                "Record",
                "Column",
                "Value",
                "Issue",
                "Severity",
                "Suggested Correction",
            ],
        ),

        "duplicate_report": duplicate_report,

        "record_statuses": record_statuses,

        "mapping_result": mapping_result,

        "transformation_errors": transformation_errors,

        "summary": {
            "total_records": total_records,
            "successful_records": successful_records,
            "failed_records": failed_records,
            "warning_count": warning_count,
            "duplicate_issues": duplicate_issues,
            "mapping_errors": len(
                mapping_result.get("errors", [])
            ),
            "mapping_warnings": len(
                mapping_result.get("warnings", [])
            ),
            "transformation_errors": len(
                transformation_errors
            ),
        },
    }
