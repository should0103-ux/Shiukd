# One-click Image → 3D → Animated GLB (Google Colab)

This beginner-friendly pipeline runs in a Google Colab runtime with a free T4 GPU. It downloads an image from a public HTTP(S) URL, removes the background with rembg, reconstructs a mesh with TripoSR, then uses headless Blender to export a GLB with a simple root control rig and looped object animation.

## Start here (no coding)
1. Open [run.ipynb](https://colab.research.google.com/github/should0103-ux/Shiukd/blob/main/run.ipynb) in Google Colab.
2. Add two Colab Secrets in the key icon sidebar: \`NGROK_AUTHTOKEN\` and \`NGROK_STATIC_DOMAIN\`. The domain must be reserved in your ngrok account (for example, \`my-pipeline.ngrok.app\`).
3. Run the notebook cells from top to bottom. Copy the printed HTTPS URL into your Custom GPT Action and import \`openapi_schema.json\`.

## API
- \`GET /health\` — runtime status and CUDA availability.
- \`POST /generate\` — JSON body: \`{"image_url":"https://.../image.png","animation_type":"walk"}\`.
- \`animation_type\`: \`walk\` (default), \`idle\`, \`turntable\`, or \`none\`.
- Success response includes \`glb_url\`, a direct public URL to the generated file.

## Important limitations
- TripoSR reconstructs an approximate object from a single view. It cannot infer unseen surfaces perfectly; multi-view inputs or a dedicated character workflow are needed for high-fidelity characters.
- The root armature is a basic editable control rig. The included walk/idle motion animates the whole generated object; it is **not** automatic per-limb skinning or a production skeletal walk cycle.
- A free Colab T4 runtime is temporary and can disconnect or hit usage limits. A reserved ngrok domain keeps the hostname stable, but it does not keep the Colab runtime alive.
- The service is intended for personal testing. Do not expose it to untrusted users without authentication, rate limiting, and stronger URL-fetch protections.
- Never commit ngrok tokens or other secrets to this repository. Store them only in Colab Secrets.
- The server uses a synchronous generation request; large generations may take several minutes. Keep the Colab runtime active while generating/downloading.
