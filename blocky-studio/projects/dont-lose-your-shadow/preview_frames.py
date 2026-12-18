import bpy, os

PROJ = r"c:\Users\emil-\Downloads\Skill Roblox v3\blocky-studio\projects\dont-lose-your-shadow"
PREV_DIR = os.path.join(PROJ, "previews")
os.makedirs(PREV_DIR, exist_ok=True)

scene = bpy.context.scene
scene.render.image_settings.media_type = 'IMAGE'
scene.render.image_settings.file_format = 'PNG'
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.eevee.taa_render_samples = 8

frames = [30, 360, 480, 1100, 1250, 1680, 2130, 2870, 3450]
for f in frames:
    scene.frame_set(f)
    scene.render.filepath = os.path.join(PREV_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
print("Rendered 9 preview frames to", PREV_DIR)
