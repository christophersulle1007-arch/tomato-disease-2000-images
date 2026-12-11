# Tomato Disease 2,000-Image Dataset

A reproducible builder for a balanced subset of the PlantVillage tomato-leaf dataset: **2,000 images total**, with 200 images from each of 10 tomato classes, plus `metadata.csv`.

## Download

After the GitHub Actions workflow completes, download `tomato-disease-2000.zip` from the repository's [Releases](https://github.com/christophersulle1007-arch/tomato-disease-2000-images/releases) page. The archive contains `images/`, a 2,000-row `metadata.csv`, and a dataset README.

To build it yourself instead, go to **Actions → Build tomato image archive → Run workflow**. The first run reads the PlantVillage image index from Hugging Face and downloads the 2,000 selected source images from GitHub.

## What's included

- 2,000 original color leaf images, balanced across: bacterial spot, early blight, late blight, leaf mold, Septoria leaf spot, spider mites, target spot, yellow leaf curl virus, mosaic virus, and healthy.
- `metadata.csv`: relative image path, class, crop, disease, source split, source path, source dataset, and license.
- A deterministic sample (seed `42`); images retain the source split as metadata.

## Source and attribution

Subset of [PlantVillage](https://huggingface.co/datasets/mohanty/PlantVillage), color images from [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset), by Sharada P. Mohanty, David P. Hughes, and Marcel Salathé. The upstream dataset is marked **CC BY-SA 3.0**. This subset and its metadata are distributed under the same license. Please attribute the source and cite:

> Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). Using deep learning for image-based plant disease detection. *Frontiers in Plant Science*, 7, 1419. https://doi.org/10.3389/fpls.2016.01419

This research dataset shows controlled-condition leaf images and is not a substitute for field diagnosis.
