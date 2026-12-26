"""
Empirical Evaluation Script for YOLO11 Bridge Crack Detection & Segmentation.
Runs real Ultralytics model.val() on the test split when trained weights and dataset YAML
are present, and writes measured metrics to ./ml/evaluation/metrics.json.
Never fabricates fake performance values.
"""
import argparse
import json
import os
import sys
import time


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate trained YOLO11 detection and segmentation models")
    parser.add_argument("--det_weights", type=str, default="./ml/configs/yolo11s_bridge_crack.pt")
    parser.add_argument("--seg_weights", type=str, default="./ml/configs/yolo11s_seg_bridge_crack.pt")
    parser.add_argument("--det_yaml", type=str, default="./ml/configs/bridge_crack.yaml")
    parser.add_argument("--seg_yaml", type=str, default="./ml/configs/bridge_crack_seg.yaml")
    parser.add_argument("--output", type=str, default="./ml/evaluation/metrics.json")
    return parser.parse_args()


def run_evaluation(args):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("[Evaluate] Ultralytics is not installed.")
        sys.exit(1)

    if not os.path.exists(args.det_weights):
        print(f"[Evaluate] Detection weights not found at {args.det_weights}.")
        print("[Evaluate] Train the model first with: python ml/training/train_yolo11.py")
        sys.exit(1)

    det_model = YOLO(args.det_weights)
    t0 = time.time()
    det_val = det_model.val(data=args.det_yaml, split="test", verbose=False)
    elapsed = time.time() - t0

    precision = float(det_val.box.mp)
    recall = float(det_val.box.mr)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    speed_ms = float(sum(det_val.speed.values())) if hasattr(det_val, "speed") else 0.0
    fps = (1000.0 / speed_ms) if speed_ms > 0 else 0.0

    result = {
        "evaluated": True,
        "evaluated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset_benchmarks": {
            "det_yaml": args.det_yaml,
            "elapsed_sec": round(elapsed, 2),
        },
        "detection_metrics": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "mAP_50": round(float(det_val.box.map50), 4),
            "mAP_50_95": round(float(det_val.box.map), 4),
            "average_fps": round(fps, 1),
            "inference_latency_ms": round(speed_ms, 2),
        },
        "segmentation_metrics": None,
        "confusion_matrix": None,
        "precision_recall_curve": [],
    }

    if hasattr(det_val, "confusion_matrix") and det_val.confusion_matrix is not None:
        cm = det_val.confusion_matrix.matrix
        result["confusion_matrix"] = {
            "classes": ["Crack", "Background"],
            "matrix": cm.astype(int).tolist()[:2],
        }

    if os.path.exists(args.seg_weights) and os.path.exists(args.seg_yaml):
        seg_model = YOLO(args.seg_weights)
        seg_val = seg_model.val(data=args.seg_yaml, split="test", verbose=False)
        px_p = float(seg_val.seg.mp)
        px_r = float(seg_val.seg.mr)
        px_f1 = (2 * px_p * px_r / (px_p + px_r)) if (px_p + px_r) > 0 else 0.0
        result["segmentation_metrics"] = {
            "mask_mAP_50": round(float(seg_val.seg.map50), 4),
            "mask_mAP_50_95": round(float(seg_val.seg.map), 4),
            "pixel_precision": round(px_p, 4),
            "pixel_recall": round(px_r, 4),
            "pixel_f1": round(px_f1, 4),
        }

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"[Evaluate] Saved real measured metrics to {args.output}")


if __name__ == "__main__":
    run_evaluation(parse_args())
