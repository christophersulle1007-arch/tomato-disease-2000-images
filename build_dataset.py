#!/usr/bin/env python3
"""Build a balanced 2,000-image tomato subset and a ZIP archive."""

import argparse
import csv
import random
import shutil
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import requests
from datasets import load_dataset
from PIL import Image
from io import BytesIO

DATASET_ID = "mohanty/PlantVillage"
SOURCE_REPOSITORY = "spMohanty/PlantVillage-Dataset"
SOURCE_COMMIT = "7f7ecc7e1eaca78107e3affe7cb5abd9427e139a"
CONFIG = "default"
PER_CLASS = 200
SEED = 42
CLASSES = [
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
]
CLASS_BY_KEY = {"".join(c.lower() for c in label if c.isalnum()): label for label in CLASSES}


def canonical_label(value):
    return "".join(char.lower() for char in str(value) if char.isalnum())


def fetch_image(source_path, destination):
    url = (
        f"https://raw.githubusercontent.com/{SOURCE_REPOSITORY}/{SOURCE_COMMIT}/"
        f"{quote(source_path, safe='/')}"
    )
    response = requests.get(url, timeout=(15, 60))
    response.raise_for_status()
    image_bytes = response.content
    with Image.open(BytesIO(image_bytes)) as image:
        image.verify()
    destination.write_bytes(image_bytes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("tomato-disease-dataset"))
    parser.add_argument("--per-class", type=int, default=PER_CLASS)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.per_class <= 0:
        raise ValueError("--per-class must be greater than zero")
    if args.output_dir.exists():
        raise FileExistsError(f"Output directory already exists: {args.output_dir}")

    print(f"Loading image paths from {DATASET_ID} ({CONFIG}).", flush=True)
    source = load_dataset(DATASET_ID, CONFIG)
    candidates = {name: [] for name in CLASSES}

    for split_name, split in source.items():
        if "text" not in split.column_names:
            raise RuntimeError(f"Expected a text path column in {split_name}; found {split.column_names}")
        for index, source_path in enumerate(split["text"]):
            parts = str(source_path).split("/")
            if len(parts) < 4 or parts[:2] != ["raw", "color"]:
                continue
            label = CLASS_BY_KEY.get(canonical_label(parts[2]))
            if label is not None:
                candidates[label].append((split_name, index, str(source_path)))

    for label in CLASSES:
        available = len(candidates[label])
        if available < args.per_class:
            raise RuntimeError(f"Class {label} has {available} color images; {args.per_class} required")

    images_root = args.output_dir / "images"
    args.output_dir.mkdir(parents=True)
    rows = []
    downloads = []
    selected_total = 0

    for label in CLASSES:
        chosen = random.Random(args.seed).sample(candidates[label], args.per_class)
        class_dir = images_root / label.replace(" ", "_")
        class_dir.mkdir(parents=True)
        for split_name, _, source_path in chosen:
            filename = f"image_{selected_total + 1:04d}{Path(source_path).suffix.lower()}"
            relative_path = Path("images") / class_dir.name / filename
            destination = args.output_dir / relative_path
            downloads.append((source_path, destination))
            _, _, disease = label.partition("___")
            rows.append({
                "image_path": relative_path.as_posix(),
                "label": label,
                "crop": "Tomato",
                "disease": disease,
                "source_split": split_name,
                "source_image_path": source_path,
                "source_dataset": f"{SOURCE_REPOSITORY}@{SOURCE_COMMIT}",
                "license": "CC BY-SA 3.0",
            })
            selected_total += 1

    print(f"Downloading {len(downloads)} original images.", flush=True)
    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(fetch_image, source_path, destination) for source_path, destination in downloads]
        for future in futures:
            future.result()

    manifest_path = args.output_dir / "metadata.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    shutil.copyfile(Path(__file__).with_name("DATASET_README.md"), args.output_dir / "README.md")

    expected_total = args.per_class * len(CLASSES)
    if selected_total != expected_total:
        raise RuntimeError(f"Expected {expected_total} images, wrote {selected_total}")
    archive_path = Path("tomato-disease-2000.zip")
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for path in sorted(args.output_dir.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(args.output_dir.parent))
    print(f"Created {selected_total} images, {len(rows)} metadata rows: {archive_path}", flush=True)


if __name__ == "__main__":
    main()
