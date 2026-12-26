"""
YOLO11-seg Bridge Crack Segmentation Training Pipeline
Trains pixel-level segmentation mask predictions with polygon boundaries.
"""
import argparse

def parse_args():
    parser = argparse.ArgumentParser(description="Train YOLO11-seg on Bridge Crack Segmentation Dataset")
    parser.add_argument("--data", type=str, default="./ml/configs/bridge_crack_seg.yaml", help="Segmentation YAML file")
    parser.add_argument("--model", type=str, default="yolo11s-seg.pt", help="Pretrained segmentation weights")
    parser.add_argument("--epochs", type=int, default=100, help="Training epochs")
    parser.add_argument("--imgsz", type=int, default=640, help="Input dimension")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--device", type=str, default="0", help="CUDA device or 'cpu'")
    parser.add_argument("--project", type=str, default="./ml/runs/segment", help="Runs directory")
    parser.add_argument("--name", type=str, default="yolo11s_seg_bridge_crack", help="Run name")
    return parser.parse_args()

def train_seg(args):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("[Error] Ultralytics is not installed. Run 'pip install ultralytics' with GPU/network access.")
        return

    print(f"[YOLO11-seg] Starting segmentation model fine-tuning with {args.model}")
    model = YOLO(args.model)

    results = model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        project=args.project,
        name=args.name,
        patience=25,
        save=True,
        mask_ratio=4,
        overlap_mask=True
    )

    print("[YOLO11-seg] Validation evaluation:")
    metrics = model.val()
    print(f"Mask mAP@50: {metrics.seg.map50:.4f}")
    print(f"Mask mAP@50-95: {metrics.seg.map:.4f}")

if __name__ == "__main__":
    train_seg(parse_args())

