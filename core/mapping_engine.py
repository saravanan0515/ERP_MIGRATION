
import re
import pandas as pd


# ==================================================
# CONFIGURATION
# ==================================================

REQUIRED_COLUMNS = [
    "ERPNext New Column",
    "ePromise Old Column",
]


# ==================================================
# COLUMN NORMALIZATION
# ==================================================

def normalize_column_name(column):
    """
    Normalize column names for flexible comparison.

    Example:
        First Name  -> firstname
        first_name  -> firstname
        FIRST-NAME  -> firstname
    """

    if column is None:
        return ""

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(column).strip().casefold()
    )


def check_duplicate_headers(columns):
    """Find duplicate headers after normalization."""

    normalized = [
        normalize_column_name(column)
        for column in columns
    ]

    return sorted({
        name
        for name in normalized
        if name and normalized.count(name) > 1
    })


def build_column_lookup(columns):
    """Build a normalized header lookup."""

    lookup = {}

    for column in columns:

        normalized = normalize_column_name(column)

        if normalized and normalized not in lookup:
            lookup[normalized] = column

    return lookup


# ==================================================
# VALIDATION RESULT
# ==================================================

def create_result(
    valid,
    errors=None,
    warnings=None,
    mapping=None,
    unmapped_source=None,
    unmapped_destination=None,
):
    """Return a consistent mapping validation result."""

    return {
        "valid": valid,
        "errors": errors or [],
        "warnings": warnings or [],
        "mapping": (
            mapping
            if mapping is not None
            else pd.DataFrame(columns=REQUIRED_COLUMNS)
        ),
        "unmapped_source": unmapped_source or [],
        "unmapped_destination": unmapped_destination or [],
    }


# ==================================================
# MAPPING VALIDATION
# ==================================================

