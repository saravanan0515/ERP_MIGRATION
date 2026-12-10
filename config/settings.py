
from pathlib import Path


# ==================================================
# PROJECT DIRECTORIES
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CORE_DIRECTORY = PROJECT_ROOT / "core"

DATABASE_DIRECTORY = PROJECT_ROOT / "database"

CONFIG_DIRECTORY = PROJECT_ROOT / "config"

ADAPTERS_DIRECTORY = PROJECT_ROOT / "adapters"

UPLOAD_DIRECTORY = PROJECT_ROOT / "uploads"

OUTPUT_DIRECTORY = PROJECT_ROOT / "output"

REPORTS_DIRECTORY = PROJECT_ROOT / "reports"

LOGS_DIRECTORY = PROJECT_ROOT / "logs"

MAPPING_PROFILES_DIRECTORY = PROJECT_ROOT / "mapping_profiles"

DOCUMENTATION_DIRECTORY = PROJECT_ROOT / "docs"

TESTS_DIRECTORY = PROJECT_ROOT / "tests"


# ==================================================
# APPLICATION INFORMATION
# ==================================================

APP_NAME = "ERP Data Migration Assistant"

APP_VERSION = "1.0.0"

APP_DESCRIPTION = (
    "A reusable ERP data migration and validation platform."
)

APP_AUTHOR = "ERP Migration Team"


# ==================================================
# ERP SYSTEM CONFIGURATION
# ==================================================

SUPPORTED_SOURCE_ERP_SYSTEMS = [
    "ePromise",
    "SAP",
    "Oracle",
    "Microsoft Dynamics 365",
    "Odoo",
    "ERPNext",
    "Other",
]

SUPPORTED_DESTINATION_ERP_SYSTEMS = [
    "ERPNext",
    "SAP",
    "Oracle",
    "Microsoft Dynamics 365",
    "Odoo",
    "Other",
]


# ==================================================
# MIGRATION MODULES
# ==================================================

SUPPORTED_MIGRATION_MODULES = [
    "Employees",
    "Suppliers",
    "Customers",
    "Items",
    "Accounts",
    "Departments",
    "Designations",
    "Warehouses",
    "Projects",
    "Cost Centers",
    "Assets",
    "Stock",
    "Material Requests",
    "Purchase Orders",
    "Goods Receipt Notes",
    "Purchase Invoices",
    "Sales Orders",
    "Sales Invoices",
    "Payments",
    "Other",
]


# ==================================================
# REQUIRED UPLOAD FILES
# ==================================================

REQUIRED_UPLOAD_FILES = {
    "source": {
        "label": "Old ERP Export File",
        "description": (
            "Excel file exported from the source ERP system."
        ),
    },

    "destination": {
        "label": "New ERP Import Template",
        "description": (
            "Excel template provided by the destination ERP."
        ),
    },

    "mapping": {
        "label": "Column Mapping File",
        "description": (
            "Excel file containing source and destination column mappings."
        ),
    },
}


# ==================================================
# MAPPING CONFIGURATION
# ==================================================

MAPPING_SOURCE_COLUMN = "ePromise Old Column"

MAPPING_DESTINATION_COLUMN = "ERPNext New Column"

REQUIRED_MAPPING_COLUMNS = [
    MAPPING_DESTINATION_COLUMN,
    MAPPING_SOURCE_COLUMN,
]


# ==================================================
# EXCEL CONFIGURATION
# ==================================================

SUPPORTED_UPLOAD_EXTENSIONS = [
    ".xlsx",
    ".xls",
    ".xlsm",
]

SUPPORTED_EXPORT_EXTENSIONS = [
    ".xlsx",
    ".xlsm",
]

DEFAULT_HEADER_ROW = 1

MAX_PREVIEW_ROWS = 10

DEFAULT_EXPORT_FILENAME = "Migrated_ERP_Data.xlsx"


# ==================================================
# MIGRATION VALIDATION SETTINGS
# ==================================================

ALLOWED_SEVERITIES = [
    "ERROR",
    "WARNING",
    "INFO",
]

