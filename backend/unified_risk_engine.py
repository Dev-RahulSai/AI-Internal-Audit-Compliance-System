
import json
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"

FINDINGS_FILE = REPORTS_DIR / "audit_findings.csv"
RISK_FILE = REPORTS_DIR / "enhanced_risk_assessment.csv"
ML_FILE = REPORTS_DIR / "ml_anomaly_report.csv"

OUTPUT_FILE = REPORTS_DIR / "unified_risk_assessment.csv"
SUMMARY_FILE = REPORTS_DIR / "unified_audit_summary.json"


# --------------------------------------------------
# STEP 1: LOAD INPUT FILES
# --------------------------------------------------

def load_input_files():

    findings = pd.read_csv(FINDINGS_FILE)
    risk = pd.read_csv(RISK_FILE)
    ml_report = pd.read_csv(ML_FILE)

    return findings, risk, ml_report


# --------------------------------------------------
# STEP 2: VALIDATE INPUT FILES
# --------------------------------------------------

def validate_inputs(findings, risk, ml_report):

    required_findings = {
        "expense_id",
        "rule_id",
        "severity"
    }

    required_risk = {
        "expense_id",
        "enhanced_risk_score",
        "enhanced_risk_level"
    }

    required_ml = {
        "expense_id",
        "anomaly_score",
        "anomaly_label",
        "anomaly_rank"
    }

    if not required_findings.issubset(findings.columns):
        raise ValueError("Audit findings file is missing required columns.")

    if not required_risk.issubset(risk.columns):
        raise ValueError("Enhanced risk assessment file is missing required columns.")

    if not required_ml.issubset(ml_report.columns):
        raise ValueError("ML anomaly report is missing required columns.")

    for name, dataframe in [
        ("Audit findings", findings),
        ("Risk assessment", risk),
        ("ML report", ml_report)
    ]:

        if dataframe["expense_id"].isna().any():
            raise ValueError(f"{name} contains missing expense IDs.")

        if dataframe["expense_id"].duplicated().any() and name != "Audit findings":
            raise ValueError(
                f"{name} contains duplicate expense IDs."
            )


# --------------------------------------------------
# STEP 3: AGGREGATE RULE-BASED FINDINGS
# --------------------------------------------------

def aggregate_findings(findings):

    if findings.empty:

        return pd.DataFrame(
            columns=[
                "expense_id",
                "rule_finding_count",
                "rule_ids",
                "finding_severities"
            ]
        )

    aggregated = (
        findings.groupby("expense_id")
        .agg(
            rule_finding_count=("rule_id", "count"),
            rule_ids=(
                "rule_id",
                lambda values: ", ".join(
                    sorted(set(values.astype(str)))
                )
            ),
            finding_severities=(
                "severity",
                lambda values: ", ".join(
                    sorted(set(values.astype(str)))
                )
            )
        )
        .reset_index()
    )

    return aggregated


# --------------------------------------------------
# STEP 4: BUILD UNIFIED RISK REPORT
# --------------------------------------------------

