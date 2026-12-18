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
if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 8

# 18 representative frames spanning all 4 acts & every key story beat!
FRAMES = [
    # Sheet 1: Act 1 & Character Setups
    45,    # 1. Toby walking Main St with townspeople
    165,   # 2. 3 Collectors marching down Main St with jars
    340,   # 3. Wife walking floating Old Pete on kite string
    468,   # 4. Neighbor Owen sneezing -> floating up!
    635,   # 5. Shadow peeling rule edge
    795,   # 6. Cracked jar shadow shooting to warm streetlight
    1025,  # 7. Toby smacking Grandpa's flickering brass flashlight
    1125,  # 8. School hallway: Trent mocking Toby + classmates
    1265,  # 9. Warm sunset porch: Grandpa & Toby two-shot
    # Sheet 2: Blackout, Three Failures, Climax & Coda
    1455,  # 10. Blackout! Streetlights snap off on Main St
    1640,  # 11. Tall coats marching down Main St with green lanterns
    1755,  # 12. Mayor's three red road flares
    1885,  # 13. Red Fire Truck blocked by Collectors on road!
    2085,  # 14. Trent floating up toward power lines
    2295,  # 15. Collectors' jars with trapped shadows reaching for green light
    2865,  # 16. Toby's wide golden flashlight beam hitting Collectors & shaking jars!
    3175,  # 17. Trent landing softly beside Toby as crowd gathers
    3458,  # 18. Sunny Coda: Old Pete landed beside Wife after cutting kite string!
]

paths = []
for f in FRAMES:
    scene.frame_set(f)
    out_p = os.path.join(PREV_DIR, f"v3_{f:04d}.png")
    scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    paths.append((f, out_p))

def make_sheet(items, sheet_name):
    # Blender image pixels are bottom-to-top RGBA float32
    grid = np.zeros((H * 3, W * 3, 4), dtype=np.float32)
    for idx, (f, p) in enumerate(items):
        img = bpy.data.images.load(p)
        px = np.empty(W * H * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        tile = px.reshape((H, W, 4))
        row_from_top = idx // 3
        col = idx % 3
        # Bottom-to-top row index:
        r_bot = (2 - row_from_top) * H
        c_left = col * W
        grid[r_bot:r_bot+H, c_left:c_left+W, :] = tile
    out_img = bpy.data.images.new(sheet_name, width=W*3, height=H*3, alpha=True)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = os.path.join(PREV_DIR, sheet_name)
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print("Saved contact sheet:", os.path.join(PREV_DIR, sheet_name))

make_sheet(paths[:9],  "v3_sheet_1.png")
make_sheet(paths[9:],  "v3_sheet_2.png")
print("Rendered all 18 v3 verification frames!")
