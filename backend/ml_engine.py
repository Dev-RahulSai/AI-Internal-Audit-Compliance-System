
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"

INPUT_FILE = BASE_DIR / "data" / "cleaned_expenses.csv"
FINDINGS_FILE = REPORTS_DIR / "audit_findings.csv"

OUTPUT_FILE = REPORTS_DIR / "ml_anomaly_report.csv"

# Configurable threshold:
# Higher anomaly scores indicate more unusual transactions.
# Zero is the default Isolation Forest decision boundary
# when contamination="auto".
ANOMALY_SCORE_THRESHOLD = 0.0


def prepare_ml_features(expenses):

    df = expenses.copy()

    df["amount"] = pd.to_numeric(
        df["amount"], errors="raise"
    )

    if (df["amount"] <= 0).any():
        raise ValueError("Expense amounts must be positive.")

    df["employee_expense_count"] = (
        df.groupby("employee_id")["expense_id"]
        .transform("count")
    )

    df["employee_avg_amount"] = (
        df.groupby("employee_id")["amount"]
        .transform("mean")
    )

    df["category_avg_amount"] = (
        df.groupby("category")["amount"]
        .transform("mean")
    )

    df["amount_vs_category_avg"] = (
        df["amount"]
        / df["category_avg_amount"].replace(0, np.nan)
    )

    df["amount_vs_employee_avg"] = (
        df["amount"]
        / df["employee_avg_amount"].replace(0, np.nan)
    )

    numeric_features = [
        "amount",
        "employee_expense_count",
        "employee_avg_amount",
        "category_avg_amount",
        "amount_vs_category_avg",
        "amount_vs_employee_avg",
    ]

    categorical_features = [
        "category",
        "department",
    ]

    features = df[
        numeric_features + categorical_features
    ].copy()

    if features.isnull().any().any():
        raise ValueError("Missing values found in ML features.")

    return (
        df,
        features,
        numeric_features,
        categorical_features,
    )


def train_anomaly_model(
    features,
    numeric_features,
    categorical_features,
):

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                StandardScaler(),
                numeric_features,
            ),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                categorical_features,
            ),
        ]
    )

    model = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "isolation_forest",
                IsolationForest(
                    n_estimators=200,
                    contamination="auto",
                    random_state=42,
                ),
            ),
        ]
    )

    model.fit(features)

    return model


def generate_anomaly_report(
    expenses,
    model,
    features,
    findings_df,
):

    results = expenses.copy()

    # Calculate anomaly scores.
    # Higher scores mean more unusual transactions.
    anomaly_scores = -model.decision_function(features)

    results["anomaly_score"] = anomaly_scores

    # Apply our configurable threshold.
    results["ml_anomaly_label"] = np.where(
        results["anomaly_score"] > ANOMALY_SCORE_THRESHOLD,
        "Anomaly",
        "Normal",
    )

    # Count rule-based audit findings for each expense.
    findings_count = (
        findings_df.groupby("expense_id")
        .size()
    )

    results["audit_findings_count"] = (
        results["expense_id"]
        .map(findings_count)
        .fillna(0)
        .astype(int)
    )

    # Record which audit rules were triggered.
    if "rule_id" in findings_df.columns:

        rule_summary = (
            findings_df.groupby("expense_id")["rule_id"]
            .agg(
                lambda values: ", ".join(
                    sorted(set(values.dropna().astype(str)))
                )
            )
        )

        results["audit_rule_ids"] = (
            results["expense_id"]
            .map(rule_summary)
            .fillna("")
        )

    else:
        results["audit_rule_ids"] = ""

    # A transaction requires review if either system flags it.
    ml_flag = results["ml_anomaly_label"] == "Anomaly"

    audit_flag = results["audit_findings_count"] > 0

    results["audit_review_flag"] = ml_flag | audit_flag

    # Explain why a transaction requires review.
    results["review_reason"] = np.select(
        [
            ml_flag & audit_flag,
            ml_flag,
            audit_flag,
        ],
        [
            "ML anomaly and rule-based audit finding",
            "ML anomaly",
            "Rule-based audit finding",
        ],
        default="No review required",
    )

    # Rank all transactions by unusualness.
    results["anomaly_rank"] = (
        results["anomaly_score"]
        .rank(method="first", ascending=False)
        .astype(int)
    )

    results = results.sort_values(
        "anomaly_score",
        ascending=False,
    )

    return results


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Expense dataset not found: {INPUT_FILE}"
        )

    if not FINDINGS_FILE.exists():
        raise FileNotFoundError(
            f"Audit findings file not found: {FINDINGS_FILE}"
        )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    expenses = pd.read_csv(INPUT_FILE)
    findings_df = pd.read_csv(FINDINGS_FILE)

    if expenses.empty:
        raise ValueError("Expense dataset is empty.")

    if "expense_id" not in findings_df.columns:
        raise ValueError(
            "Audit findings must contain expense_id."
        )

    print("Preparing ML features...")

    (
        prepared_expenses,
        features,
        numeric_features,
        categorical_features,
    ) = prepare_ml_features(expenses)

    print("Training Isolation Forest model...")

    model = train_anomaly_model(
        features,
        numeric_features,
        categorical_features,
    )

    print("Detecting unusual transactions...")

    report = generate_anomaly_report(
        prepared_expenses,
        model,
        features,
        findings_df,
    )

    report.to_csv(OUTPUT_FILE, index=False)

    anomaly_count = (
        report["ml_anomaly_label"] == "Anomaly"
    ).sum()

    review_count = (
        report["audit_review_flag"]
    ).sum()

    normal_count = (
        report["ml_anomaly_label"] == "Normal"
    ).sum()

    print("\nEnhanced ML Anomaly Detection Completed!")
    print("-----------------------------------------")

    print(f"Total expenses: {len(report)}")
    print(f"ML anomalies: {anomaly_count}")
    print(f"ML normal transactions: {normal_count}")
    print(f"Transactions requiring audit review: {review_count}")

    print("\nReview reasons:")

    print(
        report["review_reason"]
        .value_counts()
        .to_string()
    )

    print("\nTop 10 unusual transactions:")

    print(
        report[
            [
                "expense_id",
                "employee_id",
                "amount",
                "anomaly_score",
                "ml_anomaly_label",
                "audit_findings_count",
                "audit_review_flag",
                "review_reason",
            ]
        ].head(10).to_string(index=False)
    )

    print(f"\nReport saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
