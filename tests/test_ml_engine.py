
import numpy as np
import pandas as pd
import pytest

from backend.ml_engine import (
    prepare_ml_features,
    train_anomaly_model,
    generate_anomaly_report,
)


@pytest.fixture
def sample_expenses():

    return pd.DataFrame([
        {
            "expense_id": f"EXP{i:03d}",
            "employee_id": f"E{i % 3 + 1}",
            "department": ["IT", "HR", "Sales"][i % 3],
            "category": [
                "MEALS",
                "TRAVEL",
                "OFFICE SUPPLIES"
            ][i % 3],
            "amount": amount,
        }
        for i, amount in enumerate([
            1200, 2500, 1800, 1300, 3000,
            2200, 1400, 2800, 150000, 1600
        ])
    ])


@pytest.fixture
def sample_findings():

    return pd.DataFrame([
        {
            "expense_id": "EXP001",
            "rule_id": "MISSING_RECEIPT",
        },
        {
            "expense_id": "EXP002",
            "rule_id": "POLICY_VIOLATION",
        },
    ])


def build_model(sample_expenses):

    prepared, features, numeric, categorical = (
        prepare_ml_features(sample_expenses)
    )

    model = train_anomaly_model(
        features,
        numeric,
        categorical,
    )

    return prepared, features, model


def test_feature_preparation(sample_expenses):

    prepared, features, numeric, categorical = (
        prepare_ml_features(sample_expenses)
    )

    assert len(prepared) == 10
    assert len(features) == 10

    assert "amount_vs_category_avg" in features.columns
    assert "amount_vs_employee_avg" in features.columns

    assert not features.isnull().any().any()


def test_model_training(sample_expenses):

    prepared, features, model = build_model(sample_expenses)

    predictions = model.predict(features)

    assert len(predictions) == 10
    assert set(predictions).issubset({-1, 1})


def test_anomaly_report_generation(
    sample_expenses,
    sample_findings,
):

    prepared, features, model = build_model(sample_expenses)

    report = generate_anomaly_report(
        prepared,
        model,
        features,
        sample_findings,
    )

    assert len(report) == 10

    assert set(report["ml_anomaly_label"]).issubset(
        {"Normal", "Anomaly"}
    )

    assert np.isfinite(report["anomaly_score"]).all()

    assert report["anomaly_rank"].nunique() == 10


def test_audit_review_flag(
    sample_expenses,
    sample_findings,
):

    prepared, features, model = build_model(sample_expenses)

    report = generate_anomaly_report(
        prepared,
        model,
        features,
        sample_findings,
    )

    expense = report[
        report["expense_id"] == "EXP001"
    ].iloc[0]

    assert expense["audit_findings_count"] == 1
    assert expense["audit_review_flag"] == True

    assert "rule-based audit finding" in expense["review_reason"].lower()


def test_review_flag_combines_both_systems(
    sample_expenses,
    sample_findings,
):

    prepared, features, model = build_model(sample_expenses)

    report = generate_anomaly_report(
        prepared,
        model,
        features,
        sample_findings,
    )

    for _, row in report.iterrows():

        expected = (
            row["ml_anomaly_label"] == "Anomaly"
            or row["audit_findings_count"] > 0
        )

        assert bool(row["audit_review_flag"]) == expected


def test_invalid_expense_amount(sample_expenses):

    sample_expenses.loc[0, "amount"] = -500

    with pytest.raises(ValueError):
        prepare_ml_features(sample_expenses)