def validate_mapping(source_df, destination_df, mapping_df):
    """
    Validate source, destination and mapping DataFrames.

    Mapping direction:

        ERPNext New Column = Destination
        ePromise Old Column = Source

    Returns:
        valid
        errors
        warnings
        mapping
        unmapped_source
        unmapped_destination
    """

    errors = []
    warnings = []

    # ----------------------------------------------
    # 1. CHECK INPUT DATA
    # ----------------------------------------------

    if source_df is None:
        errors.append("Source data is missing.")

    elif not isinstance(source_df, pd.DataFrame):
        errors.append("Source data must be a pandas DataFrame.")

    if destination_df is None:
        errors.append("Destination template is missing.")

    elif not isinstance(destination_df, pd.DataFrame):
        errors.append(
            "Destination data must be a pandas DataFrame."
        )

    if mapping_df is None:
        errors.append("Mapping workbook is missing.")

    elif not isinstance(mapping_df, pd.DataFrame):
        errors.append(
            "Mapping data must be a pandas DataFrame."
        )

    if errors:
        return create_result(
            False,
            errors=errors
        )

    # ----------------------------------------------
    # 2. CHECK WORKSHEET STRUCTURE
    # ----------------------------------------------

    if len(source_df.columns) == 0:
        errors.append("Source worksheet has no columns.")

    if len(destination_df.columns) == 0:
        errors.append("Destination worksheet has no columns.")

    if source_df.empty:
        errors.append("Source worksheet contains no records.")

    if errors:
        return create_result(
            False,
            errors=errors
        )

    # ----------------------------------------------
    # 3. CHECK DUPLICATE SOURCE HEADERS
    # ----------------------------------------------

    duplicate_source = check_duplicate_headers(
        source_df.columns
    )

    if duplicate_source:
        errors.append(
            f"Duplicate source headers detected: "
            f"{duplicate_source}"
        )

    # ----------------------------------------------
    # 4. CHECK DUPLICATE DESTINATION HEADERS
    # ----------------------------------------------

    duplicate_destination = check_duplicate_headers(
        destination_df.columns
    )

    if duplicate_destination:
        errors.append(
            f"Duplicate destination headers detected: "
            f"{duplicate_destination}"
        )

    # ----------------------------------------------
    # 5. CHECK MAPPING WORKBOOK HEADERS
    # ----------------------------------------------

    mapping_header_lookup = build_column_lookup(
        mapping_df.columns
    )

    actual_mapping_headers = {}

    for required in REQUIRED_COLUMNS:

        normalized = normalize_column_name(required)

        if normalized not in mapping_header_lookup:

            errors.append(
                f"Required mapping header not found: "
                f"{required}"
            )

        else:

            actual_mapping_headers[required] = (
                mapping_header_lookup[normalized]
            )

    duplicate_mapping_headers = check_duplicate_headers(
        mapping_df.columns
    )

    if duplicate_mapping_headers:

        errors.append(
            "Duplicate mapping workbook headers detected: "
            f"{duplicate_mapping_headers}"
        )

    if errors:
        return create_result(
            False,
            errors=errors
        )

    # ----------------------------------------------
    # 6. BUILD SOURCE AND DESTINATION LOOKUPS
    # ----------------------------------------------

    source_lookup = build_column_lookup(
        source_df.columns
    )

    destination_lookup = build_column_lookup(
        destination_df.columns
    )

    source_columns = set(source_lookup.keys())

    destination_columns = set(
        destination_lookup.keys()
    )

    # ----------------------------------------------
    # 7. READ MAPPING DATA
    # ----------------------------------------------

    mapping = mapping_df[
        [
            actual_mapping_headers["ERPNext New Column"],
            actual_mapping_headers["ePromise Old Column"],
        ]
    ].copy()

    mapping.columns = REQUIRED_COLUMNS

    for column in REQUIRED_COLUMNS:

        mapping[column] = (
            mapping[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Remove completely empty rows.

    completely_blank = (
        mapping["ERPNext New Column"].eq("")
        & mapping["ePromise Old Column"].eq("")
    )

    mapping = mapping.loc[
        ~completely_blank
    ].copy()

    if mapping.empty:

        errors.append(
            "Mapping workbook contains no mapping entries."
        )

        return create_result(
            False,
            errors=errors
        )

    # ----------------------------------------------
    # 8. CHECK INCOMPLETE MAPPING ROWS
    # ----------------------------------------------

    incomplete = (
        mapping["ERPNext New Column"].eq("")
        | mapping["ePromise Old Column"].eq("")
    )

    for index in mapping.index[incomplete]:

        errors.append(
            f"Incomplete mapping entry at Excel row "
            f"{index + 2}. Both mapping columns are required."
        )

    mapping = mapping.loc[~incomplete].copy()

    # ----------------------------------------------
    # 9. VALIDATE SOURCE AND DESTINATION COLUMNS
    # ----------------------------------------------

    for index, row in mapping.iterrows():

        destination = row["ERPNext New Column"]
        source = row["ePromise Old Column"]

        normalized_source = normalize_column_name(
            source
        )

        normalized_destination = normalize_column_name(
            destination
        )

        if normalized_source not in source_columns:

            errors.append(
                f"Source column not found in source worksheet: "
                f"'{source}' (mapping row {index + 2})."
            )

        if normalized_destination not in destination_columns:

            errors.append(
                f"Destination column not found in destination "
                f"template: '{destination}' "
                f"(mapping row {index + 2})."
            )

    # ----------------------------------------------
    # 10. CHECK DUPLICATE DESTINATION MAPPINGS
    # ----------------------------------------------

    mapping["_normalized_destination"] = (
        mapping["ERPNext New Column"]
        .apply(normalize_column_name)
    )

    duplicate_mask = mapping[
        "_normalized_destination"
    ].duplicated(keep=False)

    if duplicate_mask.any():

        duplicate_names = sorted(
            mapping.loc[
                duplicate_mask,
                "ERPNext New Column"
            ].unique().tolist()
        )

        errors.append(
            "Duplicate destination mappings detected: "
            f"{duplicate_names}"
        )

    mapping.drop(
        columns=["_normalized_destination"],
        inplace=True
    )

    # ----------------------------------------------
    # 11. IDENTIFY UNMAPPED DESTINATION COLUMNS
    # ----------------------------------------------

    mapped_destinations = {
        normalize_column_name(value)
        for value in mapping["ERPNext New Column"]
    }

    unmapped_destination = sorted(
        destination_lookup[column]
        for column in destination_columns
        if column not in mapped_destinations
    )

    if unmapped_destination:

        warnings.append(
            "Destination columns without mappings: "
            f"{unmapped_destination}"
        )

    # ----------------------------------------------
    # 12. IDENTIFY UNUSED SOURCE COLUMNS
    # ----------------------------------------------

    mapped_sources = {
        normalize_column_name(value)
        for value in mapping["ePromise Old Column"]
    }

    unmapped_source = sorted(
        source_lookup[column]
        for column in source_columns
        if column not in mapped_sources
    )

    if unmapped_source:

        warnings.append(
            "Source columns not used in mapping: "
            f"{unmapped_source}"
        )

    # ----------------------------------------------
    # 13. FINAL RESULT
    # ----------------------------------------------

    return create_result(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        mapping=mapping,
        unmapped_source=unmapped_source,
        unmapped_destination=unmapped_destination,
    )


# ==================================================
# CREATE MAPPED DATA PREVIEW
# ==================================================

def create_mapped_preview(
    source_df,
    destination_df,
    mapping_df
):
    """
    Create mapped data using destination template columns.

    Source values are copied into their mapped destination
    columns.

    Destination column order is preserved.

    This function creates a DataFrame preview.
    It does not preserve the original Excel workbook
    formatting or import data into an ERP.
    """

    # ----------------------------------------------
    # 1. VALIDATE BEFORE MAPPING
    # ----------------------------------------------

    result = validate_mapping(
        source_df,
        destination_df,
        mapping_df
    )

    if not result["valid"]:

        raise ValueError(
            "Mapping validation failed:\n"
            + "\n".join(result["errors"])
        )

    # ----------------------------------------------
    # 2. CREATE EMPTY DESTINATION STRUCTURE
    # ----------------------------------------------

    output_df = pd.DataFrame(
        index=range(len(source_df)),
        columns=destination_df.columns
    )

    # ----------------------------------------------
    # 3. BUILD LOOKUPS
    # ----------------------------------------------

    source_lookup = build_column_lookup(
        source_df.columns
    )

    destination_lookup = build_column_lookup(
        destination_df.columns
    )

    # ----------------------------------------------
    # 4. APPLY MAPPING
    # ----------------------------------------------

    for _, row in result["mapping"].iterrows():

        source_name = normalize_column_name(
            row["ePromise Old Column"]
        )

        destination_name = normalize_column_name(
            row["ERPNext New Column"]
        )

        actual_source = source_lookup[source_name]

        actual_destination = destination_lookup[
            destination_name
        ]

        output_df[actual_destination] = (
            source_df[actual_source].reset_index(drop=True)
        )

    # ----------------------------------------------
    # 5. RETURN DESTINATION-FORMATTED DATA
    # ----------------------------------------------

    return output_df
