from uuid import uuid4
from datetime import datetime, timezone
from pathlib import Path
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.core.dependencies import get_current_lab_user
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.models.lab import Lab
from app.models.payment import Payment
from app.models.booking import Booking, BookingItem
from app.models.patient import Patient
from app.models.test import LabTest
from app.models.sample import Sample, SampleItem
from app.models.report import Report, ReportResult, ReportHistory, ReportApprover
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from xml.sax.saxutils import escape

from app.schemas.report import ReportListResponse, ReportResultsSaveRequest, ReportResultsSaveResponse, ReportSubmitReviewResponse, ReportApproverCreateRequest, ReportApproverResponse, ReportApprovalRequest


router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
)


def _report_code():
    return f"RPT-{uuid4().hex[:10].upper()}"


def _report_query(lab_id: int, limit: int):
    statement = (
        select(Report, Booking, Patient, Sample)
        .join(
            Booking,
            (Booking.id == Report.booking_id)
            & (Booking.lab_id == Report.lab_id),
        )
        .join(
            Patient,
            (Patient.id == Booking.patient_id)
            & (Patient.lab_id == Report.lab_id),
        )
        .join(
            Sample,
            (Sample.id == Report.sample_id)
            & (Sample.lab_id == Report.lab_id),
        )
        .where(Report.lab_id == lab_id)
        .order_by(Report.id.desc())
        .limit(limit)
    )
    return statement


def _report_response(row):
    report, booking, patient, sample = row

    return {
        "id": report.id,
        "report_code": report.report_code,
        "booking_id": booking.id,
        "booking_code": booking.booking_code,
        "patient_name": patient.full_name,
        "test_name": report.test_name,
        "sample_id": sample.id,
        "sample_code": sample.sample_code,
        "status": report.status,
        "revision": report.revision,
        "payment_status": booking.payment_status,
        "created_at": report.created_at,
        "updated_at": report.updated_at,
    }


@router.get("/", response_model=list[ReportListResponse])
def list_reports(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    rows = db.execute(
        _report_query(current_user.lab_id, limit)
    ).all()

    return [_report_response(row) for row in rows]


@router.post(
    "/from-booking/{booking_id}",
    response_model=list[ReportListResponse],
)
def generate_reports_from_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    lab_id = current_user.lab_id

    booking_statement = (
        select(Booking)
        .where(
            Booking.id == booking_id,
            Booking.lab_id == lab_id,
            Booking.is_active == True,
        )
        .options(
            selectinload(Booking.items)
            .selectinload(BookingItem.test)
            .selectinload(LabTest.parameters)
        )
    )

    booking = db.execute(
        booking_statement
    ).scalar_one_or_none()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found.",
        )

    if not booking.items:
        raise HTTPException(
            status_code=400,
            detail="This booking has no test items.",
        )

    created_count = 0

    try:
        for booking_item in booking.items:

            if booking_item.lab_id != lab_id:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid booking item lab assignment.",
                )

            test = booking_item.test

            if test is None or test.lab_id != lab_id:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid test assignment.",
                )

            existing = db.execute(
                select(Report.id).where(
                    Report.lab_id == lab_id,
                    Report.booking_item_id == booking_item.id,
                )
            ).scalar_one_or_none()

            if existing is not None:
                continue

            sample_statement = (
                select(Sample)
                .join(
                    SampleItem,
                    SampleItem.sample_id == Sample.id,
                )
                .where(
                    Sample.lab_id == lab_id,
                    Sample.booking_id == booking.id,
                    SampleItem.lab_id == lab_id,
                    SampleItem.booking_item_id == booking_item.id,
                    Sample.status == "received",
                    SampleItem.status == "received",
                )
                .order_by(Sample.id.desc())
                .limit(1)
            )

            sample = db.execute(
                sample_statement
            ).scalar_one_or_none()

            if sample is None:
                continue

            report = Report(
                lab_id=lab_id,
                booking_id=booking.id,
                booking_item_id=booking_item.id,
                sample_id=sample.id,
                report_code=_report_code(),
                test_name=booking_item.test_name,
                status="draft",
                revision=1,
                created_by=current_user.id,
            )

            db.add(report)
            db.flush()

            for parameter in test.parameters:
                db.add(
                    ReportResult(
                        lab_id=lab_id,
                        report_id=report.id,
                        test_parameter_id=parameter.id,
                        parameter_code=parameter.parameter_code,
                        parameter_name=parameter.parameter_name,
                        result_value="",
                        unit=parameter.unit,
                        reference_range=parameter.reference_range,
                        sort_order=parameter.sort_order,
                    )
                )

            db.add(
                ReportHistory(
                    lab_id=lab_id,
                    report_id=report.id,
                    action="report_generated",
                    old_status=None,
                    new_status="draft",
                    changed_by=current_user.id,
                    actor_name=current_user.full_name,
                    details=f"Generated from booking {booking.booking_code}",
                )
            )

            created_count += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    rows = db.execute(
        _report_query(lab_id, 500).where(
            Report.booking_id == booking.id
        )
    ).all()

    if created_count == 0 and not rows:
        raise HTTPException(
            status_code=409,
            detail="No received samples are available for report generation.",
        )

    return [_report_response(row) for row in rows]


