
import re
import pandas as pd
from datetime import datetime, date


# ==================================================
# BASIC VALUE CLEANING
# ==================================================

def clean_text(value):
    """Remove unnecessary spaces from text."""

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    return str(value).strip()


def uppercase(value):
    """Convert text to uppercase."""

    value = clean_text(value)

    return value.upper() if value else value


def lowercase(value):
    """Convert text to lowercase."""

    value = clean_text(value)

    return value.lower() if value else value


def title_case(value):
    """Convert text to title case."""

    value = clean_text(value)

    return value.title() if value else value


# ==================================================
# DATE TRANSFORMATION
# ==================================================

def normalize_date(value, input_format=None, output_format="%Y-%m-%d"):
    """
    Convert dates into a consistent format.

    Example:
        25/12/2026 -> 2026-12-25

    Supply input_format when the source date format
    is known and ambiguous.
    """

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    try:
        if isinstance(value, (datetime, date, pd.Timestamp)):
            parsed_date = pd.to_datetime(value)

        elif input_format:
            parsed_date = datetime.strptime(
                str(value).strip(),
                input_format
            )

        else:
            parsed_date = pd.to_datetime(
                value,
                errors="raise",
                dayfirst=True
            )

        return parsed_date.strftime(output_format)

    except (ValueError, TypeError, OverflowError):
        raise ValueError(
            f"Invalid date value: {value}"
        )


# ==================================================
# NUMBER TRANSFORMATION
# ==================================================

def normalize_number(value, decimal_places=None):
    """Convert numeric values into a consistent number."""

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    try:
        cleaned = str(value).strip().replace(",", "")

        if cleaned == "":
            return None

        number = float(cleaned)

        if decimal_places is not None:
            number = round(number, decimal_places)

        return number

    except (ValueError, TypeError, OverflowError):
        raise ValueError(
            f"Invalid number value: {value}"
        )


# ==================================================
# INTEGER TRANSFORMATION
# ==================================================

def normalize_integer(value):
    """Convert a value into an integer safely."""

    number = normalize_number(value)

    if number is None:
        return None

    if not number.is_integer():
        raise ValueError(
            f"Value is not a whole number: {value}"
        )

    return int(number)


# ==================================================
# EMAIL TRANSFORMATION
# ==================================================

def normalize_email(value):
    """Clean and lowercase email addresses."""

    value = clean_text(value)

    return value.lower() if value else value


# ==================================================
# PHONE NUMBER TRANSFORMATION
# ==================================================

def normalize_phone(value, country_code=None):
    """
    Normalize a phone number.

    This is a basic formatting helper, not a complete
    international phone-number validation library.

    country_code example: +971
    """

    value = clean_text(value)

    if not value:
        return value

    # Preserve an explicitly supplied international prefix.
    has_plus = value.startswith("+")

    digits = re.sub(r"\D", "", value)

    if not digits:
        return None

    if country_code and not has_plus:
        prefix = re.sub(r"\D", "", country_code)

        if prefix and not digits.startswith(prefix):
            digits = prefix + digits

        return "+" + digits

    return ("+" if has_plus else "") + digits


# ==================================================
# REPLACE VALUES
# ==================================================

def replace_values(value, replacements):
    """
    Replace values using a user-defined dictionary.

    Example:
        {"Active": "Enabled", "Inactive": "Disabled"}
    """

    normalized_value = clean_text(value)

    if normalized_value is None:
        return None

    for old_value, new_value in replacements.items():

        if normalized_value.casefold() == str(old_value).strip().casefold():
            return new_value

    return value


# ==================================================
# DEFAULT VALUE
# ==================================================

def apply_default(value, default_value):
    """Use a default value only when the original is empty."""

    if value is None:
        return default_value

    try:
        if pd.isna(value):
            return default_value
    except (TypeError, ValueError):
        pass

    if isinstance(value, str) and not value.strip():
        return default_value

    return value


# ==================================================
# COMBINE COLUMNS
# ==================================================

def combine_columns(
    df,
    columns,
    separator=" ",
    skip_empty=True,
):
    """
    Combine multiple columns into one Series.

    Example:
        First Name + Last Name = Full Name
    """

    missing = [
        column
        for column in columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Columns not found: {missing}"
        )

    def combine_row(row):

        values = []

        for column in columns:

            value = clean_text(row[column])

            if value is None or value == "":
                if skip_empty:
                    continue

            values.append(value)

        return separator.join(values)

    return df.apply(combine_row, axis=1)


