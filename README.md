# Blender blockout to finished shot with LTX

Block out a scene in Blender with gray boxes, paint one frame in the look you want, and LTX Layout to Render
turns the whole gray video into that look. Same camera, same buildings, any style.

Your agent (Claude Code, Codex or another) runs all of it from this repo: it builds the blockout, renders it,
paints the style frame and renders the shot.

![Cursor City: gray city to four looks](media/preview_city.gif)

![Rome: one gray street, different looks](media/preview_rome.gif)

[Full preview video](media/preview.mp4)

## Why

Modelling and texturing a big scene takes hours, or a lot of agent tokens. With this you see the
finished look in minutes and build only the version that works.

## Quick start

Tell your agent:

> Read SKILL.md in this repo and make me a 5-second shot of [your scene] in [your look].

Or run it yourself:

```bash
blender -b --factory-startup -P examples/blockout_example.py -- --save example.blend
blender -b example.blend -P scripts/render_layout.py -- --out layout --frames 121
python scripts/styleframe.py --layout layout/first_frame.png --prompt examples/prompts/styleframe.txt --out styleframe.png
python scripts/ltx_layout_to_render.py --style styleframe.png --layout layout/layout.mp4 --prompt examples/prompts/shot.txt --out out/shot.mp4
```

![Layout and result](media/example_layout_vs_result.gif)

That example (left: the layout from `examples/blockout_example.py`, right: the LTX shot) took 144 seconds on Comfy Cloud.

## You need

- Blender 4.2+ and ffmpeg
- Python 3.9+ (standard library only)
- `COMFY_CLOUD_API_KEY` from [Comfy Cloud](https://cloud.comfy.org) for LTX
- `GEMINI_API_KEY` for the style frame (Nano Banana), or any image model that can edit an image

## How it works

1. **Blockout.** Gray boxes in real proportions and a camera move. 24 fps, 8n+1 frames (121 = 5 s).
2. **Layout render.** `render_layout.py` renders flat gray frames from the scene camera and the first frame.
3. **Style frame.** The first frame repainted as a finished image, every edge kept in place. This sets the look.
4. **LTX Layout to Render.** LTX-2.5 with the Layout to Render IC-LoRA follows the gray video for shape and
   motion and the style frame for the look. 2048x1152 output.

Steps, checks and known issues are in [SKILL.md](SKILL.md).

## Models

[LTX-2.5](https://ltx.io) by Lightricks with the Layout to Render IC-LoRA, run on Comfy Cloud. Check the
LTX model license for your use. The code here is MIT.

---

Built by [Amir Mushich](https://amirmushich.com)
