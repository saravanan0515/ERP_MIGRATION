
import pandas as pd

from pathlib import Path

from core.file_reader import (
    validate_excel_file,
    inspect_excel_file,
    get_excel_sheet_names,
    read_excel_file,
)


# ==================================================
# ERPNEXT ADAPTER CONFIGURATION
# ==================================================

DESTINATION_ERP_NAME = "ERPNext"

ADAPTER_VERSION = "1.0.0"


# ==================================================
# DESTINATION SYSTEM INFORMATION
# ==================================================

def get_destination_system_info():
    """Return information about the ERPNext adapter."""

    return {
        "erp_name": DESTINATION_ERP_NAME,
        "adapter_version": ADAPTER_VERSION,
        "supported_formats": [
            ".xlsx",
            ".xls",
            ".xlsm",
        ],
        "supported_operations": [
            "Import template inspection",
            "Worksheet selection",
            "Configurable header row",
            "Destination column inspection",
            "Template structure reading",
            "Destination data preparation",
        ],
    }


# ==================================================
# VALIDATE ERPNEXT TEMPLATE
# ==================================================

def validate_destination_file(template_file):
    """
    Validate an ERPNext Excel import template.

    This checks whether the workbook can be read.
    It does not assume a specific ERPNext DocType.
    """

    result = validate_excel_file(
        template_file
    )

    if not result["valid"]:
        return {
            "valid": False,
            "erp": DESTINATION_ERP_NAME,
            "errors": [
                result["error"]
            ],
            "sheet_names": [],
        }

    return {
        "valid": True,
        "erp": DESTINATION_ERP_NAME,
        "errors": [],
        "sheet_names": result["sheet_names"],
        "message": "ERPNext template is readable.",
    }


# ==================================================
# INSPECT ERPNEXT TEMPLATE
# ==================================================

def inspect_destination_file(template_file):
    """
    Inspect the ERPNext template before migration.

    Returns workbook information and worksheets.
    """

    validation = validate_destination_file(
        template_file
    )

    if not validation["valid"]:
        raise ValueError(
            "; ".join(validation["errors"])
        )

    information = inspect_excel_file(
        template_file
    )

    information["erp"] = DESTINATION_ERP_NAME

    return information


# ==================================================
# GET ERPNEXT WORKSHEETS
# ==================================================

def get_destination_sheets(template_file):
    """Retrieve worksheet names from the ERPNext template."""

    validation = validate_destination_file(
        template_file
    )

    if not validation["valid"]:
        raise ValueError(
            "; ".join(validation["errors"])
        )

    return get_excel_sheet_names(
        template_file
    )


# ==================================================
# LOAD ERPNEXT TEMPLATE DATA
# ==================================================

def load_destination_template(
    template_file,
    sheet_name=0,
    header_row=1,
    return_metadata=True,
):
    """
    Read the selected ERPNext template worksheet.

    Parameters:
        template_file:
            Uploaded ERPNext Excel template or file path.

        sheet_name:
            Worksheet name or zero-based index.

        header_row:
            Excel header row, starting from 1.

        return_metadata:
            Whether to return template metadata.

    The original workbook is not modified.
    """

    validation = validate_destination_file(
        template_file
    )

    if not validation["valid"]:
        raise ValueError(
            "; ".join(validation["errors"])
        )

    result = read_excel_file(
        template_file,
        sheet_name=sheet_name,
        header_row=header_row,
        return_metadata=True,
    )

    template_df = result["data"]

    metadata = result["metadata"]

    metadata.update({
        "destination_erp": DESTINATION_ERP_NAME,
        "adapter_version": ADAPTER_VERSION,
        "template_filename": getattr(
            template_file,
            "name",
            Path(template_file).name
            if isinstance(template_file, (str, Path))
            else "ERPNext_Template",
        ),
    })

    if return_metadata:

        return {
            "data": template_df,
            "metadata": metadata,
        }

    return template_df


# ==================================================
# DESTINATION COLUMN INFORMATION
# ==================================================

def get_destination_columns(template_df):
    """Return destination column information."""

    if not isinstance(template_df, pd.DataFrame):
        raise ValueError(
            "Destination template must be a pandas DataFrame."
        )

    columns = []

    for position, column in enumerate(template_df.columns):

        columns.append({
            "position": position + 1,
            "column_name": str(column),
            "data_type": str(
                template_df[column].dtype
            ),
            "empty_values": int(
                template_df[column].isna().sum()
            ),
            "unique_values": int(
                template_df[column].nunique(
                    dropna=True
                )
            ),
        })

    return columns


# ==================================================
# DESTINATION TEMPLATE SUMMARY
# ==================================================

def get_destination_summary(template_df):
    """Return a summary of the ERPNext template."""

    if not isinstance(template_df, pd.DataFrame):
        raise ValueError(
            "Destination template must be a pandas DataFrame."
        )

    return {
        "destination_erp": DESTINATION_ERP_NAME,
        "total_columns": len(
            template_df.columns
        ),
        "template_columns": list(
            template_df.columns
        ),
        "duplicate_headers": (
            template_df.columns[
                template_df.columns.duplicated()
            ].tolist()
        ),
        "existing_template_rows": len(
            template_df
        ),
    }


# ==================================================
# PREPARE DESTINATION DATAFRAME
# ==================================================

def prepare_destination_dataframe(
    source_df,
    destination_columns,
):
    """
    Create an empty destination DataFrame.

    The destination column order is preserved.

    No source data is copied automatically.
    Mapping engine handles that separately.
    """

    if not isinstance(source_df, pd.DataFrame):
        raise ValueError(
            "Source data must be a pandas DataFrame."
        )

    if not destination_columns:
        raise ValueError(
            "Destination columns are required."
        )

    return pd.DataFrame(
        index=range(len(source_df)),
        columns=destination_columns,
    )


# ==================================================
# DESTINATION ADAPTER PROFILE
# ==================================================

def get_destination_profile():
    """
    Return the ERPNext adapter profile.

    Actual template columns are read dynamically.
    """

    return {
        "erp_name": DESTINATION_ERP_NAME,
        "adapter_version": ADAPTER_VERSION,
        "file_type": "Excel",
        "supports_multiple_sheets": True,
        "supports_custom_header_row": True,
        "preserves_template_structure": True,
        "requires_template_file": True,
        "automatic_column_renaming": False,
        "destination_columns": "Read from uploaded template",
        "supports_api_import": False,
    }
