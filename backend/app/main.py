import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine, Base
from app.api import auth, bridges, inspections, detection, reports, chat, model

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI-Based Bridge Crack Detection and Severity Assessment System",
    description="Final-Year BE Project API - Group B14 (PES Modern College of Engineering / SPPU)",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/storage/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/storage/detections", StaticFiles(directory=settings.DETECTION_DIR), name="detections")
app.mount("/storage/reports", StaticFiles(directory=settings.REPORT_DIR), name="reports")

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(bridges.router, prefix=settings.API_V1_STR)
app.include_router(inspections.router, prefix=settings.API_V1_STR)
app.include_router(detection.router, prefix=settings.API_V1_STR)
app.include_router(reports.router, prefix=settings.API_V1_STR)
app.include_router(chat.router, prefix=settings.API_V1_STR)
app.include_router(model.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "project": "AI-Based Bridge Crack Detection and Severity Assessment System",
        "group_id": "B14",
        "institution": "PES Modern College of Engineering, Pune",
        "university": "Savitribai Phule Pune University",
        "status": "online",
        "docs_url": "/api/docs",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "yolo_detector": "active",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
