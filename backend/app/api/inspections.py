from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import datetime
from app.core.database import get_db
from app.models.models import Inspection, Bridge, SeverityAssessment, User
from app.schemas.schemas import (
    InspectionCreate, InspectionOut, InspectionDetailOut,
    SeverityOverrideRequest, SeverityAssessmentOut
)
from app.historical.comparator import HistoricalComparator
from app.api.auth import get_current_user

router = APIRouter(prefix="/inspections", tags=["Inspections"])


@router.get("", response_model=List[InspectionOut])
def list_inspections(
    bridge_id: Optional[int] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Inspection)
    if bridge_id:
        query = query.filter(Inspection.bridge_id == bridge_id)
    if severity:
        query = query.filter(Inspection.overall_severity == severity)

    inspections = query.order_by(Inspection.inspection_date.desc()).all()
    return [
        {
            "id": insp.id,
            "bridge_id": insp.bridge_id,
            "bridge_name": insp.bridge.name if insp.bridge else "Unknown",
            "inspector_name": insp.inspector_name,
            "inspection_date": insp.inspection_date,
            "method": insp.method,
            "status": insp.status,
            "overall_severity": insp.overall_severity,
            "crack_count": insp.crack_count,
            "summary": insp.summary,
            "created_at": insp.created_at,
        }
        for insp in inspections
    ]


@router.post("", response_model=InspectionOut)
def create_inspection(
    insp_in: InspectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bridge = db.query(Bridge).filter(Bridge.id == insp_in.bridge_id).first()
    if not bridge:
        raise HTTPException(status_code=404, detail="Bridge not found")

    inspection = Inspection(
        bridge_id=insp_in.bridge_id,
        inspector_name=insp_in.inspector_name,
        method=insp_in.method or "Image",
        summary=insp_in.summary or "Initial inspection scan initialized",
        status="In Progress",
        overall_severity="Minor",
        crack_count=0,
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    return {
        "id": inspection.id,
        "bridge_id": inspection.bridge_id,
        "bridge_name": bridge.name,
        "inspector_name": inspection.inspector_name,
        "inspection_date": inspection.inspection_date,
        "method": inspection.method,
        "status": inspection.status,
        "overall_severity": inspection.overall_severity,
        "crack_count": inspection.crack_count,
        "summary": inspection.summary,
        "created_at": inspection.created_at,
    }


@router.get("/{id}", response_model=InspectionDetailOut)
def get_inspection_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    insp = db.query(Inspection).filter(Inspection.id == id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection not found")

    return {
        "id": insp.id,
        "bridge_id": insp.bridge_id,
        "bridge_name": insp.bridge.name if insp.bridge else "Unknown",
        "inspector_name": insp.inspector_name,
        "inspection_date": insp.inspection_date,
        "method": insp.method,
        "status": insp.status,
        "overall_severity": insp.overall_severity,
        "crack_count": insp.crack_count,
        "summary": insp.summary,
        "created_at": insp.created_at,
        "media": insp.media,
        "detections": insp.detections,
        "severity_assessments": insp.severity_assessments,
    }


@router.post("/severity/{id}/override", response_model=SeverityAssessmentOut)
def override_severity(
    id: int,
    override: SeverityOverrideRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if override.category not in ("Minor", "Moderate", "Major"):
        raise HTTPException(status_code=400, detail="Category must be Minor, Moderate, or Major")

    sev = db.query(SeverityAssessment).filter(SeverityAssessment.id == id).first()
    if not sev:
        raise HTTPException(status_code=404, detail="Severity assessment record not found")

    sev.category = override.category
    sev.is_overridden = True
    sev.engineer_notes = override.engineer_notes
    sev.reviewer_name = override.reviewer_name or current_user.full_name
    sev.reviewed_at = datetime.datetime.now(datetime.timezone.utc)

    inspection = sev.inspection
    if inspection:
        # Recompute overall inspection severity from all assessments
        db.flush()
        cats = [s.category for s in inspection.severity_assessments]
        if "Major" in cats:
            inspection.overall_severity = "Major"
        elif "Moderate" in cats:
            inspection.overall_severity = "Moderate"
        else:
            inspection.overall_severity = "Minor"
        inspection.status = "Reviewed"

    db.commit()
    db.refresh(sev)
    return sev


@router.get("/{id}/comparison")
def compare_with_prior_inspection(
    id: int,
    other_id: Optional[int] = Query(None, description="Optional target inspection ID to compare against"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    insp = db.query(Inspection).filter(Inspection.id == id).first()
    if not insp:
        raise HTTPException(status_code=404, detail="Inspection not found")

    if other_id is not None:
        other = db.query(Inspection).filter(Inspection.id == other_id).first()
        if not other:
            raise HTTPException(status_code=404, detail="Comparison inspection not found")
        comp = HistoricalComparator.compare_inspections(db, other.id, insp.id)
        comp["has_prior"] = True
        return comp

    prev = db.query(Inspection).filter(
        Inspection.bridge_id == insp.bridge_id,
        Inspection.id != insp.id,
        Inspection.inspection_date <= insp.inspection_date
    ).order_by(Inspection.inspection_date.desc()).first()

    if not prev:
        prev = db.query(Inspection).filter(
            Inspection.bridge_id == insp.bridge_id,
            Inspection.id != insp.id
        ).first()

    if not prev:
        return {
            "has_prior": False,
            "message": "No other inspection records exist for this bridge yet. This serves as the initial baseline.",
        }

    comparison = HistoricalComparator.compare_inspections(db, prev.id, insp.id)
    comparison["has_prior"] = True
    return comparison
