import os, uuid, socket, ipaddress, subprocess
from pathlib import Path
from urllib.parse import urlparse

import gradio as gr
import requests
import torch
from PIL import Image
from rembg import remove, new_session
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl
from starlette.middleware.wsgi import WSGIMiddleware

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
WORK = ROOT / "work"
STATIC.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)
TRIPOSR_DIR = Path(os.getenv("TRIPOSR_DIR", ROOT / "TripoSR"))
BLENDER = os.getenv("BLENDER_BIN", "blender")
MAX_IMAGE_BYTES = 20 * 1024 * 1024
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")

_rembg_session = None
_tsr_model = None

def _public_ip_check(hostname: str):
    try:
        for info in socket.getaddrinfo(hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if not ip.is_global:
                raise ValueError("Private/local image URLs are not allowed.")
    except socket.gaierror as exc:
        raise ValueError("Could not resolve image host.") from exc

def _download_image(url: str, destination: Path):
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        raise ValueError("Please provide a valid public HTTP or HTTPS image link.")
    _public_ip_check(parsed.hostname)
    with requests.get(url, stream=True, timeout=(10, 45), allow_redirects=False) as response:
        response.raise_for_status()
        if not response.headers.get("content-type", "").startswith("image/"):
            raise ValueError("The supplied URL did not return an image/* response.")
        size = int(response.headers.get("content-length", "0") or 0)
        if size > MAX_IMAGE_BYTES:
            raise ValueError("Image must be smaller than 20 MB.")
        total = 0
        with destination.open("wb") as out:
            for chunk in response.iter_content(128 * 1024):
                total += len(chunk)
                if total > MAX_IMAGE_BYTES:
                    raise ValueError("Image must be smaller than 20 MB.")
                out.write(chunk)
    with Image.open(destination) as im:
        im.verify()

def _load_tsr():
    global _tsr_model
    if _tsr_model is not None:
        return _tsr_model
    if not TRIPOSR_DIR.exists():
        raise RuntimeError("TripoSR is not installed. Restart the Colab notebook from the top.")
    import sys
    sys.path.insert(0, str(TRIPOSR_DIR))
    from tsr.system import TSR
    _tsr_model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt")
    _tsr_model.to(DEVICE)
    _tsr_model.renderer.set_chunk_size(8192)
    return _tsr_model

def _make_mesh(image_path: Path, obj_path: Path):
    global _rembg_session
    if _rembg_session is None:
        _rembg_session = new_session("u2net")
    with Image.open(image_path) as source:
        rgba = remove(source.convert("RGBA"), session=_rembg_session).convert("RGBA")
        rgba.thumbnail((1024, 1024))
        from tsr.utils import resize_foreground
        rgba = resize_foreground(rgba, 0.85)
        model = _load_tsr()
        with torch.inference_mode():
            scene_codes = model([rgba], device=DEVICE)
            meshes = model.extract_mesh(scene_codes, resolution=256)
        if not meshes:
            raise RuntimeError("The 3D model could not be generated from this image.")
        meshes[0].export(str(obj_path))
    if DEVICE == "cuda":
        torch.cuda.empty_cache()

def _blender_package(obj_path: Path, glb_path: Path, animation_type: str):
    script = ROOT / "scripts" / "package_glb.py"
    if not script.exists():
        raise RuntimeError("Blender export script is missing from the repository.")
    cmd = [BLENDER, "--background", "--factory-startup", "--python", str(script), "--",
           "--input", str(obj_path), "--output", str(glb_path), "--animation", animation_type]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0 or not glb_path.exists():
        raise RuntimeError("Blender export failed: " + (result.stderr or result.stdout)[-2500:])

def _generate_from_path(image_path: Path, animation_type: str):
    job_id = uuid.uuid4().hex
    job_dir = WORK / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    obj_path = job_dir / "mesh.obj"
    glb_path = STATIC / f"{job_id}.glb"
    try:
        _make_mesh(image_path, obj_path)
        _blender_package(obj_path, glb_path, animation_type)
        if not glb_path.exists() or glb_path.stat().st_size < 1024:
            raise RuntimeError("The GLB export was empty. Please try another image.")
        return glb_path
    except Exception:
        glb_path.unlink(missing_ok=True)
        raise
    finally:
        for item in job_dir.glob("*"):
            item.unlink(missing_ok=True)
        job_dir.rmdir()

def generate_3d(uploaded_image, image_url, animation_type):
    if uploaded_image is None and not (image_url or "").strip():
        raise gr.Error("Please upload an image OR paste a direct image link.")
    job_id = uuid.uuid4().hex
    job_dir = WORK / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    source_path = job_dir / "source_image.png"
    try:
        if uploaded_image is not None:
            with Image.open(uploaded_image) as im:
                im.convert("RGBA").save(source_path, format="PNG")
        else:
            _download_image(image_url.strip(), source_path)
        result = _generate_from_path(source_path, animation_type or "walk")
        return str(result), "Finished. Approximate single-image reconstruction; the basic root rig moves the whole object, not individual limbs."
    except Exception as exc:
        raise gr.Error(str(exc)) from exc
    finally:
        for item in job_dir.glob("*"):
            item.unlink(missing_ok=True)
        job_dir.rmdir()

class GenerateRequest(BaseModel):
    image_url: HttpUrl
    animation_type: str = "walk"

api = FastAPI(title="Shiukd Image-to-3D API", version="1.0.0",
              description="Creates an approximate animated GLB from a publicly reachable image URL.")
api.mount("/files", StaticFiles(directory=str(STATIC)), name="files")

@api.get("/health")
def health():
    return {"ok": True, "device": DEVICE, "public_base_url_configured": bool(PUBLIC_BASE_URL)}

@api.post("/generate_from_url")
def generate_from_url(request: GenerateRequest):
    animation = request.animation_type.lower()
    if animation not in {"walk", "idle", "turntable", "none"}:
        raise HTTPException(status_code=422, detail="animation_type must be walk, idle, turntable, or none")
    job_id = uuid.uuid4().hex
    job_dir = WORK / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    source_path = job_dir / "source_image"
    try:
        _download_image(str(request.image_url), source_path)
        glb_path = _generate_from_path(source_path, animation)
        base = PUBLIC_BASE_URL
        if not base:
            raise RuntimeError("PUBLIC_BASE_URL is not configured. Restart the notebook tunnel cell.")
        return {"status": "completed", "file_name": glb_path.name,
                "download_url": f"{base}/files/{glb_path.name}",
                "note": "Approximate single-image reconstruction. Basic root motion only; not a full character rig."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        for item in job_dir.glob("*"):
            item.unlink(missing_ok=True)
        job_dir.rmdir()

with gr.Blocks(title="Image to Animated 3D GLB") as demo:
    gr.Markdown("# Image → 3D Model → Animated GLB")
    gr.Markdown("Upload a picture or paste a direct public image URL. Choose an animation and press Generate.")
    with gr.Row():
        with gr.Column():
            image_input = gr.Image(label="Upload an image (optional)", type="filepath", sources=["upload"])
            url_input = gr.Textbox(label="OR paste a direct image URL", placeholder="https://example.com/character.png")
            animation_input = gr.Dropdown(choices=["walk", "idle", "turntable", "none"], value="walk", label="Animation")
            generate_button = gr.Button("Generate 3D GLB", variant="primary")
        with gr.Column():
            output_file = gr.File(label="Your generated .GLB file")
            status_output = gr.Textbox(label="Status", lines=4, interactive=False)
    generate_button.click(fn=generate_3d, inputs=[image_input, url_input, animation_input], outputs=[output_file, status_output])
    gr.Markdown("A single image cannot reveal hidden sides. The included animation is basic whole-object motion, not a fully rigged character walk cycle.")

app = gr.mount_gradio_app(api, demo, path="/ui")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
