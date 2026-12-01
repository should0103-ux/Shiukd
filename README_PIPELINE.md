# Shiukd — ChatGPT → Image URL → 3D GLB

## Start the Colab service
1. Open the [Colab notebook](https://colab.research.google.com/github/should0103-ux/Shiukd/blob/main/run.ipynb).
2. Choose Runtime → Change runtime type → T4 GPU if available.
3. Run the notebook from top to bottom.
4. The last cell starts FastAPI and Gradio, creates a free Cloudflare Quick Tunnel, and prints a live URL plus the exact OpenAPI JSON for GPT Actions.
5. Copy the printed OpenAPI JSON into GPT editor → Actions → Create new action → Schema.

Keep the Colab runtime running. Quick Tunnel URLs are temporary and change on restart.

## API
- `POST /generate_from_url` accepts JSON with `image_url` and optional `animation_type` (`walk`, `idle`, `turntable`, `none`).
- A successful response contains `download_url`, a direct public URL to the generated GLB.
- `GET /health` is a health check.
- `/docs` is Swagger UI; `/ui` is the Gradio uploader.

## Important ChatGPT limitation
The endpoint can only fetch a publicly reachable image URL. ChatGPT Actions do not automatically receive the bytes or a public URL for an image generated as an internal ChatGPT attachment. Therefore an Action cannot reliably take an internally generated image and forward it to this server without an additional publicly accessible image-hosting/transfer step. The GPT instructions cannot remove this platform boundary.

Also, this endpoint performs reconstruction synchronously. TripoSR's first run may take longer than the Custom GPT Action request timeout, so an Action call may time out even while Colab is still processing. A production-ready integration should use a queued job API (submit → poll → download) and persistent hosting rather than a temporary free Colab tunnel.

## Security and reliability
The free Quick Tunnel needs no account or token, but this starter service has no API authentication or rate limiting. Anyone who obtains the live URL can submit jobs and consume your Colab GPU. Stop the runtime when not in use and do not post the URL publicly. Colab sessions and free GPU availability are not guaranteed.

## Model limitations
TripoSR reconstructs an approximate object from one view and cannot infer hidden sides accurately. The Blender packaging script adds a basic root animation; it is not a fully rigged character with independently animated limbs.
