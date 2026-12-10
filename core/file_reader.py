"""Reliable Excel reader used by the ERP migration application.

Contract:
    read_excel_file(..., return_metadata=False) -> DataFrame
    read_excel_file(..., return_metadata=True)  -> (DataFrame, metadata_dict)

Excel row numbers shown to users are 1-based.
"""

from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union

import pandas as pd

SUPPORTED_EXTENSIONS = {".xlsx", ".xlsm", ".xls"}


def _get_filename(source: Any) -> str:
    if isinstance(source, (str, Path)):
        return str(source)
    return str(getattr(source, "name", "") or getattr(source, "filename", "") or "")


def _get_extension(source: Any) -> str:
    return Path(_get_filename(source)).suffix.lower()


def _fresh_source(source: Any):
    """Return a source positioned at byte zero without losing its filename."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Excel file not found: {path}")
        return path

    if isinstance(source, (bytes, bytearray)):
        return BytesIO(source)

    if hasattr(source, "getvalue"):
        data = source.getvalue()
        fresh = BytesIO(data)
        name = _get_filename(source)
        if name:
            fresh.name = name
        return fresh

    if hasattr(source, "read"):
        try:
            source.seek(0)
        except Exception:
            pass
        data = source.read()
        fresh = BytesIO(data)
        name = _get_filename(source)
        if name:
            fresh.name = name
        return fresh

    raise TypeError("Expected an Excel file path, bytes, or uploaded file object.")


def _validate_source(source: Any):
    filename = _get_filename(source)
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported Excel file type '{extension or 'unknown'}'. "
            "Please upload .xlsx, .xlsm, or .xls."
        )
    return _fresh_source(source), filename, extension


def _clean_headers(columns) -> List[str]:
    cleaned = []
    seen = {}
    for index, value in enumerate(columns, start=1):
        if pd.isna(value) or str(value).strip() == "":
            base = f"Unnamed_{index}"
        else:
            base = str(value).strip()
        count = seen.get(base, 0) + 1
        seen[base] = count
        cleaned.append(base if count == 1 else f"{base}_{count}")
    return cleaned


def get_excel_sheet_names(file_source) -> List[str]:
    prepared, _, _ = _validate_source(file_source)
    with pd.ExcelFile(prepared) as workbook:
        return list(workbook.sheet_names)


def validate_excel_file(file_source) -> Dict[str, Any]:
    try:
        prepared, filename, extension = _validate_source(file_source)
        with pd.ExcelFile(prepared) as workbook:
            sheets = list(workbook.sheet_names)
        return {
            "valid": True,
            "filename": filename,
            "extension": extension,
            "sheet_names": sheets,
            "error": None,
        }
    except Exception as exc:
        return {
            "valid": False,
            "filename": _get_filename(file_source),
            "extension": _get_extension(file_source),
            "sheet_names": [],
            "error": str(exc),
        }


def inspect_excel_file(file_source, preview_rows: int = 10) -> Dict[str, Any]:
    prepared, filename, extension = _validate_source(file_source)
    previews = {}
    with pd.ExcelFile(prepared) as workbook:
        for sheet in workbook.sheet_names:
            previews[sheet] = pd.read_excel(
                workbook, sheet_name=sheet, nrows=max(1, int(preview_rows))
            )
        names = list(workbook.sheet_names)
    return {
        "filename": filename,
        "extension": extension,
        "sheet_names": names,
        "previews": previews,
    }


def read_excel_file(
    file_source,
    sheet_name=0,
    header_row: int = 1,
    return_metadata: bool = False,
):
    """Read a worksheet. `header_row` is the visible Excel row number (starts at 1)."""
    if not isinstance(header_row, int) or header_row < 1:
        raise ValueError("Header row must be a whole number greater than or equal to 1.")

    prepared, filename, extension = _validate_source(file_source)

    try:
        with pd.ExcelFile(prepared) as workbook:
            sheet_names = list(workbook.sheet_names)
            if isinstance(sheet_name, int):
                if sheet_name < 0 or sheet_name >= len(sheet_names):
                    raise ValueError(
                        f"Worksheet index {sheet_name} is out of range. "
                        f"Available worksheets: {sheet_names}"
                    )
                selected_sheet = sheet_names[sheet_name]
            else:
                selected_sheet = str(sheet_name)
                if selected_sheet not in sheet_names:
                    raise ValueError(
                        f"Worksheet '{selected_sheet}' was not found. "
                        f"Available worksheets: {sheet_names}"
                    )

            # Passing the ExcelFile object avoids reopening/consuming the stream.
            df = pd.read_excel(
                workbook,
                sheet_name=selected_sheet,
                header=header_row - 1,
            )

        df.columns = _clean_headers(df.columns)
        # DataFrame index 0 corresponds to the first row immediately below header.
        source_row_numbers = [int(i) + header_row + 1 for i in range(len(df))]

        metadata = {
            "filename": filename,
            "extension": extension,
            "sheet_name": selected_sheet,
            "sheet_names": sheet_names,
            "header_row": header_row,
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": list(df.columns),
            "source_row_numbers": source_row_numbers,
        }

        if return_metadata:
            return df, metadata
        return df

    except Exception as exc:
        raise RuntimeError(
            f"Could not read worksheet '{sheet_name}' from '{filename}': {exc}"
        ) from exc


def prepare_excel_source_data(file_source, sheet_name=0, header_row=1):
    return read_excel_file(
        file_source,
        sheet_name=sheet_name,
        header_row=header_row,
        return_metadata=True,
    )
