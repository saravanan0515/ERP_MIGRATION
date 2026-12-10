
import sys
import tempfile

from pathlib import Path

import pandas as pd


# ==================================================
# PROJECT ROOT
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==================================================
# IMPORT PROJECT MODULES
# ==================================================

from core.migration_engine import run_migration

from core.exporter import export_migration_to_excel

from core.report_generator import save_migration_reports

from database.db_manager import (
    initialize_database,
    save_migration,
    get_migration_history,
)

from adapters.source.epromise import load_source_data

from adapters.destination.erpnext import (
    load_destination_template,
)


# ==================================================
# CREATE SAMPLE FILES
# ==================================================

def create_sample_files(folder):

    source_file = folder / "epromise_employees.xlsx"
    template_file = folder / "erpnext_template.xlsx"
    mapping_file = folder / "employee_mapping.xlsx"

    source_df = pd.DataFrame({
        "Emp ID": ["E001", "E002", "E003"],
        "Full Name": [
            "Arun Kumar",
            "Ravi Kumar",
            "Sanjay",
        ],
        "Email Address": [
            "arun@example.com",
            "ravi@example.com",
            "sanjay@example.com",
        ],
        "Joining Date": [
            "2025-01-10",
            "2025-02-15",
            "2025-03-20",
        ],
    })

    template_df = pd.DataFrame(columns=[
        "Employee ID",
        "Employee Name",
        "Email",
        "Date of Joining",
    ])

    mapping_df = pd.DataFrame({
        "ERPNext New Column": [
            "Employee ID",
            "Employee Name",
            "Email",
            "Date of Joining",
        ],
        "ePromise Old Column": [
            "Emp ID",
            "Full Name",
            "Email Address",
            "Joining Date",
        ],
    })

    source_df.to_excel(
        source_file,
        index=False,
        sheet_name="Employees",
    )

    template_df.to_excel(
        template_file,
        index=False,
        sheet_name="Employees",
    )

    mapping_df.to_excel(
        mapping_file,
        index=False,
    )

    return source_file, template_file, mapping_file


# ==================================================
# COMPLETE MIGRATION TEST
# ==================================================

def test_full_migration():

    print("\n========================================")
    print("FULL ERP MIGRATION TEST")
    print("========================================\n")

    with tempfile.TemporaryDirectory() as temp:

        folder = Path(temp)

        # --------------------------------------
        # STEP 1: CREATE SAMPLE FILES
        # --------------------------------------

        source_file, template_file, mapping_file = (
            create_sample_files(folder)
        )

        print("[OK] Sample files created")

        # --------------------------------------
        # STEP 2: LOAD SOURCE DATA
        # --------------------------------------

        source_result = load_source_data(
            source_file,
            sheet_name="Employees",
            header_row=1,
        )

        source_df = source_result["data"]

        print("[OK] Source data loaded")

        # --------------------------------------
        # STEP 3: LOAD DESTINATION TEMPLATE
        # --------------------------------------

        destination_result = load_destination_template(
            template_file,
            sheet_name="Employees",
            header_row=1,
        )

        destination_df = destination_result["data"]

        print("[OK] ERPNext template loaded")

        # --------------------------------------
        # STEP 4: LOAD MAPPING
        # --------------------------------------

        mapping_df = pd.read_excel(
            mapping_file
        )

        print("[OK] Mapping loaded")

        # --------------------------------------
        # STEP 5: RUN MIGRATION ENGINE
        # --------------------------------------

        migration_result = run_migration(
            source_df=source_df,
            destination_df=destination_df,
            mapping_df=mapping_df,
            required_columns=[
                "Employee ID",
                "Employee Name",
                "Email",
            ],
            field_rules={
                "Email": {
                    "type": "email",
                    "required": True,
                },
            },
            unique_columns=[
                "Employee ID",
            ],
        )

        print("[OK] Migration engine executed")

        # --------------------------------------
        # STEP 6: CHECK MIGRATION DATA
        # --------------------------------------

        mapped_df = migration_result["mapped_data"]

        assert len(mapped_df) == 3

        assert mapped_df.iloc[0]["Employee ID"] == "E001"

        assert mapped_df.iloc[1]["Employee Name"] == "Ravi Kumar"

        print("[OK] Migrated records verified")

        # --------------------------------------
        # STEP 7: CHECK DUPLICATE DETECTION
        # --------------------------------------

        duplicate_report = migration_result[
            "duplicate_report"
        ]

        assert len(duplicate_report) == 0

        print("[OK] Duplicate detection executed")

        # --------------------------------------
        # STEP 8: EXPORT TO ERPNEXT TEMPLATE
        # --------------------------------------

        export_path = folder / "Migrated_Employees.xlsx"

        export_migration_to_excel(
            template_file=template_file,
            mapped_df=mapped_df,
            output_path=export_path,
            sheet_name="Employees",
            header_row=1,
        )

        assert export_path.exists()

        print("[OK] ERPNext Excel export created")

        # --------------------------------------
        # STEP 9: VERIFY EXPORTED EXCEL
        # --------------------------------------

        exported_df = pd.read_excel(
            export_path,
            sheet_name="Employees",
        )

        assert len(exported_df) == 3

        assert exported_df.iloc[0]["Employee ID"] == "E001"

        print("[OK] Exported Excel verified")

        # --------------------------------------
        # STEP 10: GENERATE REPORTS
        # --------------------------------------

        reports_directory = folder / "reports"

        migration_details = {
            "migration_name": "Sample Employee Migration",
            "source_erp": "ePromise",
            "destination_erp": "ERPNext",
            "module": "Employees",
            "source_filename": source_file.name,
            "destination_filename": template_file.name,
            "mapping_filename": mapping_file.name,
            "status": "EXPORTED",
        }

        report_result = save_migration_reports(
            migration_result=migration_result,
            output_directory=reports_directory,
            migration_details=migration_details,
        )

        assert reports_directory.exists()

        assert any(
            path.is_file()
            for path in reports_directory.rglob("*")
        )

        print("[OK] Migration reports generated")

        # --------------------------------------
        # STEP 11: TEST DATABASE
        # --------------------------------------

        database_path = folder / "test_history.db"

        initialize_database(
            db_path=database_path
        )

        save_migration(
            migration_result=migration_result,
            migration_details=migration_details,
            report_directory=str(reports_directory),
            db_path=database_path,
        )

        history = get_migration_history(
            limit=10,
            db_path=database_path,
        )

        assert len(history) >= 1

        print("[OK] Migration history saved")

        # --------------------------------------
        # STEP 12: FINAL RESULT
        # --------------------------------------

        print("\n========================================")
        print("FULL MIGRATION TEST PASSED!")
        print("========================================")

        print("Source records:", len(source_df))
        print("Migrated records:", len(mapped_df))
        print("Export file:", export_path.name)
        print("Reports directory:", reports_directory.name)
        print("Database history records:", len(history))


# ==================================================
# RUN TEST
# ==================================================

if __name__ == "__main__":
    test_full_migration()
