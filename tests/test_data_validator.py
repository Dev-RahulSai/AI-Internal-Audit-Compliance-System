
import pandas as pd

from backend.data_validator import clean_and_validate


VALID_CATEGORIES = {
    "MEALS",
    "TRAVEL",
    "ACCOMMODATION",
    "OFFICE SUPPLIES",
    "CLIENT ENTERTAINMENT",
    "FUEL",
}


def sample_expense(expense_id="EXP0001"):
    return {
        "expense_id": expense_id,
        "employee_id": "E001",
        "expense_date": "2026-11-15",
        "category": "MEALS",
        "amount": "1500",
        "currency": "INR",
        "approval_status": "APPROVED",
        "receipt_provided": "YES",
        "payment_reference": "PAY123456",
    }


def test_valid_expense_is_accepted():
    df = pd.DataFrame([sample_expense()])

    valid, rejected = clean_and_validate(
        df, VALID_CATEGORIES
    )

    assert len(valid) == 1
    assert len(rejected) == 0


def test_invalid_amount_is_rejected():
    expense = sample_expense()
    expense["amount"] = "-500"

    df = pd.DataFrame([expense])

    valid, rejected = clean_and_validate(
        df, VALID_CATEGORIES
    )

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "Amount must be greater than zero" in (
        rejected.iloc[0]["validation_errors"]
    )


def test_duplicate_expense_ids_are_rejected():
    df = pd.DataFrame([
        sample_expense("EXP0001"),
        sample_expense("EXP0001"),
    ])

    valid, rejected = clean_and_validate(
        df, VALID_CATEGORIES
    )

    assert len(valid) == 0
    assert len(rejected) == 2
    assert rejected["validation_errors"].str.contains(
        "Duplicate expense_id"
    ).all()


def test_missing_receipt_is_not_a_data_quality_error():
    expense = sample_expense()
    expense["receipt_provided"] = "NO"

    df = pd.DataFrame([expense])

    valid, rejected = clean_and_validate(
        df, VALID_CATEGORIES
    )

    assert len(valid) == 1
    assert len(rejected) == 0
