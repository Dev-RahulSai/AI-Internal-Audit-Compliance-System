# AI-Powered Internal Audit & Compliance Monitoring System

An end-to-end internal audit and compliance monitoring application that uses rule-based auditing, machine learning, and risk scoring to identify suspicious expense claims, detect policy violations, and support audit investigations.

## Project Overview

The system analyzes employee expense records to identify potential financial irregularities and compliance risks. It combines configurable audit rules with an Isolation Forest anomaly detection model to prioritize expenses for investigation.

A Streamlit dashboard provides auditors with visibility into risk assessments, audit findings, reviewer activity, and supporting evidence.

**Note:** This project uses traditional machine learning and rule-based techniques. It does not depend on LLMs or paid AI APIs.

## Key Features

- **Expense Data Validation:** Cleans and validates uploaded expense records.
- **Duplicate Claim Detection:** Identifies potentially duplicated expense payments.
- **Policy Compliance Monitoring:** Flags expenses exceeding configured category limits.
- **Missing Documentation Checks:** Identifies missing receipts and approval information.
- **Unusual Spending Detection:** Detects unusually high expense amounts.
- **Risk Scoring:** Assigns risk scores and classifies expenses into Low, Medium, High, and Critical categories.
- **Machine Learning Anomaly Detection:** Uses Isolation Forest to identify unusual expense patterns.
- **Unified Risk Assessment:** Combines rule-based findings, risk scores, and ML anomaly results.
- **Audit Dashboard:** Visualizes risk distribution, review priorities, and flagged expenses.
- **Reviewer Workflow:** Supports investigation status updates, reviewer comments, and review history.
- **Evidence Management:** Allows supporting documents to be uploaded and associated with individual expense investigations.
- **Report Export:** Supports CSV and PDF report generation.

## Technology Stack

| Category             | Technologies                   |
| -------------------- | ------------------------------ |
| Programming Language | Python                         |
| Data Processing      | Pandas, NumPy                  |
| Machine Learning     | Scikit-learn, Isolation Forest |
| Database             | SQLite                         |
| Dashboard            | Streamlit                      |
| Visualization        | Plotly                         |
| File Handling        | OpenPyXL                       |
| PDF Reports          | ReportLab                      |
| Testing              | Pytest                         |

## System Architecture

1. **Data Input:** Expense records and policy limits are provided as CSV files.
2. **Data Validation:** Records are cleaned, normalized, and validated.
3. **Audit Rule Engine:** Configurable rules identify duplicate claims, missing receipts, missing approvals, policy violations, and unusual spending.
4. **Risk Scoring Engine:** Calculates expense-level and employee-pattern risk scores.
5. **ML Anomaly Detection:** Isolation Forest identifies potentially unusual expense patterns.
6. **Unified Risk Assessment:** Combines the outputs into a consolidated assessment.
7. **Dashboard:** Displays audit findings and risk insights.
8. **Reviewer Workflow:** Enables investigation, evidence collection, and review tracking.

## Project Structure

```text
AI_Internal_Audit_System/
│
├── backend/
│   ├── audit_engine.py
│   ├── data_validator.py
│   ├── ml_engine.py
│   ├── risk_scoring.py
│   ├── unified_risk_engine.py
│   ├── reviewer_workflow.py
│   ├── database.py
│   ├── main.py
│   └── __init__.py
│
├── frontend/
│   └── app.py
│
├── data/
│   ├── expenses.csv
│   ├── policy_limits.csv
│   └── generate_dataset.py
│
├── reports/
│
├── tests/
│   ├── test_audit_engine.py
│   ├── test_data_validator.py
│   ├── test_ml_engine.py
│   ├── test_reviewer_workflow.py
│   └── test_risk_scoring.py
│
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Dev-RahulSai/AI-Internal-Audit-Compliance-System.git
cd AI_Internal_Audit_System
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python -m streamlit run frontend/app.py
```

The application will open in your browser.

## Running Tests

Execute the complete test suite using:

```bash
python -m pytest -v
```

**Current test result:** 27 tests passed.

## Sample Project Results

The system was tested using a synthetic dataset containing 155 expense records.

| Metric                            | Result |
| --------------------------------- | -----: |
| Total expense records             |    155 |
| Expenses requiring review         |     71 |
| ML anomalies detected             |     13 |
| Expenses with rule-based findings |     67 |
| Expenses not requiring review     |     84 |

These results are from the current demonstration dataset and are not production audit outcomes.

## Business Use Cases

- Internal financial audits
- Employee expense monitoring
- Expense policy compliance
- Duplicate payment identification
- Financial anomaly detection
- Audit investigation management
- Supporting evidence tracking

## Future Enhancements

- Employee-level audit overview and risk history
- Advanced audit trend analytics
- Role-based access control
- Automated audit report generation
- Integration with enterprise financial systems

## Disclaimer

This is an educational and demonstration project built using synthetic expense data. Its findings are intended to support audit review and do not constitute proof of fraud, misconduct, or regulatory non-compliance.

## Author

**Rahul Sai**
