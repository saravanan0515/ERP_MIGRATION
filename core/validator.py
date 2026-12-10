
import re
import pandas as pd


# ==================================================
# CONFIGURATION
# ==================================================

COLUMN_ALIASES = {
    "employee_id": [
        "Employee ID",
        "Employee Code",
        "Staff ID",
        "Employee Number",
        "Staff Code",
        "ID",
    ],
    "first_name": [
        "First Name",
        "Employee First Name",
        "Given Name",
    ],
    "last_name": [
        "Last Name",
        "Employee Last Name",
        "Family Name",
    ],
    "email": [
        "Email",
        "Email Address",
        "Work Email",
        "Official Email",
    ],
    "joining_date": [
        "Date of Joining",
        "Joining Date",
        "Hire Date",
        "Employment Start Date",
    ],
    "phone": [
        "Phone",
        "Phone Number",
        "Mobile",
        "Mobile No",
        "Mobile Number",
        "Contact Number",
    ],
}

DEFAULT_REQUIRED_FIELDS = [
    "employee_id",
    "first_name",
    "email",
]

ISSUE_COLUMNS = [
    "Record",
    "Column",
    "Value",
    "Issue",
    "Severity",
    "Suggested Correction",
]


# ==================================================
# NORMALIZATION
# ==================================================

def normalize_column_name(name):
    """Normalize column names for comparison."""

    if name is None:
        return ""

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(name).strip().casefold()
    )


def is_empty(value):
    """Safely check whether a value is missing."""

    if value is None:
        return True

    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass

    return str(value).strip() == ""


def find_column(df, possible_names):
    """
    Find a column using configured aliases.

    Returns None if the matching header is ambiguous.
    """

    normalized_columns = {}

    for column in df.columns:

        normalized = normalize_column_name(column)

        if normalized in normalized_columns:
            normalized_columns[normalized] = None
        else:
            normalized_columns[normalized] = column

    for name in possible_names:

        normalized = normalize_column_name(name)

        if normalized in normalized_columns:

            match = normalized_columns[normalized]

            if match is not None:
                return match

    return None


# ==================================================
# VALUE VALIDATION HELPERS
# ==================================================

def is_valid_email(value):
    """Basic email format validation."""

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    return bool(
        re.fullmatch(
            pattern,
            str(value).strip()
        )
    )


def is_valid_phone(value):
    """Check for 7 to 15 digits."""

    digits = re.sub(r"\D", "", str(value))

    return 7 <= len(digits) <= 15


def is_valid_date(value):
    """Check whether a date can be parsed."""

    parsed = pd.to_datetime(
        value,
        errors="coerce"
    )

    return not pd.isna(parsed)


def is_valid_number(value):
    """Check whether a value is numeric."""

    try:
        return bool(pd.notna(float(value)))
    except (ValueError, TypeError, OverflowError):
        return False


def is_valid_integer(value):
    """Check whether a value is a whole number."""

    try:
        number = float(value)

        return (
            pd.notna(number)
            and number.is_integer()
        )

    except (ValueError, TypeError, OverflowError):
        return False


# ==================================================
# ISSUE MANAGEMENT
# ==================================================

def add_issue(
    issues,
    record,
    column,
    value,
    issue,
    severity="Error",
    suggestion=""
):
    """Add a validation issue."""

    display_value = (
        ""
        if is_empty(value)
        else str(value)
    )

    issues.append({
        "Record": record,
        "Column": str(column),
        "Value": display_value,
        "Issue": issue,
        "Severity": severity,
        "Suggested Correction": suggestion,
    })


def create_empty_result(
    message,
    total_records=0
):
    """Return a consistent file-level error result."""

    issues = pd.DataFrame(
        [{
            "Record": "-",
            "Column": "File",
            "Value": "",
            "Issue": message,
            "Severity": "Error",
            "Suggested Correction": (
                "Check the uploaded workbook and try again."
            ),
        }],
        columns=ISSUE_COLUMNS
    )

    return {
        "valid": False,
        "issues": issues,
        "summary": {
            "total_records": total_records,
            "total_errors": 1,
            "total_warnings": 0,
            "total_info": 0,
            "passed_records": 0,
            "failed_records": 0,
        },
    }


