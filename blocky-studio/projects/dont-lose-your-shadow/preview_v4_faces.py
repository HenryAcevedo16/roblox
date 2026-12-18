import bpy, os
import numpy as np

PROJ = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = os.path.join(PROJ, "previews")
os.makedirs(PREV_DIR, exist_ok=True)

scene = bpy.context.scene
if hasattr(scene.render.image_settings, "media_type"):
    scene.render.image_settings.media_type = 'IMAGE'
scene.render.image_settings.file_format = 'PNG'
W, H = 360, 640
scene.render.resolution_x = W
scene.render.resolution_y = H
scene.render.resolution_percentage = 100
if hasattr(scene, "eevee"):
    if hasattr(scene.eevee, "taa_render_samples"): scene.eevee.taa_render_samples = 6
    if hasattr(scene.eevee, "use_raytracing"): scene.eevee.use_raytracing = False

# 9 exact reaction/face-change frames!
FRAMES = [
    22,    # Toby happy (intro)
    483,   # Owen EXACT "sneezes" face (> < eyes + big open mouth!)
    662,   # Toby shocked EXACT "peels" (shadow peeling off!)
    1033,  # Toby determined smacking flickering flashlight
    1432,  # Boom! Toby, Trent, Mayor ALL shocked + recoil jump!
    2015,  # Trent shocked EXACT "Zero." phone dies!
    2691,  # Collectors eye flare + Toby scared ("turned toward me")
    3220,  # Everyone silent, staring in AWE at flashlight!
    3462,  # Old Pete & Wife blink_happy cheering after cutting string!
]

paths = []
for f in FRAMES:
    scene.frame_set(f)
    out_p = os.path.join(PREV_DIR, f"v4_{f:04d}.png")
    scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    paths.append((f, out_p))

grid = np.zeros((H * 3, W * 3, 4), dtype=np.float32)
for idx, (f, p) in enumerate(paths):
    img = bpy.data.images.load(p)
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    tile = px.reshape((H, W, 4))
    r_bot = (2 - (idx // 3)) * H
    c_left = (idx % 3) * W
    grid[r_bot:r_bot+H, c_left:c_left+W, :] = tile

out_img = bpy.data.images.new("v4_faces_sheet.png", width=W*3, height=H*3, alpha=True)
out_img.pixels.foreach_set(grid.ravel())
out_img.filepath_raw = os.path.join(PREV_DIR, "v4_faces_sheet.png")
out_img.file_format = 'PNG'
out_img.save()
bpy.data.images.remove(out_img)
print("Saved v4 face verification sheet:", os.path.join(PREV_DIR, "v4_faces_sheet.png"))
