
import json
from pathlib import Path

import pandas as pd


# Resolve project folders relative to this Python file.
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

INPUT_FILE = DATA_DIR / "expenses.csv"
POLICY_FILE = DATA_DIR / "policy_limits.csv"

CLEANED_FILE = DATA_DIR / "cleaned_expenses.csv"
REJECTED_FILE = DATA_DIR / "rejected_expenses.csv"
REPORT_FILE = DATA_DIR / "validation_report.json"


# Columns needed for the audit system to process an expense.
REQUIRED_COLUMNS = [
    "expense_id",
    "employee_id",
    "expense_date",
    "category",
    "amount",
    "currency",
    "approval_status",
    "receipt_provided",
    "payment_reference",
]

ALLOWED_CURRENCIES = {"INR"}
ALLOWED_APPROVAL_STATUSES = {"APPROVED", "PENDING", "REJECTED"}
ALLOWED_RECEIPT_STATUSES = {"YES", "NO"}


def load_data(expense_file, policy_file):
    """Load expense records and policy limits."""
    expenses = pd.read_csv(expense_file, dtype=str)
    policies = pd.read_csv(policy_file)

    return expenses, policies


def validate_columns(df):
    """Check that all required columns are present."""
    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )


def normalize_text(df):
    """Remove unnecessary spaces and standardize text fields."""
    text_columns = df.select_dtypes(include=["object", "string"]).columns

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # Standardize fields that are expected to use fixed values.
    for column in [
        "category",
        "currency",
        "approval_status",
        "receipt_provided",
    ]:
        df[column] = df[column].str.upper()

    return df


def validate_policy_file(policies):
    """Validate the policy reference data."""
    required_policy_columns = {
        "category",
        "max_allowed_amount",
        "currency",
    }

    missing = required_policy_columns - set(policies.columns)

    if missing:
        raise ValueError(
            f"Policy file is missing columns: {sorted(missing)}"
        )

    policies = policies.copy()

    policies["category"] = (
        policies["category"].astype("string").str.strip().str.upper()
    )

    policies["currency"] = (
        policies["currency"].astype("string").str.strip().str.upper()
    )

    policies["max_allowed_amount"] = pd.to_numeric(
        policies["max_allowed_amount"],
        errors="coerce"
    )

    if policies["category"].isna().any():
        raise ValueError("Policy file contains a missing category.")

    if policies["category"].duplicated().any():
        raise ValueError("Policy file contains duplicate categories.")

    if (
        policies["max_allowed_amount"].isna().any()
        or (policies["max_allowed_amount"] <= 0).any()
    ):
        raise ValueError(
            "Policy limits must be valid positive numbers."
        )

    if not policies["currency"].eq("INR").all():
        raise ValueError("Policy currency must be INR.")

    return set(policies["category"])


