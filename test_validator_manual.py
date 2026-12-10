
import pandas as pd

from core.validator import validate_employee_data

test_data = pd.DataFrame({
    "Staff Code": [
        "EMP001",
        "EMP002",
        "EMP001",
        ""
    ],
    "Given Name": [
        "Arun",
        "Ravi",
        "Kumar",
        ""
    ],
    "Work Email": [
        "arun@example.test",
        "invalid-email",
        "kumar@example.test",
        ""
    ],
    "Joining Date": [
        "2025-01-10",
        "invalid-date",
        "2025-03-15",
        "2025-04-01"
    ],
    "Mobile No": [
        "+971500000001",
        "123",
        "+971500000003",
        "+971500000004"
    ]
})

result = validate_employee_data(test_data)

print("\nVALIDATION SUMMARY")
print(result["summary"])

print("\nVALIDATION ISSUES")
print(result["issues"].to_string(index=False))

print("\nVALIDATION STATUS")
print(result["valid"])
