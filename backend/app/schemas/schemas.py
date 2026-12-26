from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: Dict[str, Any]


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: Optional[str] = "engineer"


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Bridge Schemas
class BridgeBase(BaseModel):
    bridge_id: str
    name: str
    location: str
    bridge_type: str
    material: str
    description: Optional[str] = None


class BridgeCreate(BridgeBase):
    pass


class BridgeUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    bridge_type: Optional[str] = None
    material: Optional[str] = None
    description: Optional[str] = None


class BridgeOut(BridgeBase):
    id: int
    registration_date: datetime
    created_at: datetime
    inspection_count: Optional[int] = 0
    highest_severity: Optional[str] = "None"

    class Config:
        from_attributes = True


# Detection & Segmentation Schemas
class SegmentationOut(BaseModel):
    id: int
    mask_path: Optional[str] = None
    polygon_data: Optional[List[List[List[float]]]] = None
    contour_count: int

    class Config:
        from_attributes = True


class SeverityAssessmentOut(BaseModel):
    id: int
    category: str
    score: float
    reason: str
    supporting_evidence: Optional[Dict[str, Any]] = None
    assessment_method: str
    is_overridden: bool
    engineer_notes: Optional[str] = None
    reviewer_name: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    disclaimer: str = "Automated severity assessment is intended for preliminary inspection assistance. Final structural assessment must be performed by a qualified engineer."

    class Config:
        from_attributes = True


class SeverityOverrideRequest(BaseModel):
    category: str  # Minor, Moderate, Major
    engineer_notes: str
    reviewer_name: str


class DetectionOut(BaseModel):
    id: int
    crack_id: str
    confidence: float
    bbox_x1: float
    bbox_y1: float
    bbox_x2: float
    bbox_y2: float
    pixel_area: Optional[float] = None
    pixel_length: Optional[float] = None
    pixel_width: Optional[float] = None
    physical_length_mm: Optional[float] = None
    physical_width_mm: Optional[float] = None
    segmentation: Optional[SegmentationOut] = None
    severity: Optional[SeverityAssessmentOut] = None

    class Config:
        from_attributes = True


# Inspection Schemas
class InspectionMediaOut(BaseModel):
    id: int
    media_type: str
    file_path: str
    annotated_path: Optional[str] = None
    filename: str
    created_at: datetime

    class Config:
        from_attributes = True


class InspectionBase(BaseModel):
    bridge_id: int
    inspector_name: str
    method: Optional[str] = "Image"
    summary: Optional[str] = None


class InspectionCreate(InspectionBase):
    pass


class InspectionOut(InspectionBase):
    id: int
    inspection_date: datetime
    status: str
    overall_severity: str
    crack_count: int
    bridge_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class InspectionDetailOut(InspectionOut):
    media: List[InspectionMediaOut] = []
    detections: List[DetectionOut] = []
    severity_assessments: List[SeverityAssessmentOut] = []

    class Config:
        from_attributes = True


# Historical Comparison Schemas
class HistoricalComparisonOut(BaseModel):
    id: int
    bridge_id: int
    inspection_a_id: int
    inspection_b_id: int
    diff_summary: str
    crack_count_delta: int
    severity_shift: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Reports Schemas
class ReportCreate(BaseModel):
    inspection_id: int
    title: Optional[str] = None


class ReportOut(BaseModel):
    id: int
    inspection_id: int
    report_number: str
    title: str
    generated_date: datetime
    pdf_path: Optional[str] = None
    html_content: Optional[str] = None
    ai_summary: Optional[str] = None
    status: str

    class Config:
        from_attributes = True


# Chat Schemas
class ChatMessageCreate(BaseModel):
    content: str
    session_id: Optional[int] = None
    bridge_id: Optional[int] = None


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    sources: Optional[List[Dict[str, Any]]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatSessionOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    messages: List[ChatMessageOut] = []

    class Config:
        from_attributes = True


# Runtime Settings Schemas
class RuntimeConfigOut(BaseModel):
    default_confidence_threshold: float
    default_iou_threshold: float
    live_sample_interval_ms: int
    default_mm_per_pixel: Optional[float] = None


class RuntimeConfigUpdate(BaseModel):
    default_confidence_threshold: Optional[float] = Field(None, ge=0.05, le=0.95)
    default_iou_threshold: Optional[float] = Field(None, ge=0.10, le=0.95)
    live_sample_interval_ms: Optional[int] = Field(None, ge=100, le=2000)
    default_mm_per_pixel: Optional[float] = Field(None, gt=0.0)
