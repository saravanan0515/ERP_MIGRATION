
import streamlit as st
import pandas as pd
import traceback

from io import BytesIO
from pathlib import Path
from datetime import datetime


# ============================================================
# PROJECT MODULES
# ============================================================

from config.settings import (
    APP_NAME,
    APP_VERSION,
    OUTPUT_DIRECTORY,
    REPORTS_DIRECTORY,
    SUPPORTED_MIGRATION_MODULES,
    SUPPORTED_SOURCE_ERP_SYSTEMS,
    SUPPORTED_DESTINATION_ERP_SYSTEMS,
    create_project_directories,
)

from core.file_reader import read_excel_file

from core.mapping_engine import (
    validate_mapping,
    create_mapped_preview,
)

from core.validator import validate_data

from core.migration_engine import run_migration

from core.exporter import export_migration_to_excel

from core.report_generator import (
    save_migration_reports,
    create_migration_id,
)

from database.db_manager import (
    initialize_database,
    save_migration,
    get_migration_history,
    get_migration_statistics,
)


# ============================================================
# INITIALIZATION
# ============================================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🔄",
    layout="wide",
)

create_project_directories()
initialize_database()


# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_SESSION_VALUES = {
    "source_df": None,
    "destination_df": None,
    "mapping_df": None,
    "mapped_df": None,

    "source_bytes": None,
    "destination_bytes": None,
    "mapping_bytes": None,

    "source_filename": None,
    "destination_filename": None,
    "mapping_filename": None,

    "source_sheet": None,
    "destination_sheet": None,
    "mapping_sheet": None,

    "source_header_row": 1,
    "destination_header_row": 1,
    "mapping_header_row": 1,

    "migration_result": None,
    "migration_id": None,
    "export_path": None,
    "report_result": None,
    "migration_details": None,
    "migration_saved": False,
    "auto_navigation_done": False,
    "manual_validation_result": None,
    "corrected_mapped_df": None,
    "validation_required_columns": [],
    "validation_unique_columns": [],
    "correction_editor_version": 0,
}

for key, default_value in DEFAULT_SESSION_VALUES.items():

    if key not in st.session_state:
        st.session_state[key] = default_value


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def create_named_file_buffer(file_bytes, filename):
    """Create a seekable Excel buffer while retaining its filename."""
    if not filename:
        raise ValueError("Uploaded filename is missing.")

    buffer = BytesIO(file_bytes)
    buffer.name = str(filename)
    return buffer


def read_excel_sheets(file_bytes):

    excel = pd.ExcelFile(
        BytesIO(file_bytes)
    )

    return excel.sheet_names


def load_mapping_file(
    file_bytes,
    sheet_name,
    header_row,
):

    return pd.read_excel(
        BytesIO(file_bytes),
        sheet_name=sheet_name,
        header=header_row - 1,
    )


def display_dataframe(df, rows=10):

    if df is not None:

        st.dataframe(
            df.head(rows),
            use_container_width=True,
            hide_index=True,
        )


def reset_migration_analysis():

    st.session_state.mapped_df = None
    st.session_state.migration_result = None
    st.session_state.migration_id = None
    st.session_state.export_path = None
    st.session_state.report_result = None
    st.session_state.migration_details = None
    st.session_state.migration_saved = False


def clear_uploaded_data():

    for key in [
        "source_df",
        "destination_df",
        "mapping_df",
        "mapped_df",
        "source_bytes",
        "destination_bytes",
        "mapping_bytes",
        "source_filename",
        "destination_filename",
        "mapping_filename",
        "source_sheet",
        "destination_sheet",
        "mapping_sheet",
    ]:

        st.session_state[key] = None

    st.session_state["auto_navigation_done"] = False
    reset_migration_analysis()


def show_issues(issues):

    if issues is None:
        st.info("No issues available.")
        return

    if isinstance(issues, pd.DataFrame):

        if issues.empty:
            st.success("No issues found.")
        else:
            st.dataframe(
                issues,
                use_container_width=True,
                hide_index=True,
            )

    else:
        st.write(issues)


def get_uploaded_file_extension(filename):

    return Path(filename).suffix.lower()


def show_download_file(path, label):

    path = Path(path)

    if not path.exists() or not path.is_file():
        return

    st.download_button(
        label=label,
        data=path.read_bytes(),
        file_name=path.name,
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
            if path.suffix.lower() in [".xlsx", ".xlsm"]
            else "text/plain"
        ),
        key=f"download_{path.resolve()}",
    )


