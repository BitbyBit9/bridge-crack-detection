import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="engineer")  # inspector, engineer, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")


class Bridge(Base):
    __tablename__ = "bridges"
    
    id = Column(Integer, primary_key=True, index=True)
    bridge_id = Column(String(100), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    bridge_type = Column(String(100), nullable=False)  # Girder, Arch, Suspension, Cable-stayed, Truss
    material = Column(String(100), nullable=False)     # Reinforced Concrete, Prestressed Concrete, Steel-Composite
    description = Column(Text, nullable=True)
    registration_date = Column(DateTime, default=datetime.datetime.utcnow)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    inspections = relationship("Inspection", back_populates="bridge", cascade="all, delete-orphan")
    historical_comparisons = relationship("HistoricalComparison", back_populates="bridge", cascade="all, delete-orphan")


class Inspection(Base):
    __tablename__ = "inspections"
    
    id = Column(Integer, primary_key=True, index=True)
    bridge_id = Column(Integer, ForeignKey("bridges.id"), nullable=False)
    inspection_date = Column(DateTime, default=datetime.datetime.utcnow)
    inspector_name = Column(String(255), nullable=False)
    method = Column(String(50), default="Image")  # Image, Video, Live
    status = Column(String(50), default="Completed") # In Progress, Completed, Under Review
    summary = Column(Text, nullable=True)
    overall_severity = Column(String(50), default="Minor") # Minor, Moderate, Major
    crack_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    bridge = relationship("Bridge", back_populates="inspections")
    media = relationship("InspectionMedia", back_populates="inspection", cascade="all, delete-orphan")
    detections = relationship("Detection", back_populates="inspection", cascade="all, delete-orphan")
    severity_assessments = relationship("SeverityAssessment", back_populates="inspection", cascade="all, delete-orphan")
    reports = relationship("InspectionReport", back_populates="inspection", cascade="all, delete-orphan")


class InspectionMedia(Base):
    __tablename__ = "inspection_media"
    
    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    media_type = Column(String(50), nullable=False)  # image, video
    file_path = Column(String(500), nullable=False)
    annotated_path = Column(String(500), nullable=True)
    filename = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    inspection = relationship("Inspection", back_populates="media")
    detections = relationship("Detection", back_populates="media", cascade="all, delete-orphan")


class Detection(Base):
    __tablename__ = "detections"
    
    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    media_id = Column(Integer, ForeignKey("inspection_media.id"), nullable=True)
    crack_id = Column(String(100), nullable=False)
    confidence = Column(Float, nullable=False)
    bbox_x1 = Column(Float, nullable=False)
    bbox_y1 = Column(Float, nullable=False)
    bbox_x2 = Column(Float, nullable=False)
    bbox_y2 = Column(Float, nullable=False)
    pixel_area = Column(Float, nullable=True)
    pixel_length = Column(Float, nullable=True)
    pixel_width = Column(Float, nullable=True)
    physical_length_mm = Column(Float, nullable=True)
    physical_width_mm = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    inspection = relationship("Inspection", back_populates="detections")
    media = relationship("InspectionMedia", back_populates="detections")
    segmentation = relationship("SegmentationResult", back_populates="detection", uselist=False, cascade="all, delete-orphan")
    severity = relationship("SeverityAssessment", back_populates="detection", uselist=False, cascade="all, delete-orphan")


class SegmentationResult(Base):
    __tablename__ = "segmentation_results"
    
    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(Integer, ForeignKey("detections.id"), nullable=False)
    mask_path = Column(String(500), nullable=True)
    polygon_data = Column(JSON, nullable=True)
    contour_count = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    detection = relationship("Detection", back_populates="segmentation")


class SeverityAssessment(Base):
    __tablename__ = "severity_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    detection_id = Column(Integer, ForeignKey("detections.id"), nullable=True)
    category = Column(String(50), nullable=False)  # Minor, Moderate, Major
    score = Column(Float, nullable=False)          # 0.0 to 10.0 scale
    reason = Column(Text, nullable=False)
    supporting_evidence = Column(JSON, nullable=True)
    assessment_method = Column(String(100), default="Rule-based Multi-parameter Crack Analysis")
    is_overridden = Column(Boolean, default=False)
    engineer_notes = Column(Text, nullable=True)
    reviewer_name = Column(String(255), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    inspection = relationship("Inspection", back_populates="severity_assessments")
    detection = relationship("Detection", back_populates="severity")


class HistoricalComparison(Base):
    __tablename__ = "historical_comparisons"
    
    id = Column(Integer, primary_key=True, index=True)
    bridge_id = Column(Integer, ForeignKey("bridges.id"), nullable=False)
    inspection_a_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    inspection_b_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    diff_summary = Column(Text, nullable=False)
    crack_count_delta = Column(Integer, default=0)
    severity_shift = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    bridge = relationship("Bridge", back_populates="historical_comparisons")


class InspectionReport(Base):
    __tablename__ = "inspection_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("inspections.id"), nullable=False)
    report_number = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    generated_date = Column(DateTime, default=datetime.datetime.utcnow)
    pdf_path = Column(String(500), nullable=True)
    html_content = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)
    status = Column(String(50), default="Approved")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    inspection = relationship("Inspection", back_populates="reports")


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), default="Bridge Inspection Analysis")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(50), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    sources = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    session = relationship("ChatSession", back_populates="messages")

