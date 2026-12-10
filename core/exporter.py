
import os
from pathlib import Path
from io import BytesIO
from copy import copy

import pandas as pd
from openpyxl import load_workbook


# ==================================================
# SUPPORTED DESTINATION FORMATS
# ==================================================

SUPPORTED_EXPORT_FORMATS = {
    ".xlsx",
    ".xlsm",
}


# ==================================================
# FILE INPUT
# ==================================================

def get_template_extension(template_file):

    if isinstance(template_file, (str, Path)):
        return Path(template_file).suffix.lower()

    filename = getattr(template_file, "name", "")

    return Path(filename).suffix.lower()


def prepare_template_source(template_file):

    if isinstance(template_file, (str, Path)):

        path = Path(template_file)

        if not path.exists():
            raise FileNotFoundError(
                f"Template file not found: {path}"
            )

        return str(path)

    if isinstance(template_file, bytes):
        return BytesIO(template_file)

    if hasattr(template_file, "getvalue"):
        return BytesIO(template_file.getvalue())

    if hasattr(template_file, "read"):
        template_file.seek(0)
        return BytesIO(template_file.read())

    raise ValueError(
        "Unsupported template input."
    )


# ==================================================
# WORKBOOK LOADING
# ==================================================

def load_template_workbook(template_file):

    extension = get_template_extension(template_file)

    if extension not in SUPPORTED_EXPORT_FORMATS:
        raise ValueError(
            "Export supports XLSX and XLSM destination templates. "
            "Convert older XLS templates to XLSX first."
        )

    source = prepare_template_source(template_file)

    try:

        workbook = load_workbook(
            source,
            keep_vba=(extension == ".xlsm"),
        )

        return workbook

    except Exception as error:

        raise ValueError(
            f"Unable to open destination template: {error}"
        ) from error


# ==================================================
# HEADER NORMALIZATION
# ==================================================

def normalize_header(value):

    if value is None:
        return ""

    return str(value).strip().casefold()


def get_worksheet_column_map(
    worksheet,
    header_row,
):
    """
    Identify worksheet columns using the selected header row.

    Returns:
        Dictionary of normalized header -> Excel column number.
    """

    column_map = {}

    duplicates = []

    for column_number in range(
        1,
        worksheet.max_column + 1
    ):

        header = worksheet.cell(
            row=header_row,
            column=column_number,
        ).value

        normalized = normalize_header(header)

        if not normalized:
            continue

        if normalized in column_map:
            duplicates.append(header)
        else:
            column_map[normalized] = column_number

    if duplicates:
        raise ValueError(
            f"Destination template contains duplicate headers: {duplicates}"
        )

    return column_map


# ==================================================
# EXCEL VALUE CONVERSION
# ==================================================

def convert_excel_value(value):

    if value is None:
        return None

    try:

        if pd.isna(value):
            return None

    except (TypeError, ValueError):
        pass

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if hasattr(value, "item"):

        try:
            return value.item()
        except (ValueError, TypeError):
            pass

    return value


# ==================================================
# CELL STYLE COPYING
# ==================================================

def copy_row_style(
    worksheet,
    source_row,
    destination_row,
):
    """
    Copy existing row styles when additional rows
    need to be created.
    """

    for column_number in range(
        1,
        worksheet.max_column + 1
    ):

        source_cell = worksheet.cell(
            row=source_row,
            column=column_number,
        )

        destination_cell = worksheet.cell(
            row=destination_row,
            column=column_number,
        )

        if source_cell.has_style:
            destination_cell._style = copy(
                source_cell._style
            )

        if source_cell.number_format:
            destination_cell.number_format = (
                source_cell.number_format
            )

        if source_cell.alignment:
            destination_cell.alignment = copy(
                source_cell.alignment
            )

        if source_cell.protection:
            destination_cell.protection = copy(
                source_cell.protection
            )

    source_dimension = worksheet.row_dimensions[source_row]
    destination_dimension = worksheet.row_dimensions[destination_row]

    destination_dimension.height = source_dimension.height
    destination_dimension.hidden = source_dimension.hidden


# ==================================================
# WORKSHEET DATA EXPORT
# ==================================================