def get_report_files():

    if not REPORTS_DIRECTORY.exists():
        return []

    return sorted(
        [
            path
            for path in REPORTS_DIRECTORY.rglob("*")
            if path.is_file()
        ],
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )


# ============================================================
# APPLICATION HEADER
# ============================================================

st.title("🔄 ERP Data Migration Assistant")

st.caption(
    f"Universal ERP Data Migration Platform | Version {APP_VERSION}"
)

st.divider()


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title("Navigation")

# Apply automatic navigation before the radio widget is created.
if st.session_state.pop("go_to_column_mapping", False):
    st.session_state["erp_migration_main_navigation"] = "Column Mapping"

page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "File Upload & Inspection",
        "Column Mapping",
        "Data Validation",
        "Migration",
        "Reports",
        "Migration History",
    ],
    key="erp_migration_main_navigation",
)

st.sidebar.divider()

st.sidebar.subheader("Current Migration")

if st.session_state.source_filename:
    st.sidebar.caption(
        f"Source: {st.session_state.source_filename}"
    )

if st.session_state.destination_filename:
    st.sidebar.caption(
        f"Template: {st.session_state.destination_filename}"
    )

if st.session_state.mapping_filename:
    st.sidebar.caption(
        f"Mapping: {st.session_state.mapping_filename}"
    )

if st.session_state.migration_result is not None:
    st.sidebar.success("Migration analysis available")

if st.session_state.export_path:
    st.sidebar.success("Export created")


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.header("Migration Dashboard")

    source_df = st.session_state.source_df
    destination_df = st.session_state.destination_df
    mapping_df = st.session_state.mapping_df
    mapped_df = st.session_state.mapped_df

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Source Records",
        len(source_df) if source_df is not None else 0,
    )

    col2.metric(
        "Destination Columns",
        len(destination_df.columns)
        if destination_df is not None else 0,
    )

    col3.metric(
        "Mapping Rows",
        len(mapping_df) if mapping_df is not None else 0,
    )

    col4.metric(
        "Mapped Records",
        len(mapped_df) if mapped_df is not None else 0,
    )

    st.divider()

    st.subheader("Welcome")

    st.write(
        "Prepare and validate data before migrating "
        "between different ERP systems."
    )

    st.info(
        "Start by uploading your source ERP export, "
        "destination ERP template, and mapping workbook."
    )

    st.subheader("Migration Workflow")

    workflow = [
        "Upload three Excel files",
        "Inspect source and destination columns",
        "Validate column mappings",
        "Validate records and identify duplicates",
        "Review migration results",
        "Approve and export ERPNext import workbook",
        "Generate reports and save migration history",
    ]

    for index, item in enumerate(workflow, start=1):

        st.write(f"**{index}.** {item}")

    st.divider()

    if all(
        item is not None
        for item in [
            source_df,
            destination_df,
            mapping_df,
        ]
    ):

        st.success("All three input files are loaded.")

    if st.session_state.export_path:

        st.success("An ERPNext export has been generated.")


# ============================================================
# FILE UPLOAD & INSPECTION
# ============================================================

