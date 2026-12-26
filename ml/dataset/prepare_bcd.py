"""
Dataset Preparation: Bridge Crack Dataset (BCD)
Xu et al., 'Automatic Bridge Crack Detection Using a Convolutional Neural Network', Applied Sciences, 2019.
2,068 original 1024x1024 images, cropped to 512x512 patches (6,069 retained: 4,058 crack, 2,011 background).
"""
import os
import glob
import cv2
import argparse
from typing import List, Tuple

def parse_args():
    parser = argparse.ArgumentParser(description="Process Bridge Crack Dataset (BCD)")
    parser.add_argument("--source_dir", type=str, default="./ml/dataset/raw_bcd", help="Directory containing raw BCD images")
    parser.add_argument("--output_dir", type=str, default="./ml/dataset/processed/bcd", help="Output directory")
    parser.add_argument("--crop_size", type=int, default=512, help="Patch size for cropping")
    return parser.parse_args()

def process_bcd_images(source_dir: str, output_dir: str, crop_size: int = 512):
    os.makedirs(os.path.join(output_dir, "images"), exist_ok=True)
    os.makedirs(os.path.join(output_dir, "labels"), exist_ok=True)

    image_paths = glob.glob(os.path.join(source_dir, "**", "*.jpg"), recursive=True) + \
                  glob.glob(os.path.join(source_dir, "**", "*.png"), recursive=True)

    print(f"[BCD] Found {len(image_paths)} raw images in {source_dir}")
    if not image_paths:
        print("[BCD] No raw images found. Creating directory template and instructions.")
        with open(os.path.join(output_dir, "README.md"), "w") as f:
            f.write("# BCD Raw Data Placement\nPlace raw 1024x1024 UAV bridge images in this directory.")
        return

    processed_count = 0
    for img_path in image_paths:
        img = cv2.imread(img_path)
        if img is None:
            continue
        h, w = img.shape[:2]
        base_name = os.path.splitext(os.path.basename(img_path))[0]

        # Crop into 512x512 non-overlapping tiles
        tile_idx = 0
        for y in range(0, h - crop_size + 1, crop_size):
            for x in range(0, w - crop_size + 1, crop_size):
                patch = img[y:y+crop_size, x:x+crop_size]
                out_name = f"{base_name}_patch_{tile_idx:02d}.jpg"
                cv2.imwrite(os.path.join(output_dir, "images", out_name), patch)
                tile_idx += 1
                processed_count += 1

    print(f"[BCD] Generated {processed_count} cropped patches into {output_dir}")

if __name__ == "__main__":
    args = parse_args()
    process_bcd_images(args.source_dir, args.output_dir, args.crop_size)

