"""Render the gray layout of a Blender scene for LTX Layout to Render.

    blender -b scene.blend -P render_layout.py -- --out layout [--start 1] [--frames 121] [--portrait]

Writes
  layout/frames/0001.png ...   flat gray frames from the scene camera (Workbench: fast, same result every time)
  layout/first_frame.png       the frame to paint the style frame from
  layout/layout.mp4            24 fps video for ltx_layout_to_render.py (needs ffmpeg on PATH)
The .blend file is never saved. Frame count must be 8n+1 (121 = 5 s, 241 = 10 s at 24 fps).
"""
import bpy, os, shutil, subprocess, sys

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
out = os.path.abspath(opt("--out", "layout"))
start, count = int(opt("--start", "1")), int(opt("--frames", "121"))
if (count - 1) % 8: sys.exit(f"--frames must be 8n+1 (121, 161, 201, 241), got {count}")

s = bpy.context.scene
if s.camera is None: sys.exit("The scene has no active camera.")
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light, sh.color_type = "STUDIO", "SINGLE"
sh.single_color = (0.8, 0.8, 0.8)
sh.show_shadows = False          # Workbench stencil shadows flash as big dark polygons in motion: keep them off
sh.show_cavity = True            # soft edge shading keeps every block readable for the model

if s.world is None: s.world = bpy.data.worlds.new("World")
s.world.color = (0.78, 0.79, 0.81)        # light even sky; an empty black or flat sky can band in the result (see SKILL.md)
s.view_settings.view_transform = "Standard"
s.render.resolution_x, s.render.resolution_y = (1088, 1920) if "--portrait" in a else (1920, 1088)
s.render.resolution_percentage = 100
s.render.fps, s.render.fps_base = 24, 1.0
s.render.image_settings.file_format = "PNG"

fdir = os.path.join(out, "frames"); os.makedirs(fdir, exist_ok=True)
for i in range(count):
    s.frame_set(start + i)
    s.render.filepath = os.path.join(fdir, f"{i + 1:04d}.png")
    bpy.ops.render.render(write_still=True)
shutil.copy(os.path.join(fdir, "0001.png"), os.path.join(out, "first_frame.png"))

mp4 = os.path.join(out, "layout.mp4")
if shutil.which("ffmpeg"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", os.path.join(fdir, "%04d.png"),
                    "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", mp4], check=True)
    print("DONE", mp4)
else:
    print("DONE frames in", fdir, "- ffmpeg not found, make the video with:\n  ffmpeg -framerate 24 -i frames/%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p layout.mp4")