def clean_and_validate(expenses, valid_categories):
    """
    Validate each expense row.

    Returns:
        valid_expenses: rows that passed data-quality checks
        rejected_expenses: rows with validation errors
    """
    df = expenses.copy().reset_index(drop=True)

    # Keep the original row number for traceability.
    df.insert(0, "source_row", range(2, len(df) + 2))

    # Store one or more validation errors for each row.
    df["validation_errors"] = ""

    def add_error(mask, message):
        """Add an error message to all rows selected by mask."""
        mask = mask.fillna(False)

        existing = df.loc[mask, "validation_errors"]

        df.loc[mask, "validation_errors"] = existing.apply(
            lambda value: f"{value}; {message}" if value else message
        )

    # 1. Check missing essential values.
    for column in REQUIRED_COLUMNS:
        missing_mask = (
            df[column].isna()
            | df[column].astype("string").str.strip().eq("")
        )

        add_error(missing_mask, f"Missing {column}")

    # 2. Check duplicate expense IDs.
    # Reject all rows sharing an ID instead of arbitrarily keeping one.
    duplicate_id_mask = (
        df["expense_id"].notna()
        & df["expense_id"].duplicated(keep=False)
    )

    add_error(duplicate_id_mask, "Duplicate expense_id")

    # 3. Validate expense amount.
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

    add_error(
        df["amount"].isna(),
        "Invalid or non-numeric amount"
    )

    add_error(
        df["amount"].notna() & (df["amount"] <= 0),
        "Amount must be greater than zero"
    )

    # 4. Validate expense date.
    parsed_dates = pd.to_datetime(
        df["expense_date"],
        errors="coerce",
        format="mixed"
    )

    add_error(
        parsed_dates.isna(),
        "Invalid expense date"
    )

    # Store valid dates in a consistent format.
    df["expense_date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    # 5. Validate category against the policy file.
    add_error(
        ~df["category"].isin(valid_categories),
        "Unknown expense category"
    )

    # 6. Validate currency.
    add_error(
        ~df["currency"].isin(ALLOWED_CURRENCIES),
        "Unsupported currency"
    )

    # 7. Validate approval status.
    add_error(
        ~df["approval_status"].isin(ALLOWED_APPROVAL_STATUSES),
        "Invalid approval status"
    )

    # 8. Validate receipt status.
    add_error(
        ~df["receipt_provided"].isin(ALLOWED_RECEIPT_STATUSES),
        "Invalid receipt status"
    )

    # Separate valid and rejected rows.
    rejected_expenses = df[
        df["validation_errors"] != ""
    ].copy()

    valid_expenses = df[
        df["validation_errors"] == ""
    ].copy()

    # Remove the validation column from the clean output.
    valid_expenses = valid_expenses.drop(
        columns=["validation_errors"]
    )

    return valid_expenses, rejected_expenses


def create_report(total, valid, rejected):
    """Create a summary of the validation results."""
    reason_counts = {}

    if not rejected.empty:
        all_errors = rejected["validation_errors"].str.split("; ")
        flattened_errors = [
            error
            for row_errors in all_errors
            for error in row_errors
        ]

        reason_counts = pd.Series(
            flattened_errors
        ).value_counts().to_dict()

    return {
        "total_records": int(total),
        "valid_records": int(len(valid)),
        "rejected_records": int(len(rejected)),
        "validation_success_rate": (
            round((len(valid) / total) * 100, 2)
            if total > 0 else 0
        ),
        "rejection_reasons": {
            str(reason): int(count)
            for reason, count in reason_counts.items()
        },
    }


def main():
    print("Starting data cleaning and validation...")

    # Confirm that the input files exist.
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Expense file not found: {INPUT_FILE}"
        )

    if not POLICY_FILE.exists():
        raise FileNotFoundError(
            f"Policy file not found: {POLICY_FILE}"
        )

    # Load and validate input.
    expenses, policies = load_data(INPUT_FILE, POLICY_FILE)

    validate_columns(expenses)

    expenses = normalize_text(expenses)

    valid_categories = validate_policy_file(policies)

    # Clean and validate expense records.
    valid_expenses, rejected_expenses = clean_and_validate(
        expenses,
        valid_categories
    )

    # Save outputs.
    valid_expenses.to_csv(CLEANED_FILE, index=False)
    rejected_expenses.to_csv(REJECTED_FILE, index=False)

    # Generate JSON validation report.
    report = create_report(
        total=len(expenses),
        valid=valid_expenses,
        rejected=rejected_expenses,
    )

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    # Display results.
    print("\nData validation completed!")
    print("--------------------------------")
    print(f"Total records:   {report['total_records']}")
    print(f"Valid records:   {report['valid_records']}")
    print(f"Rejected records:{report['rejected_records']}")
    print(
        "Success rate:   "
        f"{report['validation_success_rate']}%"
    )

    print("\nValidation report saved to:")
    print(REPORT_FILE)

    print("\nCleaned data saved to:")
    print(CLEANED_FILE)

    print("\nRejected data saved to:")
    print(REJECTED_FILE)


if __name__ == "__main__":
    main()
