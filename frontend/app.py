import json
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

import uuid

from backend import reviewer_workflow as workflow




# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI Internal Audit System",
    page_icon="📊",
    layout="wide"
)

# Render a visible checkpoint before initializing the reviewer database.
st.title("📊 AI-Powered Internal Audit & Compliance System")
st.caption("Starting the audit dashboard...")

try:
    workflow.initialize_database()
except Exception as error:
    st.error(f"Reviewer database initialization failed: {error}")
    st.exception(error)
    st.stop()


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"

UNIFIED_REPORT = REPORTS_DIR / "unified_risk_assessment.csv"
SUMMARY_FILE = REPORTS_DIR / "unified_audit_summary.json"


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():

    if not UNIFIED_REPORT.exists():
        raise FileNotFoundError(
            "Unified risk assessment file not found. "
            "Run backend/unified_risk_engine.py first."
        )

    if not SUMMARY_FILE.exists():
        raise FileNotFoundError(
            "Audit summary file not found."
        )

    df = pd.read_csv(UNIFIED_REPORT)

    with open(SUMMARY_FILE, "r", encoding="utf-8") as file:
        summary = json.load(file)

    return df, summary


def generate_pdf_report(data):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=15
    )

    elements = []

    elements.append(
        Paragraph(
            "Internal Audit & Compliance Report",
            title_style
        )
    )

    elements.append(
        Paragraph(
            "Expense Monitoring and Risk Assessment",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 12))

    total = len(data)

    review_count = int(
        data["final_audit_review_flag"].sum()
    )

    if "ml_anomaly_label" in data.columns:
        ml_count = int(data["ml_anomaly_label"].astype(str).str.casefold().eq("anomaly").sum())
    else:
        ml_count = 0

    critical_count = int(
        (data["enhanced_risk_level"] == "Critical").sum()
    )

    summary_data = [
        ["Metric", "Result"],
        ["Total Expenses", str(total)],
        ["Expenses Requiring Review", str(review_count)],
        ["ML Anomalies", str(ml_count)],
        ["Critical Risk Expenses", str(critical_count)]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[75 * mm, 45 * mm]
    )

    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")
        ])
    )

    elements.append(
        Paragraph("Audit Summary", styles["Heading2"])
    )

    elements.append(summary_table)
    elements.append(Spacer(1, 18))

    elements.append(
        Paragraph(
            "Expense Review Details",
            styles["Heading2"]
        )
    )

    columns = [
        "expense_id",
        "employee_name",
        "enhanced_risk_level",
        "final_review_priority",
        "amount",
        "final_review_reason"
    ]

    available_columns = [
        column for column in columns
        if column in data.columns
    ]

    report_data = [
        [
            "Expense ID",
            "Employee",
            "Risk",
            "Priority",
            "Amount",
            "Review Reason"
        ]
    ]

    for _, row in data.head(30).iterrows():

        report_data.append([
            str(row.get("expense_id", "")),
            str(row.get("employee_name", "")),
            str(row.get("enhanced_risk_level", "")),
            str(row.get("final_review_priority", "")),
            f"INR {row.get('amount', 0):,.2f}",
            str(row.get("final_review_reason", ""))
        ])

    details_table = Table(
        report_data,
        colWidths=[
            25 * mm,
            35 * mm,
            22 * mm,
            32 * mm,
            25 * mm,
            115 * mm
        ],
        repeatRows=1
    )

    details_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.whitesmoke,
                colors.white
            ])
        ])
    )

    elements.append(details_table)

    if len(data) > 30:

        elements.append(Spacer(1, 10))

        elements.append(
            Paragraph(
                "Note: The PDF displays the first 30 matching "
                "expenses. Download the CSV for the complete dataset.",
                styles["Normal"]
            )
        )

    document.build(elements)

    buffer.seek(0)

    return buffer.getvalue()



# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

st.markdown(
    "### Expense Monitoring and Risk Assessment Dashboard"
)

st.markdown(
    "Monitor expenses, identify potential policy violations, "
    "and prioritize internal audit reviews."
)

st.divider()


# --------------------------------------------------
# LOAD DASHBOARD DATA
# --------------------------------------------------

try:
    df, summary = load_data()

except Exception as error:
    st.error(str(error))
    st.stop()


# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.subheader("Audit Overview")

total_expenses = summary["total_expenses"]

expenses_requiring_review = summary[
    "expenses_requiring_review"
]

expenses_not_requiring_review = summary[
    "expenses_not_requiring_review"
]

ml_anomalies = summary["ml_anomalies_detected"]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="Total Expenses",
        value=total_expenses
    )

with col2:
    st.metric(
        label="Requires Review",
        value=expenses_requiring_review
    )

with col3:
    st.metric(
        label="No Review Required",
        value=expenses_not_requiring_review
    )

with col4:
    st.metric(
        label="ML Anomalies",
        value=ml_anomalies
    )


st.divider()


# --------------------------------------------------
# RISK DISTRIBUTION
# --------------------------------------------------

st.subheader("Risk Assessment Overview")

risk_distribution = (
    df["enhanced_risk_level"]
    .value_counts()
    .reindex(
        ["Low", "Medium", "High", "Critical"],
        fill_value=0
    )
    .reset_index()
)

risk_distribution.columns = ["Risk Level", "Expenses"]

col1, col2 = st.columns(2)

with col1:

    st.markdown("#### Risk Level Distribution")

    fig = px.bar(
        risk_distribution,
        x="Risk Level",
        y="Expenses",
        color="Risk Level",
        text="Expenses",
        category_orders={
            "Risk Level": [
                "Low",
                "Medium",
                "High",
                "Critical"
            ]
        },
        title="Expenses by Risk Level"
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Risk Level",
        yaxis_title="Number of Expenses"
    )

    st.plotly_chart(fig, use_container_width=True)