@router.put(
    "/{report_id}/results",
    response_model=ReportResultsSaveResponse,
)
def save_report_results(
    report_id: int,
    payload: ReportResultsSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    from app.schemas.report import ReportResultsSaveResponse

    lab_id = current_user.lab_id

    report = db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    if report.status not in ("draft", "entered"):
        raise HTTPException(
            status_code=409,
            detail="Results cannot be edited in the current report status.",
        )

    try:
        result_rows = db.execute(
            select(ReportResult).where(
                ReportResult.report_id == report.id,
                ReportResult.lab_id == lab_id,
            )
        ).scalars().all()

        existing_ids = {item.id for item in result_rows}
        submitted_ids = [item.result_id for item in payload.results]

        if len(submitted_ids) != len(set(submitted_ids)):
            raise HTTPException(
                status_code=400,
                detail="Duplicate result IDs are not allowed.",
            )

        invalid_ids = set(submitted_ids) - existing_ids

        if invalid_ids:
            raise HTTPException(
                status_code=400,
                detail="One or more result IDs do not belong to this report.",
            )

        results_by_id = {item.id: item for item in result_rows}

        for update in payload.results:
            result = results_by_id[update.result_id]
            result.result_value = update.result_value.strip()
            result.flag = update.flag
            result.remarks = update.remarks

        if payload.result_text is not None:
            report.result_text = payload.result_text.strip()

        if payload.interpretation is not None:
            report.interpretation = payload.interpretation.strip()

        if result_rows:
            all_complete = all(
                bool(item.result_value.strip())
                for item in result_rows
            )
        else:
            all_complete = bool(
                report.result_text and report.result_text.strip()
            )

        old_status = report.status
        report.status = "entered" if all_complete else "draft"

        db.add(
            ReportHistory(
                lab_id=lab_id,
                report_id=report.id,
                action="results_saved",
                old_status=old_status,
                new_status=report.status,
                changed_by=current_user.id,
                actor_name=current_user.full_name,
                details=(
                    f"Saved {len(payload.results)} parameter result(s). "
                    f"Total parameters: {len(result_rows)}."
                ),
            )
        )

        db.commit()
        db.refresh(report)

        result_rows = db.execute(
            select(ReportResult)
            .where(
                ReportResult.report_id == report.id,
                ReportResult.lab_id == lab_id,
            )
            .order_by(ReportResult.sort_order, ReportResult.id)
        ).scalars().all()

        return {
            "report_id": report.id,
            "report_code": report.report_code,
            "status": report.status,
            "result_text": report.result_text,
            "interpretation": report.interpretation,
            "results": result_rows,
        }

    except Exception:
        db.rollback()
        raise



@router.get(
    "/{report_id}/results",
    response_model=ReportResultsSaveResponse,
)
def get_report_results(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    lab_id = current_user.lab_id

    report = db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    result_rows = db.execute(
        select(ReportResult)
        .where(
            ReportResult.report_id == report.id,
            ReportResult.lab_id == lab_id,
        )
        .order_by(ReportResult.sort_order, ReportResult.id)
    ).scalars().all()

    return {
        "report_id": report.id,
        "report_code": report.report_code,
        "status": report.status,
        "result_text": report.result_text,
        "interpretation": report.interpretation,
        "results": result_rows,
    }



@router.post(
    "/{report_id}/submit-review",
    response_model=ReportSubmitReviewResponse,
)
def submit_report_for_review(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    lab_id = current_user.lab_id

    report = db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    if report.status != "entered":
        raise HTTPException(
            status_code=409,
            detail="Only entered reports can be submitted for review.",
        )

    result_rows = db.execute(
        select(ReportResult).where(
            ReportResult.report_id == report.id,
            ReportResult.lab_id == lab_id,
        )
    ).scalars().all()

    if result_rows:
        incomplete = [
            item.parameter_name
            for item in result_rows
            if not item.result_value or not item.result_value.strip()
        ]

        if incomplete:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Some parameter results are incomplete.",
                    "incomplete_parameters": incomplete,
                },
            )
    elif not (report.result_text and report.result_text.strip()):
        raise HTTPException(
            status_code=400,
            detail="Result text is required before review submission.",
        )

    try:
        old_status = report.status
        report.status = "under_review"

        db.add(
            ReportHistory(
                lab_id=lab_id,
                report_id=report.id,
                action="submitted_for_review",
                old_status=old_status,
                new_status="under_review",
                changed_by=current_user.id,
                actor_name=current_user.full_name,
                details="Report submitted for clinical review.",
            )
        )

        db.commit()
        db.refresh(report)

        return {
            "report_id": report.id,
            "report_code": report.report_code,
            "status": report.status,
            "message": "Report successfully submitted for review.",
        }

    except Exception:
        db.rollback()
        raise



@router.post(
    "/approvers",
    response_model=ReportApproverResponse,
)
def create_report_approver(
    payload: ReportApproverCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    if current_user.role != "lab_admin":
        raise HTTPException(
            status_code=403,
            detail="Only lab admin can register an approver.",
        )

    approver = ReportApprover(
        lab_id=current_user.lab_id,
        full_name=payload.full_name.strip(),
        qualification=payload.qualification.strip(),
        registration_number=payload.registration_number.strip(),
        pin_hash=hash_password(payload.pin),
        is_active=True,
        created_by=current_user.id,
    )

    db.add(approver)
    db.commit()
    db.refresh(approver)

    return {
        "id": approver.id,
        "full_name": approver.full_name,
        "qualification": approver.qualification,
        "registration_number": approver.registration_number,
        "is_active": approver.is_active,
    }


@router.get(
    "/approvers",
    response_model=list[ReportApproverResponse],
)
def list_report_approvers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    approvers = db.execute(
        select(ReportApprover).where(
            ReportApprover.lab_id == current_user.lab_id,
            ReportApprover.is_active == True,
        ).order_by(ReportApprover.id.desc())
    ).scalars().all()

    return [
        {
            "id": item.id,
            "full_name": item.full_name,
            "qualification": item.qualification,
            "registration_number": item.registration_number,
            "is_active": item.is_active,
        }
        for item in approvers
    ]


@router.post(
    "/{report_id}/approve",
    response_model=ReportSubmitReviewResponse,
)
def approve_report(
    report_id: int,
    payload: ReportApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    lab_id = current_user.lab_id

    report = db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    if report.status != "under_review":
        raise HTTPException(
            status_code=409,
            detail="Only reports under review can be approved.",
        )

    approver = db.execute(
        select(ReportApprover).where(
            ReportApprover.id == payload.approver_id,
            ReportApprover.lab_id == lab_id,
            ReportApprover.is_active == True,
        )
    ).scalar_one_or_none()

    if approver is None:
        raise HTTPException(
            status_code=404,
            detail="Active approver not found.",
        )

    if not verify_password(payload.pin, approver.pin_hash):
        raise HTTPException(
            status_code=403,
            detail="Invalid approver PIN.",
        )

    try:
        old_status = report.status
        approved_at = datetime.now(timezone.utc)

        report.status = "approved"
        report.approved_by_approver_id = approver.id
        report.approved_at = approved_at
        report.approval_note = (
            payload.approval_note.strip()
            if payload.approval_note else None
        )

        db.add(
            ReportHistory(
                lab_id=lab_id,
                report_id=report.id,
                action="clinically_approved",
                old_status=old_status,
                new_status="approved",
                changed_by=current_user.id,
                actor_name=approver.full_name,
                details=(
                    f"Approved by {approver.full_name}; "
                    f"Qualification: {approver.qualification}; "
                    f"Registration: {approver.registration_number}; "
                    f"Approval time: {approved_at.isoformat()}"
                ),
            )
        )

        db.commit()
        db.refresh(report)

        return {
            "report_id": report.id,
            "report_code": report.report_code,
            "status": report.status,
            "message": "Report clinically approved successfully.",
        }

    except Exception:
        db.rollback()
        raise



# ============================================================
# REPORT RELEASE
# A report can be released only after clinical approval AND
# accepted payments covering the complete booking amount.
# ============================================================

@router.post(
    "/{report_id}/release",
    response_model=ReportSubmitReviewResponse,
)
def release_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    lab_id = current_user.lab_id

    report = db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")

    if report.status != "approved":
        raise HTTPException(
            status_code=409,
            detail="Only clinically approved reports can be released.",
        )

    if not report.approved_by_approver_id or not report.approved_at:
        raise HTTPException(
            status_code=409,
            detail="Clinical approval details are incomplete.",
        )

    booking = db.execute(
        select(Booking).where(
            Booking.id == report.booking_id,
            Booking.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")

    accepted_amount = db.execute(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.lab_id == lab_id,
            Payment.booking_id == booking.id,
            Payment.status == "accepted",
        )
    ).scalar_one()

    accepted_amount = accepted_amount or 0
    booking_total = booking.total_amount or 0

    if accepted_amount < booking_total:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Payment is not complete. Report cannot be released.",
                "booking_total": str(booking_total),
                "accepted_payment_total": str(accepted_amount),
                "balance_due": str(booking_total - accepted_amount),
            },
        )

    try:
        old_status = report.status
        report.status = "released"

        db.add(
            ReportHistory(
                lab_id=lab_id,
                report_id=report.id,
                action="released",
                old_status=old_status,
                new_status="released",
                changed_by=current_user.id,
                actor_name=current_user.full_name,
                details=(
                    f"Report released after clinical approval and payment "
                    f"verification. Accepted payment: {accepted_amount}; "
                    f"Booking total: {booking_total}."
                ),
            )
        )

        db.commit()
        db.refresh(report)

        return {
            "report_id": report.id,
            "report_code": report.report_code,
            "status": report.status,
            "message": "Report released successfully.",
        }

    except Exception:
        db.rollback()
        raise


# ============================================================
# RELEASED REPORT PDF
# ============================================================

def _safe_lab_logo_path(logo_path):
    if not logo_path:
        return None

    project_root = Path(__file__).resolve().parents[3]

    allowed_roots = [
        project_root / "frontend",
        project_root / "uploads",
        project_root / "backend" / "uploads",
    ]

    try:
        candidate = Path(logo_path)

        if not candidate.is_absolute():
            candidate = project_root / candidate

        candidate = candidate.resolve()

        for root in allowed_roots:
            root = root.resolve()

            if candidate.is_relative_to(root) and candidate.is_file():
                return candidate

    except (OSError, ValueError, RuntimeError):
        return None

    return None


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    lab_id = current_user.lab_id

    report = db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")

    if report.status != "released":
        raise HTTPException(
            status_code=409,
            detail="PDF is available only after report release.",
        )

    booking = db.execute(
        select(Booking).where(
            Booking.id == report.booking_id,
            Booking.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")

    patient = db.execute(
        select(Patient).where(
            Patient.id == booking.patient_id,
            Patient.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")

    booking_item = db.execute(
        select(BookingItem).where(
            BookingItem.id == report.booking_item_id,
            BookingItem.booking_id == booking.id,
            BookingItem.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if booking_item is None:
        raise HTTPException(status_code=404, detail="Booking test not found.")

    sample = db.execute(
        select(Sample).where(
            Sample.id == report.sample_id,
            Sample.booking_id == booking.id,
            Sample.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if sample is None:
        raise HTTPException(status_code=404, detail="Sample not found.")

    lab = db.execute(
        select(Lab).where(Lab.id == lab_id)
    ).scalar_one_or_none()

    if lab is None:
        raise HTTPException(status_code=404, detail="Lab details not found.")

    approver = db.execute(
        select(ReportApprover).where(
            ReportApprover.id == report.approved_by_approver_id,
            ReportApprover.lab_id == lab_id,
        )
    ).scalar_one_or_none()

    if approver is None or report.approved_at is None:
        raise HTTPException(
            status_code=409,
            detail="Clinical approver details are unavailable.",
        )

    results = db.execute(
        select(ReportResult).where(
            ReportResult.report_id == report.id,
            ReportResult.lab_id == lab_id,
        ).order_by(ReportResult.sort_order, ReportResult.id)
    ).scalars().all()

    # Escape database text before inserting it into PDF paragraphs.
    def p(value):
        text_value = escape(str(value if value not in (None, "") else "-"))
        return Paragraph(text_value, styles["BodyText"])

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"Report {report.report_code}",
        author=lab.name,
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="LabTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=17,
            leading=21,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=11,
            leading=14,
            spaceBefore=10,
            spaceAfter=5,
        )
    )

    story = []

    logo = _safe_lab_logo_path(lab.logo_path)
    if logo:
        try:
            story.append(Image(str(logo), width=35 * mm, height=22 * mm))
        except Exception:
            pass

    story.append(Paragraph(escape(lab.name), styles["LabTitle"]))

    lab_contact = " | ".join(
        str(value) for value in (lab.phone, lab.email) if value
    )
    if lab.address:
        story.append(Paragraph(escape(lab.address), styles["BodyText"]))
    if lab_contact:
        story.append(Paragraph(escape(lab_contact), styles["BodyText"]))

    story.append(Spacer(1, 8))

    story.append(Paragraph("LABORATORY REPORT", styles["Heading1"]))

    patient_data = [
        [p("Patient Name"), p(patient.full_name),
         p("Patient Code"), p(patient.patient_code)],
        [p("Age"), p(getattr(patient, "age", None)),
         p("Gender"), p(getattr(patient, "gender", None))],
        [p("Mobile"), p(patient.mobile),
         p("Booking Code"), p(booking.booking_code)],
        [p("Report Code"), p(report.report_code),
         p("Sample Code"), p(sample.sample_code)],
        [p("Test Name"), p(report.test_name),
         p("Revision"), p(report.revision)],
    ]

    patient_table = Table(
        patient_data,
        colWidths=[27 * mm, 57 * mm, 27 * mm, 57 * mm],
    )
    patient_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("BACKGROUND", (2, 0), (2, -1), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    story.append(patient_table)
    story.append(Paragraph("Test Results", styles["SectionHeading"]))

    if results:
        result_data = [[
            p("Parameter"),
            p("Result"),
            p("Unit"),
            p("Reference Range"),
            p("Flag"),
        ]]

        for item in results:
            result_data.append([
                p(item.parameter_name),
                p(item.result_value),
                p(item.unit),
                p(item.reference_range),
                p(item.flag),
            ])

        result_table = Table(
            result_data,
            colWidths=[39 * mm, 32 * mm, 23 * mm, 43 * mm, 25 * mm],
            repeatRows=1,
        )
        result_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(result_table)
    else:
        story.append(Paragraph(
            escape(report.result_text or "-"),
            styles["BodyText"],
        ))

    if report.result_text and results:
        story.append(Paragraph("Result Summary", styles["SectionHeading"]))
        story.append(p(report.result_text))

    if report.interpretation:
        story.append(Paragraph("Interpretation", styles["SectionHeading"]))
        story.append(p(report.interpretation))

    story.append(Paragraph("Clinical Approval", styles["SectionHeading"]))
    story.append(p(f"Approver: {approver.full_name}"))
    story.append(p(f"Qualification: {approver.qualification}"))
    story.append(p(f"Registration Number: {approver.registration_number}"))
    story.append(p(
        "Approved At: "
        + report.approved_at.strftime("%d-%m-%Y %H:%M")
    ))
    if report.approval_note:
        story.append(p(f"Approval Note: {report.approval_note}"))

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "This report is issued by the laboratory after clinical approval. "
        "Reference ranges and interpretation should be considered in the "
        "context of the patient's clinical condition and the laboratory's "
        "validated methods.",
        styles["Italic"],
    ))

    document.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'inline; filename="{report.report_code}.pdf"'
            )
        },
    )

