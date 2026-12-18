---
name: blender-ltx-layout-to-render
description: Turn a gray Blender blockout into a finished video shot with LTX Layout to Render. Use when someone wants to see how a 3D scene, level, city or world will look before modelling and texturing it for real, wants several looks of the same scene from the same camera, or asks for "Layout to Render", "LTX", "gray box to video" or "blockout to render".
---

# Blender blockout to finished shot (LTX Layout to Render)

You block out a scene in Blender with plain gray boxes and animate the camera. LTX Layout to Render then
turns that gray video into a finished shot, keeping every box, edge and the camera move. A style frame
(the first frame, painted from the gray first frame) sets the look. Change the style frame and you get
a new look of the same scene from the same camera.

Use it to choose a look before spending hours or tokens on real models and textures.

## What the user needs

- Blender 4.2 or newer on PATH (`blender`), ffmpeg on PATH.
- Python 3.9+ (standard library only, nothing to install).
- `COMFY_CLOUD_API_KEY`: Comfy Cloud runs LTX (https://cloud.comfy.org). About 2-5 min per 5 s shot.
- `GEMINI_API_KEY` for the style frame (Nano Banana), or any image model that edits an image.

Ask for missing keys. Never write keys into files, logs or chat.

## Steps

### 1. Blockout (you write the Blender script)

Write a Python script for Blender that builds the scene from primitives and saves a `.blend`.
`examples/blockout_example.py` is a working example (a small downtown and a drone push-in).

- Real proportions: 3 m per storey, 10-15 m streets, cars 4.5 m. LTX reads scale from the boxes.
- Every object that should appear in the shot is a box or simple shape in the right place and size.
  Windows, roofs and details come from the style frame; don't model them.
- Moving things (cars, a rider, a door) move in the blockout, at the speed they should have.
- Camera: one continuous move, no cuts, 24 fps, **8n+1 frames** (121 = 5 s, 241 = 10 s).
- Fill the frame edges: ground to the horizon, buildings or terrain behind. An empty background is
  where problems start (see Known issues).

### 2. Render the gray layout

```
blender -b scene.blend -P scripts/render_layout.py -- --out layout --frames 121
```

Gives `layout/layout.mp4` and `layout/first_frame.png`. Look at a few frames: everything readable,
no black areas, no flicker. Add `--portrait` for 9:16.

### 3. Paint the style frame

```
python scripts/styleframe.py --layout layout/first_frame.png --prompt look.txt --out styleframe.png [--ref reference.png]
```

Prompt templates: `examples/prompts/styleframe.txt` (describe the look) and
`styleframe_with_reference.txt` (take the look from a reference image). The prompt must say: keep the
composition, camera and every edge; change materials, light and atmosphere only.

**Check it before going on.** Overlay or flip between `first_frame.png` and `styleframe.png`: towers,
roads and horizon must sit where the boxes are. A styleframe that moved things gives a shot that
fights the layout. Regenerate rather than continue. Images are cheap; video passes are not.

This is the step that decides quality. A flat, plastic style frame gives a flat, plastic shot.
Make it look like a final frame of a film or game.

### 4. Render the shot with LTX

```
python scripts/ltx_layout_to_render.py --style styleframe.png --layout layout/layout.mp4 --prompt shot.txt --out out/shot.mp4
```

`shot.txt` describes the finished shot and how things move (`examples/prompts/shot.txt`): what the
camera does, what moves in the scene, the light. End with "stable geometry, steady camera, no cuts".
Output: 2048x1152, 24 fps. If the wait drops, run again with `--resume <prompt id>`; never resubmit.

Several looks: repeat steps 3-4 with new style frames and the same layout. Runs can go in parallel.

### 5. Check the result

Look at frames 0, the middle and the last at full size: geometry stays put, no melting, no drift,
the look holds to the end. Show the user the style frame next to the shot.

## Known issues

- **Bands in the sky.** If the layout has an empty flat background and the style frame paints a sky,
  hard horizontal stripes can slide down the sky while the camera moves (seen on stylised looks;
  photoreal looks were clean). Fill the background in the blockout or keep the sky simple.
- **Workbench shadows flash.** Stencil shadows in Workbench can flash as large dark polygons in motion,
  so `render_layout.py` turns them off. Keep them off in your own renders too.
- **Text and logos** in the style frame drift and smear in motion. Ask for none.
- **Fine detail softens** over long shots. Keep important detail big in frame, or use short shots.

## Files

- `scripts/render_layout.py`: gray layout video + first frame from any `.blend`.
- `scripts/styleframe.py`: style frame with Nano Banana (Gemini API).
- `scripts/ltx_layout_to_render.py` + `layout_to_render_api.json`: LTX-2.5 Layout to Render on Comfy Cloud.
- `examples/`: a blockout script and prompt templates.
