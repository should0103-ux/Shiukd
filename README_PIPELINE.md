# One-click Image → 3D → Animated GLB (Google Colab)

No ngrok, no account tokens, no Custom GPT Actions, and no coding.

## Start it
1. Open the [one-click Google Colab notebook](https://colab.research.google.com/github/should0103-ux/Shiukd/blob/main/run.ipynb).
2. In Colab choose Runtime → Change runtime type → T4 GPU if one is offered. GPU access is subject to Colab availability.
3. Run the notebook cells from top to bottom. The final cell starts Gradio with \`share=True\` and prints a clickable public \`gradio.live\` link.
4. Open that link, upload a picture OR paste a direct image URL, choose an animation, and click **Generate 3D GLB**. Download the resulting GLB from the page.

## What is included
- \`app.py\`: Gradio interface and generation pipeline.
- \`requirements.txt\`: Python dependencies.
- \`run.ipynb\`: beginner-friendly Colab launcher.
- \`scripts/package_glb.py\`: Blender mesh packaging, root rig, and basic animation.
- \`openapi_schema.json\`: retained for developers who may want an API integration later; it is not needed for this Gradio workflow.

## Limitations
- Gradio share links are temporary and normally change after restarting the notebook. Keep the Colab runtime alive while generating.
- Free Colab GPU availability and session duration are controlled by Google; a T4 is not guaranteed.
- TripoSR reconstructs an approximate 3D object from one image. It cannot accurately infer hidden sides.
- The included root armature and walk/idle animation move the whole object. They do not provide separate skeletal animation for arms and legs.
- The first generation takes longer because the AI model and background-removal model must load.