def populate_template_worksheet(
    worksheet,
    mapped_df,
    header_row=1,
):
    """
    Populate an existing destination template worksheet.

    Keeps:
        Existing worksheet names
        Header row
        Other worksheets
        Existing cell formatting
        Workbook structure where supported

    Replaces:
        Existing data values in destination columns
        Below the selected header row.
    """

    if not isinstance(mapped_df, pd.DataFrame):
        raise ValueError(
            "Mapped data must be a pandas DataFrame."
        )

    if not isinstance(header_row, int) or header_row < 1:
        raise ValueError(
            "Header row must be a positive integer."
        )

    if header_row > worksheet.max_row:
        raise ValueError(
            "The selected header row does not exist."
        )

    if mapped_df.columns.duplicated().any():
        raise ValueError(
            "Mapped data contains duplicate column names."
        )

    worksheet_columns = get_worksheet_column_map(
        worksheet,
        header_row,
    )

    if not worksheet_columns:
        raise ValueError(
            "No column headers were found in the selected worksheet."
        )

    mapped_columns = {
        normalize_header(column): column
        for column in mapped_df.columns
    }

    missing_columns = [
        column
        for column in mapped_columns
        if column not in worksheet_columns
    ]

    if missing_columns:
        raise ValueError(
            "Mapped columns are missing from the destination "
            f"worksheet: {missing_columns}"
        )

    # Only write columns that exist in both locations.
    column_pairs = [
        (
            mapped_column,
            worksheet_columns[normalized],
        )
        for normalized, mapped_column in mapped_columns.items()
    ]

    # Remember the first existing data row's style.
    style_source_row = (
        header_row + 1
        if worksheet.max_row > header_row
        else None
    )

    # Clear previous data values in destination columns.
    # Formatting is retained.
    for row_number in range(
        header_row + 1,
        worksheet.max_row + 1
    ):

        for _, excel_column in column_pairs:

            worksheet.cell(
                row=row_number,
                column=excel_column,
            ).value = None

    # Write the new migrated records.
    for record_position in range(len(mapped_df)):

        excel_row = header_row + 1 + record_position

        # Copy style if the new row extends beyond the existing template.
        if (
            style_source_row is not None
            and excel_row > worksheet.max_row
        ):

            copy_row_style(
                worksheet,
                style_source_row,
                excel_row,
            )

        for dataframe_column, excel_column in column_pairs:

            value = convert_excel_value(
                mapped_df.iloc[record_position][dataframe_column]
            )

            cell = worksheet.cell(
                row=excel_row,
                column=excel_column,
            )

            cell.value = value

            # Prevent text beginning with "=" from being interpreted
            # as an Excel formula.
            if isinstance(value, str):
                cell.data_type = "s"

    return {
        "worksheet": worksheet.title,
        "records_exported": len(mapped_df),
        "columns_exported": len(column_pairs),
        "header_row": header_row,
    }


# ==================================================
# EXPORT TO FILE
# ==================================================

def export_migration_to_excel(
    template_file,
    mapped_df,
    output_path,
    sheet_name,
    header_row=1,
    overwrite=False,
):
    """
    Export migrated records into a copy of the destination template.

    The original destination template is never overwritten.

    Returns export metadata.
    """

    output_path = Path(output_path)

    if output_path.suffix.lower() not in SUPPORTED_EXPORT_FORMATS:
        raise ValueError(
            "Output file must use .xlsx or .xlsm extension."
        )

    if output_path.exists() and not overwrite:
        raise FileExistsError(
            f"Output already exists: {output_path}. "
            "Choose another filename or explicitly allow overwrite."
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    workbook = load_template_workbook(
        template_file
    )

    if sheet_name not in workbook.sheetnames:
        raise ValueError(
            f"Worksheet '{sheet_name}' does not exist. "
            f"Available worksheets: {workbook.sheetnames}"
        )

    worksheet = workbook[sheet_name]

    export_info = populate_template_worksheet(
        worksheet,
        mapped_df,
        header_row,
    )

    try:

        workbook.save(output_path)

    except Exception as error:

        raise RuntimeError(
            f"Unable to save migration workbook: {error}"
        ) from error

    finally:
        workbook.close()

    return {
        "success": True,
        "output_path": str(output_path.resolve()),
        "filename": output_path.name,
        "worksheet": export_info["worksheet"],
        "records_exported": export_info["records_exported"],
        "columns_exported": export_info["columns_exported"],
        "message": "Migration workbook exported successfully.",
    }


# ==================================================
# EXPORT TO MEMORY
# ==================================================

def export_migration_to_bytes(
    template_file,
    mapped_df,
    sheet_name,
    header_row=1,
):
    """
    Export a migrated workbook into memory.

    Useful for Streamlit download buttons.
    Does not require saving a permanent file.
    """

    workbook = load_template_workbook(
        template_file
    )

    try:

        if sheet_name not in workbook.sheetnames:
            raise ValueError(
                f"Worksheet '{sheet_name}' does not exist."
            )

        worksheet = workbook[sheet_name]

        export_info = populate_template_worksheet(
            worksheet,
            mapped_df,
            header_row,
        )

        output = BytesIO()

        workbook.save(output)

        output.seek(0)

        return {
            "file": output,
            "filename": "Migrated_ERP_Data.xlsx",
            "records_exported": export_info["records_exported"],
            "columns_exported": export_info["columns_exported"],
        }

    finally:
        workbook.close()