elif page == "File Upload & Inspection":

    st.header("File Upload & Inspection")

    st.write(
        "Upload the three required Excel files. "
        "You can select worksheets and configure header rows."
    )

    st.caption(
        "The original files are read but never modified."
    )

    st.divider()

    # --------------------------------------------------------
    # SOURCE FILE
    # --------------------------------------------------------

    st.subheader("1. Source ERP Export")

    source_erp = st.selectbox(
        "Source ERP System",
        SUPPORTED_SOURCE_ERP_SYSTEMS,
        index=SUPPORTED_SOURCE_ERP_SYSTEMS.index("ePromise"),
    )

    source_file = st.file_uploader(
        "Upload source ERP Excel export",
        type=["xlsx", "xls", "xlsm"],
        key="source_file",
    )

    if source_file is not None:

        uploaded_bytes = source_file.getvalue()

        if (
            uploaded_bytes != st.session_state.source_bytes
            or source_file.name != st.session_state.source_filename
        ):
            st.session_state.source_bytes = uploaded_bytes
            st.session_state.source_filename = source_file.name
            st.session_state.source_df = None
            st.session_state.source_sheet = None
            st.session_state.auto_navigation_done = False
            reset_migration_analysis()

    if st.session_state.source_bytes is not None:

        try:
            source_sheets = read_excel_sheets(st.session_state.source_bytes)

            source_sheet = st.selectbox(
                "Select source worksheet",
                source_sheets,
                key="source_sheet_selector",
            )

            source_header_row = st.number_input(
                "Source header row (Excel row number)",
                min_value=1,
                value=1,
                step=1,
                key="source_header_input",
            )

            # Automatically inspect as soon as the file is uploaded.
            # Re-inspect if the selected worksheet or header row changes.
            if (
                st.session_state.source_df is None
                or st.session_state.source_sheet != source_sheet
                or st.session_state.source_header_row != int(source_header_row)
            ):
                if source_erp != "ePromise":
                    st.warning(
                        "The current source reader is configured for ePromise. "
                        "Other ERP-specific adapters can be added later."
                    )
                else:
                    source_df, source_metadata = read_excel_file(
                        create_named_file_buffer(
                            st.session_state.source_bytes,
                            st.session_state.source_filename,
                        ),
                        sheet_name=source_sheet,
                        header_row=int(source_header_row),
                        return_metadata=True,
                    )

                    st.session_state.source_df = source_df
                    st.session_state.source_sheet = source_sheet
                    st.session_state.source_header_row = int(source_header_row)
                    reset_migration_analysis()
                    st.success("Source file inspected automatically.")

            if st.session_state.source_df is not None:
                st.write("Source data preview")
                display_dataframe(st.session_state.source_df)
                st.metric("Source Records", len(st.session_state.source_df))

        except Exception as error:
            st.error(f"Source file error: {error}")
            with st.expander("Show technical details", expanded=True):
                st.code(traceback.format_exc(), language="python")

    st.divider()

    # --------------------------------------------------------
    # DESTINATION FILE
    # --------------------------------------------------------

    st.subheader("2. Destination ERP Import Template")

    destination_erp = st.selectbox(
        "Destination ERP System",
        SUPPORTED_DESTINATION_ERP_SYSTEMS,
        index=SUPPORTED_DESTINATION_ERP_SYSTEMS.index("ERPNext"),
    )

    destination_file = st.file_uploader(
        "Upload destination ERP import template",
        type=["xlsx", "xls", "xlsm"],
        key="destination_file",
    )

    if destination_file is not None:

        uploaded_bytes = destination_file.getvalue()

        if (
            uploaded_bytes != st.session_state.destination_bytes
            or destination_file.name != st.session_state.destination_filename
        ):
            st.session_state.destination_bytes = uploaded_bytes
            st.session_state.destination_filename = destination_file.name
            st.session_state.destination_df = None
            st.session_state.destination_sheet = None
            st.session_state.auto_navigation_done = False
            reset_migration_analysis()

    if st.session_state.destination_bytes is not None:

        try:
            destination_sheets = read_excel_sheets(
                st.session_state.destination_bytes
            )

            destination_sheet = st.selectbox(
                "Select destination worksheet",
                destination_sheets,
                key="destination_sheet_selector",
            )

            destination_header_row = st.number_input(
                "Destination header row (Excel row number)",
                min_value=1,
                value=1,
                step=1,
                key="destination_header_input",
            )

            # Automatically inspect the destination template.
            if (
                st.session_state.destination_df is None
                or st.session_state.destination_sheet != destination_sheet
                or st.session_state.destination_header_row != int(destination_header_row)
            ):
                if destination_erp != "ERPNext":
                    st.warning(
                        "The current destination reader is configured for ERPNext."
                    )
                else:
                    destination_df, destination_metadata = read_excel_file(
                        create_named_file_buffer(
                            st.session_state.destination_bytes,
                            st.session_state.destination_filename,
                        ),
                        sheet_name=destination_sheet,
                        header_row=int(destination_header_row),
                        return_metadata=True,
                    )

                    st.session_state.destination_df = destination_df
                    st.session_state.destination_sheet = destination_sheet
                    st.session_state.destination_header_row = int(destination_header_row)
                    reset_migration_analysis()
                    st.success("Destination template inspected automatically.")

            if st.session_state.destination_df is not None:
                st.write("Destination template preview")
                display_dataframe(st.session_state.destination_df)
                st.metric(
                    "Destination Columns",
                    len(st.session_state.destination_df.columns),
                )

        except Exception as error:
            st.error(f"Destination template error: {error}")
            with st.expander("Show technical details", expanded=True):
                st.code(traceback.format_exc(), language="python")

    st.divider()

    # --------------------------------------------------------
    # MAPPING FILE
    # --------------------------------------------------------

    st.subheader("3. Column Mapping Workbook")

    mapping_file = st.file_uploader(
        "Upload column mapping Excel file",
        type=["xlsx", "xls", "xlsm"],
        key="mapping_file",
    )

    if mapping_file is not None:

        uploaded_bytes = mapping_file.getvalue()

        if (
            uploaded_bytes != st.session_state.mapping_bytes
            or mapping_file.name != st.session_state.mapping_filename
        ):
            st.session_state.mapping_bytes = uploaded_bytes
            st.session_state.mapping_filename = mapping_file.name
            st.session_state.mapping_df = None
            st.session_state.mapping_sheet = None
            st.session_state.auto_navigation_done = False
            reset_migration_analysis()

    if st.session_state.mapping_bytes is not None:

        try:
            mapping_sheets = read_excel_sheets(st.session_state.mapping_bytes)

            mapping_sheet = st.selectbox(
                "Select mapping worksheet",
                mapping_sheets,
                key="mapping_sheet_selector",
            )

            mapping_header_row = st.number_input(
                "Mapping header row (Excel row number)",
                min_value=1,
                value=1,
                step=1,
                key="mapping_header_input",
            )

            # Automatically inspect the mapping workbook.
            if (
                st.session_state.mapping_df is None
                or st.session_state.mapping_sheet != mapping_sheet
                or st.session_state.mapping_header_row != int(mapping_header_row)
            ):
                mapping_df = load_mapping_file(
                    st.session_state.mapping_bytes,
                    mapping_sheet,
                    int(mapping_header_row),
                )

                st.session_state.mapping_df = mapping_df
                st.session_state.mapping_sheet = mapping_sheet
                st.session_state.mapping_header_row = int(mapping_header_row)
                reset_migration_analysis()
                st.success("Mapping workbook inspected automatically.")

            if st.session_state.mapping_df is not None:
                st.write("Mapping preview")
                display_dataframe(st.session_state.mapping_df)
                st.metric("Mapping Rows", len(st.session_state.mapping_df))

        except Exception as error:
            st.error(f"Mapping workbook error: {error}")
            with st.expander("Show technical details", expanded=True):
                st.code(traceback.format_exc(), language="python")

    st.divider()

    # --------------------------------------------------------
    # UPLOAD SUMMARY
    # --------------------------------------------------------

    st.subheader("Upload Summary")

    uploaded_count = sum([
        st.session_state.source_df is not None,
        st.session_state.destination_df is not None,
        st.session_state.mapping_df is not None,
    ])

    st.progress(
        uploaded_count / 3,
        text=f"{uploaded_count} of 3 files inspected",
    )

    if uploaded_count == 3:

        st.success(
            "All three files have been inspected successfully. "
            "Opening Column Mapping..."
        )

        # Navigate automatically only once when the three files first become
        # ready. Do not redirect users when they later return to this page.
        if not st.session_state.get("auto_navigation_done", False):
            st.session_state["auto_navigation_done"] = True
            st.session_state["go_to_column_mapping"] = True
            st.rerun()

    else:

        st.warning(
            "Inspect all three files before starting migration."
        )

    if st.button(
        "Clear All Uploaded Data",
        type="secondary",
    ):

        clear_uploaded_data()

        st.rerun()