# ==================================================
# FIELD RULE VALIDATION
# ==================================================

def validate_field_value(value, rule):
    """
    Validate a value against a configurable rule.

    Supported types:
        email
        phone
        date
        number
        integer
        text

    Optional rules:
        required
        allowed_values
        min
        max
    """

    if is_empty(value):

        if rule.get("required", False):
            return (
                "Required value is missing.",
                "Enter a value in this field."
            )

        return None

    field_type = rule.get("type", "text")

    # EMAIL

    if field_type == "email":

        if not is_valid_email(value):
            return (
                "Email address format is invalid.",
                "Enter a valid email address."
            )

    # PHONE

    elif field_type == "phone":

        if not is_valid_phone(value):
            return (
                "Phone number should contain 7 to 15 digits.",
                "Check the country code and phone number."
            )

    # DATE

    elif field_type == "date":

        if not is_valid_date(value):
            return (
                "Date value is invalid.",
                "Enter a valid date."
            )

    # NUMBER

    elif field_type == "number":

        if not is_valid_number(value):
            return (
                "Value must be numeric.",
                "Enter a valid number."
            )

    # INTEGER

    elif field_type == "integer":

        if not is_valid_integer(value):
            return (
                "Value must be a whole number.",
                "Remove decimal values and enter an integer."
            )

    # TEXT

    elif field_type == "text":

        if not isinstance(value, (str, int, float)):
            return (
                "Unexpected text value.",
                "Check the value and its data type."
            )

    else:

        return (
            f"Unsupported validation type: {field_type}.",
            "Correct the field validation configuration."
        )

    # ALLOWED VALUES

    allowed_values = rule.get("allowed_values")

    if allowed_values is not None:

        allowed_normalized = {
            str(item).strip().casefold()
            for item in allowed_values
        }

        if str(value).strip().casefold() not in allowed_normalized:

            return (
                f"Unexpected value. Allowed values: {allowed_values}.",
                "Select one of the configured allowed values."
            )

    # MINIMUM AND MAXIMUM

    if field_type in ("number", "integer"):

        numeric_value = float(value)

        minimum = rule.get("min")
        maximum = rule.get("max")

        if minimum is not None and numeric_value < minimum:
            return (
                f"Value is below the minimum of {minimum}.",
                f"Enter a value greater than or equal to {minimum}."
            )

        if maximum is not None and numeric_value > maximum:
            return (
                f"Value exceeds the maximum of {maximum}.",
                f"Enter a value less than or equal to {maximum}."
            )

    return None


# ==================================================
# UNIVERSAL DATA VALIDATION ENGINE
# ==================================================