with col2:

    st.markdown("#### Review Status")

    review_distribution = pd.DataFrame({
        "Review Status": [
            "Requires Review",
            "No Review Required"
        ],
        "Expenses": [
            expenses_requiring_review,
            expenses_not_requiring_review
        ]
    })

    fig = px.pie(
        review_distribution,
        names="Review Status",
        values="Expenses",
        hole=0.45,
        title="Audit Review Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)


st.divider()


# --------------------------------------------------
# REVIEW PRIORITY DISTRIBUTION
# --------------------------------------------------

st.subheader("Review Priority")

priority_distribution = (
    df["final_review_priority"]
    .value_counts()
    .reset_index()
)

priority_distribution.columns = [
    "Review Priority",
    "Expenses"
]

fig = px.bar(
    priority_distribution,
    x="Review Priority",
    y="Expenses",
    color="Review Priority",
    text="Expenses",
    title="Expenses by Review Priority"
)

st.plotly_chart(
    fig,
    use_container_width=True
)


# --------------------------------------------------
# EXPENSE FILTERS
# --------------------------------------------------

st.divider()

st.subheader("Expense Investigation")

st.markdown(
    "Filter expense records and investigate potential audit risks."
)

# Create a separate filtered dataset.
filtered_df = df.copy()

# Sidebar filters
st.sidebar.title("Audit Filters")

# Department filter
if "department" in filtered_df.columns:

    departments = sorted(
        filtered_df["department"].dropna().unique().tolist()
    )

    selected_departments = st.sidebar.multiselect(
        "Department",
        departments,
        default=departments
    )

    filtered_df = filtered_df[
        filtered_df["department"].isin(selected_departments)
    ]


# Risk level filter
if "enhanced_risk_level" in filtered_df.columns:

    risk_levels = ["Low", "Medium", "High", "Critical"]

    selected_risks = st.sidebar.multiselect(
        "Risk Level",
        risk_levels,
        default=risk_levels
    )

    filtered_df = filtered_df[
        filtered_df["enhanced_risk_level"].isin(selected_risks)
    ]


# Review priority filter
if "final_review_priority" in filtered_df.columns:

    priorities = sorted(
        filtered_df["final_review_priority"].dropna().unique().tolist()
    )

    selected_priorities = st.sidebar.multiselect(
        "Review Priority",
        priorities,
        default=priorities
    )

    filtered_df = filtered_df[
        filtered_df["final_review_priority"].isin(selected_priorities)
    ]


# ML anomaly filter
if "ml_anomaly_label" in filtered_df.columns:

    anomaly_filter = st.sidebar.selectbox(
        "ML Anomaly Status",
        ["All", "Anomalies Only", "Normal Only"]
    )

    if anomaly_filter == "Anomalies Only":
        filtered_df = filtered_df[
            filtered_df["ml_anomaly_label"].astype(str).str.casefold() == "anomaly"
        ]

    elif anomaly_filter == "Normal Only":
        filtered_df = filtered_df[
            filtered_df["ml_anomaly_label"].astype(str).str.casefold() == "normal"
        ]


# Employee search
if "employee_name" in filtered_df.columns:

    employee_search = st.sidebar.text_input(
        "Search Employee"
    )

    if employee_search.strip():

        filtered_df = filtered_df[
            filtered_df["employee_name"]
            .astype(str)
            .str.contains(
                employee_search.strip(),
                case=False,
                na=False
            )
        ]


# --------------------------------------------------
# FILTERED RESULTS
# --------------------------------------------------

st.markdown("### Filtered Expense Records")

st.metric(
    "Matching Expenses",
    len(filtered_df)
)

display_columns = [
    "expense_id",
    "employee_name",
    "department",
    "category",
    "amount",
    "enhanced_risk_score",
    "enhanced_risk_level",
    "ml_anomaly_label",
    "final_audit_review_flag",
    "final_review_priority"
]

available_columns = [
    column for column in display_columns
    if column in filtered_df.columns
]

st.dataframe(
    filtered_df[available_columns],
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# INDIVIDUAL EXPENSE INVESTIGATION
# --------------------------------------------------

st.markdown("### Investigate Individual Expense")

if not filtered_df.empty:

    expense_ids = filtered_df["expense_id"].astype(str).tolist()

    selected_expense_id = st.selectbox(
        "Select Expense ID",
        expense_ids
    )

    expense = filtered_df[
        filtered_df["expense_id"].astype(str)
        == selected_expense_id
    ].iloc[0]

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("#### Expense Information")

        information_columns = [
            "expense_id",
            "employee_name",
            "employee_id",
            "department",
            "expense_date",
            "category",
            "merchant",
            "description",
            "amount",
            "currency"
        ]

        for column in information_columns:

            if column in expense.index:
                st.write(
                    f"**{column.replace('_', ' ').title()}:** "
                    f"{expense[column]}"
                )

    with col2:

        st.markdown("#### Audit Risk Information")

        audit_columns = [
            "enhanced_risk_score",
            "enhanced_risk_level",
            "anomaly_score",
            "ml_anomaly_label",
            "rule_finding_count",
            "rule_ids",
            "finding_severities",
            "final_audit_review_flag",
            "final_review_priority",
            "final_review_reason"
        ]

        for column in audit_columns:

            if column in expense.index:
                st.write(
                    f"**{column.replace('_', ' ').title()}:** "
                    f"{expense[column]}"
                )

    # --------------------------------------------------
    # REVIEWER WORKFLOW
    # --------------------------------------------------

    st.divider()
    st.subheader("Reviewer Workflow")

    existing_review = workflow.get_review(selected_expense_id)

    default_reviewer = (
        existing_review["reviewer_name"] if existing_review else ""
    )
    default_status = (
        existing_review["review_status"] if existing_review else "Pending"
    )
    default_comments = (
        existing_review["reviewer_comments"] if existing_review else ""
    )

    with st.form(f"review_form_{selected_expense_id}"):
        reviewer_name = st.text_input(
            "Reviewer Name",
            value=default_reviewer,
            placeholder="Enter reviewer name"
        )

        status_options = ["Pending", "Under Review", "Resolved"]
        review_status = st.selectbox(
            "Review Status",
            status_options,
            index=status_options.index(default_status)
            if default_status in status_options else 0
        )

        reviewer_comments = st.text_area(
            "Investigation Comments",
            value=default_comments,
            placeholder="Enter investigation observations..."
        )

        submit_review = st.form_submit_button(
            "Save Review",
            use_container_width=True
        )

    if submit_review:
        if not reviewer_name.strip():
            st.error("Please enter the reviewer name.")
        else:
            try:
                workflow.save_review(
                    selected_expense_id,
                    reviewer_name.strip(),
                    review_status,
                    reviewer_comments.strip()
                )
                st.success("Review saved successfully!")
                st.rerun()
            except Exception as error:
                st.error(f"Unable to save review: {error}")

    # --------------------------------------------------
    # EVIDENCE UPLOAD
    # --------------------------------------------------

    st.divider()
    st.subheader("Evidence Management")

    evidence_file = st.file_uploader(
        "Upload Supporting Evidence",
        type=["pdf", "png", "jpg", "jpeg", "xlsx", "csv", "docx"],
        key=f"evidence_{selected_expense_id}"
    )

    evidence_description = st.text_input(
        "Evidence Description",
        key=f"evidence_description_{selected_expense_id}",
        placeholder="Describe the uploaded evidence"
    )

    evidence_reviewer = st.text_input(
        "Uploaded By",
        key=f"evidence_reviewer_{selected_expense_id}",
        placeholder="Enter reviewer name"
    )

    if st.button(
        "Upload Evidence",
        key=f"upload_{selected_expense_id}"
    ):
        if evidence_file is None:
            st.error("Please select a file.")
        elif not evidence_reviewer.strip():
            st.error("Please enter the reviewer name.")
        else:
            try:
                evidence_directory = BASE_DIR / "data" / "evidence"
                evidence_directory.mkdir(parents=True, exist_ok=True)

                safe_filename = Path(evidence_file.name).name
                unique_filename = f"{uuid.uuid4().hex}_{safe_filename}"
                evidence_path = evidence_directory / unique_filename
                evidence_path.write_bytes(evidence_file.getvalue())

                relative_path = str(evidence_path.relative_to(BASE_DIR))

                workflow.add_evidence(
                    selected_expense_id,
                    safe_filename,
                    evidence_description.strip(),
                    relative_path,
                    evidence_reviewer.strip()
                )

                st.success("Evidence uploaded successfully!")
                st.rerun()
            except Exception as error:
                st.error(f"Evidence upload failed: {error}")

    # --------------------------------------------------
    # DISPLAY EVIDENCE RECORDS
    # --------------------------------------------------

    st.markdown("#### Uploaded Evidence")
    evidence_records = workflow.get_evidence(selected_expense_id)

    if evidence_records:
        evidence_df = pd.DataFrame(evidence_records)
        st.dataframe(
            evidence_df[
                ["evidence_name", "evidence_description", "uploaded_by", "uploaded_at"]
            ],
            use_container_width=True,
            hide_index=True
        )

        for evidence in evidence_records:
            stored_path = Path(evidence["evidence_path"])
            if not stored_path.is_absolute():
                stored_path = BASE_DIR / stored_path

            if stored_path.is_file():
                st.download_button(
                    label=f"Download {evidence['evidence_name']}",
                    data=stored_path.read_bytes(),
                    file_name=evidence["evidence_name"],
                    key=f"download_evidence_{evidence['id']}"
                )
            else:
                st.warning(
                    f"Evidence file not found: {evidence['evidence_name']}"
                )
    else:
        st.info("No evidence uploaded for this expense yet.")

    # --------------------------------------------------
    # REVIEW HISTORY
    # --------------------------------------------------

    st.markdown("#### Review History")
    history = workflow.get_review_history(selected_expense_id)

    if history:
        history_df = pd.DataFrame(history)
        st.dataframe(
            history_df[
                ["reviewer_name", "action", "comments", "created_at"]
            ],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No review history available yet.")

else:

    st.warning(
        "No expenses match the selected filters. "
        "Try changing your filter selections."
    )



# --------------------------------------------------
# AUDIT REPORT DOWNLOADS
# --------------------------------------------------

st.divider()

st.subheader("Download Audit Reports")

st.write(
    "Export the currently filtered expense records "
    "for further investigation and documentation."
)

col1, col2 = st.columns(2)

with col1:

    csv_data = filtered_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Audit Report (CSV)",
        data=csv_data,
        file_name="internal_audit_report.csv",
        mime="text/csv",
        use_container_width=True
    )

with col2:

    pdf_data = generate_pdf_report(filtered_df)

    st.download_button(
        label="Download Audit Summary (PDF)",
        data=pdf_data,
        file_name="internal_audit_summary.pdf",
        mime="application/pdf",
        use_container_width=True
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "AI-Powered Internal Audit & Compliance Monitoring System "
)
