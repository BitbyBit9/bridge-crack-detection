import cv2
import numpy as np
import os
import time
from typing import List, Dict, Any
from app.core.config import settings


class YOLO11CrackDetector:
    """
    Crack Detection Engine supporting Ultralytics YOLO11 weights with GPU/CPU
    fallback, plus a deterministic OpenCV multi-scale Black-Hat morphological
    detector when trained YOLO11 weights are not yet present.
    """

    def __init__(self, weights_path: str = settings.MODEL_WEIGHTS_PATH):
        self.weights_path = weights_path
        self.model = None
        self.model_type = "opencv-morphological"
        self.device = self._detect_device()
        self.total_inferences = 0
        self.last_latency_ms = 0.0
        self._load_model()

    def _detect_device(self) -> str:
        try:
            import torch
            return "cuda:0" if torch.cuda.is_available() else "cpu"
        except Exception:
            return "cpu"

    def _load_model(self):
        try:
            from ultralytics import YOLO
            if os.path.exists(self.weights_path):
                self.model = YOLO(self.weights_path)
                self.model_type = "yolo11"
                print(f"[Detector] Loaded YOLO11 weights from {self.weights_path} on {self.device}")
            else:
                print(f"[Detector] YOLO11 weights not found at {self.weights_path}. Using OpenCV morphological fallback on {self.device}.")
        except Exception as e:
            print(f"[Detector] Ultralytics YOLO11 unavailable ({e}). Using OpenCV morphological fallback.")

    def detect(
        self,
        image: np.ndarray,
        conf_threshold: float = settings.DEFAULT_CONFIDENCE_THRESHOLD,
        iou_threshold: float = settings.DEFAULT_IOU_THRESHOLD
    ) -> List[Dict[str, Any]]:
        """Detect cracks in an image and return bounding boxes and confidence scores."""
        t0 = time.time()
        detections: List[Dict[str, Any]] = []

        if self.model_type == "yolo11" and self.model is not None:
            try:
                results = self.model.predict(
                    source=image,
                    conf=conf_threshold,
                    iou=iou_threshold,
                    device=self.device,
                    verbose=False
                )
                for i, r in enumerate(results):
                    for j, box in enumerate(r.boxes):
                        xyxy = box.xyxy[0].tolist()
                        conf = float(box.conf[0])
                        detections.append({
                            "crack_id": f"CRACK-Y11-{i + 1}-{j + 1:02d}",
                            "confidence": round(conf, 3),
                            "bbox": [round(c, 1) for c in xyxy],
                            "class_id": int(box.cls[0]) if box.cls is not None else 0,
                            "class_name": "crack"
                        })
                self.total_inferences += 1
                self.last_latency_ms = round((time.time() - t0) * 1000, 1)
                return detections
            except Exception as e:
                print(f"[Detector] YOLO11 inference error: {e}. Falling back to morphological detection.")

        detections = self._detect_morphological(image, conf_threshold)
        self.total_inferences += 1
        self.last_latency_ms = round((time.time() - t0) * 1000, 1)
        return detections

    def _detect_morphological(self, image: np.ndarray, conf_threshold: float) -> List[Dict[str, Any]]:
        height, width = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        smooth = cv2.bilateralFilter(gray, 7, 50, 50)
        kernel_sizes = [9, 15, 21]
        blackhat_combined = np.zeros_like(gray)
        for k in kernel_sizes:
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
            bh = cv2.morphologyEx(smooth, cv2.MORPH_BLACKHAT, kernel)
            blackhat_combined = cv2.max(blackhat_combined, bh)

        thresh = cv2.adaptiveThreshold(
            blackhat_combined,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            15,
            -2
        )

        clean_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        thresh_clean = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, clean_kernel)

        line_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        thresh_connected = cv2.morphologyEx(thresh_clean, cv2.MORPH_CLOSE, line_kernel)

        contours, _ = cv2.findContours(thresh_connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detections = []
        crack_idx = 1
        min_area = max(50, int((height * width) * 0.0001))
        contours = sorted(contours, key=cv2.contourArea, reverse=True)

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area:
                continue

            x, y, w, h = cv2.boundingRect(cnt)
            pad_x = int(w * 0.1) + 4
            pad_y = int(h * 0.1) + 4
            x1 = max(0, x - pad_x)
            y1 = max(0, y - pad_y)
            x2 = min(width, x + w + pad_x)
            y2 = min(height, y + h + pad_y)

            perimeter = cv2.arcLength(cnt, True)
            if area == 0:
                continue
            circularity = (4 * np.pi * area) / (perimeter * perimeter + 1e-6)
            elongation = max(w / (h + 1e-6), h / (w + 1e-6))

            crack_score = min(0.98, max(0.40, 0.90 - circularity + (min(elongation, 10.0) * 0.01)))

            if crack_score >= conf_threshold:
                detections.append({
                    "crack_id": f"CRACK-{crack_idx:03d}",
                    "confidence": round(float(crack_score), 3),
                    "bbox": [float(x1), float(y1), float(x2), float(y2)],
                    "class_id": 0,
                    "class_name": "crack"
                })
                crack_idx += 1
                if crack_idx > 15:
                    break

        if not detections and np.mean(blackhat_combined) > 5.0:
            _, max_val, _, max_loc = cv2.minMaxLoc(blackhat_combined)
            if max_val > 40:
                cx, cy = max_loc
                w_roi = int(width * 0.3)
                h_roi = int(height * 0.3)
                x1 = max(0, cx - w_roi // 2)
                y1 = max(0, cy - h_roi // 2)
                x2 = min(width, x1 + w_roi)
                y2 = min(height, y1 + h_roi)
                detections.append({
                    "crack_id": "CRACK-001",
                    "confidence": 0.65,
                    "bbox": [float(x1), float(y1), float(x2), float(y2)],
                    "class_id": 0,
                    "class_name": "crack"
                })

        return detections

    def draw_detections(self, image: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
        """Draw engineering bounding boxes and confidence labels."""
        annotated = image.copy()
        for det in detections:
            x1, y1, x2, y2 = [int(v) for v in det["bbox"]]
            conf = det["confidence"]
            label = f"{det['crack_id']} ({conf:.2f})"

            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 140, 255), 2)
            corner_len = min(15, (x2 - x1) // 4, (y2 - y1) // 4)
            cv2.line(annotated, (x1, y1), (x1 + corner_len, y1), (0, 70, 255), 3)
            cv2.line(annotated, (x1, y1), (x1, y1 + corner_len), (0, 70, 255), 3)
            cv2.line(annotated, (x2, y2), (x2 - corner_len, y2), (0, 70, 255), 3)
            cv2.line(annotated, (x2, y2), (x2, y2 - corner_len), (0, 70, 255), 3)

            (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated, (x1, max(0, y1 - 22)), (x1 + w + 10, max(0, y1)), (0, 140, 255), -1)
            cv2.putText(annotated, label, (x1 + 5, max(14, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

        return annotated


detector = YOLO11CrackDetector()
