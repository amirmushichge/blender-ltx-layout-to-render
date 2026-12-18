"""Example blockout an agent can write in a minute: a small downtown of gray boxes and a 5 s drone push-in.

    blender -b --factory-startup -P examples/blockout_example.py -- --save example.blend
Real proportions matter more than detail: a 3 m storey, 12 m wide streets, a camera at human or drone height.
"""
import bpy, math, random, sys

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
save = a[a.index("--save") + 1] if "--save" in a else "example.blend"
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.frame_start, s.frame_end = 1, 121

def box(name, x, y, w, d, h):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2))
    o = bpy.context.object; o.name = name; o.scale = (w, d, h)
    return o

box("ground", 0, 0, 600, 600, 0.2)
block, street = 40, 12
for i in range(-4, 5):
    for j in range(-4, 5):
        cx, cy = i * (block + street), j * (block + street)
        dist = math.hypot(i, j)
        if dist < 1.5:                                   # downtown: a few towers per block
            for k in range(2):
                box(f"tower_{i}_{j}_{k}", cx + (k - 0.5) * 18, cy, 16, 30, random.uniform(90, 180))
        else:                                            # lower blocks further out
            for k in range(4):
                box(f"block_{i}_{j}_{k}", cx + (k % 2 - 0.5) * 20, cy + (k // 2 - 0.5) * 20, 17, 17, random.uniform(9, 30 + 40 / dist))

cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); s.collection.objects.link(cam); s.camera = cam
cam.data.lens = 28
target = bpy.data.objects.new("target", None); s.collection.objects.link(target); target.location = (0, 0, 60)
c = cam.constraints.new("TRACK_TO"); c.target = target; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
for f, loc in ((1, (-260, -320, 210)), (121, (-120, -170, 90))):   # drone push-in toward the towers
    cam.location = loc; cam.keyframe_insert("location", frame=f)
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath("//") + save if save.startswith("//") else save)
print("SAVED", save)
