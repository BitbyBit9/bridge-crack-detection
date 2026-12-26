"""
Dataset Preparation: SDNET2018 Bridge Deck Subset
SDNET2018 contains 56,092 images (256x256). Bridge Deck subset contains 13,620 images:
- 2,025 cracked (CD)
- 11,595 non-cracked (UD)
"""
import os
import glob
import shutil
import argparse

def parse_args():
    parser = argparse.ArgumentParser(description="Prepare SDNET2018 Bridge Deck Subset")
    parser.add_argument("--source_dir", type=str, default="./ml/dataset/raw_sdnet2018", help="Raw SDNET2018 directory")
    parser.add_argument("--output_dir", type=str, default="./ml/dataset/processed/sdnet", help="Processed destination")
    return parser.parse_args()

def process_sdnet(source_dir: str, output_dir: str):
    deck_cracked = os.path.join(source_dir, "D", "CD")
    deck_uncracked = os.path.join(source_dir, "D", "UD")

    out_images = os.path.join(output_dir, "images")
    out_labels = os.path.join(output_dir, "labels")
    os.makedirs(out_images, exist_ok=True)
    os.makedirs(out_labels, exist_ok=True)

    cracked_imgs = glob.glob(os.path.join(deck_cracked, "*.jpg"))
    uncracked_imgs = glob.glob(os.path.join(deck_uncracked, "*.jpg"))

    print(f"[SDNET2018] Found {len(cracked_imgs)} cracked and {len(uncracked_imgs)} uncracked bridge deck images.")
    if not cracked_imgs and not uncracked_imgs:
        print("[SDNET2018] Raw files not found at expected path. Documenting structure.")
        with open(os.path.join(output_dir, "README.md"), "w") as f:
            f.write("# SDNET2018 Bridge Deck Subset\nPlace D/CD (cracked) and D/UD (uncracked) images here.")
        return

    # Process and organize with manifest
    for p in cracked_imgs:
        fname = "sdnet_deck_crack_" + os.path.basename(p)
        shutil.copyfile(p, os.path.join(out_images, fname))
    for p in uncracked_imgs[:len(cracked_imgs)]: # Balanced ratio
        fname = "sdnet_deck_bg_" + os.path.basename(p)
        shutil.copyfile(p, os.path.join(out_images, fname))

    print(f"[SDNET2018] Successfully staged balanced subset to {output_dir}")

if __name__ == "__main__":
    args = parse_args()
    process_sdnet(args.source_dir, args.output_dir)

