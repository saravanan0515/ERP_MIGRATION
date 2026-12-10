# ERP Data Migration Assistant

[**GitHub Repository**](https://github.com/saravanan0515/ERP_MIGRATION)

## Repository

Clone this project from: https://github.com/saravanan0515/ERP_MIGRATION

A local Streamlit application for preparing, validating, correcting, and migrating data between ERP systems using Excel workbooks.

The initial migration workflow is designed for **ePromise → ERPNext**, while the project is structured so that additional source and destination ERP systems can be supported through adapters and configurable mappings.

> **Important:** Always test migrations with copies of your files and review the generated workbook before importing it into a live ERP system.

## Features

- Upload three Excel workbooks:
  1. Source ERP export (for example, ePromise).
  2. Destination ERP import template (for example, ERPNext).
  3. Column mapping workbook.
- Automatically inspect uploaded workbooks and move to the Column Mapping page when all required files are ready.
- Preview source data, destination template columns, and mapping definitions.
- Map source columns to destination columns without changing the destination template's column order.
- Validate mapping definitions and identify missing or invalid fields.
- Validate data and review missing values or other validation issues.
- Correct supported data issues manually in the application and rerun validation.
- Transform and prepare data for the destination template.
- Export the migration result while preserving the destination workbook's structure and formatting where supported.
- Generate migration summaries and reports.
- Keep processing local by default; migration data is not intentionally sent to an external AI service.

## Technology

- Python
- Streamlit
- pandas
- openpyxl
- SQLAlchemy / SQLite

## Project structure

```text
ERP_Migration_Assistant/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── core/
│   ├── file_reader.py
│   ├── mapping_engine.py
│   ├── validator.py
│   ├── transformation.py
│   ├── duplicate_detector.py
│   ├── migration_engine.py
│   ├── exporter.py
│   └── report_generator.py
├── database/
│   └── db_manager.py
├── config/
│   └── settings.py
├── adapters/
│   ├── source/
│   │   └── epromise.py
│   └── destination/
│       └── erpnext.py
├── tests/
├── uploads/
├── output/
├── logs/
├── reports/
└── mapping_profiles/
```

Some folders may be created automatically by the application when it starts.

## Requirements

- Windows 10/11, macOS, or Linux
- Python 3.10 or newer recommended
- pip
- Git (only if cloning the repository)
- Excel workbooks in a supported format: `.xlsx`, `.xls`, or `.xlsm` (depending on the installed Excel-reading engine and project configuration)

Check your Python installation:

```bash
python --version
```

## Installation and run

### 1. Clone the repository

Replace `<YOUR_GITHUB_REPOSITORY_URL>` with the repository URL:

```bash
git clone https://github.com/saravanan0515/ERP_MIGRATION.git
cd ERP_MIGRATION
```

If you downloaded the project as a ZIP file, extract it and open the extracted project folder in VS Code instead.

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can allow it for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

From the project root, run:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Start the application

```bash
streamlit run app.py
```

Streamlit will print a local address, usually:

```text
http://localhost:8501
```

Open that address in your browser.

To stop the application, press `Ctrl + C` in the terminal.

## Prepare your Excel files

You need three workbooks for a migration.

### 1. Source ERP export

Export the records from the old ERP system and save them as an Excel workbook.

Example: `epromise_export.xlsx`

### 2. Destination ERP template

Download or prepare the import template from the destination ERP system.

Example: `erpnext_import_template.xlsx`

**Do not rearrange the destination template columns.** The migration output is prepared according to the destination template's column order.

### 3. Column mapping workbook

Create an Excel workbook containing these two required columns:

| ERPNext New Column | ePromise Old Column |
|---|---|
| employee_name | Employee Name |
| email | Email Address |
| phone | Mobile Number |
| department | Department Name |

The mapping direction is:

- `ERPNext New Column`: the destination template column.
- `ePromise Old Column`: the source export column.

Use the exact column names as they appear in the respective workbooks. The example above is illustrative; replace the names with the real headers from your files.

If a source field has no value for a record, the destination value remains blank unless a configured transformation or default supplies a value.

## Migration workflow

1. Open **File Upload & Inspection**.
2. Upload the source ERP export.
3. Upload the destination ERP template.
4. Upload the mapping workbook.
5. The application inspects the files. When all required files are ready, it navigates to **Column Mapping**.
6. Review the proposed mapping and resolve any mapping errors or warnings.
7. Open **Data Validation** and review missing or invalid data.
8. Where supported, correct values in the application and run validation again.
9. Review the migration results and approve the migration.
10. Generate the ERP-ready workbook and migration reports.
11. Open the exported workbook and verify it before importing it into the destination ERP.

You can return to the upload and inspection page from the sidebar after automatic navigation.

## Output files

The application is designed to generate migration outputs such as:

- ERP-ready Excel workbook.
- Migration report.
- Error report.
- Migration summary.

The exact files and output location depend on the application settings and the migration run. Check the application's Reports page and configured output folders after a successful migration.

## Data safety

- Keep an untouched backup of every source export and destination template.
- Work with copies of production data whenever possible.
- Review mapping errors, validation errors, warnings, and manual corrections before exporting.
- Do not upload passwords, API keys, access tokens, or other secrets into Excel mapping files.
- Do not commit real ERP exports, customer data, employee data, generated migration outputs, SQLite databases, or local environment files to Git.
- Confirm that your organization's data-handling policy permits processing the workbooks on the computer where the application runs.
- A successful export does not guarantee that the destination ERP will accept every record. Test with a small sample in a non-production ERP environment first.

## Troubleshooting

### `streamlit` is not recognized

Activate the virtual environment and run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### `ModuleNotFoundError`

Make sure the terminal is in the project root, the virtual environment is active, and dependencies are installed:

```bash
pip install -r requirements.txt
```

### Excel file cannot be read

- Confirm the workbook opens in Excel or LibreOffice.
- Confirm the file is not password-protected.
- Check that the file extension is supported.
- Select the correct worksheet and header row in the application.
- Close the workbook in Excel if another process is locking it.

### Mapping validation reports missing columns

- Check the spelling of the source and destination headers.
- Confirm the mapping workbook uses `ERPNext New Column` and `ePromise Old Column`.
- Confirm the mapping direction is destination first, source second.
- Check for duplicate destination mappings and blank mapping rows.

### Port 8501 is already in use

Run Streamlit on another port:

```bash
streamlit run app.py --server.port 8502
```

Then open `http://localhost:8502`.

## Development

Run the project's tests from the project root, if the test suite is present:

```bash
python -m pytest
```

If pytest is not installed:

```bash
pip install pytest
```

Before submitting changes, test the complete workflow with sample workbooks:

- Upload and inspect all three files.
- Verify column mapping and destination column order.
- Test missing and invalid values.
- Test manual corrections and revalidation.
- Export and inspect the resulting workbook.
- Verify the reports and migration history.

## Current scope

The first supported workflow focuses on Excel-based migration from ePromise to ERPNext. Other ERP systems, modules, and integrations may require additional adapters, mappings, validation rules, and testing before they are supported.

## Contributing

Project repository: https://github.com/saravanan0515/ERP_MIGRATION

Contributions are welcome. For substantial changes, please open an issue first to discuss the proposed improvement. Keep test data synthetic and never commit confidential business records.

## License

No license has been selected yet. Unless a license is added to this repository, the default copyright restrictions apply; others do not automatically have permission to reuse, modify, or distribute the code.
