import argparse, os, requests, torch
from pathlib import Path
from PIL import Image
from rembg import remove, new_session

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--image-url",required=True)
    p.add_argument("--output",default="image_to_3d.obj")
    args=p.parse_args()
    url=args.image_url.strip()
    if not url.startswith(("https://","http://")): raise SystemExit("Use a public http(s) image URL")
    response=requests.get(url,timeout=60,headers={"User-Agent":"Shiukd-Image3D/1.0"})
    response.raise_for_status()
    src=Path("source_reference.png")
    src.write_bytes(response.content)
    with Image.open(src) as im:
        rgba=remove(im.convert("RGBA"),session=new_session("u2net")).convert("RGBA")
        rgba.thumbnail((512,512))
    from tsr.system import TSR
    from tsr.utils import resize_foreground
    rgba=resize_foreground(rgba,0.85)
    device="cuda" if torch.cuda.is_available() else "cpu"
    model=TSR.from_pretrained("stabilityai/TripoSR",config_name="config.yaml",weight_name="model.ckpt")
    model.to(device); model.renderer.set_chunk_size(8192)
    with torch.inference_mode():
        codes=model([rgba],device=device)
        meshes=model.extract_mesh(codes,resolution=128)
    if not meshes: raise RuntimeError("TripoSR did not return a mesh")
    meshes[0].export(args.output)
    print(f"3D mesh exported: {args.output}; device={device}; note: single-view approximation, not a fully rigged character.")

if __name__=="__main__": main()
