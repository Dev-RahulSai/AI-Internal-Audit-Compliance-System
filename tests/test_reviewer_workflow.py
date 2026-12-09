
import pytest

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend import reviewer_workflow as workflow


@pytest.fixture(autouse=True)
def setup_database(tmp_path, monkeypatch):

    test_database = tmp_path / "test_review.db"

    monkeypatch.setattr(
        workflow,
        "DATABASE_PATH",
        test_database
    )

    workflow.initialize_database()


def test_save_and_get_review():

    workflow.save_review(
        "EXP0001",
        "Rahul",
        "Under Review",
        "Checking the expense receipt."
    )

    result = workflow.get_review("EXP0001")

    assert result is not None
    assert result["reviewer_name"] == "Rahul"
    assert result["review_status"] == "Under Review"


def test_update_review():

    workflow.save_review(
        "EXP0002",
        "Rahul",
        "Pending",
        "Initial review."
    )

    workflow.save_review(
        "EXP0002",
        "Rahul",
        "Resolved",
        "Issue resolved after verification."
    )

    result = workflow.get_review("EXP0002")

    assert result["review_status"] == "Resolved"


def test_review_history():

    workflow.save_review(
        "EXP0003",
        "Rahul",
        "Pending",
        "First review."
    )

    workflow.save_review(
        "EXP0003",
        "Rahul",
        "Under Review",
        "Investigation started."
    )

    history = workflow.get_review_history("EXP0003")

    assert len(history) == 2


def test_add_and_get_evidence():

    workflow.add_evidence(
        "EXP0004",
        "receipt.pdf",
        "Expense receipt submitted by employee.",
        "evidence/receipt.pdf",
        "Rahul"
    )

    evidence = workflow.get_evidence("EXP0004")

    assert len(evidence) == 1
    assert evidence[0]["evidence_name"] == "receipt.pdf"


def test_invalid_review_status():

    with pytest.raises(ValueError):

        workflow.save_review(
            "EXP0005",
            "Rahul",
            "Invalid Status",
            "Testing invalid status."
        )
