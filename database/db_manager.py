
import sqlite3
import json

from pathlib import Path
from datetime import datetime, timezone


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_DIRECTORY = PROJECT_ROOT / "database"

DATABASE_PATH = DATABASE_DIRECTORY / "migration_history.db"


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_connection(db_path=None):
    """Create a connection to the local SQLite database."""

    path = Path(db_path) if db_path else DATABASE_PATH

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        str(path),
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==================================================
# DATABASE INITIALIZATION
# ==================================================

def initialize_database(db_path=None):
    """
    Create the migration history table and indexes.

    Safe to execute multiple times.
    """

    connection = get_connection(db_path)

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS migrations (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                migration_id TEXT NOT NULL UNIQUE,

                migration_name TEXT NOT NULL,

                migration_date TEXT NOT NULL,

                source_erp TEXT,

                destination_erp TEXT,

                module TEXT,

                source_file TEXT,

                destination_template TEXT,

                output_file TEXT,

                report_directory TEXT,

                total_records INTEGER DEFAULT 0,

                successful_records INTEGER DEFAULT 0,

                failed_records INTEGER DEFAULT 0,

                warning_count INTEGER DEFAULT 0,

                duplicate_issues INTEGER DEFAULT 0,

                mapping_errors INTEGER DEFAULT 0,

                mapping_warnings INTEGER DEFAULT 0,

                transformation_errors INTEGER DEFAULT 0,

                migration_status TEXT NOT NULL,

                summary_json TEXT,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL

            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_migrations_date
            ON migrations(migration_date)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_migrations_status
            ON migrations(migration_status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_migrations_module
            ON migrations(module)
        """)

        connection.commit()

        return {
            "success": True,
            "database_path": str(
                Path(db_path or DATABASE_PATH).resolve()
            ),
            "message": "Database initialized successfully.",
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==================================================
# DATABASE VALUE HELPERS
# ==================================================

def current_timestamp():
    """Return the current timezone-aware timestamp."""

    return datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")


def safe_integer(value):
    """Convert a value into an integer safely."""

    try:
        return int(value or 0)

    except (ValueError, TypeError, OverflowError):
        return 0


def safe_text(value, default=""):
    """Convert values into safe text."""

    if value is None:
        return default

    return str(value).strip()


# ==================================================
# SAVE MIGRATION HISTORY
# ==================================================

def save_migration(
    migration_result,
    migration_details=None,
    report_directory=None,
    db_path=None,
):
    """
    Save a completed migration preparation result.

    Stores migration metadata and summary information,
    not the underlying employee or supplier records.

    Returns the saved migration ID.
    """

    if not isinstance(migration_result, dict):
        raise ValueError(
            "Migration result must be a dictionary."
        )

    if not isinstance(migration_details or {}, dict):
        raise ValueError(
            "Migration details must be a dictionary."
        )

    details = migration_details or {}

    summary = migration_result.get(
        "summary",
        {},
    )

    if not isinstance(summary, dict):
        raise ValueError(
            "Migration summary must be a dictionary."
        )

    migration_id = safe_text(
        details.get("migration_id")
    )

    if not migration_id:

        migration_id = datetime.now(
            timezone.utc
        ).strftime("MIG-%Y%m%d-%H%M%S-%f")

    migration_name = safe_text(
        details.get(
            "migration_name",
            "ERP Data Migration",
        )
    )

    migration_date = current_timestamp()

    created_at = migration_date

    migration_status = safe_text(
        migration_result.get(
            "status",
            "UNKNOWN",
        )
    )

    summary_json = json.dumps(
        summary,
        default=str,
    )

    connection = get_connection(db_path)

    try:

        connection.execute("""
            INSERT INTO migrations (

                migration_id,
                migration_name,
                migration_date,

                source_erp,
                destination_erp,
                module,

                source_file,
                destination_template,
                output_file,
                report_directory,

                total_records,
                successful_records,
                failed_records,

                warning_count,
                duplicate_issues,

                mapping_errors,
                mapping_warnings,
                transformation_errors,

                migration_status,
                summary_json,

                created_at,
                updated_at

            )

            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )

        """, (

            migration_id,
            migration_name,
            migration_date,

            safe_text(details.get("source_erp")),
            safe_text(details.get("destination_erp")),
            safe_text(details.get("module")),

            safe_text(details.get("source_file")),
            safe_text(details.get("destination_template")),
            safe_text(details.get("output_file")),

            safe_text(
                report_directory
                or details.get("report_directory")
            ),

            safe_integer(summary.get("total_records")),
            safe_integer(summary.get("successful_records")),
            safe_integer(summary.get("failed_records")),

            safe_integer(summary.get("warning_count")),
            safe_integer(summary.get("duplicate_issues")),

            safe_integer(summary.get("mapping_errors")),
            safe_integer(summary.get("mapping_warnings")),
            safe_integer(summary.get("transformation_errors")),

            migration_status,
            summary_json,

            created_at,
            migration_date,

        ))

        connection.commit()

        return {
            "success": True,
            "migration_id": migration_id,
            "message": "Migration history saved successfully.",
        }

    except sqlite3.IntegrityError as error:

        connection.rollback()

        raise ValueError(
            f"Migration ID already exists: {migration_id}"
        ) from error

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


# ==================================================
# GET MIGRATION HISTORY
# ==================================================

def get_migration_history(
    limit=100,
    status=None,
    module=None,
    db_path=None,
):
    """
    Retrieve migration history.

    Optional filters:
        status
        module

    Newest migrations appear first.
    """

    if not isinstance(limit, int) or limit < 1:
        raise ValueError(
            "Limit must be a positive integer."
        )

    query = """
        SELECT *
        FROM migrations
        WHERE 1 = 1
    """

    parameters = []

    if status:

        query += """
            AND migration_status = ?
        """

        parameters.append(status)

    if module:

        query += """
            AND module = ?
        """

        parameters.append(module)

    query += """
        ORDER BY id DESC
        LIMIT ?
    """

    parameters.append(limit)

    connection = get_connection(db_path)

    try:

        rows = connection.execute(
            query,
            parameters,
        ).fetchall()

        return [
            dict(row)
            for row in rows
        ]

    finally:
        connection.close()


# ==================================================
# GET ONE MIGRATION
# ==================================================

def get_migration_by_id(
    migration_id,
    db_path=None,
):
    """Retrieve one migration using its unique ID."""

    if not migration_id:
        raise ValueError(
            "Migration ID is required."
        )

    connection = get_connection(db_path)

    try:

        row = connection.execute("""
            SELECT *
            FROM migrations
            WHERE migration_id = ?
        """, (migration_id,)).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


# ==================================================
# UPDATE MIGRATION STATUS
# ==================================================

def update_migration_status(
    migration_id,
    new_status,
    output_file=None,
    report_directory=None,
    db_path=None,
):
    """
    Update the status of an existing migration.

    Example statuses:
        READY_FOR_REVIEW
        VALIDATION_FAILED
        APPROVED
        EXPORTED
        IMPORTED
        IMPORT_FAILED
    """

    if not migration_id:
        raise ValueError(
            "Migration ID is required."
        )

    if not new_status:
        raise ValueError(
            "New migration status is required."
        )

    connection = get_connection(db_path)

    try:

        existing = connection.execute("""
            SELECT migration_id
            FROM migrations
            WHERE migration_id = ?
        """, (migration_id,)).fetchone()

        if existing is None:
            raise ValueError(
                f"Migration not found: {migration_id}"
            )

        connection.execute("""
            UPDATE migrations

            SET
                migration_status = ?,

                output_file = COALESCE(
                    ?,
                    output_file
                ),

                report_directory = COALESCE(
                    ?,
                    report_directory
                ),

                updated_at = ?

            WHERE migration_id = ?

        """, (
            safe_text(new_status),
            output_file,
            report_directory,
            current_timestamp(),
            migration_id,
        ))

        connection.commit()

        return {
            "success": True,
            "migration_id": migration_id,
            "new_status": new_status,
            "message": "Migration status updated.",
        }

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


# ==================================================
# DASHBOARD STATISTICS
# ==================================================

def get_migration_statistics(db_path=None):
    """Retrieve summary statistics for the dashboard."""

    connection = get_connection(db_path)

    try:

        row = connection.execute("""
            SELECT

                COUNT(*) AS total_migrations,

                COALESCE(
                    SUM(total_records),
                    0
                ) AS total_records,

                COALESCE(
                    SUM(successful_records),
                    0
                ) AS successful_records,

                COALESCE(
                    SUM(failed_records),
                    0
                ) AS failed_records,

                COALESCE(
                    SUM(warning_count),
                    0
                ) AS total_warnings,

                COALESCE(
                    SUM(duplicate_issues),
                    0
                ) AS total_duplicate_issues

            FROM migrations

        """).fetchone()

        status_rows = connection.execute("""
            SELECT
                migration_status,
                COUNT(*) AS count

            FROM migrations

            GROUP BY migration_status

        """).fetchall()

        return {
            "total_migrations": row["total_migrations"],
            "total_records": row["total_records"],
            "successful_records": row["successful_records"],
            "failed_records": row["failed_records"],
            "total_warnings": row["total_warnings"],
            "total_duplicate_issues": row["total_duplicate_issues"],

            "status_counts": {
                item["migration_status"]: item["count"]
                for item in status_rows
            },
        }

    finally:
        connection.close()


# ==================================================
# DATABASE INFORMATION
# ==================================================

def get_database_info(db_path=None):
    """Return basic database information."""

    path = Path(db_path) if db_path else DATABASE_PATH

    return {
        "database_exists": path.exists(),
        "database_path": str(path.resolve()),
        "database_size_bytes": (
            path.stat().st_size
            if path.exists()
            else 0
        ),
    }


# ==================================================
# DATABASE INITIALIZATION ON IMPORT
# ==================================================

initialize_database()
