
import sys
from pathlib import Path


# ==================================================
# ADD PROJECT ROOT TO PYTHON IMPORT PATH
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==================================================
# PROJECT IMPORT TEST
# ==================================================

def test_project_imports():

    print("\nChecking ERP Migration Assistant modules...\n")

    # Core modules
    from core import file_reader
    from core import mapping_engine
    from core import validator
    from core import transformation
    from core import duplicate_detector
    from core import migration_engine
    from core import exporter
    from core import report_generator

    print("[OK] Core modules imported")

    # Database
    from database import db_manager

    print("[OK] Database manager imported")

    # Configuration
    from config import settings

    print("[OK] Application settings imported")

    # Source adapter
    from adapters.source import epromise

    print("[OK] ePromise adapter imported")

    # Destination adapter
    from adapters.destination import erpnext

    print("[OK] ERPNext adapter imported")

    # Verify essential functions
    assert callable(mapping_engine.validate_mapping)
    assert callable(mapping_engine.create_mapped_preview)

    assert callable(validator.validate_data)
    assert callable(validator.validate_employee_data)

    assert callable(transformation.transform_dataframe)

    assert callable(duplicate_detector.detect_duplicates)

    assert callable(migration_engine.run_migration)

    assert callable(exporter.export_migration_to_excel)

    assert callable(report_generator.save_migration_reports)

    assert callable(db_manager.initialize_database)

    assert callable(epromise.load_source_data)

    assert callable(erpnext.load_destination_template)

    print("[OK] Essential functions verified")

    print("\nALL IMPORT CHECKS PASSED!")


if __name__ == "__main__":
    test_project_imports()
