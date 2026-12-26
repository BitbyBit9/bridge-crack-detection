import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import InspectionReport, User
from app.schemas.schemas import ReportCreate, ReportOut
from app.reports.generator import ReportGenerator
from app.api.auth import get_current_user, get_current_user_optional_query

router = APIRouter(prefix="/reports", tags=["Inspection Reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(InspectionReport).order_by(InspectionReport.generated_date.desc()).all()


@router.post("/generate", response_model=ReportOut)
def generate_report(
    req: ReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return ReportGenerator.generate_report(db, inspection_id=req.inspection_id, title=req.title)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {e}")


@router.post("/{id}/regenerate", response_model=ReportOut)
def regenerate_report(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = db.query(InspectionReport).filter(InspectionReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportGenerator.generate_report(
        db,
        inspection_id=report.inspection_id,
        title=report.title,
        existing_report=report
    )


@router.get("/{id}", response_model=ReportOut)
def get_report(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = db.query(InspectionReport).filter(InspectionReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.get("/{id}/html", response_class=HTMLResponse)
def view_report_html(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional_query)
):
    report = db.query(InspectionReport).filter(InspectionReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return HTMLResponse(content=report.html_content)


@router.get("/{id}/pdf")
def download_report_pdf(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional_query)
):
    report = db.query(InspectionReport).filter(InspectionReport.id == id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if not report.pdf_path or not os.path.exists(report.pdf_path) or not report.pdf_path.endswith(".pdf"):
        report = ReportGenerator.generate_report(
            db,
            inspection_id=report.inspection_id,
            title=report.title,
            existing_report=report
        )

    return FileResponse(
        path=report.pdf_path,
        media_type="application/pdf",
        filename=f"{report.report_number}.pdf"
    )
