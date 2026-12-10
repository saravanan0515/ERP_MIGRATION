
import pandas as pd

from pathlib import Path

from core.file_reader import (
    validate_excel_file,
    inspect_excel_file,
    get_excel_sheet_names,
    read_excel_file,
)


# ==================================================
# EPROMISE ADAPTER CONFIGURATION
# ==================================================

SOURCE_ERP_NAME = "ePromise"

ADAPTER_VERSION = "1.0.0"


# ==================================================
# SOURCE SYSTEM INFORMATION
# ==================================================

def get_source_system_info():
    """Return information about the ePromise adapter."""

    return {
        "erp_name": SOURCE_ERP_NAME,
        "adapter_version": ADAPTER_VERSION,
        "supported_formats": [
            ".xlsx",
            ".xls",
            ".xlsm",
        ],
        "supported_operations": [
            "Excel file inspection",
            "Worksheet selection",
            "Configurable header row",
            "Source data reading",
            "Column inspection",
            "Source row tracking",
        ],
    }


# ==================================================
# VALIDATE EPROMISE EXPORT
# ==================================================

def validate_source_file(source_file):
    """
    Validate an ePromise export file.

    This checks the Excel file structure.
    It does not assume specific employee,
    supplier, customer, or item columns.
    """

    result = validate_excel_file(source_file)

    if not result["valid"]:
        return {
            "valid": False,
            "erp": SOURCE_ERP_NAME,
            "errors": [
                result["error"]
            ],
            "sheet_names": [],
        }

    return {
        "valid": True,
        "erp": SOURCE_ERP_NAME,
        "errors": [],
        "sheet_names": result["sheet_names"],
        "message": "ePromise export file is readable.",
    }


# ==================================================
# INSPECT EPROMISE EXPORT
# ==================================================

def inspect_source_file(source_file):
    """
    Inspect an ePromise export before reading its data.

    Returns:
        Filename
        File extension
        Worksheet names
        Number of worksheets
    """

    validation = validate_source_file(source_file)

    if not validation["valid"]:
        raise ValueError(
            "; ".join(validation["errors"])
        )

    information = inspect_excel_file(
        source_file
    )

    information["erp"] = SOURCE_ERP_NAME

    return information


# ==================================================
# GET WORKSHEET NAMES
# ==================================================

def get_source_sheets(source_file):
    """Retrieve available worksheets from an ePromise export."""

    validation = validate_source_file(source_file)

    if not validation["valid"]:
        raise ValueError(
            "; ".join(validation["errors"])
        )

    return get_excel_sheet_names(
        source_file
    )


# ==================================================
# LOAD EPROMISE DATA
# ==================================================

def load_source_data(
    source_file,
    sheet_name=0,
    header_row=1,
    return_metadata=True,
):
    """
    Load data from an ePromise Excel export.

    Parameters:
        source_file:
            Uploaded Excel file or file path.

        sheet_name:
            Worksheet name or zero-based index.

        header_row:
            Actual Excel header row, starting from 1.

        return_metadata:
            Whether to return worksheet and row metadata.

    Important:
        No source columns are renamed.
        No source records are deleted.
        Original source file is not modified.
    """

    validation = validate_source_file(
        source_file
    )

    if not validation["valid"]:
        raise ValueError(
            "; ".join(validation["errors"])
        )

    result = read_excel_file(
        source_file,
        sheet_name=sheet_name,
        header_row=header_row,
        return_metadata=True,
    )

    source_df = result["data"]

    metadata = result["metadata"]

    metadata.update({
        "source_erp": SOURCE_ERP_NAME,
        "adapter_version": ADAPTER_VERSION,
        "source_filename": getattr(
            source_file,
            "name",
            Path(source_file).name
            if isinstance(source_file, (str, Path))
            else "ePromise_Export",
        ),
    })

    if return_metadata:

        return {
            "data": source_df,
            "metadata": metadata,
        }

    return source_df


# ==================================================
# SOURCE COLUMN INFORMATION
# ==================================================

def get_source_columns(source_df):
    """Return column information without changing the DataFrame."""

    if not isinstance(source_df, pd.DataFrame):
        raise ValueError(
            "Source data must be a pandas DataFrame."
        )

    columns = []

    for position, column in enumerate(source_df.columns):

        columns.append({
            "position": position + 1,
            "column_name": str(column),
            "data_type": str(
                source_df[column].dtype
            ),
            "empty_values": int(
                source_df[column].isna().sum()
            ),
            "unique_values": int(
                source_df[column].nunique(
                    dropna=True
                )
            ),
        })

    return columns


# ==================================================
# SOURCE DATA SUMMARY
# ==================================================

def get_source_summary(source_df):
    """Return a general summary of ePromise source data."""

    if not isinstance(source_df, pd.DataFrame):
        raise ValueError(
            "Source data must be a pandas DataFrame."
        )

    return {
        "source_erp": SOURCE_ERP_NAME,
        "total_records": len(source_df),
        "total_columns": len(source_df.columns),
        "columns": list(
            source_df.columns
        ),
        "duplicate_headers": (
            source_df.columns[
                source_df.columns.duplicated()
            ].tolist()
        ),
        "empty_rows": int(
            source_df.isna().all(axis=1).sum()
        ),
    }


# ==================================================
# SOURCE ADAPTER PROFILE
# ==================================================

def get_source_profile():
    """
    Return the ePromise adapter profile.

    Column mappings are intentionally not hardcoded.
    Actual column names must come from the user's
    real ePromise export and mapping workbook.
    """

    return {
        "erp_name": SOURCE_ERP_NAME,
        "adapter_version": ADAPTER_VERSION,
        "file_type": "Excel",
        "supports_multiple_sheets": True,
        "supports_custom_header_row": True,
        "requires_mapping_file": True,
        "column_mapping": "User supplied",
        "automatic_column_renaming": False,
        "source_file_modification": False,
    }