# ============================================================
# COLUMN MAPPING
# ============================================================

elif page == "Column Mapping":

    st.header("Column Mapping Engine")

    source_df = st.session_state.source_df
    destination_df = st.session_state.destination_df
    mapping_df = st.session_state.mapping_df

    if any(
        item is None
        for item in [
            source_df,
            destination_df,
            mapping_df,
        ]
    ):

        st.warning(
            "Please inspect all three Excel files "
            "in File Upload & Inspection first."
        )

    else:

        try:

            result = validate_mapping(
                source_df,
                destination_df,
                mapping_df,
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Mappings",
                len(result["mapping"]),
            )

            col2.metric(
                "Errors",
                len(result["errors"]),
            )

            col3.metric(
                "Warnings",
                len(result["warnings"]),
            )

            st.divider()

            if result["valid"]:

                st.success("Mapping validation passed.")

            else:

                st.error("Mapping validation failed.")

            for error in result["errors"]:
                st.error(error)

            for warning in result["warnings"]:
                st.warning(warning)

            st.subheader("Source-to-Destination Mapping")

            st.dataframe(
                result["mapping"],
                use_container_width=True,
                hide_index=True,
            )

            if result["valid"]:

                preview_df = create_mapped_preview(
                    source_df,
                    destination_df,
                    mapping_df,
                )

                # Do not overwrite user corrections when they revisit this page.
                if st.session_state.mapped_df is None:
                    st.session_state.mapped_df = preview_df

                st.divider()

                st.subheader("Mapped Data Preview")

                st.metric(
                    "Mapped Records",
                    len(preview_df),
                )

                display_dataframe(preview_df)

                preview_output = BytesIO()

                with pd.ExcelWriter(
                    preview_output,
                    engine="openpyxl",
                ) as writer:

                    preview_df.to_excel(
                        writer,
                        index=False,
                        sheet_name="Mapped Data",
                    )

                st.download_button(
                    "Download Mapped Preview",
                    data=preview_output.getvalue(),
                    file_name="ERPNext_Mapped_Preview.xlsx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                )

                st.success(
                    "Mapped preview created. "
                    "No ERPNext import has taken place."
                )

        except Exception as error:

            st.error(
                f"Mapping engine error: {error}"
            )


# ============================================================
# DATA VALIDATION
# ============================================================

elif page == "Data Validation":

    st.header("Data Validation & Manual Correction")

    mapped_df = st.session_state.mapped_df

    if mapped_df is None:
        st.warning("Please complete Column Mapping first.")

    else:
        st.write(
            "Validate your mapped records, identify missing values, "
            "and correct them here before migration."
        )

        # Keep the corrected data separately so the original mapped preview
        # can still be recovered by rebuilding the mapping if needed.
        if st.session_state.corrected_mapped_df is None:
            st.session_state.corrected_mapped_df = mapped_df.copy(deep=True)

        working_df = st.session_state.corrected_mapped_df.copy(deep=True)

        required_columns = st.multiselect(
            "Select mandatory destination fields",
            list(working_df.columns),
            default=[c for c in st.session_state.validation_required_columns if c in working_df.columns],
            help="Empty values in these fields will be flagged as missing.",
            key="validation_required_fields_widget",
        )
        unique_columns = st.multiselect(
            "Select fields that must be unique",
            list(working_df.columns),
            default=[c for c in st.session_state.validation_unique_columns if c in working_df.columns],
            help="Duplicate values in these fields will be identified.",
            key="validation_unique_fields_widget",
        )
        st.session_state.validation_required_columns = required_columns
        st.session_state.validation_unique_columns = unique_columns

        # Explicitly list missing values in required columns.
        missing_records = []
        for row_position, row in working_df.iterrows():
            for column in required_columns:
                value = row[column]
                if pd.isna(value) or (isinstance(value, str) and not value.strip()):
                    missing_records.append({
                        "Excel Data Row": int(row_position) + 2,
                        "Column": column,
                        "Current Value": "Missing",
                    })

        st.divider()
        st.subheader("Missing Values")
        if missing_records:
            st.warning(f"Found {len(missing_records)} missing value(s) in selected mandatory fields.")
            st.dataframe(pd.DataFrame(missing_records), use_container_width=True, hide_index=True)
        else:
            st.success("No missing values found in the selected mandatory fields.")

        st.subheader("Edit and Correct Data")
        st.caption(
            "Edit blank cells or incorrect values directly in the table. "
            "Then click Save Corrections. Row order is preserved; rows cannot be added or deleted here."
        )
        edited_df = st.data_editor(
            working_df,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            key=f"mapped_data_correction_editor_{st.session_state.correction_editor_version}",
        )

        save_col, reset_col = st.columns(2)
        with save_col:
            if st.button("Save Corrections", type="primary", key="save_data_corrections"):
                st.session_state.corrected_mapped_df = edited_df.copy(deep=True)
                st.session_state.mapped_df = edited_df.copy(deep=True)
                st.session_state.migration_result = None
                st.session_state.migration_id = None
                st.session_state.export_path = None
                st.session_state.report_result = None
                st.session_state.migration_saved = False
                st.session_state.manual_validation_result = None
                st.session_state.correction_editor_version += 1
                st.success("Corrections saved. Run validation again to check the updated data.")
                st.rerun()

        with reset_col:
            if st.button("Reset Corrections", key="reset_data_corrections"):
                original_preview = create_mapped_preview(
                    st.session_state.source_df,
                    st.session_state.destination_df,
                    st.session_state.mapping_df,
                )
                st.session_state.corrected_mapped_df = original_preview.copy(deep=True)
                st.session_state.mapped_df = original_preview.copy(deep=True)
                st.session_state.migration_result = None
                st.session_state.migration_id = None
                st.session_state.export_path = None
                st.session_state.report_result = None
                st.session_state.migration_saved = False
                st.session_state.manual_validation_result = None
                st.session_state.correction_editor_version += 1
                st.success("All manual corrections have been reset to the original mapped data.")
                st.rerun()

        st.divider()
        if st.button("Run Data Validation", type="primary", key="run_manual_data_validation"):
            validation_result = validate_data(
                st.session_state.corrected_mapped_df,
                required_columns=required_columns or None,
                unique_columns=unique_columns or None,
            )
            st.session_state.manual_validation_result = validation_result

        validation_result = st.session_state.manual_validation_result
        if validation_result is not None:
            st.subheader("Validation Summary")
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Records", len(st.session_state.corrected_mapped_df))
            col2.metric("Issues Found", len(validation_result.get("issues", [])))
            col3.metric("Validation Status", "Passed" if validation_result.get("valid") else "Issues Found")
            st.write("Detailed summary")
            st.json(validation_result.get("summary", {}))
            st.subheader("Validation Issues")
            show_issues(validation_result.get("issues", []))
            if validation_result.get("valid"):
                st.success("Validation passed. Your corrected data is ready for migration analysis.")
            else:
                st.info("Fix the remaining issues in the editable table, save corrections, and run validation again.")


# ============================================================
# MIGRATION
# ============================================================

elif page == "Migration":

    st.header("Migration Preparation")

    source_df = st.session_state.source_df
    destination_df = st.session_state.destination_df
    mapping_df = st.session_state.mapping_df
    mapped_df = st.session_state.mapped_df

    if any(
        item is None
        for item in [
            source_df,
            destination_df,
            mapping_df,
            mapped_df,
        ]
    ):

        st.warning(
            "Complete file inspection and column mapping first."
        )

    else:

        st.info(
            "This stage prepares and analyzes migration data. "
            "It does not send data to ERPNext."
        )

        st.subheader("Migration Configuration")

        migration_name = st.text_input(
            "Migration Name",
            value="Employee Data Migration",
        )

        source_erp = st.selectbox(
            "Source ERP",
            SUPPORTED_SOURCE_ERP_SYSTEMS,
            index=SUPPORTED_SOURCE_ERP_SYSTEMS.index("ePromise"),
            key="migration_source_erp",
        )

        destination_erp = st.selectbox(
            "Destination ERP",
            SUPPORTED_DESTINATION_ERP_SYSTEMS,
            index=SUPPORTED_DESTINATION_ERP_SYSTEMS.index("ERPNext"),
            key="migration_destination_erp",
        )

        module = st.selectbox(
            "Migration Module",
            SUPPORTED_MIGRATION_MODULES,
            index=SUPPORTED_MIGRATION_MODULES.index("Employees"),
        )

        required_columns = st.multiselect(
            "Mandatory fields",
            list(mapped_df.columns),
            key="migration_required_columns",
        )

        unique_columns = st.multiselect(
            "Unique fields",
            list(mapped_df.columns),
            key="migration_unique_columns",
        )

        st.divider()

        if st.button(
            "Run Migration Analysis",
            type="primary",
        ):

            if source_erp != "ePromise":

                st.error(
                    "The ePromise source adapter is currently "
                    "the only implemented source adapter."
                )

            elif destination_erp != "ERPNext":

                st.error(
                    "The ERPNext destination adapter is currently "
                    "the only implemented destination adapter."
                )

            elif not migration_name.strip():

                st.error(
                    "Please enter a migration name."
                )

            else:

                with st.spinner(
                    "Running migration analysis..."
                ):

                    try:

                        migration_result = run_migration(
                            source_df=source_df,
                            destination_df=destination_df,
                            mapping_df=mapping_df,
                            required_columns=(
                                required_columns or None
                            ),
                            unique_columns=(
                                unique_columns or None
                            ),
                        )

                        # Apply saved manual corrections to the final migration
                        # dataset so the exported workbook contains corrected values.
                        corrected_data = st.session_state.get("corrected_mapped_df")
                        if corrected_data is not None:
                            corrected_data = corrected_data.copy(deep=True)
                            migration_result["mapped_data"] = corrected_data
                            corrected_validation = validate_data(
                                corrected_data,
                                required_columns=required_columns or None,
                                unique_columns=unique_columns or None,
                            )
                            migration_result["validation_issues"] = corrected_validation.get("issues", [])
                            migration_result["summary"]["manual_corrections_applied"] = True
                            migration_result["summary"]["corrected_record_count"] = len(corrected_data)

                        st.session_state.migration_result = (
                            migration_result
                        )

                        st.session_state.migration_id = None

                        st.session_state.export_path = None

                        st.session_state.report_result = None

                        st.session_state.migration_saved = False

                        st.session_state.migration_details = {
                            "migration_name": migration_name,
                            "source_erp": source_erp,
                            "destination_erp": destination_erp,
                            "module": module,
                            "source_filename": (
                                st.session_state.source_filename
                            ),
                            "destination_filename": (
                                st.session_state.destination_filename
                            ),
                            "mapping_filename": (
                                st.session_state.mapping_filename
                            ),
                            "status": "READY_FOR_REVIEW",
                        }

                        st.success(
                            "Migration analysis completed."
                        )

                    except Exception as error:

                        st.error(
                            f"Migration analysis failed: {error}"
                        )

        # ----------------------------------------------------
        # MIGRATION RESULT
        # ----------------------------------------------------

        migration_result = st.session_state.migration_result

        if migration_result is not None:

            st.divider()

            st.subheader("Migration Analysis Results")

            summary = migration_result.get(
                "summary",
                {},
            )

            st.write("Migration summary")

            st.json(summary)

            migrated_data = migration_result.get(
                "mapped_data"
            )

            if migrated_data is not None:

                st.subheader("Prepared Data")

                st.metric(
                    "Prepared Records",
                    len(migrated_data),
                )

                display_dataframe(migrated_data)

            validation_issues = migration_result.get(
                "validation_issues"
            )

            st.subheader("Validation Issues")

            show_issues(validation_issues)

            duplicate_report = migration_result.get(
                "duplicate_report"
            )

            st.subheader("Duplicate Detection")

            show_issues(duplicate_report)

            record_statuses = migration_result.get(
                "record_statuses"
            )

            st.subheader("Record Statuses")

            show_issues(record_statuses)

            mapping_result = migration_result.get(
                "mapping_result",
                {},
            )

            if mapping_result.get("warnings"):

                st.subheader("Mapping Warnings")

                for warning in mapping_result["warnings"]:
                    st.warning(warning)

            st.divider()

            st.subheader("Approval Before Export")

            st.warning(
                "Review the mapping, validation issues, "
                "and duplicate report before exporting."
            )

            approved = st.checkbox(
                "I have reviewed the migration results "
                "and approve generating the ERPNext import file.",
                key="migration_export_approval",
            )

            if approved:

                if st.button(
                    "Approve & Export ERPNext File",
                    type="primary",
                ):

                    try:

                        destination_filename = (
                            st.session_state.destination_filename
                        )

                        extension = get_uploaded_file_extension(
                            destination_filename
                        )

                        if extension not in [".xlsx", ".xlsm"]:

                            st.error(
                                "The current exporter supports "
                                "XLSX and XLSM templates. "
                                "Please upload an XLSX or XLSM template."
                            )

                        else:

                            migration_id = create_migration_id()

                            migration_folder = (
                                OUTPUT_DIRECTORY / migration_id
                            )

                            migration_folder.mkdir(
                                parents=True,
                                exist_ok=False,
                            )

                            export_filename = (
                                "ERPNext_Import" + extension
                            )

                            export_path = (
                                migration_folder / export_filename
                            )

                            with st.spinner(
                                "Creating ERPNext import workbook..."
                            ):

                                export_migration_to_excel(
                                    template_file=create_named_file_buffer(
                                        st.session_state.destination_bytes,
                                        st.session_state.destination_filename,
                                    ),
                                    mapped_df=migration_result[
                                        "mapped_data"
                                    ],
                                    output_path=export_path,
                                    sheet_name=(
                                        st.session_state.destination_sheet
                                    ),
                                    header_row=(
                                        st.session_state.destination_header_row
                                    ),
                                    overwrite=False,
                                )

                            st.session_state.migration_id = migration_id

                            st.session_state.export_path = str(
                                export_path
                            )

                            details = st.session_state.migration_details

                            details["status"] = "EXPORTED"

                            details["migration_id"] = migration_id

                            st.session_state.migration_details = details

                            st.success(
                                "ERPNext import workbook created successfully."
                            )

                            # --------------------------------
                            # GENERATE REPORTS
                            # --------------------------------

                            try:

                                report_result = save_migration_reports(
                                    migration_result=migration_result,
                                    output_directory=REPORTS_DIRECTORY,
                                    migration_details=details,
                                )

                                st.session_state.report_result = (
                                    report_result
                                )

                                st.success(
                                    "Migration reports generated."
                                )

                            except Exception as report_error:

                                st.warning(
                                    "Excel export succeeded, but report "
                                    f"generation failed: {report_error}"
                                )

                            # --------------------------------
                            # SAVE DATABASE HISTORY
                            # --------------------------------

                            try:

                                save_migration(
                                    migration_result=migration_result,
                                    migration_details=details,
                                    report_directory=str(
                                        REPORTS_DIRECTORY
                                    ),
                                )

                                st.session_state.migration_saved = True

                                st.success(
                                    "Migration history saved."
                                )

                            except Exception as database_error:

                                st.warning(
                                    "Excel export succeeded, but database "
                                    f"history could not be saved: {database_error}"
                                )

                    except FileExistsError:

                        st.error(
                            "A migration folder with this ID already exists. "
                            "Please try exporting again."
                        )

                    except Exception as error:

                        st.error(
                            f"Export failed: {error}"
                        )

            # ------------------------------------------------
            # EXPORT RESULT
            # ------------------------------------------------

            if st.session_state.export_path:

                st.divider()

                st.subheader("Export Result")

                export_path = Path(
                    st.session_state.export_path
                )

                if export_path.exists():

                    st.success(
                        "Your ERPNext import workbook is ready."
                    )

                    show_download_file(
                        export_path,
                        "Download ERPNext Import Workbook",
                    )

                    st.caption(
                        f"Saved locally at: {export_path}"
                    )


# ============================================================
# REPORTS
# ============================================================

elif page == "Reports":

    st.header("Migration Reports")

    if st.session_state.report_result is not None:

        st.success(
            "Report generation was completed for the latest migration."
        )

        st.write(
            st.session_state.report_result
        )

    elif st.session_state.export_path:

        st.info(
            "The import workbook exists, but no report result "
            "is available in the current session."
        )

    else:

        st.info(
            "Complete and approve a migration to generate reports."
        )

    st.divider()

    st.subheader("Available Report Files")

    report_files = get_report_files()

    if report_files:

        for report_file in report_files:

            st.write(
                f"**{report_file.name}**"
            )

            show_download_file(
                report_file,
                f"Download {report_file.name}",
            )

    else:

        st.info(
            "No migration reports are available yet."
        )

    if st.session_state.export_path:

        st.divider()

        st.subheader("Latest Export")

        show_download_file(
            st.session_state.export_path,
            "Download Latest ERPNext Import",
        )


# ============================================================
# MIGRATION HISTORY
# ============================================================

elif page == "Migration History":

    st.header("Migration History")

    try:

        initialize_database()

        statistics = get_migration_statistics()

        st.subheader("Migration Statistics")

        if isinstance(statistics, dict):

            stat_columns = st.columns(
                min(max(len(statistics), 1), 4)
            )

            for index, (key, value) in enumerate(
                statistics.items()
            ):

                stat_columns[
                    index % len(stat_columns)
                ].metric(
                    str(key).replace("_", " ").title(),
                    value if isinstance(
                        value,
                        (int, float, str),
                    ) else str(value),
                )

        st.divider()

        st.subheader("Saved Migration Records")

        history = get_migration_history(
            limit=100,
        )

        if history:

            history_df = pd.DataFrame(
                [
                    dict(item)
                    for item in history
                ]
            )

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                "Download Migration History",
                data=history_df.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="Migration_History.csv",
                mime="text/csv",
            )

        else:

            st.info(
                "No migration history has been recorded yet."
            )

    except Exception as error:

        st.error(
            f"Unable to load migration history: {error}"
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "ERP Data Migration Assistant | "
    "Local processing | Review before export"
)
