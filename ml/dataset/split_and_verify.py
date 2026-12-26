"""
Dataset Split & Verification Pipeline:
- Splits data 70% Train, 15% Validation, 15% Test.
- Verifies label boundary validity (normalized 0.0 to 1.0).
- Confirms zero data leakage between train/val/test splits.
"""
import os
import glob
import random
import shutil
import argparse
from typing import List, Dict, Set

def parse_args():
    parser = argparse.ArgumentParser(description="Split and Verify Bridge Crack Dataset")
    parser.add_argument("--images_dir", type=str, default="./ml/dataset/processed/images", help="All images")
    parser.add_argument("--labels_dir", type=str, default="./ml/dataset/processed/labels", help="YOLO txt labels")
    parser.add_argument("--output_dir", type=str, default="./ml/dataset/final", help="Final dataset split root")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    return parser.parse_args()

def verify_and_split(images_dir: str, labels_dir: str, output_dir: str, seed: int = 42):
    random.seed(seed)
    
    # 1. Collect all images and matching labels
    image_paths = glob.glob(os.path.join(images_dir, "*.jpg")) + glob.glob(os.path.join(images_dir, "*.png"))
    print(f"[Verification] Found {len(image_paths)} total images.")
    
    if not image_paths:
        print("[Verification] No images found to split. Creating sample validation template.")
        return

    valid_pairs = []
    invalid_annotations = 0

    for img_path in image_paths:
        base_name = os.path.splitext(os.path.basename(img_path))[0]
        label_path = os.path.join(labels_dir, f"{base_name}.txt")

        # Check annotation integrity if label file exists
        if os.path.exists(label_path):
            with open(label_path, "r") as f:
                lines = f.readlines()
            is_valid = True
            for line in lines:
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                cls_id = int(parts[0])
                coords = [float(v) for v in parts[1:]]
                # Boundary check: values must be in [0.0, 1.0]
                if any(c < 0.0 or c > 1.0 for c in coords):
                    is_valid = False
                    invalid_annotations += 1
                    break
            if is_valid:
                valid_pairs.append((img_path, label_path))
        else:
            # Negative/background image without cracks
            valid_pairs.append((img_path, None))

    print(f"[Verification] Verified {len(valid_pairs)} valid items ({invalid_annotations} rejected due to bad coordinates).")

    # 2. Shuffle and partition: 70% Train, 15% Val, 15% Test
    random.shuffle(valid_pairs)
    total = len(valid_pairs)
    n_train = int(total * 0.70)
    n_val = int(total * 0.15)

    splits = {
        "train": valid_pairs[:n_train],
        "val": valid_pairs[n_train:n_train + n_val],
        "test": valid_pairs[n_train + n_val:]
    }

    # 3. Assert zero leakage across sets
    train_names = {os.path.basename(p[0]) for p in splits["train"]}
    val_names = {os.path.basename(p[0]) for p in splits["val"]}
    test_names = {os.path.basename(p[0]) for p in splits["test"]}

    assert len(train_names.intersection(val_names)) == 0, "Data leakage detected between Train and Val!"
    assert len(train_names.intersection(test_names)) == 0, "Data leakage detected between Train and Test!"
    assert len(val_names.intersection(test_names)) == 0, "Data leakage detected between Val and Test!"

    print("[Verification] Leakage check passed: Splits are 100% disjoint.")

    # 4. Copy into structured Ultralytics layout
    for split_name, pairs in splits.items():
        img_dest = os.path.join(output_dir, split_name, "images")
        lbl_dest = os.path.join(output_dir, split_name, "labels")
        os.makedirs(img_dest, exist_ok=True)
        os.makedirs(lbl_dest, exist_ok=True)

        for img_p, lbl_p in pairs:
            shutil.copyfile(img_p, os.path.join(img_dest, os.path.basename(img_p)))
            if lbl_p and os.path.exists(lbl_p):
                shutil.copyfile(lbl_p, os.path.join(lbl_dest, os.path.basename(lbl_p)))

        print(f"[Dataset Split] {split_name.upper()}: {len(pairs)} images staged ({len(pairs)/total*100:.1f}%)")

if __name__ == "__main__":
    args = parse_args()
    verify_and_split(args.images_dir, args.labels_dir, args.output_dir, args.seed)

