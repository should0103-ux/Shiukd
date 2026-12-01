import os, uuid, socket, ipaddress, subprocess, tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
from io import BytesIO

import requests
import torch
from PIL import Image
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, HttpUrl
from rembg import remove, new_session

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
WORK = ROOT / "work"
STATIC.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)
TRIPOSR_DIR = Path(os.getenv("TRIPOSR_DIR", ROOT / "TripoSR"))
BLENDER = os.getenv("BLENDER_BIN", "blender")
MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", str(20 * 1024 * 1024)))
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

app = FastAPI(
    title="Image-to-3D Animation API",
    version="1.0.0",
    description="Generate a 3D GLB from one image with TripoSR, then package it with a Blender root rig and simple looping animation."
)
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
_rembg_session = None
_tsr_model = None

class GenerateRequest(BaseModel):
    image_url: HttpUrl
    animation_type: str = Field(default="walk", pattern="^(walk|idle|turntable|none)$")

def _public_ip_check(hostname: str):
    try:
        infos = socket.getaddrinfo(hostname, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if not ip.is_global:
                raise ValueError("Private or local network URLs are not allowed.")
    except socket.gaierror as exc:
        raise ValueError("Could not resolve image host.") from exc

def _download_image(url: str, destination: Path):
    parsed = urlparse(url)
    if parsed.scheme != "https" and parsed.scheme != "http":
        raise ValueError("image_url must use HTTP or HTTPS.")
    if not parsed.hostname:
        raise ValueError("Invalid image_url.")
    _public_ip_check(parsed.hostname)
    with requests.get(url, stream=True, timeout=(10, 45), allow_redirects=False) as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if not content_type.startswith("image/"):
            raise ValueError("The URL must return an image.")
        length = int(response.headers.get("content-length", "0") or 0)
        if length > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds the 20 MB upload limit.")
        total = 0
        with destination.open("wb") as out:
            for chunk in response.iter_content(1024 * 128):
                total += len(chunk)
                if total > MAX_IMAGE_BYTES:
                    raise ValueError("Image exceeds the 20 MB upload limit.")
                out.write(chunk)
    with Image.open(destination) as im:
        im.verify()

def _load_tsr():
    global _tsr_model
    if _tsr_model is not None:
        return _tsr_model
    if not TRIPOSR_DIR.exists():
        raise RuntimeError("TripoSR source is missing. Run the provided Colab notebook setup first.")
    import sys
    sys.path.insert(0, str(TRIPOSR_DIR))
    from tsr.system import TSR
    _tsr_model = TSR.from_pretrained(
        "stabilityai/TripoSR",
        config_name="config.yaml",
        weight_name="model.ckpt"
    )
    _tsr_model.to(DEVICE)
    _tsr_model.renderer.set_chunk_size(8192)
    return _tsr_model

def _make_mesh(image_path: Path, obj_path: Path):
    global _rembg_session
    if _rembg_session is None:
        _rembg_session = new_session("u2net")
    with Image.open(image_path) as source:
        rgba = remove(source.convert("RGBA"), session=_rembg_session)
        rgba = rgba.convert("RGBA")
        rgba.thumbnail((1024, 1024))
        # TripoSR's recommended foreground framing.
        from tsr.utils import resize_foreground
        rgba = resize_foreground(rgba, 0.85)
        model = _load_tsr()
        with torch.inference_mode():
            scene_codes = model([rgba], device=DEVICE)
            meshes = model.extract_mesh(scene_codes, resolution=256)
        if not meshes:
            raise RuntimeError("TripoSR did not return a mesh.")
        meshes[0].export(str(obj_path))
        if DEVICE == "cuda":
            torch.cuda.empty_cache()

def _blender_package(obj_path: Path, glb_path: Path, animation_type: str):
    script = ROOT / "scripts" / "package_glb.py"
    if not script.exists():
        raise RuntimeError("Blender packaging script is missing.")
    cmd = [
        BLENDER, "--background", "--factory-startup",
        "--python", str(script), "--",
        "--input", str(obj_path), "--output", str(glb_path),
        "--animation", animation_type
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0 or not glb_path.exists():
        detail = (result.stderr or result.stdout)[-4000:]
        raise RuntimeError("Blender GLB packaging failed: " + detail)

@app.get("/health")
def health():
    return {"status": "ok", "device": DEVICE, "cuda_available": torch.cuda.is_available()}

@app.post("/generate")
def generate(payload: GenerateRequest):
    job_id = uuid.uuid4().hex
    job_dir = WORK / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    image_path = job_dir / "source_image"
    obj_path = job_dir / "mesh.obj"
    glb_name = f"{job_id}.glb"
    glb_path = STATIC / glb_name
    try:
        _download_image(str(payload.image_url), image_path)
        _make_mesh(image_path, obj_path)
        _blender_package(obj_path, glb_path, payload.animation_type)
        if not glb_path.exists() or glb_path.stat().st_size < 1024:
            raise RuntimeError("The exported GLB is missing or unexpectedly small.")
        base = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
        if not base:
            base = "http://localhost:8000"
        return {
            "status": "success",
            "filename": glb_name,
            "animation_type": payload.animation_type,
            "device": DEVICE,
            "glb_url": f"{base}/static/{glb_name}",
            "notes": "Single-image reconstruction is approximate. The included root rig animates the whole object; it is not a full character skeletal walk cycle."
        }
    except Exception as exc:
        glb_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        # Keep generated GLB; remove temporary source and OBJ files.
        for item in job_dir.glob("*"):
            item.unlink(missing_ok=True)
        job_dir.rmdir()
