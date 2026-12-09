
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"

INPUT_RISK_FILE = REPORTS_DIR / "risk_assessment.csv"
INPUT_FINDINGS_FILE = REPORTS_DIR / "audit_findings.csv"

OUTPUT_FILE = REPORTS_DIR / "enhanced_risk_assessment.csv"


def classify_risk(score):
    """Convert a numerical risk score into a risk category."""

    if score >= 70:
        return "Critical"
    elif score >= 40:
        return "High"
    elif score >= 20:
        return "Medium"
    return "Low"


def calculate_employee_pattern_bonus(flagged_count):
    """Give additional points for repeated flagged expenses."""

    if flagged_count >= 5:
        return 15
    elif flagged_count >= 3:
        return 10
    elif flagged_count == 2:
        return 5

    return 0


def calculate_severity_bonus(high_severity_count):
    """Give additional points for multiple high-severity findings."""

    if high_severity_count >= 2:
        return 5

    return 0


def calculate_enhanced_risk(risk_df, findings_df):

    required_risk_columns = {
        "expense_id",
        "employee_id",
        "risk_score",
    }

    required_finding_columns = {
        "expense_id",
        "employee_id",
        "severity",
    }

    missing_risk = required_risk_columns - set(risk_df.columns)
    missing_findings = required_finding_columns - set(findings_df.columns)

    if missing_risk:
        raise ValueError(
            f"Missing columns in risk assessment: {sorted(missing_risk)}"
        )

    if missing_findings:
        raise ValueError(
            f"Missing columns in audit findings: {sorted(missing_findings)}"
        )

    risk_df = risk_df.copy()
    findings_df = findings_df.copy()

    # Ensure the existing risk scores are numeric.
    risk_df["risk_score"] = pd.to_numeric(
        risk_df["risk_score"], errors="raise"
    )

    # Count flagged expenses for each employee.
    flagged_counts = (
        risk_df[risk_df["risk_score"] > 0]
        .groupby("employee_id")["expense_id"]
        .nunique()
    )

    risk_df["employee_flagged_count"] = (
        risk_df["employee_id"]
        .map(flagged_counts)
        .fillna(0)
        .astype(int)
    )

    # Calculate employee pattern bonus.
    risk_df["employee_pattern_bonus"] = (
        risk_df["employee_flagged_count"]
        .apply(calculate_employee_pattern_bonus)
    )

    # Count high-severity findings for each expense.
    high_severity_counts = (
        findings_df[
            findings_df["severity"]
            .astype(str)
            .str.strip()
            .str.lower()
            == "high"
        ]
        .groupby("expense_id")
        .size()
    )

    risk_df["high_severity_count"] = (
        risk_df["expense_id"]
        .map(high_severity_counts)
        .fillna(0)
        .astype(int)
    )

    # Calculate high-severity bonus.
    risk_df["high_severity_bonus"] = (
        risk_df["high_severity_count"]
        .apply(calculate_severity_bonus)
    )

    # Calculate enhanced risk score.
    risk_df["enhanced_risk_score"] = (
        risk_df["risk_score"]
        + risk_df["employee_pattern_bonus"]
        + risk_df["high_severity_bonus"]
    ).clip(upper=100).round().astype(int)

    # Assign enhanced risk categories.
    risk_df["enhanced_risk_level"] = (
        risk_df["enhanced_risk_score"]
        .apply(classify_risk)
    )

    # Assign review priority.
    priority_map = {
        "Critical": "Immediate Review",
        "High": "High Priority",
        "Medium": "Moderate Priority",
        "Low": "Routine Review",
    }

    risk_df["review_priority"] = (
        risk_df["enhanced_risk_level"].map(priority_map)
    )

    return risk_df


def main():

    if not INPUT_RISK_FILE.exists():
        raise FileNotFoundError(
            f"Risk assessment report not found: {INPUT_RISK_FILE}"
        )

    if not INPUT_FINDINGS_FILE.exists():
        raise FileNotFoundError(
            f"Audit findings report not found: {INPUT_FINDINGS_FILE}"
        )

    risk_df = pd.read_csv(INPUT_RISK_FILE)
    findings_df = pd.read_csv(INPUT_FINDINGS_FILE)

    enhanced_df = calculate_enhanced_risk(
        risk_df,
        findings_df,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    enhanced_df.to_csv(OUTPUT_FILE, index=False)

    print("\nEnhanced Risk Scoring Completed!")
    print("--------------------------------")

    print(f"Expenses assessed: {len(enhanced_df)}")

    print("\nRisk distribution:")
    print(
        enhanced_df["enhanced_risk_level"]
        .value_counts()
        .to_string()
    )

    print("\nReview priority distribution:")
    print(
        enhanced_df["review_priority"]
        .value_counts()
        .to_string()
    )

    print(f"\nReport saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
