from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.models import Bridge, User
from app.schemas.schemas import BridgeCreate, BridgeUpdate, BridgeOut
from app.historical.comparator import HistoricalComparator
from app.api.auth import get_current_user

router = APIRouter(prefix="/bridges", tags=["Bridges"])


def _serialize_bridge(b: Bridge) -> dict:
    insp_count = len(b.inspections)
    highest = "None"
    if insp_count > 0:
        sevs = [i.overall_severity for i in b.inspections]
        highest = "Major" if "Major" in sevs else ("Moderate" if "Moderate" in sevs else "Minor")
    return {
        "id": b.id,
        "bridge_id": b.bridge_id,
        "name": b.name,
        "location": b.location,
        "bridge_type": b.bridge_type,
        "material": b.material,
        "description": b.description,
        "registration_date": b.registration_date,
        "created_at": b.created_at,
        "inspection_count": insp_count,
        "highest_severity": highest,
    }


@router.get("", response_model=List[BridgeOut])
def list_bridges(
    search: Optional[str] = Query(None, description="Search by name, ID or location"),
    bridge_type: Optional[str] = Query(None, description="Filter by bridge type"),
    material: Optional[str] = Query(None, description="Filter by construction material"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Bridge)
    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            (Bridge.name.ilike(search_fmt))
            | (Bridge.bridge_id.ilike(search_fmt))
            | (Bridge.location.ilike(search_fmt))
        )
    if bridge_type:
        query = query.filter(Bridge.bridge_type == bridge_type)
    if material:
        query = query.filter(Bridge.material == material)

    bridges = query.order_by(Bridge.created_at.desc()).all()
    return [_serialize_bridge(b) for b in bridges]


@router.post("", response_model=BridgeOut)
def create_bridge(
    bridge_in: BridgeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing = db.query(Bridge).filter(Bridge.bridge_id == bridge_in.bridge_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Bridge ID already exists")

    bridge = Bridge(**bridge_in.dict())
    db.add(bridge)
    db.commit()
    db.refresh(bridge)
    return _serialize_bridge(bridge)


@router.get("/{id}", response_model=BridgeOut)
def get_bridge(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bridge = db.query(Bridge).filter(Bridge.id == id).first()
    if not bridge:
        raise HTTPException(status_code=404, detail="Bridge not found")
    return _serialize_bridge(bridge)


@router.put("/{id}", response_model=BridgeOut)
def update_bridge(
    id: int,
    bridge_in: BridgeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bridge = db.query(Bridge).filter(Bridge.id == id).first()
    if not bridge:
        raise HTTPException(status_code=404, detail="Bridge not found")

    for field, value in bridge_in.dict(exclude_unset=True).items():
        setattr(bridge, field, value)
    db.commit()
    db.refresh(bridge)
    return _serialize_bridge(bridge)


@router.delete("/{id}")
def delete_bridge(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bridge = db.query(Bridge).filter(Bridge.id == id).first()
    if not bridge:
        raise HTTPException(status_code=404, detail="Bridge not found")
    db.delete(bridge)
    db.commit()
    return {"message": "Bridge deleted successfully"}


@router.get("/{id}/history")
def get_bridge_history(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    bridge = db.query(Bridge).filter(Bridge.id == id).first()
    if not bridge:
        raise HTTPException(status_code=404, detail="Bridge not found")
    timeline = HistoricalComparator.get_bridge_timeline(db, id)
    return {
        "bridge": {
            "id": bridge.id,
            "bridge_id": bridge.bridge_id,
            "name": bridge.name,
            "location": bridge.location,
            "bridge_type": bridge.bridge_type,
            "material": bridge.material,
        },
        "inspections": timeline,
    }
