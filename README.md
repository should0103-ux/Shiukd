# Full Blender CPU Setup

This repository starts from a clean slate. It does not use Kaggle or require a GPU.

## What this does

The GitHub Actions workflow `.github/workflows/install-blender.yml` runs on a GitHub-hosted Ubuntu CPU runner. It downloads the official Blender 5.2.0 Linux x64 release, verifies that Blender starts in background mode, runs a small Python API check, and uploads the original full Blender archive plus verification logs as workflow artifacts.

## Start the installation

1. Open the repository's **Actions** tab.
2. Select **Full Blender CPU install**.
3. Press **Run workflow** and confirm.
4. When the run finishes, open it and download the **blender-linux-x64** artifact.

## Important

- This installs the full Linux desktop build, including modeling, animation, EEVEE, Cycles, and Python API. It does not use a GPU; rendering runs on CPU.
- GitHub-hosted runners are temporary. The workflow artifact preserves the downloaded installer archive, not a permanently running Blender computer.
- The Linux build will not run natively on Android. To use the GUI, you need a compatible Linux/Windows/macOS computer. Android can manage the repository and download files, but cannot run this Linux desktop build as a normal Android app.
- Blender 5.2.0 is the pinned target. The workflow fails clearly if the official release URL is unavailable.


## Image-to-3D animation pipeline

A Google Colab T4 pipeline is available in [`run.ipynb`](run.ipynb). It uses `app.py`, `requirements.txt`, `scripts/package_glb.py`, and [`openapi_schema.json`](openapi_schema.json) to generate a GLB from an image URL. See [`README_PIPELINE.md`](README_PIPELINE.md) for the beginner-friendly setup and limitations. Store ngrok credentials only in Colab Secrets; never commit them.
