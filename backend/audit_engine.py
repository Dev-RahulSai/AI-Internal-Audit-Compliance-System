
import json
from pathlib import Path

import pandas as pd


# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
REPORTS_DIR = PROJECT_DIR / "reports"

CLEANED_FILE = DATA_DIR / "cleaned_expenses.csv"
POLICY_FILE = DATA_DIR / "policy_limits.csv"

FINDINGS_FILE = REPORTS_DIR / "audit_findings.csv"
RISK_FILE = REPORTS_DIR / "risk_assessment.csv"
SUMMARY_FILE = REPORTS_DIR / "audit_summary.json"


# Risk points assigned to each audit exception.
RULES = {
    "DUPLICATE_CLAIM": {
        "name": "Duplicate Expense Claim",
        "risk_points": 35,
        "severity": "High",
    },
    "MISSING_RECEIPT": {
        "name": "Missing Receipt",
        "risk_points": 15,
        "severity": "Medium",
    },
    "MISSING_APPROVAL": {
        "name": "Missing Approval Evidence",
        "risk_points": 30,
        "severity": "High",
    },
    "POLICY_VIOLATION": {
        "name": "Expense Exceeds Policy Limit",
        "risk_points": 30,
        "severity": "High",
    },
    "UNUSUAL_SPENDING": {
        "name": "Unusually High Expense",
        "risk_points": 25,
        "severity": "Medium",
    },
}


def load_audit_data(expense_file, policy_file):
    """Load cleaned expenses and policy limits."""

    expenses = pd.read_csv(expense_file)
    policies = pd.read_csv(policy_file)

    return expenses, policies


