
import pandas as pd


# ==================================================
# DUPLICATE DETECTION CONFIGURATION
# ==================================================

DUPLICATE_REPORT_COLUMNS = [
    "Record",
    "Duplicate Record",
    "Column",
    "Value",
    "Duplicate Type",
    "Severity",
    "Suggested Action",
]


# ==================================================
# VALUE NORMALIZATION
# ==================================================

def normalize_value(value):
    """
    Normalize values for duplicate comparison.

    Handles:
        Leading/trailing spaces
        Upper/lowercase differences
        Missing values
    """

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    normalized = str(value).strip().casefold()

    return normalized if normalized else None


# ==================================================
# ROW NUMBER HELPER
# ==================================================

def get_record_number(position, source_row_numbers=None):
    """Get original Excel row number when available."""

    if source_row_numbers is not None:
        return source_row_numbers[position]

    return position + 1


# ==================================================
# RESULT GENERATOR
# ==================================================

def create_result(duplicates=None, total_records=0):

    if duplicates is None:
        duplicates = pd.DataFrame(
            columns=DUPLICATE_REPORT_COLUMNS
        )

    total_duplicate_issues = len(duplicates)

    affected_records = (
        duplicates["Record"].nunique()
        if not duplicates.empty
        else 0
    )

    return {
        "has_duplicates": not duplicates.empty,
        "duplicates": duplicates,
        "summary": {
            "total_records": total_records,
            "total_duplicate_issues": total_duplicate_issues,
            "affected_records": affected_records,
        },
    }


# ==================================================
# SINGLE COLUMN DUPLICATE DETECTION
# ==================================================

def detect_column_duplicates(
    df,
    column,
    source_row_numbers=None,
    severity="Error",
):
    """
    Detect duplicate values in a single column.

    Example:
        employee_id
        supplier_code
        item_code
    """

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Input must be a pandas DataFrame.")

    if column not in df.columns:
        raise ValueError(
            f"Column '{column}' does not exist."
        )

    if source_row_numbers is not None:

        if len(source_row_numbers) != len(df):
            raise ValueError(
                "Source row numbers do not match record count."
            )

    values = df[column].apply(normalize_value)

    duplicate_mask = (
        values.notna()
        & values.duplicated(keep=False)
    )

    duplicates = []

    duplicate_positions = [
        position
        for position, is_duplicate in enumerate(duplicate_mask)
        if is_duplicate
    ]

    for position in duplicate_positions:

        duplicate_value = values.iloc[position]

        matching_positions = [
            other_position
            for other_position in duplicate_positions
            if values.iloc[other_position] == duplicate_value
        ]

        current_record = get_record_number(
            position,
            source_row_numbers
        )

        # Identify the first other matching record.
        other_position = next(
            (
                item
                for item in matching_positions
                if item != position
            ),
            None
        )

        other_record = (
            get_record_number(
                other_position,
                source_row_numbers
            )
            if other_position is not None
            else "-"
        )

        duplicates.append({
            "Record": current_record,
            "Duplicate Record": other_record,
            "Column": column,
            "Value": df.iloc[position][column],
            "Duplicate Type": "Single Column",
            "Severity": severity,
            "Suggested Action": (
                "Review both records and confirm whether "
                "they represent the same business record."
            ),
        })

    return pd.DataFrame(
        duplicates,
        columns=DUPLICATE_REPORT_COLUMNS
    )


# ==================================================
# MULTIPLE COLUMN DUPLICATE DETECTION
# ==================================================

