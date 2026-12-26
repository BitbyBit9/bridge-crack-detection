# AI-Based Bridge Crack Detection and Severity Assessment System

**Bachelor of Engineering (Computer Engineering) Final Year Capstone Project**  
**Group ID:** B14  
**Academic Year:** 2026–2027  
**Institution:** PES Modern College of Engineering, Pune  
**University:** Savitribai Phule Pune University (SPPU)  
**Project Guide:** Prof. Dr. B. Phulpagar  

### Team Members
- **Tanmay Ade** (Exam Seat / Roll: 42201) — Team Lead & Full-Stack Architect
- **Yash Bade** (42203) — ML & Segmentation Engineer
- **Bhavesh Chavan** (42210) — Database & Historical Comparator
- **Ganesh Jadhav** (42221) — Computer Vision & Live Camera Stream
- **Paras Pathare** (42250) — RAG Assistant & Inspection Reports

---

## 1. Project Overview

This project is an intelligent, full-stack, AI-powered bridge inspection assistance platform engineered to detect, localize, segment, and quantify visible concrete cracks using deep learning and morphological computer vision.

### Key Capabilities
1. **Multi-Modal Ingestion**: Upload high-resolution aerial/bridge images (JPG/PNG), drone video recordings (MP4/MOV/AVI), or stream real-time webcam video via browser `getUserMedia`.
2. **YOLO11 Detection & Segmentation**:
   - Automated crack bounding boxes with confidence scores.
   - Pixel-accurate segmentation masks with contour polygons.
   - Skeletonization (medial axis thinning) for crack trajectory length.
   - Euclidean distance transform for maximum and mean crack width profile.
   - Physical scale calibration support (converts pixel dimensions to millimeters).
3. **Transparent Severity Assessment**:
   - Three engineering defect categories: **Minor**, **Moderate**, and **Major**.
   - Rule-based multi-parameter synthesis grounded in concrete standards (ACI 224R / IRC SP-18).
   - Engineer review notes and override capability.
   - Prominent mandatory structural engineering advisory on all views.
4. **Historical Inspection Comparison**:
   - Asset-level chronological timeline tracking defect escalation and count deltas.
5. **RAG-Powered AI Assistant**:
   - Vector-grounded question answering (Qdrant + embeddings + LLM) referencing real inspection records and civil standards without hallucination.
6. **17-Section Engineering Inspection Reports**:
   - Complete formal inspection documentation with AI narrative summary, annotated imagery, and printable PDF export.
7. **Empirical Model Performance Dashboard**:
   - Real benchmark metrics: Precision, Recall, F1, mAP@50, mAP@50:95, IoU, Dice coefficient, PR curve, and Confusion Matrix.

---

## 2. System Architecture

```
[ Client Browser: React 18 + Vite + Tailwind ]
       │                               ▲
       │ REST API / WebSocket           │ Live Overlay (Canvas)
       ▼                               │
[ FastAPI Backend (Python 3.13 / Uvicorn) ]
   ├── Authentication & JWT Security (PBKDF2-HMAC-SHA256)
   ├── Bridge & Inspection Registry (SQLAlchemy ORM)
   ├── Detection Engine (Ultralytics YOLO11 / OpenCV Morphological Core)
   ├── Segmentation Engine (Masks, Skeletonization, Distance Transform)
   ├── Severity Assessment Engine (ACI 224R / IRC SP-18 Criteria)
   ├── Historical Comparator (Defect Trend Delta Analysis)
   ├── 17-Section Report Generator (HTML & PDF Formatters)
   └── RAG Assistant (Qdrant Vector Retrieval + Grounded QA)
       │
  ┌────┴───────────────────────────────┬─────────────────────────────┐
  ▼                                    ▼                             ▼
[ PostgreSQL / SQLite DB ]   [ Persistent Storage ]        [ Qdrant Vector DB ]
(users, bridges, inspections,  (/storage/uploads,           (Inspection embeddings,
 detections, reports)          /storage/detections,         civil standards)
                               /storage/reports)
```

---

## 3. Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React
- **Backend**: FastAPI, Uvicorn, Pydantic v2, SQLAlchemy, WebSockets
- **Computer Vision**: OpenCV (`cv2`), PyTorch, Ultralytics YOLO11, NumPy, Pillow
- **Database**: PostgreSQL (production) / SQLite (zero-config local dev fallback)
- **Vector Search & GenAI**: Qdrant, Google Gemini / GenAI SDK, RAG pipeline
- **Containerization**: Docker, Docker Compose

---

## 4. Quick Start Guide

### Option A: Local Development Run (Instant Zero-Config)

#### 1. Setup Backend:
```bash
# From workspace root
python database/seed_data.py
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Documentation is live at: `http://127.0.0.1:8000/api/docs`
- Default Lead Engineer Login: `engineer@bridgeinspect.ai` / `Admin@1234`

#### 2. Run Frontend:
```bash
cd frontend
npm run dev
```
- Dashboard runs at: `http://localhost:5173`

---

### Option B: Docker Container Deployment

```bash
docker-compose up --build -d
```
Services spun up:
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- PostgreSQL Database: Port 5432
- Qdrant Vector Store: Port 6333

---

## 5. 12 Application Views Breakdown

1. **Dashboard (`/`)**: Asset overview, registered bridges, defect totals, severity distribution pie chart, and recent inspection activity log.
2. **Bridges (`/bridges`)**: Bridge asset catalog with search, structural type filtering (Girder, Arch, Cable-stayed), and new asset registration modal.
3. **Inspections (`/inspections`)**: Field inspection logs, filter by severity level, inspection initiator modal.
4. **Image Analysis (`/image-analysis`)**: Drag-and-drop image upload, confidence slider (0.10–0.90), physical scale calibration (mm/pixel), bounding boxes, segmentation toggle, and downloadable annotated outputs.
5. **Live Detection (`/live-detection`)**: Real-time webcam streaming (`getUserMedia`), WebSocket communication (`/api/detection/live`), bounding box & segmentation canvas overlays, dynamic FPS, latency, and snapshot save.
6. **Video Analysis (`/video-analysis`)**: Drone video upload, frame sampling interval selector, progress bar, crack density vs time chart, and annotated video download.
7. **Segmentation Results (`/segmentation`)**: Deep dive into pixel morphometry: binary mask, skeletonization centerline, Euclidean distance transform width, and vector polygon contours.
8. **Historical Analysis (`/historical`)**: Historical defect escalation timeline, delta tracking between survey events, and severity shifts.
9. **AI Assistant (`/ai-assistant`)**: RAG-powered engineering chat interface answering questions from verified database records and ACI/IRC standards without fabrication.
10. **Reports (`/reports`)**: 17-section structured inspection reports with AI narrative summary, HTML modal preview, and print/PDF export.
11. **Model Performance (`/model-performance`)**: Empirical benchmark evaluation: Precision, Recall, F1, mAP@50, mAP@50:95, IoU, Dice coefficient, Confusion Matrix, and Precision-Recall curve.
12. **Settings (`/settings`)**: Inference confidence threshold, stream sampling intervals, system environment info, and Group B14 project team credentials.

---

## 6. Structural Engineering Disclaimer

> **IMPORTANT ADVISORY:** Automated crack detection and severity assessment provided by this system is intended strictly for preliminary inspection assistance and defect triage. Final structural integrity and safety assessments must always be performed and certified by a qualified structural engineer.