# ==================================================
# SPLIT COLUMN
# ==================================================

def split_column(
    series,
    separator=" ",
    maxsplit=-1,
):
    """
    Split one column into multiple columns.

    Returns a DataFrame.

    Example:
        Full Name -> First Name, Last Name
    """

    return series.fillna("").astype(str).str.split(
        separator,
        n=maxsplit,
        expand=True
    )


# ==================================================
# GENERIC TRANSFORMATION ENGINE
# ==================================================

def transform_value(value, rules):
    """
    Apply a sequence of transformation rules to one value.

    Example rules:

    [
        {"type": "trim"},
        {"type": "lowercase"}
    ]
    """

    result = value

    for rule in rules:

        if not isinstance(rule, dict):
            raise ValueError(
                "Each transformation rule must be a dictionary."
            )

        rule_type = rule.get("type")

        if rule_type == "trim":
            result = clean_text(result)

        elif rule_type == "uppercase":
            result = uppercase(result)

        elif rule_type == "lowercase":
            result = lowercase(result)

        elif rule_type == "title_case":
            result = title_case(result)

        elif rule_type == "date":
            result = normalize_date(
                result,
                input_format=rule.get("input_format"),
                output_format=rule.get(
                    "output_format",
                    "%Y-%m-%d"
                ),
            )

        elif rule_type == "number":
            result = normalize_number(
                result,
                decimal_places=rule.get("decimal_places"),
            )

        elif rule_type == "integer":
            result = normalize_integer(result)

        elif rule_type == "email":
            result = normalize_email(result)

        elif rule_type == "phone":
            result = normalize_phone(
                result,
                country_code=rule.get("country_code"),
            )

        elif rule_type == "replace":
            result = replace_values(
                result,
                rule.get("values", {}),
            )

        elif rule_type == "default":
            result = apply_default(
                result,
                rule.get("value"),
            )

        elif rule_type == "text":
            result = clean_text(result)

        elif rule_type is None:
            raise ValueError(
                "Transformation rule is missing its type."
            )

        else:
            raise ValueError(
                f"Unsupported transformation type: {rule_type}"
            )

    return result


# ==================================================
# DATAFRAME TRANSFORMATION
# ==================================================

def transform_dataframe(df, transformation_rules):
    """
    Apply configured transformations to DataFrame columns.

    Example:

    {
        "Email": [
            {"type": "trim"},
            {"type": "email"}
        ],
        "Employee Name": [
            {"type": "title_case"}
        ],
        "Joining Date": [
            {
                "type": "date",
                "input_format": "%d/%m/%Y"
            }
        ]
    }

    Returns:
        transformed_df
        transformation_errors
    """

    if not isinstance(df, pd.DataFrame):
        raise ValueError(
            "Input must be a pandas DataFrame."
        )

    if not isinstance(transformation_rules, dict):
        raise ValueError(
            "Transformation rules must be a dictionary."
        )

    transformed_df = df.copy()

    errors = []

    for column, rules in transformation_rules.items():

        if column not in transformed_df.columns:

            errors.append({
                "Record": "-",
                "Column": column,
                "Value": None,
                "Error": "Transformation column not found.",
            })

            continue

        if not isinstance(rules, list):

            errors.append({
                "Record": "-",
                "Column": column,
                "Value": None,
                "Error": "Transformation rules must be a list.",
            })

            continue

        for position in range(len(transformed_df)):

            original_value = transformed_df.iloc[
                position
            ][column]

            try:

                transformed_value = transform_value(
                    original_value,
                    rules,
                )

                transformed_df.at[
                    transformed_df.index[position],
                    column
                ] = transformed_value

            except Exception as error:

                errors.append({
                    "Record": position + 1,
                    "Column": column,
                    "Value": original_value,
                    "Error": str(error),
                })

                # Keep the original value when transformation fails.
                # The error report makes the problem visible.

    return {
        "data": transformed_df,
        "errors": pd.DataFrame(
            errors,
            columns=[
                "Record",
                "Column",
                "Value",
                "Error",
            ],
        ),
        "summary": {
            "total_records": len(df),
            "transformed_columns": len(
                transformation_rules
            ),
            "transformation_errors": len(errors),
        },
    }