def validate_data(
    df,
    required_columns=None,
    field_rules=None,
    unique_columns=None,
    source_row_numbers=None
):
    """
    Universal validation engine for ERP migration.

    Parameters
    ----------
    df:
        Mapped DataFrame.

    required_columns:
        List of actual destination column names that
        must contain values.

    field_rules:
        Dictionary containing validation rules.

        Example:
        {
            "email": {"type": "email"},
            "joining_date": {"type": "date"},
            "salary": {"type": "number", "min": 0}
        }

    unique_columns:
        Columns that must contain unique values.

    source_row_numbers:
        Original Excel row numbers, aligned positionally.

    Important:
        No fields are assumed mandatory unless configured.
    """

    if df is None:
        return create_empty_result(
            "No data was provided."
        )

    if not isinstance(df, pd.DataFrame):
        return create_empty_result(
            "Data must be a pandas DataFrame."
        )

    if len(df.columns) == 0:
        return create_empty_result(
            "Worksheet contains no columns."
        )

    if df.empty:
        return create_empty_result(
            "Worksheet contains no records."
        )

    required_columns = required_columns or []
    field_rules = field_rules or {}
    unique_columns = unique_columns or []

    if source_row_numbers is not None:

        if len(source_row_numbers) != len(df):

            return create_empty_result(
                "Source row numbers do not match record count.",
                len(df)
            )

    # ----------------------------------------------
    # 1. CHECK DUPLICATE HEADERS
    # ----------------------------------------------

    normalized_headers = [
        normalize_column_name(column)
        for column in df.columns
    ]

    duplicate_headers = sorted({
        name
        for name in normalized_headers
        if normalized_headers.count(name) > 1
    })

    if duplicate_headers:

        return create_empty_result(
            f"Duplicate column headers detected: {duplicate_headers}",
            len(df)
        )

    column_lookup = {
        normalize_column_name(column): column
        for column in df.columns
    }

    issues = []

    # ----------------------------------------------
    # 2. CHECK REQUIRED COLUMNS
    # ----------------------------------------------

    resolved_required = []

    for column in required_columns:

        normalized = normalize_column_name(column)

        actual_column = column_lookup.get(normalized)

        if actual_column is None:

            add_issue(
                issues,
                "-",
                column,
                "",
                "Required column not found in worksheet.",
                "Error",
                "Check the destination template and column mapping."
            )

        else:

            resolved_required.append(actual_column)

    # ----------------------------------------------
    # 3. RESOLVE FIELD RULES
    # ----------------------------------------------

    resolved_rules = {}

    for column, rule in field_rules.items():

        if not isinstance(rule, dict):

            add_issue(
                issues,
                "-",
                column,
                "",
                "Field validation rule must be a dictionary.",
                "Error",
                "Correct the validation configuration."
            )

            continue

        normalized = normalize_column_name(column)

        actual_column = column_lookup.get(normalized)

        if actual_column is None:

            add_issue(
                issues,
                "-",
                column,
                "",
                "Configured validation column not found.",
                "Warning",
                "Check the column name or mapping configuration."
            )

        else:

            resolved_rules[actual_column] = rule

    # ----------------------------------------------
    # 4. CHECK REQUIRED VALUES AND FIELD RULES
    # ----------------------------------------------

    failed_record_numbers = set()

    for position in range(len(df)):

        row = df.iloc[position]

        if source_row_numbers is not None:
            record_number = source_row_numbers[position]
        else:
            record_number = position + 1

        # Required values

        for column in resolved_required:

            value = row[column]

            if is_empty(value):

                add_issue(
                    issues,
                    record_number,
                    column,
                    value,
                    "Required value is missing.",
                    "Error",
                    "Enter a value before migration."
                )

        # Configured field rules

        for column, rule in resolved_rules.items():

            result = validate_field_value(
                row[column],
                rule
            )

            if result is not None:

                message, suggestion = result

                severity = (
                    "Error"
                    if rule.get("required", False)
                    or message.startswith("Value")
                    or message.startswith("Email")
                    or message.startswith("Phone")
                    or message.startswith("Date")
                    or message.startswith("Unexpected value")
                    else "Warning"
                )

                add_issue(
                    issues,
                    record_number,
                    column,
                    row[column],
                    message,
                    severity,
                    suggestion
                )

    # ----------------------------------------------
    # 5. CHECK UNIQUE COLUMNS
    # ----------------------------------------------

    for column in unique_columns:

        normalized = normalize_column_name(column)

        actual_column = column_lookup.get(normalized)

        if actual_column is None:

            add_issue(
                issues,
                "-",
                column,
                "",
                "Configured unique column was not found.",
                "Error",
                "Check the column name and mapping."
            )

            continue

        values = (
            df[actual_column]
            .astype("string")
            .str.strip()
            .str.casefold()
        )

        duplicate_mask = (
            values.notna()
            & values.ne("")
            & values.duplicated(keep=False)
        )

        for position in range(len(df)):

            if duplicate_mask.iloc[position]:

                if source_row_numbers is not None:
                    record_number = source_row_numbers[position]
                else:
                    record_number = position + 1

                add_issue(
                    issues,
                    record_number,
                    actual_column,
                    df.iloc[position][actual_column],
                    "Duplicate value detected.",
                    "Error",
                    "Review the duplicate records. Do not merge automatically."
                )

    # ----------------------------------------------
    # 6. CREATE ISSUE REPORT
    # ----------------------------------------------

    issues_df = pd.DataFrame(
        issues,
        columns=ISSUE_COLUMNS
    )

    if issues_df.empty:

        total_errors = 0
        total_warnings = 0
        total_info = 0
        failed_records = 0

    else:

        total_errors = int(
            (issues_df["Severity"] == "Error").sum()
        )

        total_warnings = int(
            (issues_df["Severity"] == "Warning").sum()
        )

        total_info = int(
            (issues_df["Severity"] == "Info").sum()
        )

        record_issues = issues_df[
            issues_df["Record"] != "-"
        ]

        failed_records = record_issues.loc[
            record_issues["Severity"] == "Error",
            "Record"
        ].nunique()

    total_records = len(df)

    passed_records = (
        total_records - failed_records
    )

    # ----------------------------------------------
    # 7. RETURN RESULTS
    # ----------------------------------------------

    summary = {
        "total_records": total_records,
        "total_errors": total_errors,
        "total_warnings": total_warnings,
        "total_info": total_info,
        "passed_records": passed_records,
        "failed_records": failed_records,
    }

    return {
        "valid": total_errors == 0,
        "issues": issues_df,
        "summary": summary,
    }


