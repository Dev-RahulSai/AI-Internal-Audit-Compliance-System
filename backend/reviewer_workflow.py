
import sqlite3
from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATA_DIR / "review_workflow.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# INITIALIZE DATABASE TABLES
# --------------------------------------------------

def initialize_database():

    connection = get_connection()

    cursor = connection.cursor()

    # Current review details
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id TEXT UNIQUE NOT NULL,
            reviewer_name TEXT,
            review_status TEXT DEFAULT 'Pending',
            reviewer_comments TEXT,
            updated_at TEXT
        )
    """)

    # Review activity history
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS review_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id TEXT NOT NULL,
            reviewer_name TEXT,
            action TEXT,
            comments TEXT,
            created_at TEXT
        )
    """)

    # Evidence records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evidence_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id TEXT NOT NULL,
            evidence_name TEXT NOT NULL,
            evidence_description TEXT,
            evidence_path TEXT,
            uploaded_by TEXT,
            uploaded_at TEXT
        )
    """)

    connection.commit()

    connection.close()


# --------------------------------------------------
# SAVE OR UPDATE REVIEW
# --------------------------------------------------

def save_review(
    expense_id,
    reviewer_name,
    review_status,
    reviewer_comments
):

    allowed_statuses = [
        "Pending",
        "Under Review",
        "Resolved"
    ]

    if review_status not in allowed_statuses:
        raise ValueError("Invalid review status.")

    if not expense_id or not reviewer_name.strip():
        raise ValueError(
            "Expense ID and reviewer name are required."
        )

    connection = get_connection()

    cursor = connection.cursor()

    timestamp = datetime.now().isoformat(timespec="seconds")

    cursor.execute("""
        INSERT INTO audit_reviews (
            expense_id,
            reviewer_name,
            review_status,
            reviewer_comments,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?)

        ON CONFLICT(expense_id)
        DO UPDATE SET
            reviewer_name = excluded.reviewer_name,
            review_status = excluded.review_status,
            reviewer_comments = excluded.reviewer_comments,
            updated_at = excluded.updated_at
    """, (
        expense_id,
        reviewer_name,
        review_status,
        reviewer_comments,
        timestamp
    ))

    cursor.execute("""
        INSERT INTO review_history (
            expense_id,
            reviewer_name,
            action,
            comments,
            created_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        expense_id,
        reviewer_name,
        review_status,
        reviewer_comments,
        timestamp
    ))

    connection.commit()

    connection.close()


# --------------------------------------------------
# GET REVIEW DETAILS
# --------------------------------------------------

def get_review(expense_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM audit_reviews
        WHERE expense_id = ?
    """, (expense_id,))

    result = cursor.fetchone()

    connection.close()

    if result:
        return dict(result)

    return None


# --------------------------------------------------
# GET ALL REVIEWS
# --------------------------------------------------

def get_all_reviews():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM audit_reviews
        ORDER BY updated_at DESC
    """)

    results = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    return results


# --------------------------------------------------
# ADD EVIDENCE RECORD
# --------------------------------------------------

def add_evidence(
    expense_id,
    evidence_name,
    evidence_description,
    evidence_path,
    uploaded_by
):

    if not expense_id or not evidence_name.strip():
        raise ValueError(
            "Expense ID and evidence name are required."
        )

    connection = get_connection()

    cursor = connection.cursor()

    timestamp = datetime.now().isoformat(timespec="seconds")

    cursor.execute("""
        INSERT INTO evidence_records (
            expense_id,
            evidence_name,
            evidence_description,
            evidence_path,
            uploaded_by,
            uploaded_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        expense_id,
        evidence_name,
        evidence_description,
        evidence_path,
        uploaded_by,
        timestamp
    ))

    connection.commit()

    connection.close()


# --------------------------------------------------
# GET EVIDENCE FOR AN EXPENSE
# --------------------------------------------------

def get_evidence(expense_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM evidence_records
        WHERE expense_id = ?
        ORDER BY uploaded_at DESC
    """, (expense_id,))

    results = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    return results


# --------------------------------------------------
# GET REVIEW HISTORY
# --------------------------------------------------

def get_review_history(expense_id):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM review_history
        WHERE expense_id = ?
        ORDER BY created_at DESC
    """, (expense_id,))

    results = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    return results


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    initialize_database()

    print("Reviewer workflow database initialized!")

    print("Database location:")
    print(DATABASE_PATH)