def detect_combination_duplicates(
    df,
    columns,
    source_row_numbers=None,
    severity="Warning",
):
    """
    Detect duplicate combinations of multiple columns.

    Example:
        Supplier Name + Tax ID
        Customer Name + Email
        Item Name + Item Group
    """

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Input must be a pandas DataFrame.")

    if not columns:
        raise ValueError(
            "At least one column must be provided."
        )

    missing_columns = [
        column
        for column in columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Columns not found: {missing_columns}"
        )

    if source_row_numbers is not None:

        if len(source_row_numbers) != len(df):
            raise ValueError(
                "Source row numbers do not match record count."
            )

    normalized = df[columns].apply(
        lambda column: column.map(normalize_value)
    )

    # Ignore records where every combination field is empty.
    valid_mask = normalized.notna().any(axis=1)

    duplicate_mask = (
        valid_mask
        & normalized.duplicated(keep=False)
    )

    duplicates = []

    duplicate_positions = [
        position
        for position, is_duplicate in enumerate(duplicate_mask)
        if is_duplicate
    ]

    for position in duplicate_positions:

        current_key = tuple(
            normalized.iloc[position].tolist()
        )

        matching_positions = [
            other_position
            for other_position in duplicate_positions
            if tuple(normalized.iloc[other_position].tolist())
            == current_key
        ]

        other_position = next(
            (
                item
                for item in matching_positions
                if item != position
            ),
            None
        )

        current_record = get_record_number(
            position,
            source_row_numbers
        )

        other_record = (
            get_record_number(
                other_position,
                source_row_numbers
            )
            if other_position is not None
            else "-"
        )

        original_values = df.iloc[position][columns].to_dict()

        duplicates.append({
            "Record": current_record,
            "Duplicate Record": other_record,
            "Column": ", ".join(columns),
            "Value": str(original_values),
            "Duplicate Type": "Multiple Column Combination",
            "Severity": severity,
            "Suggested Action": (
                "Compare the combined field values and "
                "confirm whether this is a duplicate."
            ),
        })

    return pd.DataFrame(
        duplicates,
        columns=DUPLICATE_REPORT_COLUMNS
    )


# ==================================================
# COMPARE SOURCE AGAINST DESTINATION RECORDS
# ==================================================

def compare_with_existing_records(
    source_df,
    destination_df,
    source_column,
    destination_column,
    source_row_numbers=None,
):
    """
    Find source records whose identifier already exists
    in destination records.

    The two identifier columns can have different names.
    """

    if not isinstance(source_df, pd.DataFrame):
        raise ValueError("Source must be a DataFrame.")

    if not isinstance(destination_df, pd.DataFrame):
        raise ValueError("Destination must be a DataFrame.")

    if source_column not in source_df.columns:
        raise ValueError(
            f"Source column '{source_column}' not found."
        )

    if destination_column not in destination_df.columns:
        raise ValueError(
            f"Destination column '{destination_column}' not found."
        )

    if source_row_numbers is not None:

        if len(source_row_numbers) != len(source_df):
            raise ValueError(
                "Source row numbers do not match source record count."
            )

    existing_values = {
        normalize_value(value)
        for value in destination_df[destination_column]
        if normalize_value(value) is not None
    }

    duplicates = []

    for position in range(len(source_df)):

        value = source_df.iloc[position][source_column]

        normalized = normalize_value(value)

        if normalized is None:
            continue

        if normalized in existing_values:

            duplicates.append({
                "Record": get_record_number(
                    position,
                    source_row_numbers
                ),
                "Duplicate Record": "Existing destination",
                "Column": source_column,
                "Value": value,
                "Duplicate Type": "Existing Destination Match",
                "Severity": "Warning",
                "Suggested Action": (
                    "Check whether this record already exists "
                    "in the destination ERP before importing."
                ),
            })

    return pd.DataFrame(
        duplicates,
        columns=DUPLICATE_REPORT_COLUMNS
    )


# ==================================================
# UNIVERSAL DUPLICATE DETECTION
# ==================================================

def detect_duplicates(
    df,
    unique_columns=None,
    combination_columns=None,
    source_row_numbers=None,
):
    """
    Run duplicate detection for configured columns.

    Parameters:
        df:
            DataFrame to inspect.

        unique_columns:
            Columns where duplicate values are errors.

        combination_columns:
            Groups of columns where matching combinations
            should be flagged as warnings.

        source_row_numbers:
            Original Excel row numbers.

    Returns:
        has_duplicates
        duplicates
        summary
    """

    if not isinstance(df, pd.DataFrame):
        raise ValueError(
            "Input must be a pandas DataFrame."
        )

    if source_row_numbers is not None:

        if len(source_row_numbers) != len(df):
            raise ValueError(
                "Source row numbers do not match record count."
            )

    unique_columns = unique_columns or []
    combination_columns = combination_columns or []

    reports = []

    # Single-column duplicate checks.

    for column in unique_columns:

        report = detect_column_duplicates(
            df,
            column,
            source_row_numbers,
            severity="Error",
        )

        if not report.empty:
            reports.append(report)

    # Multiple-column duplicate checks.

    for columns in combination_columns:

        report = detect_combination_duplicates(
            df,
            columns,
            source_row_numbers,
            severity="Warning",
        )

        if not report.empty:
            reports.append(report)

    if reports:
        final_report = pd.concat(
            reports,
            ignore_index=True
        )
    else:
        final_report = pd.DataFrame(
            columns=DUPLICATE_REPORT_COLUMNS
        )

    return create_result(
        final_report,
        total_records=len(df)
    )


