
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

from adapters.source.epromise import load_source_data

from adapters.destination.erpnext import (
    load_destination_template,
)

from core.mapping_engine import (
    validate_mapping,
    create_mapped_preview,
)

from core.validator import validate_data


# ==================================================
# CREATE SAMPLE EXCEL FILES
# ==================================================

def create_sample_files(folder):

    source_file = folder / "sample_epromise.xlsx"

    destination_file = folder / "sample_erpnext_template.xlsx"

    mapping_file = folder / "sample_mapping.xlsx"

    # Sample ePromise data
    source_df = pd.DataFrame({
        "Emp ID": ["E001", "E002", "E003"],
        "Full Name": ["Arun Kumar", "Ravi Kumar", "Sanjay"],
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

    # Sample ERPNext template
    destination_df = pd.DataFrame(columns=[
        "Employee ID",
        "Employee Name",
        "Email",
        "Date of Joining",
    ])

    # Sample mapping workbook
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

    destination_df.to_excel(
        destination_file,
        index=False,
        sheet_name="Employees",
    )

    mapping_df.to_excel(
        mapping_file,
        index=False,
        sheet_name="Mapping",
    )

    return (
        source_file,
        destination_file,
        mapping_file,
    )


# ==================================================
# TEST COMPLETE MAPPING WORKFLOW
# ==================================================

def test_migration_workflow():

    print("\n======================================")
    print("ERP MIGRATION WORKFLOW TEST")
    print("======================================\n")

    with tempfile.TemporaryDirectory() as temp_folder:

        folder = Path(temp_folder)

        # ------------------------------------------
        # STEP 1: CREATE SAMPLE FILES
        # ------------------------------------------

        source_file, destination_file, mapping_file = (
            create_sample_files(folder)
        )

        print("[OK] Sample Excel files created")

        # ------------------------------------------
        # STEP 2: LOAD SOURCE DATA
        # ------------------------------------------

        source_result = load_source_data(
            source_file,
            sheet_name="Employees",
            header_row=1,
            return_metadata=True,
        )

        source_df = source_result["data"]

        print(
            f"[OK] ePromise source loaded: "
            f"{len(source_df)} records"
        )

        # ------------------------------------------
        # STEP 3: LOAD DESTINATION TEMPLATE
        # ------------------------------------------

        destination_result = load_destination_template(
            destination_file,
            sheet_name="Employees",
            header_row=1,
            return_metadata=True,
        )

        destination_df = destination_result["data"]

        print(
            f"[OK] ERPNext template loaded: "
            f"{len(destination_df.columns)} columns"
        )

        # ------------------------------------------
        # STEP 4: LOAD MAPPING FILE
        # ------------------------------------------

        mapping_df = pd.read_excel(
            mapping_file,
            sheet_name="Mapping",
        )

        print(
            f"[OK] Mapping file loaded: "
            f"{len(mapping_df)} mappings"
        )

        # ------------------------------------------
        # STEP 5: VALIDATE MAPPING
        # ------------------------------------------

        mapping_result = validate_mapping(
            source_df,
            destination_df,
            mapping_df,
        )

        if not mapping_result["valid"]:

            print("\nMapping errors:")

            for error in mapping_result["errors"]:
                print("-", error)

            raise AssertionError(
                "Mapping validation failed."
            )

        print("[OK] Column mapping validated")

        # ------------------------------------------
        # STEP 6: CREATE MAPPED DATA
        # ------------------------------------------

        mapped_df = create_mapped_preview(
            source_df,
            destination_df,
            mapping_df,
        )

        print(
            f"[OK] Mapped data created: "
            f"{len(mapped_df)} records"
        )

        # ------------------------------------------
        # STEP 7: VERIFY MAPPED VALUES
        # ------------------------------------------

        expected_columns = [
            "Employee ID",
            "Employee Name",
            "Email",
            "Date of Joining",
        ]

        assert list(mapped_df.columns) == expected_columns

        assert mapped_df.iloc[0]["Employee ID"] == "E001"

        assert mapped_df.iloc[0]["Employee Name"] == "Arun Kumar"

        assert mapped_df.iloc[1]["Email"] == "ravi@example.com"

        print("[OK] Mapped values verified")

        # ------------------------------------------
        # STEP 8: VALIDATE MAPPED DATA
        # ------------------------------------------

        validation_result = validate_data(
            mapped_df
        )

        print("[OK] Data validation executed")

        print(
            "Validation status:",
            validation_result["valid"],
        )

        print(
            "Validation summary:",
            validation_result["summary"],
        )

        # ------------------------------------------
        # STEP 9: FINAL RESULT
        # ------------------------------------------

        assert len(mapped_df) == 3

        assert len(mapped_df.columns) == 4

        assert not mapped_df.isnull().all(axis=1).any()

        print("\n======================================")
        print("MIGRATION WORKFLOW TEST PASSED!")
        print("======================================")


# ==================================================
# RUN TEST
# ==================================================

if __name__ == "__main__":
    test_migration_workflow()
