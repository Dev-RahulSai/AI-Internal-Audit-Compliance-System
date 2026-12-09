
import pandas as pd

from backend.audit_engine import run_audit


def make_expense(
    expense_id="EXP0001",
    amount=1500,
    category="MEALS",
    receipt="YES",
    approval="APPROVED",
    approver="AP101",
    payment_reference="PAY123456",
):
    return {
        "expense_id": expense_id,
        "employee_id": "E001",
        "department": "FINANCE",
        "expense_date": "2026-11-15",
        "category": category,
        "merchant": "CAFE CENTRAL",
        "amount": amount,
        "currency": "INR",
        "approval_status": approval,
        "approver_id": approver,
        "receipt_provided": receipt,
        "payment_reference": payment_reference,
    }


def make_policies():
    return pd.DataFrame([
        {
            "category": "MEALS",
            "max_allowed_amount": 2500,
            "currency": "INR",
        },
        {
            "category": "TRAVEL",
            "max_allowed_amount": 15000,
            "currency": "INR",
        },
    ])


def test_duplicate_claim_detection():
    expenses = pd.DataFrame([
        make_expense("EXP0001", payment_reference="PAY111"),
        make_expense("EXP0002", payment_reference="PAY111"),
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert len(findings[
        findings["rule_id"] == "DUPLICATE_CLAIM"
    ]) == 2


def test_missing_receipt_detection():
    expenses = pd.DataFrame([
        make_expense(receipt="NO")
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert "MISSING_RECEIPT" in findings["rule_id"].values


def test_missing_approval_detection():
    expenses = pd.DataFrame([
        make_expense(
            approval="APPROVED",
            approver=""
        )
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert "MISSING_APPROVAL" in findings["rule_id"].values


def test_policy_violation_detection():
    expenses = pd.DataFrame([
        make_expense(amount=5000)
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert "POLICY_VIOLATION" in findings["rule_id"].values


def test_unusual_spending_detection():
    expenses = pd.DataFrame([
        make_expense(
            amount=85000,
            category="TRAVEL"
        )
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert "UNUSUAL_SPENDING" in findings["rule_id"].values


def test_risk_score_and_classification():
    expenses = pd.DataFrame([
        make_expense(receipt="NO")
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert risk.iloc[0]["risk_score"] == 15
    assert risk.iloc[0]["risk_level"] == "Low"
    assert risk.iloc[0]["audit_flag"] == True


def test_no_findings_for_normal_expense():
    expenses = pd.DataFrame([
        make_expense()
    ])

    findings, risk, summary = run_audit(
        expenses, make_policies()
    )

    assert findings.empty
    assert risk.iloc[0]["risk_score"] == 0
    assert risk.iloc[0]["risk_level"] == "Low"
    assert risk.iloc[0]["audit_flag"] == False