def build_unified_report(findings, risk, ml_report):

    risk_data = risk.copy()

    ml_data = ml_report[
        [
            "expense_id",
            "anomaly_score",
            "anomaly_label",
            "anomaly_rank"
        ]
    ].copy()

    ml_data = ml_data.rename(
        columns={
            "anomaly_label": "ml_anomaly_label"
        }
    )

    # Merge enhanced risk and ML results.
    unified = risk_data.merge(
        ml_data,
        on="expense_id",
        how="left",
        validate="one_to_one"
    )

    # Aggregate rule-based findings.
    aggregated_findings = aggregate_findings(findings)

    unified = unified.merge(
        aggregated_findings,
        on="expense_id",
        how="left",
        validate="one_to_one"
    )

    # Fill missing values.
    unified["rule_finding_count"] = (
        unified["rule_finding_count"]
        .fillna(0)
        .astype(int)
    )

    unified["rule_ids"] = unified["rule_ids"].fillna("")
    unified["finding_severities"] = (
        unified["finding_severities"].fillna("")
    )

    unified["anomaly_score"] = pd.to_numeric(
        unified["anomaly_score"],
        errors="coerce"
    ).fillna(0)

    unified["enhanced_risk_score"] = pd.to_numeric(
        unified["enhanced_risk_score"],
        errors="coerce"
    ).fillna(0)

    # Normalize ML anomaly labels.
    unified["ml_anomaly_label"] = (
        unified["ml_anomaly_label"]
        .fillna("Normal")
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes", "anomaly", "-1"])
    )

    # --------------------------------------------------
    # STEP 5: FINAL AUDIT REVIEW FLAG
    # --------------------------------------------------

    # Only Medium, High and Critical risk levels
    # automatically qualify based on risk classification.

    elevated_risk = (
        unified["enhanced_risk_level"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["medium", "high", "critical"])
    )

    rule_flag = unified["rule_finding_count"] > 0

    ml_flag = unified["ml_anomaly_label"]

    unified["final_audit_review_flag"] = (
        elevated_risk | rule_flag | ml_flag
    )

    # --------------------------------------------------
    # STEP 6: REVIEW REASONS
    # --------------------------------------------------

    def generate_review_reason(row):

        reasons = []

        if row["ml_anomaly_label"]:
            reasons.append("ML anomaly detected")

        if row["rule_finding_count"] > 0:
            reasons.append("Rule-based audit finding")

        if str(row["enhanced_risk_level"]).lower() in [
            "medium", "high", "critical"
        ]:
            reasons.append(
                f"Elevated risk level: {row['enhanced_risk_level']}"
            )

        if not reasons:
            return "No immediate review required"

        return "; ".join(reasons)

    unified["final_review_reason"] = unified.apply(
        generate_review_reason,
        axis=1
    )

    # --------------------------------------------------
    # STEP 7: REVIEW PRIORITY
    # --------------------------------------------------

    def determine_priority(row):

        risk_level = str(
            row["enhanced_risk_level"]
        ).strip().lower()

        if risk_level == "critical":
            return "Immediate Review"

        if risk_level == "high":
            return "High Priority"

        if risk_level == "medium":
            return "Moderate Priority"

        if row["ml_anomaly_label"]:
            return "ML Review"

        if row["rule_finding_count"] > 0:
            return "Rule-Based Review"

        return "Routine Review"

    unified["final_review_priority"] = unified.apply(
        determine_priority,
        axis=1
    )

    # --------------------------------------------------
    # STEP 8: SORT RESULTS
    # --------------------------------------------------

    unified = unified.sort_values(
        by=[
            "final_audit_review_flag",
            "enhanced_risk_score",
            "anomaly_score"
        ],
        ascending=[False, False, False]
    ).reset_index(drop=True)

    return unified


# --------------------------------------------------
# STEP 9: GENERATE AUDIT SUMMARY
# --------------------------------------------------

def generate_summary(unified):

    total_expenses = len(unified)

    flagged_expenses = int(
        unified["final_audit_review_flag"].sum()
    )

    ml_anomalies = int(
        unified["ml_anomaly_label"].sum()
    )

    rule_findings = int(
        (unified["rule_finding_count"] > 0).sum()
    )

    risk_distribution = (
        unified["enhanced_risk_level"]
        .value_counts()
        .to_dict()
    )

    priority_distribution = (
        unified["final_review_priority"]
        .value_counts()
        .to_dict()
    )

    summary = {
        "total_expenses": total_expenses,
        "expenses_requiring_review": flagged_expenses,
        "expenses_not_requiring_review": (
            total_expenses - flagged_expenses
        ),
        "ml_anomalies_detected": ml_anomalies,
        "expenses_with_rule_findings": rule_findings,
        "risk_level_distribution": risk_distribution,
        "review_priority_distribution": priority_distribution
    }

    return summary


# --------------------------------------------------
# STEP 10: MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\nStarting Unified Risk Assessment...")

    findings, risk, ml_report = load_input_files()

    validate_inputs(findings, risk, ml_report)

    unified = build_unified_report(
        findings,
        risk,
        ml_report
    )

    summary = generate_summary(unified)

    # Diagnostic information
    print("\n--- RISK ASSESSMENT DIAGNOSTICS ---")

    print("\nEnhanced Risk Score Statistics:")
    print(unified["enhanced_risk_score"].describe())

    print("\nRisk Level Distribution:")
    print(unified["enhanced_risk_level"].value_counts())

    print("\nReview Flag Breakdown:")

    print(
        "Expenses with elevated risk:",
        unified["enhanced_risk_level"]
        .astype(str)
        .str.lower()
        .isin(["medium", "high", "critical"])
        .sum()
    )

    print(
        "Expenses flagged by ML:",
        unified["ml_anomaly_label"].sum()
    )

    print(
        "Expenses with rule findings:",
        (unified["rule_finding_count"] > 0).sum()
    )

    print(
        "Expenses requiring review:",
        summary["expenses_requiring_review"]
    )

    # Save reports
    unified.to_csv(OUTPUT_FILE, index=False)

    with open(SUMMARY_FILE, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\nUnified risk assessment completed!")

    print("Total expenses:", summary["total_expenses"])

    print(
        "Expenses requiring review:",
        summary["expenses_requiring_review"]
    )

    print(
        "ML anomalies detected:",
        summary["ml_anomalies_detected"]
    )

    print(
        "Expenses with rule findings:",
        summary["expenses_with_rule_findings"]
    )

    print("\nGenerated files:")
    print(OUTPUT_FILE)
    print(SUMMARY_FILE)


if __name__ == "__main__":
    main()
