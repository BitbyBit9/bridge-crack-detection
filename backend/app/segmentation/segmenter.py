import cv2
import numpy as np
import os
from typing import Dict, Any, List, Tuple
from app.core.config import settings


class CrackSegmenter:
    """
    Pixel-Level Crack Segmentation & Morphometry Engine:
    - Uses YOLO11-seg weights when available
    - Falls back to localized Otsu + Black-Hat mask extraction
    - Computes pixel area, medial-axis skeleton length, and Euclidean width
    """

    def __init__(self, weights_path: str = settings.SEG_WEIGHTS_PATH):
        self.weights_path = weights_path
        self.model = None
        self.model_type = "opencv-mask-morphometry"
        self.device = self._detect_device()
        self._load_seg_model()

    def _detect_device(self) -> str:
        try:
            import torch
            return "cuda:0" if torch.cuda.is_available() else "cpu"
        except Exception:
            return "cpu"

    def _load_seg_model(self):
        try:
            from ultralytics import YOLO
            if os.path.exists(self.weights_path):
                self.model = YOLO(self.weights_path)
                self.model_type = "yolo11-seg"
                print(f"[Segmenter] Loaded YOLO11-seg weights from {self.weights_path} on {self.device}")
            else:
                print(f"[Segmenter] YOLO11-seg weights not found at {self.weights_path}. Using OpenCV mask processing.")
        except Exception as e:
            print(f"[Segmenter] Ultralytics YOLO11-seg unavailable ({e}). Using OpenCV mask processing.")

    def segment_detection(self, image: np.ndarray, bbox: List[float]) -> Dict[str, Any]:
        """Produce pixel-level segmentation mask and crack geometry for a bounding box."""
        height, width = image.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in bbox]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(width, x2), min(height, y2)

        roi = image[y1:y2, x1:x2]
        if roi.size == 0:
            return {
                "mask": np.zeros((height, width), dtype=np.uint8),
                "roi_mask": np.zeros((1, 1), dtype=np.uint8),
                "pixel_area": 0.0,
                "pixel_length": 0.0,
                "pixel_width": 0.0,
                "polygons": [],
            }

        bin_roi = None
        if self.model_type == "yolo11-seg" and self.model is not None:
            try:
                results = self.model.predict(source=roi, device=self.device, verbose=False)
                if results and results[0].masks is not None and len(results[0].masks.data) > 0:
                    combined_roi = np.zeros((roi.shape[0], roi.shape[1]), dtype=np.uint8)
                    for m_tensor in results[0].masks.data:
                        m_np = (m_tensor.cpu().numpy() > 0.5).astype(np.uint8) * 255
                        m_resized = cv2.resize(m_np, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_NEAREST)
                        combined_roi = cv2.bitwise_or(combined_roi, m_resized)
                    bin_roi = combined_roi
            except Exception as e:
                print(f"[Segmenter] YOLO11-seg inference error ({e}), falling back to OpenCV mask.")

        if bin_roi is None:
            gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if len(roi.shape) == 3 else roi
            smooth_roi = cv2.GaussianBlur(gray_roi, (5, 5), 0)
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
            blackhat = cv2.morphologyEx(smooth_roi, cv2.MORPH_BLACKHAT, kernel)
            _, bin_roi = cv2.threshold(blackhat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            clean_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            bin_roi = cv2.morphologyEx(bin_roi, cv2.MORPH_OPEN, clean_kernel)

        full_mask = np.zeros((height, width), dtype=np.uint8)
        full_mask[y1:y2, x1:x2] = bin_roi

        pixel_area = float(np.sum(bin_roi > 0))
        skeleton = self._skeletonize(bin_roi)
        pixel_length = float(np.sum(skeleton > 0))

        if pixel_area > 0:
            dist_transform = cv2.distanceTransform(bin_roi, cv2.DIST_L2, 5)
            pixel_width = float(np.max(dist_transform) * 2.0)
        else:
            pixel_width = 0.0

        contours, _ = cv2.findContours(bin_roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        polygons = []
        for cnt in contours:
            if cv2.contourArea(cnt) < 10:
                continue
            epsilon = 0.005 * cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, epsilon, True)
            pts = [[float(pt[0][0] + x1), float(pt[0][1] + y1)] for pt in approx]
            if len(pts) >= 3:
                polygons.append(pts)

        return {
            "mask": full_mask,
            "roi_mask": bin_roi,
            "pixel_area": round(pixel_area, 1),
            "pixel_length": round(pixel_length, 1),
            "pixel_width": round(pixel_width, 2),
            "polygons": polygons,
        }

    def _skeletonize(self, img: np.ndarray) -> np.ndarray:
        size = np.size(img)
        skel = np.zeros(img.shape, np.uint8)
        _, element = cv2.threshold(img, 127, 255, 0)
        kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
        curr = element.copy()
        iters = 0
        while iters < 256:
            eroded = cv2.erode(curr, kernel)
            temp = cv2.dilate(eroded, kernel)
            temp = cv2.subtract(curr, temp)
            skel = cv2.bitwise_or(skel, temp)
            curr = eroded.copy()
            if size - cv2.countNonZero(curr) == size:
                break
            iters += 1
        return skel

    def overlay_segmentation(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        color: Tuple[int, int, int] = (0, 230, 255),
        alpha: float = 0.45
    ) -> np.ndarray:
        overlay = image.copy()
        mask_bool = mask > 0
        if not np.any(mask_bool):
            return overlay
        colored_mask = np.zeros_like(image, dtype=np.uint8)
        colored_mask[mask_bool] = color
        cv2.addWeighted(colored_mask, alpha, overlay, 1 - alpha, 0, overlay)
        edges = cv2.Canny(mask, 100, 200)
        overlay[edges > 0] = (255, 255, 255)
        return overlay


segmenter = CrackSegmenter()