DEFAULT_STOP_ON_WARNINGS = False

ALLOW_DUPLICATE_IMPORT = False

AUTO_DELETE_DUPLICATES = False

AUTO_MERGE_DUPLICATES = False


# ==================================================
# MIGRATION STATUS
# ==================================================

MIGRATION_STATUSES = [
    "UPLOADED",
    "MAPPING_FAILED",
    "VALIDATION_FAILED",
    "REVIEW_REQUIRED",
    "READY_FOR_REVIEW",
    "APPROVED",
    "EXPORTED",
    "IMPORTED",
    "IMPORT_FAILED",
    "CANCELLED",
]


# ==================================================
# OUTPUT CONFIGURATION
# ==================================================

CREATE_SEPARATE_MIGRATION_FOLDER = True

PRESERVE_DESTINATION_TEMPLATE = True

GENERATE_MIGRATION_REPORT = True

GENERATE_ERROR_REPORT = True

GENERATE_TEXT_SUMMARY = True


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

DATABASE_FILENAME = "migration_history.db"

DATABASE_PATH = DATABASE_DIRECTORY / DATABASE_FILENAME


# ==================================================
# LOGGING CONFIGURATION
# ==================================================

LOG_FILENAME = "migration_assistant.log"

LOG_FILE_PATH = LOGS_DIRECTORY / LOG_FILENAME

LOG_LEVEL = "INFO"

LOG_FORMAT = (
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)


# ==================================================
# STREAMLIT CONFIGURATION
# ==================================================

STREAMLIT_PAGE_TITLE = APP_NAME

STREAMLIT_PAGE_ICON = "🔄"

STREAMLIT_LAYOUT = "wide"


# ==================================================
# SECURITY CONFIGURATION
# ==================================================

ALLOW_EXTERNAL_DATA_TRANSMISSION = False

STORE_SOURCE_FILE_CONTENTS_IN_DATABASE = False

STORE_DESTINATION_FILE_CONTENTS_IN_DATABASE = False

REQUIRE_USER_APPROVAL_BEFORE_EXPORT = True

REQUIRE_USER_APPROVAL_BEFORE_IMPORT = True


# ==================================================
# CREATE PROJECT DIRECTORIES
# ==================================================

def create_project_directories():
    """
    Create required application directories.

    Existing folders and files are not deleted.
    """

    directories = [
        CORE_DIRECTORY,
        DATABASE_DIRECTORY,
        CONFIG_DIRECTORY,
        ADAPTERS_DIRECTORY,
        UPLOAD_DIRECTORY,
        OUTPUT_DIRECTORY,
        REPORTS_DIRECTORY,
        LOGS_DIRECTORY,
        MAPPING_PROFILES_DIRECTORY,
        DOCUMENTATION_DIRECTORY,
        TESTS_DIRECTORY,
    ]

    for directory in directories:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    return {
        "success": True,
        "created_directories": [
            str(directory)
            for directory in directories
        ],
    }


# ==================================================
# APPLICATION CONFIGURATION SUMMARY
# ==================================================

def get_application_settings():
    """Return application configuration for display."""

    return {
        "application_name": APP_NAME,
        "version": APP_VERSION,
        "project_root": str(PROJECT_ROOT),
        "supported_source_erp": SUPPORTED_SOURCE_ERP_SYSTEMS,
        "supported_destination_erp": SUPPORTED_DESTINATION_ERP_SYSTEMS,
        "supported_modules": SUPPORTED_MIGRATION_MODULES,
        "supported_upload_extensions": SUPPORTED_UPLOAD_EXTENSIONS,
        "supported_export_extensions": SUPPORTED_EXPORT_EXTENSIONS,
        "database_path": str(DATABASE_PATH),
        "output_directory": str(OUTPUT_DIRECTORY),
        "require_approval_before_export": REQUIRE_USER_APPROVAL_BEFORE_EXPORT,
        "require_approval_before_import": REQUIRE_USER_APPROVAL_BEFORE_IMPORT,
    }


# ==================================================
# INITIALIZE PROJECT DIRECTORIES
# ==================================================

create_project_directories()
