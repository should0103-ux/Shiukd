# Shiukd

## ChatGPT-connected Image-to-3D Generator

Open the [Google Colab notebook](https://colab.research.google.com/github/should0103-ux/Shiukd/blob/main/run.ipynb) and run all cells. It starts FastAPI + Gradio and creates a free Cloudflare Quick Tunnel. The final cell prints the current public URL and a complete OpenAPI JSON schema for GPT Actions.

- API: `POST /generate_from_url` accepts a public `image_url` and returns a direct GLB `download_url`.
- Gradio: `/ui` offers manual upload or direct URL input.
- API docs: `/docs`.

**Important:** ChatGPT Actions can send only a publicly reachable image URL. They cannot automatically obtain a public URL for an image that exists only as an internal ChatGPT-generated attachment. The endpoint also runs synchronously and may exceed a Custom GPT Action's request timeout. The free tunnel is temporary and currently has no authentication or rate limiting; anyone with its URL can submit jobs. See [README_PIPELINE.md](README_PIPELINE.md) and [Custom GPT instruction template](CHATGPT_ACTION_INSTRUCTIONS.md).

## Blender CPU setup

The repository also contains the Full Blender CPU Setup workflow. Its GitHub-hosted runner is temporary and separate from the Google Colab GPU workflow.
