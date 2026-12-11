#!/usr/bin/env python3
"""Build a balanced 2,000-image tomato subset and a ZIP archive."""

import argparse
import csv
import random
import shutil
import zipfile
from pathlib import Path

from datasets import load_dataset
from PIL import Image

DATASET_ID = "mohanty/PlantVillage"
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


def readable_label(value, feature):
    if isinstance(value, str):
        return value
    if hasattr(feature, "int2str"):
        return feature.int2str(int(value))
    return str(value)


def canonical_label(value):
    return "".join(char.lower() for char in str(value) if char.isalnum())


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

    print(f"Loading {DATASET_ID} ({CONFIG}); first run downloads the source dataset.", flush=True)
    source = load_dataset(DATASET_ID, CONFIG)
    candidates = {name: [] for name in CLASSES}

    for split_name, split in source.items():
        if "label" in split.column_names:
            feature = split.features["label"]
            raw_labels = [readable_label(value, feature) for value in split["label"]]
        elif "crop" in split.column_names and "disease" in split.column_names:
            raw_labels = [f"{crop}___{disease}" for crop, disease in zip(split["crop"], split["disease"])]
        else:
            sample = repr(split[0])[:2000]
            raise RuntimeError(f"No label or crop/disease columns in {split_name}; features={split.features}; sample={sample}")

        paths = split["image_path"] if "image_path" in split.column_names else [""] * len(split)
        leaf_ids = split["leaf_id"] if "leaf_id" in split.column_names else [""] * len(split)
        for index, raw_label in enumerate(raw_labels):
            label = CLASS_BY_KEY.get(canonical_label(raw_label))
            if label is not None:
                candidates[label].append((split_name, index, paths[index], leaf_ids[index]))

    for label in CLASSES:
        available = len(candidates[label])
        if available < args.per_class:
            raise RuntimeError(f"Class {label} has {available} images; {args.per_class} required")

    images_root = args.output_dir / "images"
    args.output_dir.mkdir(parents=True)
    rows = []
    selected_total = 0

    for label in CLASSES:
        chosen = random.Random(args.seed).sample(candidates[label], args.per_class)
        class_dir = images_root / label.replace(" ", "_")
        class_dir.mkdir(parents=True)
        for split_name, index, source_path, leaf_id in chosen:
            record = source[split_name][index]
            image = record["image"]
            if not isinstance(image, Image.Image):
                raise TypeError(f"Expected a decoded image for {label} at row {index}")
            filename = f"image_{selected_total + 1:04d}.jpg"
            relative_path = Path("images") / class_dir.name / filename
            image.convert("RGB").save(args.output_dir / relative_path, format="JPEG", quality=95)
            _, _, disease = label.partition("___")
            rows.append({
                "image_path": relative_path.as_posix(),
                "label": label,
                "crop": "Tomato",
                "disease": disease,
                "leaf_id": leaf_id,
                "source_split": split_name,
                "source_image_path": source_path,
                "source_dataset": DATASET_ID,
                "license": "CC BY-SA 3.0",
            })
            selected_total += 1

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
