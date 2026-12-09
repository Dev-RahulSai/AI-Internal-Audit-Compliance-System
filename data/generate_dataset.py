
import csv
import random
from datetime import date, timedelta
from pathlib import Path

# Reproducible data: running this script again generates the same dataset.
random.seed(42)

DATA_DIR = Path(__file__).parent
EXPENSE_FILE = DATA_DIR / "expenses.csv"
POLICY_FILE = DATA_DIR / "policy_limits.csv"

# Maximum permitted expense by category (INR).
POLICY_LIMITS = {
    "Meals": 2500,
    "Travel": 15000,
    "Accommodation": 12000,
    "Office Supplies": 5000,
    "Client Entertainment": 8000,
    "Fuel": 6000,
}

EMPLOYEES = [
    ("E001", "Arjun Rao", "Finance"),
    ("E002", "Priya Sharma", "HR"),
    ("E003", "Kiran Kumar", "IT"),
    ("E004", "Sneha Reddy", "Sales"),
    ("E005", "Rahul Verma", "Marketing"),
    ("E006", "Ananya Das", "Operations"),
    ("E007", "Vikram Singh", "Finance"),
    ("E008", "Meera Nair", "IT"),
    ("E009", "Rohan Patel", "Sales"),
    ("E010", "Divya Iyer", "HR"),
]

MERCHANTS = {
    "Meals": ["Food Court", "Cafe Central", "Spice Garden"],
    "Travel": ["City Cabs", "Metro Travels", "Rail Connect"],
    "Accommodation": ["Grand Hotel", "Comfort Stay", "City Residency"],
    "Office Supplies": ["Office Mart", "Stationery Hub", "Tech Store"],
    "Client Entertainment": ["Event Lounge", "Business Bistro"],
    "Fuel": ["Quick Fuel", "Highway Petrol"],
}

CATEGORIES = list(POLICY_LIMITS.keys())
APPROVAL_STATUSES = ["Approved", "Pending", "Rejected"]


def random_date():
    """Generate a date within the last 90 days of a fixed reference date."""
    start = date(2026, 9, 1)
    return start + timedelta(days=random.randint(0, 89))


def create_expense(expense_id):
    """Create one ordinary fictional expense claim."""
    employee_id, employee_name, department = random.choice(EMPLOYEES)
    category = random.choice(CATEGORIES)

    limit = POLICY_LIMITS[category]
    amount = round(random.uniform(100, limit * 0.85), 2)

    status = random.choice(APPROVAL_STATUSES)

    # Ordinary approved claims have an approver.
    approver_id = (
        f"AP{random.randint(101, 110)}"
        if status == "Approved"
        else ""
    )

    return {
        "expense_id": expense_id,
        "employee_id": employee_id,
        "employee_name": employee_name,
        "department": department,
        "expense_date": random_date().isoformat(),
        "category": category,
        "merchant": random.choice(MERCHANTS[category]),
        "description": f"{category} expense",
        "amount": amount,
        "currency": "INR",
        "approval_status": status,
        "approver_id": approver_id,
        "receipt_provided": random.choice(["Yes", "Yes", "Yes", "No"]),
        "payment_reference": f"PAY{random.randint(100000, 999999)}",
    }


def main():
    expenses = []

    # 1. Generate 150 ordinary expense records.
    for number in range(1, 151):
        expenses.append(create_expense(f"EXP{number:04d}"))

    # 2. Inject duplicate claims.
    # These have different expense IDs but the same underlying payment details.
    for number in range(5):
        duplicate = expenses[number].copy()
        duplicate["expense_id"] = f"EXP{151 + number:04d}"
        expenses.append(duplicate)

    # 3. Inject missing receipt cases.
    for index in range(10, 15):
        expenses[index]["receipt_provided"] = "No"

    # 4. Inject approved claims with missing approver IDs.
    for index in range(15, 20):
        expenses[index]["approval_status"] = "Approved"
        expenses[index]["approver_id"] = ""

    # 5. Inject policy-limit violations.
    for index in range(20, 25):
        category = expenses[index]["category"]
        expenses[index]["amount"] = round(
            POLICY_LIMITS[category] * 1.8, 2
        )
        expenses[index]["approval_status"] = "Approved"
        expenses[index]["approver_id"] = "AP101"

    # 6. Inject unusually large expense amounts.
    unusual_amounts = [85000, 95000, 120000]

    for index, amount in zip(range(25, 28), unusual_amounts):
        expenses[index]["category"] = "Travel"
        expenses[index]["merchant"] = "Metro Travels"
        expenses[index]["amount"] = amount
        expenses[index]["approval_status"] = "Approved"
        expenses[index]["approver_id"] = "AP102"

    # Write expense dataset.
    with open(EXPENSE_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=expenses[0].keys())
        writer.writeheader()
        writer.writerows(expenses)

    # Write category policy limits.
    with open(POLICY_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["category", "max_allowed_amount", "currency"]
        )
        writer.writeheader()

        for category, limit in POLICY_LIMITS.items():
            writer.writerow({
                "category": category,
                "max_allowed_amount": limit,
                "currency": "INR",
            })

    print("Dataset generation completed successfully!")
    print(f"Total expense records: {len(expenses)}")
    print(f"Expense file: {EXPENSE_FILE}")
    print(f"Policy file: {POLICY_FILE}")


if __name__ == "__main__":
    main()
