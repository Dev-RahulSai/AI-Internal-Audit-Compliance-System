
import pandas as pd

from backend.risk_scoring import (
    classify_risk,
    calculate_employee_pattern_bonus,
    calculate_severity_bonus,
    calculate_enhanced_risk,
)


def test_risk_classification():
    assert classify_risk(10) == "Low"
    assert classify_risk(25) == "Medium"
    assert classify_risk(50) == "High"
    assert classify_risk(75) == "Critical"


def test_employee_pattern_bonus():
    assert calculate_employee_pattern_bonus(1) == 0
    assert calculate_employee_pattern_bonus(2) == 5
    assert calculate_employee_pattern_bonus(3) == 10
    assert calculate_employee_pattern_bonus(5) == 15


def test_severity_bonus():
    assert calculate_severity_bonus(1) == 0
    assert calculate_severity_bonus(2) == 5


def test_enhanced_risk_calculation():

    risk_df = pd.DataFrame([
        {
            "expense_id": "E001",
            "employee_id": "EMP01",
            "risk_score": 35,
        },
        {
            "expense_id": "E002",
            "employee_id": "EMP01",
            "risk_score": 30,
        },
        {
            "expense_id": "E003",
            "employee_id": "EMP01",
            "risk_score": 20,
        },
    ])

    findings_df = pd.DataFrame([
        {
            "expense_id": "E001",
            "employee_id": "EMP01",
            "severity": "High",
        },
        {
            "expense_id": "E001",
            "employee_id": "EMP01",
            "severity": "High",
        },
    ])

    result = calculate_enhanced_risk(risk_df, findings_df)

    first_expense = result[result["expense_id"] == "E001"].iloc[0]

    assert first_expense["employee_pattern_bonus"] == 10
    assert first_expense["high_severity_bonus"] == 5
    assert first_expense["enhanced_risk_score"] == 50
    assert first_expense["enhanced_risk_level"] == "High"


def test_risk_score_cannot_exceed_100():

    risk_df = pd.DataFrame([
        {
            "expense_id": "E001",
            "employee_id": "EMP01",
            "risk_score": 95,
        },
    ])

    findings_df = pd.DataFrame([
        {
            "expense_id": "E001",
            "employee_id": "EMP01",
            "severity": "High",
        },
        {
            "expense_id": "E001",
            "employee_id": "EMP01",
            "severity": "High",
        },
    ])

    result = calculate_enhanced_risk(risk_df, findings_df)

    assert result.iloc[0]["enhanced_risk_score"] == 100