def prepare_data(expenses, policies):
    """Normalize fields and prepare policy lookup."""

    expenses = expenses.copy()
    policies = policies.copy()

    required_expense_columns = {
        "expense_id",
        "employee_id",
        "department",
        "expense_date",
        "category",
        "merchant",
        "amount",
        "currency",
        "approval_status",
        "approver_id",
        "receipt_provided",
        "payment_reference",
    }

    required_policy_columns = {
        "category",
        "max_allowed_amount",
        "currency",
    }

    missing_expense = (
        required_expense_columns - set(expenses.columns)
    )

    missing_policy = (
        required_policy_columns - set(policies.columns)
    )

    if missing_expense:
        raise ValueError(
            f"Missing expense columns: {sorted(missing_expense)}"
        )

    if missing_policy:
        raise ValueError(
            f"Missing policy columns: {sorted(missing_policy)}"
        )

    # Standardize text values.
    for column in [
        "category",
        "currency",
        "approval_status",
        "receipt_provided",
    ]:
        expenses[column] = (
            expenses[column]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.upper()
        )

    for column in [
        "expense_id",
        "employee_id",
        "approver_id",
        "payment_reference",
        "merchant",
    ]:
        expenses[column] = (
            expenses[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    policies["category"] = (
        policies["category"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    policies["currency"] = (
        policies["currency"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    expenses["amount"] = pd.to_numeric(
        expenses["amount"],
        errors="coerce"
    )

    policies["max_allowed_amount"] = pd.to_numeric(
        policies["max_allowed_amount"],
        errors="coerce"
    )

    if expenses["amount"].isna().any():
        raise ValueError(
            "Cleaned expense data contains invalid amounts."
        )

    if (
        policies["max_allowed_amount"].isna().any()
        or (policies["max_allowed_amount"] <= 0).any()
    ):
        raise ValueError("Invalid policy limits.")

    if policies["category"].duplicated().any():
        raise ValueError("Duplicate policy categories found.")

    if not policies["currency"].eq("INR").all():
        raise ValueError("This audit engine currently supports INR policies.")

    policy_limits = policies.set_index(
        "category"
    )["max_allowed_amount"].to_dict()

    return expenses, policy_limits


def classify_risk(score):
    """Convert a numerical score into a risk category."""

    if score >= 70:
        return "Critical"
    elif score >= 40:
        return "High"
    elif score >= 20:
        return "Medium"
    else:
        return "Low"


def add_finding(
    findings,
    row,
    rule_id,
    description,
    evidence,
    recommended_action,
):
    """Add one audit finding."""

    rule = RULES[rule_id]

    findings.append({
        "expense_id": row["expense_id"],
        "employee_id": row["employee_id"],
        "rule_id": rule_id,
        "finding_name": rule["name"],
        "severity": rule["severity"],
        "risk_points": rule["risk_points"],
        "description": description,
        "evidence": evidence,
        "recommended_action": recommended_action,
    })


def run_audit(expenses, policies, unusual_multiplier=3.0):
    """
    Apply audit rules to expense records.

    Returns:
        findings_df
        risk_assessment_df
        summary
    """

    expenses, policy_limits = prepare_data(
        expenses,
        policies
    )

    findings = []

    # Map each expense to its category policy limit.
    expenses["policy_limit"] = expenses["category"].map(
        policy_limits
    )

    # --------------------------------------------------
    # RULE 1: Duplicate payment reference detection
    # --------------------------------------------------

    duplicate_mask = (
        expenses["payment_reference"].ne("")
        & expenses["payment_reference"].duplicated(keep=False)
    )

    for _, row in expenses[duplicate_mask].iterrows():
        add_finding(
            findings,
            row,
            "DUPLICATE_CLAIM",
            "The payment reference is used by multiple expense claims.",
            (
                f"Payment reference: {row['payment_reference']}; "
                f"Expense ID: {row['expense_id']}"
            ),
            "Compare the related claims and verify the original payment.",
        )

    # --------------------------------------------------
    # RULE 2: Missing receipt detection
    # --------------------------------------------------

    missing_receipt_mask = (
        expenses["receipt_provided"] == "NO"
    )

    for _, row in expenses[missing_receipt_mask].iterrows():
        add_finding(
            findings,
            row,
            "MISSING_RECEIPT",
            "The expense claim does not have a supporting receipt.",
            f"Receipt provided: {row['receipt_provided']}",
            "Request the receipt or supporting expense documentation.",
        )

    # --------------------------------------------------
    # RULE 3: Missing approval evidence
    # --------------------------------------------------

    missing_approval_mask = (
        (expenses["approval_status"] == "APPROVED")
        & (expenses["approver_id"] == "")
    )

    for _, row in expenses[missing_approval_mask].iterrows():
        add_finding(
            findings,
            row,
            "MISSING_APPROVAL",
            "The expense is marked approved but has no approver ID.",
            (
                f"Approval status: {row['approval_status']}; "
                f"Approver ID: Missing"
            ),
            "Verify the approval record and identify the authorized approver.",
        )

    # --------------------------------------------------
    # RULE 4: Expense exceeding policy limit
    # --------------------------------------------------

    policy_violation_mask = (
        expenses["policy_limit"].notna()
        & (expenses["amount"] > expenses["policy_limit"])
    )

    for _, row in expenses[policy_violation_mask].iterrows():
        add_finding(
            findings,
            row,
            "POLICY_VIOLATION",
            "The claimed expense exceeds the category policy limit.",
            (
                f"Claimed amount: INR {row['amount']:.2f}; "
                f"Policy limit: INR {row['policy_limit']:.2f}"
            ),
            "Review the claim and verify whether an authorized exception exists.",
        )

    # --------------------------------------------------
    # RULE 5: Unusually high spending
    # --------------------------------------------------

    unusual_mask = (
        expenses["policy_limit"].notna()
        & (
            expenses["amount"]
            >= expenses["policy_limit"] * unusual_multiplier
        )
    )

    for _, row in expenses[unusual_mask].iterrows():
        add_finding(
            findings,
            row,
            "UNUSUAL_SPENDING",
            "The expense is unusually high compared with its category limit.",
            (
                f"Claimed amount: INR {row['amount']:.2f}; "
                f"Category limit: INR {row['policy_limit']:.2f}; "
                f"Threshold: {unusual_multiplier}x policy limit"
            ),
            "Investigate the business purpose and supporting documentation.",
        )

    # Convert findings into a DataFrame.
    findings_df = pd.DataFrame(
        findings,
        columns=[
            "expense_id",
            "employee_id",
            "rule_id",
            "finding_name",
            "severity",
            "risk_points",
            "description",
            "evidence",
            "recommended_action",
        ],
    )

    # --------------------------------------------------
    # Calculate risk score for each expense
    # --------------------------------------------------

    if findings_df.empty:
        score_by_expense = pd.Series(dtype="int64")
    else:
        score_by_expense = (
            findings_df.groupby("expense_id")["risk_points"]
            .sum()
        )

    risk_assessment = expenses[
        ["expense_id", "employee_id", "department", "amount", "category"]
    ].copy()

    risk_assessment["risk_score"] = (
        risk_assessment["expense_id"]
        .map(score_by_expense)
        .fillna(0)
        .clip(upper=100)
        .astype(int)
    )

    risk_assessment["risk_level"] = (
        risk_assessment["risk_score"].apply(classify_risk)
    )

    # Mark whether at least one rule was triggered.
    risk_assessment["audit_flag"] = (
        risk_assessment["risk_score"] > 0
    )

    # --------------------------------------------------
    # Generate audit summary
    # --------------------------------------------------

    risk_distribution = (
        risk_assessment["risk_level"]
        .value_counts()
        .reindex(
            ["Low", "Medium", "High", "Critical"],
            fill_value=0
        )
        .to_dict()
    )

    rule_distribution = (
        findings_df["rule_id"].value_counts().to_dict()
        if not findings_df.empty
        else {}
    )

    summary = {
        "total_expenses_reviewed": int(len(expenses)),
        "total_audit_findings": int(len(findings_df)),
        "expenses_flagged": int(
            risk_assessment["audit_flag"].sum()
        ),
        "expenses_without_findings": int(
            (~risk_assessment["audit_flag"]).sum()
        ),
        "risk_distribution": {
            key: int(value)
            for key, value in risk_distribution.items()
        },
        "findings_by_rule": {
            key: int(value)
            for key, value in rule_distribution.items()
        },
    }

    return findings_df, risk_assessment, summary


def main():
    print("Starting internal audit rule engine...")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    if not CLEANED_FILE.exists():
        raise FileNotFoundError(
            f"Cleaned expense file not found: {CLEANED_FILE}"
        )

    if not POLICY_FILE.exists():
        raise FileNotFoundError(
            f"Policy file not found: {POLICY_FILE}"
        )

    expenses, policies = load_audit_data(
        CLEANED_FILE,
        POLICY_FILE
    )

    findings, risk_assessment, summary = run_audit(
        expenses,
        policies
    )

    # Save the audit outputs.
    findings.to_csv(FINDINGS_FILE, index=False)
    risk_assessment.to_csv(RISK_FILE, index=False)

    with open(SUMMARY_FILE, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    # Display summary.
    print("\nAudit completed successfully!")
    print("--------------------------------")
    print(
        f"Expenses reviewed: "
        f"{summary['total_expenses_reviewed']}"
    )
    print(
        f"Total findings: "
        f"{summary['total_audit_findings']}"
    )
    print(
        f"Expenses flagged: "
        f"{summary['expenses_flagged']}"
    )

    print("\nRisk distribution:")
    for level, count in summary["risk_distribution"].items():
        print(f"{level}: {count}")

    print("\nFindings by rule:")
    for rule, count in summary["findings_by_rule"].items():
        print(f"{rule}: {count}")

    print("\nReports saved in:")
    print(REPORTS_DIR)


if __name__ == "__main__":
    main()