# ==================================================
# EMPLOYEE VALIDATION COMPATIBILITY
# ==================================================

def validate_employee_data(
    df,
    required_fields=None,
    source_row_numbers=None
):
    """
    Employee-specific validation using the universal engine.

    Preserves the existing app.py function interface.
    """

    if df is None:
        return create_empty_result(
            "No employee data was provided."
        )

    if not isinstance(df, pd.DataFrame):
        return create_empty_result(
            "Employee data must be a pandas DataFrame."
        )

    if len(df.columns) == 0:
        return create_empty_result(
            "Employee worksheet contains no columns."
        )

    if df.empty:
        return create_empty_result(
            "Employee worksheet contains no records."
        )

    if required_fields is None:
        required_fields = DEFAULT_REQUIRED_FIELDS

    unknown_fields = [
        field
        for field in required_fields
        if field not in COLUMN_ALIASES
    ]

    if unknown_fields:

        return create_empty_result(
            f"Unknown employee validation fields: {unknown_fields}",
            len(df)
        )

    # Resolve employee aliases.

    detected_columns = {}

    for field, aliases in COLUMN_ALIASES.items():

        detected_columns[field] = find_column(
            df,
            aliases
        )

    required_columns = []

    for field in required_fields:

        actual_column = detected_columns[field]

        if actual_column is None:

            return create_empty_result(
                f"Required employee column could not be identified: "
                f"{field}. Expected one of: {COLUMN_ALIASES[field]}",
                len(df)
            )

        required_columns.append(actual_column)

    # Configure employee-specific rules.

    field_rules = {}

    if detected_columns["email"] is not None:

        field_rules[detected_columns["email"]] = {
            "type": "email",
            "required": "email" in required_fields,
        }

    if detected_columns["phone"] is not None:

        field_rules[detected_columns["phone"]] = {
            "type": "phone",
        }

    if detected_columns["joining_date"] is not None:

        field_rules[detected_columns["joining_date"]] = {
            "type": "date",
        }

    unique_columns = []

    if detected_columns["employee_id"] is not None:

        unique_columns.append(
            detected_columns["employee_id"]
        )

    return validate_data(
        df=df,
        required_columns=required_columns,
        field_rules=field_rules,
        unique_columns=unique_columns,
        source_row_numbers=source_row_numbers,
    )
