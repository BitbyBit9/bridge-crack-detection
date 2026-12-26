import json
import os
from fastapi import APIRouter, Depends
from app.detection.detector import detector
from app.segmentation.segmenter import segmenter
from app.rag.assistant import rag_assistant
from app.core.config import settings, load_runtime_config, save_runtime_config
from app.schemas.schemas import RuntimeConfigOut, RuntimeConfigUpdate
from app.api.auth import get_current_user
from app.models.models import User

router = APIRouter(prefix="/model", tags=["Model Performance & Status"])


@router.get("/status")
def get_model_status(current_user: User = Depends(get_current_user)):
    cfg = load_runtime_config()
    det_weights_present = os.path.exists(settings.MODEL_WEIGHTS_PATH)
    seg_weights_present = os.path.exists(settings.SEG_WEIGHTS_PATH)
    return {
        "detection_model": "YOLO11s-BridgeCrack" if det_weights_present else "OpenCV Morphological Crack Detector (Fallback)",
        "segmentation_model": "YOLO11s-Seg-BridgeCrack" if seg_weights_present else "OpenCV Mask + Skeleton + Distance Transform",
        "detector_backend": detector.model_type,
        "segmenter_backend": segmenter.model_type,
        "weights_configured": settings.MODEL_WEIGHTS_PATH,
        "det_weights_present": det_weights_present,
        "seg_weights_present": seg_weights_present,
        "device": detector.device,
        "total_inferences_this_session": detector.total_inferences,
        "last_inference_latency_ms": detector.last_latency_ms,
        "rag_vector_backend": rag_assistant.qdrant_mode,
        "rag_llm_configured": rag_assistant.genai_client is not None,
        "default_confidence_threshold": cfg["default_confidence_threshold"],
        "default_iou_threshold": cfg["default_iou_threshold"],
        "ready": True,
    }


@router.get("/metrics")
def get_model_metrics(current_user: User = Depends(get_current_user)):
    """
    Returns actual measured evaluation metrics from ml/evaluation/metrics.json if
    the evaluation script has been run on a real test dataset. Never invents fake numbers.
    """
    if os.path.exists(settings.EVALUATION_METRICS_PATH):
        try:
            with open(settings.EVALUATION_METRICS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                data["evaluated"] = True
                return data
        except Exception:
            pass

    return {
        "evaluated": False,
        "message": (
            "No empirical evaluation run found at ml/evaluation/metrics.json. "
            "Train YOLO11 / YOLO11-seg on your annotated dataset and run "
            "'python ml/evaluation/evaluate_models.py' to populate actual measured metrics."
        ),
        "weights_present": os.path.exists(settings.MODEL_WEIGHTS_PATH),
        "runtime_telemetry": {
            "detector_backend": detector.model_type,
            "segmenter_backend": segmenter.model_type,
            "device": detector.device,
            "total_inferences_session": detector.total_inferences,
            "last_latency_ms": detector.last_latency_ms,
        },
        "dataset_benchmarks": None,
        "detection_metrics": None,
        "segmentation_metrics": None,
        "confusion_matrix": None,
        "precision_recall_curve": [],
    }


@router.get("/config", response_model=RuntimeConfigOut)
def get_runtime_config(current_user: User = Depends(get_current_user)):
    return load_runtime_config()


@router.put("/config", response_model=RuntimeConfigOut)
def update_runtime_config(
    cfg_in: RuntimeConfigUpdate,
    current_user: User = Depends(get_current_user)
):
    return save_runtime_config(cfg_in.dict(exclude_unset=True))
