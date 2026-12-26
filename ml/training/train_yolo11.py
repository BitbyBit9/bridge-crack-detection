"""
YOLO11 Crack Detection Model Training Pipeline
Performs transfer learning from pretrained yolo11s.pt on bridge inspection dataset.
"""
import argparse
import os

def parse_args():
    parser = argparse.ArgumentParser(description="Train YOLO11 on Bridge Crack Dataset")
    parser.add_argument("--data", type=str, default="./ml/configs/bridge_crack.yaml", help="Dataset YAML file")
    parser.add_argument("--model", type=str, default="yolo11s.pt", help="Base pretrained weights")
    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=640, help="Image resolution for training")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--device", type=str, default="0", help="CUDA device index or 'cpu'")
    parser.add_argument("--project", type=str, default="./ml/runs/detect", help="Output directory")
    parser.add_argument("--name", type=str, default="yolo11s_bridge_crack", help="Run identifier")
    return parser.parse_args()

def train(args):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("[Error] Ultralytics is not installed. Run 'pip install ultralytics' with GPU/network access.")
        return

    print(f"[YOLO11 Train] Initializing transfer learning using {args.model} on {args.data}")
    model = YOLO(args.model)

    results = model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        project=args.project,
        name=args.name,
        patience=20,
        save=True,
        augment=True,
        mosaic=1.0,
        mixup=0.1,
        flipud=0.5,
        fliplr=0.5,
        degrees=10.0
    )

    print("[YOLO11 Train] Training complete. Evaluating best checkpoint on validation split:")
    metrics = model.val()
    print(f"mAP@50: {metrics.box.map50:.4f}")
    print(f"mAP@50-95: {metrics.box.map:.4f}")

if __name__ == "__main__":
    train(parse_args())

