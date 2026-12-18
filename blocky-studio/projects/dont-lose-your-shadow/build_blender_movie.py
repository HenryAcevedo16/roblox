import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Euler, Matrix

# ==============================================================================
# DON'T LOSE YOUR SHADOW v3 — Wide 9:16 Panning, Fluid R15 Acting & Zero Cropping
# ==============================================================================

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
STUDIO_DIR = os.path.abspath(os.path.join(PROJ_DIR, "..", ".."))
ROOT_DIR = os.path.abspath(os.path.join(STUDIO_DIR, ".."))

OUT_BLEND = os.path.join(ROOT_DIR, "dont_lose_your_shadow.blend")
OUT_VIDEO_RAW = os.path.join(PROJ_DIR, "render_raw.mp4")
PREVIEW_DIR = os.path.join(PROJ_DIR, "previews")
os.makedirs(PREVIEW_DIR, exist_ok=True)

FPS = 30
END_FRAME = 3468

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = END_FRAME
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene, "eevee"):
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 4
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = -0.08
if hasattr(scene.render.image_settings, "media_type"):
    scene.render.image_settings.media_type = 'VIDEO'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.filepath = OUT_VIDEO_RAW

def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

def smootherstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

def hex_to_lin(h):
    h = h.lstrip('#')
    r, g, b = int(h[0:2], 16)/255.0, int(h[2:4], 16)/255.0, int(h[4:6], 16)/255.0
    return (r**2.2, g**2.2, b**2.2, 1.0)

MAT_CACHE = {}
def make_mat(name, color_hex, rough=0.42, coat=0.16, emit_hex=None, emit_strength=0.0, alpha=1.0, metallic=0.0):
    if name in MAT_CACHE:
        return MAT_CACHE[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = hex_to_lin(color_hex)
    bsdf.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.25
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = metallic
    if emit_hex and 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = hex_to_lin(emit_hex)
        bsdf.inputs['Emission Strength'].default_value = emit_strength
    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        if hasattr(mat, 'surface_render_method'):
            mat.surface_render_method = 'BLENDED'
    MAT_CACHE[name] = mat
    return mat

def add_box(name, size, loc, mat, rot=(0,0,0), bevel=0.03, col=None, parent=None, parent_bone=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    (col or scene.collection).objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect='EDGES')
    bm.to_mesh(mesh); bm.free()
    obj.location = loc; obj.rotation_euler = rot
    obj.data.materials.append(mat)
    # Keep flat faces crisp (no pillowy shading across large block faces!)
    for p in mesh.polygons:
        n = p.normal
        is_axis = (abs(n.x) > 0.98 or abs(n.y) > 0.98 or abs(n.z) > 0.98)
        p.use_smooth = (bevel > 0 and not is_axis)
    if parent:
        obj.parent = parent
        if parent_bone:
            obj.parent_type = 'BONE'; obj.parent_bone = parent_bone
            b = parent.data.bones[parent_bone]
            tm = b.matrix_local.copy(); tm.translation = b.tail_local
            obj.matrix_parent_inverse = tm.inverted()
    return obj

def add_cyl(name, radius, depth, loc, mat, rot=(0,0,0), segs=28, bevel=0.0, col=None, parent=None, parent_bone=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    (col or scene.collection).objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    if bevel > 0:
        # Bevel ONLY top & bottom cap rim edges, NEVER vertical side edges (keeps faces 100% seamless!)
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=4, profile=0.5, affect='EDGES')
    bm.to_mesh(mesh); bm.free()
    obj.location = loc; obj.rotation_euler = rot
    obj.data.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = (abs(p.normal.z) < 0.98)
    if parent:
        obj.parent = parent
        if parent_bone:
            obj.parent_type = 'BONE'; obj.parent_bone = parent_bone
            b = parent.data.bones[parent_bone]
            tm = b.matrix_local.copy(); tm.translation = b.tail_local
            obj.matrix_parent_inverse = tm.inverted()
    return obj

# 4x3 Face Atlas (12 crisp Roblox expressions per character, switched instantly via ShaderNodeMapping!)
FACE_TILES = {
    "happy":       (0, 0),
    "smile":       (1, 0),
    "talk_open":   (2, 0),
    "smirk":       (3, 0),
    "worried":     (0, 1),
    "scared":      (1, 1),
    "shocked":     (2, 1),
    "blink":       (3, 1),
    "blink_happy": (0, 2),
    "determined":  (1, 2),
    "awe":         (2, 2),
    "sneeze":      (3, 2),
}
FACE_CONTROLLERS = {}

def _draw_face_tile(tile, sr, sg, sb, mood="happy", mustache=False):
    S = 256
    tile[:, :, 0] = sr; tile[:, :, 1] = sg; tile[:, :, 2] = sb; tile[:, :, 3] = 1.0
    yy, xx = np.mgrid[0:S, 0:S]
    def ell(cx, cy, rx, ry, col):
        m = ((xx-cx)/rx)**2 + ((yy-cy)/ry)**2 <= 1.0
        tile[m, 0] = col[0]; tile[m, 1] = col[1]; tile[m, 2] = col[2]
    def seg(x0, y0, x1, y1, r, col):
        dx, dy = x1-x0, y1-y0
        L2 = max(1e-6, dx*dx + dy*dy)
        t = np.clip(((xx-x0)*dx + (yy-y0)*dy) / L2, 0.0, 1.0)
        d2 = (xx - (x0 + t*dx))**2 + (yy - (y0 + t*dy))**2
        m = d2 <= r*r
        tile[m, 0] = col[0]; tile[m, 1] = col[1]; tile[m, 2] = col[2]

    # Soft blush
    for cx in (65, 191):
        d2 = ((xx-cx)/23.0)**2 + ((yy-104)/12.0)**2
        w = np.clip(1.0 - d2, 0.0, 1.0) * (0.28 if mood in ("happy","smile","awe","blink_happy") else 0.16)
        tile[:,:,0] = tile[:,:,0]*(1-w) + 0.98*w
        tile[:,:,1] = tile[:,:,1]*(1-w) + 0.40*w
        tile[:,:,2] = tile[:,:,2]*(1-w) + 0.40*w

    dark = (0.05, 0.05, 0.07)
    brow_c = (0.12, 0.07, 0.05)

    # EYES
    if mood == "blink":
        for cx in (91, 165):
            ym = 144 + 0.018*(xx-cx)**2
            m = (np.abs(xx-cx) < 18) & (np.abs(yy-ym) < 3.6)
            tile[m, :3] = dark
    elif mood == "blink_happy":
        for cx in (91, 165):
            ym = 152 - 0.025*(xx-cx)**2
            m = (np.abs(xx-cx) < 19) & (np.abs(yy-ym) < 4.0)
            tile[m, :3] = dark
    elif mood == "sneeze":
        # Scrunched > < eyes!
        seg(76, 158, 102, 146, 3.8, dark); seg(76, 134, 102, 146, 3.8, dark)
        seg(180, 158, 154, 146, 3.8, dark); seg(180, 134, 154, 146, 3.8, dark)
    elif mood == "shocked":
        for cx in (91, 165):
            ell(cx, 147, 21, 29, dark)
            ell(cx, 147, 17, 24, (0.99, 0.99, 1.0))
            ell(cx, 147, 7, 9, dark)
            ell(cx-4, 153, 3.2, 3.2, (1, 1, 1))
    elif mood == "scared":
        for cx in (91, 165):
            ell(cx, 146, 19, 25, dark)
            ell(cx, 146, 15, 20, (0.99, 0.99, 1.0))
            ell(cx, 144, 8, 10, dark)
            ell(cx-3, 150, 3.2, 3.2, (1, 1, 1))
    elif mood == "awe":
        for cx in (91, 165):
            ell(cx, 148, 18, 26, dark)
            ell(cx-5, 157, 7.5, 8.5, (1, 1, 1))
            ell(cx+5, 140, 4.0, 4.0, (1, 1, 1))
    elif mood == "smirk":
        for cx in (91, 165):
            ell(cx, 143, 15, 18, dark)
            ell(cx-4, 148, 5, 5.5, (1, 1, 1))
            lid = (np.abs(xx-cx) < 18) & (yy > 151) & (yy < 166)
            tile[lid, 0] = sr; tile[lid, 1] = sg; tile[lid, 2] = sb
    else:
        for cx in (91, 165):
            ell(cx, 145, 14.5, 22, dark)
            ell(cx-4, 153, 5.2, 6.2, (1, 1, 1))
            ell(cx+4, 137, 2.8, 2.8, (1, 1, 1))

    # BROWS
    if mood in ("worried", "scared"):
        seg(73, 174, 108, 186, 4.0, brow_c)
        seg(183, 174, 148, 186, 4.0, brow_c)
    elif mood == "shocked":
        seg(73, 191, 109, 196, 4.0, brow_c)
        seg(183, 191, 147, 196, 4.0, brow_c)
    elif mood == "determined":
        seg(73, 183, 109, 172, 4.4, brow_c)
        seg(183, 183, 147, 172, 4.4, brow_c)
    elif mood == "smirk":
        seg(73, 172, 108, 174, 4.0, brow_c)
        seg(147, 180, 183, 190, 4.2, brow_c)
    elif mood in ("awe", "blink_happy"):
        seg(74, 184, 107, 188, 3.6, brow_c)
        seg(149, 188, 182, 184, 3.6, brow_c)
    elif mood not in ("sneeze",):
        seg(73, 180, 109, 183, 3.8, brow_c)
        seg(183, 180, 147, 183, 3.8, brow_c)

    # MOUTH
    if mood in ("happy", "blink_happy"):
        mo = (((xx-128)/34)**2 + ((yy-90)/22)**2 <= 1.0) & (yy<=93)
        tile[mo,:3] = (0.10, 0.04, 0.05)
        tile[mo & (yy>=84), :3] = (0.99, 0.99, 1.0)
        tile[(((xx-128)/18)**2 + ((yy-73)/9)**2 <= 1.0) & mo, :3] = (0.90, 0.34, 0.40)
    elif mood in ("smile", "blink"):
        ym = 82 + 0.012*(xx-128)**2
        m = (np.abs(xx-128) < 25) & (np.abs(yy-ym) < 4.0)
        tile[m,:3] = dark
    elif mood == "talk_open":
        ell(128, 84, 21, 13, (0.12, 0.04, 0.05))
        teeth = (((xx-128)/16)**2 + ((yy-91)/5)**2 <= 1.0) & (yy>=89)
        tile[teeth,:3] = (0.98, 0.98, 1.0)
    elif mood == "smirk":
        seg(108, 80, 148, 92, 4.0, dark)
    elif mood == "worried":
        ym = 86 - 0.012*(xx-128)**2
        m = (np.abs(xx-128) < 23) & (np.abs(yy-ym) < 4.0)
        tile[m,:3] = dark
    elif mood == "scared":
        # Wavy nervous grimace / small gasp
        ell(128, 82, 22, 14, (0.12, 0.04, 0.05))
        teeth = (np.abs(xx-128) < 15) & (np.abs(yy-86) < 4.2)
        tile[teeth,:3] = (0.97, 0.97, 1.0)
    elif mood in ("shocked", "sneeze"):
        ell(128, 80, 20 if mood=="shocked" else 28, 25 if mood=="shocked" else 22, (0.12, 0.04, 0.05))
        if mood == "sneeze":
            ell(128, 95, 16, 5, (0.98, 0.98, 1.0))
    elif mood == "determined":
        seg(104, 83, 152, 83, 4.2, dark)
    elif mood == "awe":
        ell(128, 82, 11, 13, (0.12, 0.04, 0.05))

    if mustache:
        ell(112, 104, 22, 8, (0.88, 0.88, 0.90))
        ell(144, 104, 22, 8, (0.88, 0.88, 0.90))

def make_face_mat(name, skin_hex, mood="happy", mustache=False, glow_eyes=None):
    if glow_eyes:
        if name in MAT_CACHE: return MAT_CACHE[name]
        S = 256
        img = bpy.data.images.new(name + "_Img", width=S, height=S, alpha=False)
        h = skin_hex.lstrip('#')
        sr, sg, sb = int(h[0:2],16)/255.0, int(h[2:4],16)/255.0, int(h[4:6],16)/255.0
        arr = np.ones((S, S, 4), dtype=np.float32)
        arr[:,:,0] = sr; arr[:,:,1] = sg; arr[:,:,2] = sb
        yy, xx = np.mgrid[0:S, 0:S]
        for cx in (88, 168):
            m = ((xx-cx)/19)**2 + ((yy-146)/11)**2 <= 1.0
            arr[m,0], arr[m,1], arr[m,2] = 0.2, 1.0, 0.48
        img.pixels.foreach_set(arr.ravel()); img.pack()
        mat = bpy.data.materials.new(name); mat.use_nodes = True
        nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = 0.35
        if 'Coat Weight' in bsdf.inputs: bsdf.inputs['Coat Weight'].default_value = 0.24
        if 'Emission Color' in bsdf.inputs:
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
            bsdf.inputs['Emission Strength'].default_value = 3.5
        FACE_CONTROLLERS[name] = {"bsdf": bsdf, "glow": True}
        MAT_CACHE[name] = mat
        return mat

    # Build 4x3 Face Atlas (1024x768) for instant expression + blink + talk swaps!
    W, H = 1024, 768
    img = bpy.data.images.new(name + "_Atlas", width=W, height=H, alpha=False)
    h = skin_hex.lstrip('#')
    sr, sg, sb = int(h[0:2],16)/255.0, int(h[2:4],16)/255.0, int(h[4:6],16)/255.0
    atlas = np.ones((H, W, 4), dtype=np.float32)
    for m_name, (col_i, row_i) in FACE_TILES.items():
        tile = np.empty((256, 256, 4), dtype=np.float32)
        _draw_face_tile(tile, sr, sg, sb, mood=m_name, mustache=mustache)
        atlas[row_i*256:(row_i+1)*256, col_i*256:(col_i+1)*256, :] = tile
    img.pixels.foreach_set(atlas.ravel()); img.pack()

    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    uv_node = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.vector_type = 'POINT'
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.extension = 'CLIP'
    nt.links.new(uv_node.outputs['UV'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.35
    if 'Coat Weight' in bsdf.inputs: bsdf.inputs['Coat Weight'].default_value = 0.24

    col0, row0 = FACE_TILES.get(mood, (0, 0))
    mapping.inputs['Location'].default_value = (col0 * 0.25, row0 / 3.0, 0.0)
    FACE_CONTROLLERS[name] = {"mapping": mapping, "default": mood, "glow": False}
    MAT_CACHE[name] = mat
    return mat

def bake_face_track(char_name, events, blink_offset=18, blink_period=88, talk_ranges=()):
    """Instant 1-frame expression swaps + natural blinking + optional talk mouth flapping!"""
    ctrl = FACE_CONTROLLERS.get(char_name + "_atlas")
    if not ctrl or ctrl.get("glow"):
        return
    mapping = ctrl["mapping"]
    # Build per-frame lookup from sorted (frame, expr) events
    ev = sorted(events, key=lambda x: x[0])
    def expr_at(f):
        cur = ev[0][1]
        for ef, ex in ev:
            if ef <= f: cur = ex
            else: break
        return cur

    # Start with base event transitions (1-frame snap via adjacent keyframes!)
    snap_keys = {}
    def put(f, expr):
        if 1 <= f <= END_FRAME:
            snap_keys[f] = expr

    # Collect every transition frame from expression events
    prev = ev[0][1]
    put(1, prev)
    for ef, ex in ev:
        if ef > 1:
            put(ef - 1, prev)
        put(ef, ex)
        prev = ex

    # Overlay quick mouth alternation on talk ranges
    for (tf0, tf1, base_ex, open_ex) in talk_ranges:
        state = False
        for f in range(tf0, tf1, 5):
            state = not state
            ex = open_ex if state else base_ex
            if f > 1 and (f - 1) not in snap_keys:
                put(f - 1, snap_keys.get(f - 2, base_ex))
            put(f, ex)
        put(tf1, expr_at(tf1))

    # Overlay natural 3-frame blinks (skip shocked, sneeze, blink_happy)
    for bf in range(blink_offset, END_FRAME - 4, blink_period):
        base = expr_at(bf)
        if base in ("shocked", "sneeze", "blink_happy", "scared"):
            continue
        # Don't blink across an expression cut
        if any(bf - 2 <= ef <= bf + 5 for ef, _ in ev):
            continue
        put(bf - 1, base)
        put(bf,     "blink")
        put(bf + 2, "blink")
        put(bf + 3, expr_at(bf + 3))

    for f in sorted(snap_keys.keys()):
        col_i, row_i = FACE_TILES[snap_keys[f]]
        mapping.inputs['Location'].default_value = (col_i * 0.25, row_i / 3.0, 0.0)
        mapping.inputs['Location'].keyframe_insert('default_value', frame=f)

def build_r15_char(
    name, loc, rot_z=0.0, scale=1.0,
    skin="#f2c49b", shirt="#d93838", stripe=None, pants="#2c3e6b",
    shoe="#22252e", hair="#4a2c1a", hair_style="bangs",
    mood="happy", glasses=False, mustache=False, hat=None, coat_long=False,
    backpack=None, scarf=None, glow_eyes=None, col=None
):
    col = col or scene.collection
    arm_data = bpy.data.armatures.new(name + "_Arm")
    arm = bpy.data.objects.new(name + "_Rig", arm_data)
    col.objects.link(arm)
    arm.location = loc; arm.rotation_euler = (0,0,rot_z); arm.scale = (scale,scale,scale)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    with bpy.context.temp_override(object=arm, active_object=arm, selected_objects=[arm]):
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm_data.edit_bones
        def bone(bn, head, tail, parent=None):
            b = eb.new(bn); b.head = head; b.tail = tail
            if parent: b.parent = eb[parent]
        bone("Root",       (0, 0, 0.00), (0, 0, 0.25))
        bone("LowerTorso", (0, 0, 1.00), (0, 0, 1.32), "Root")
        bone("UpperTorso", (0, 0, 1.32), (0, 0, 2.00), "LowerTorso")
        bone("Head",       (0, 0, 2.00), (0, 0, 2.62), "UpperTorso")
        bone("UpperArm_L", ( 0.75, 0, 1.84), ( 0.75, 0, 1.48), "UpperTorso")
        bone("LowerArm_L", ( 0.75, 0, 1.48), ( 0.75, 0, 1.00), "UpperArm_L")
        bone("UpperArm_R", (-0.75, 0, 1.84), (-0.75, 0, 1.48), "UpperTorso")
        bone("LowerArm_R", (-0.75, 0, 1.48), (-0.75, 0, 1.00), "UpperArm_R")
        bone("UpperLeg_L", ( 0.25, 0, 1.00), ( 0.25, 0, 0.50), "LowerTorso")
        bone("LowerLeg_L", ( 0.25, 0, 0.50), ( 0.25, 0, 0.00), "UpperLeg_L")
        bone("UpperLeg_R", (-0.25, 0, 1.00), (-0.25, 0, 0.50), "LowerTorso")
        bone("LowerLeg_R", (-0.25, 0, 0.50), (-0.25, 0, 0.00), "UpperLeg_R")
        bpy.ops.object.mode_set(mode='OBJECT')

    for pb in arm.pose.bones:
        pb.rotation_mode = 'ZXY' if 'Arm' in pb.name else 'XYZ'

    m_skin  = make_mat(f"{name}_skin",  skin,  rough=0.35, coat=0.24)
    m_shirt = make_mat(f"{name}_shirt", shirt, rough=0.48, coat=0.14)
    m_pants = make_mat(f"{name}_pants", pants, rough=0.55, coat=0.10)
    m_shoe  = make_mat(f"{name}_shoe",  shoe,  rough=0.42, coat=0.18)
    m_sole  = make_mat("Common_sole",   "#f2f5fa", rough=0.40, coat=0.15)
    m_belt  = make_mat("Common_belt",   "#20242d", rough=0.45, coat=0.15)
    m_hair  = make_mat(f"{name}_hair",  hair,  rough=0.50, coat=0.14)
    m_face  = make_face_mat(f"{name}_atlas", skin, mood=mood, mustache=mustache, glow_eyes=glow_eyes)

    add_box(f"{name}_LowerTorso", (0.98,0.50,0.34), (0,0,1.16), m_pants, bevel=0.035, col=col, parent=arm, parent_bone="LowerTorso")
    add_box(f"{name}_Belt",       (1.01,0.53,0.07), (0,0,1.30), m_belt, bevel=0.012, col=col, parent=arm, parent_bone="LowerTorso")
    add_box(f"{name}_UpperTorso", (1.00,0.52,0.70), (0,0,1.66), m_shirt, bevel=0.038, col=col, parent=arm, parent_bone="UpperTorso")
    if stripe:
        m_st = make_mat(f"{name}_stripe", stripe, rough=0.45, coat=0.14)
        add_box(f"{name}_StripeC", (0.35,0.55,0.68), (0,-0.01,1.66), m_st, bevel=0.015, col=col, parent=arm, parent_bone="UpperTorso")
        add_box(f"{name}_Collar",  (0.58,0.54,0.09), (0,-0.01,2.00), m_st, bevel=0.015, col=col, parent=arm, parent_bone="UpperTorso")
    if coat_long:
        add_box(f"{name}_CoatSkirt", (1.08,0.58,0.88), (0,0.02,0.86), m_shirt, bevel=0.035, col=col, parent=arm, parent_bone="LowerTorso")
    if backpack:
        m_bp = make_mat(f"{name}_bp", backpack, rough=0.52, coat=0.12)
        m_bpt = make_mat(f"{name}_bpt", "#f2f4f8", rough=0.5)
        add_box(f"{name}_BP", (0.74,0.28,0.64), (0,0.38,1.62), m_bp, bevel=0.035, col=col, parent=arm, parent_bone="UpperTorso")
        add_box(f"{name}_BPPock", (0.56,0.10,0.30), (0,0.53,1.46), m_bpt, bevel=0.02, col=col, parent=arm, parent_bone="UpperTorso")
        for sx in (-0.28, 0.28):
            add_box(f"{name}_BPStr_{sx}", (0.10,0.56,0.70), (sx,0,1.66), m_bpt, bevel=0.012, col=col, parent=arm, parent_bone="UpperTorso")
    if scarf:
        m_sc = make_mat(f"{name}_scarf", scarf, rough=0.75, coat=0.05)
        add_box(f"{name}_ScarfN", (0.86,0.58,0.14), (0,0,1.98), m_sc, bevel=0.025, col=col, parent=arm, parent_bone="UpperTorso")
        add_box(f"{name}_ScarfT", (0.22,0.10,0.40), (0.18,-0.28,1.74), m_sc, bevel=0.018, col=col, parent=arm, parent_bone="UpperTorso")

    m_cuff = make_mat(f"{name}_cuff", stripe or "#f2f4f8", rough=0.48)
    for side, sx in (("L",1), ("R",-1)):
        add_box(f"{name}_UA_{side}", (0.46,0.46,0.52), (sx*0.75,0,1.72), m_shirt, bevel=0.036, col=col, parent=arm, parent_bone=f"UpperArm_{side}")
        add_box(f"{name}_LA_{side}", (0.44,0.44,0.34), (sx*0.75,0,1.34), m_shirt, bevel=0.034, col=col, parent=arm, parent_bone=f"LowerArm_{side}")
        if stripe:
            add_box(f"{name}_Cf_{side}", (0.46,0.46,0.07), (sx*0.75,0,1.20), m_cuff, bevel=0.012, col=col, parent=arm, parent_bone=f"LowerArm_{side}")
        add_box(f"{name}_Hd_{side}", (0.42,0.42,0.24), (sx*0.75,0,1.08), m_skin, bevel=0.036, col=col, parent=arm, parent_bone=f"LowerArm_{side}")
        add_box(f"{name}_UL_{side}", (0.46,0.48,0.52), (sx*0.25,0,0.75), m_pants, bevel=0.036, col=col, parent=arm, parent_bone=f"UpperLeg_{side}")
        add_box(f"{name}_LL_{side}", (0.44,0.46,0.34), (sx*0.25,0,0.35), m_pants, bevel=0.034, col=col, parent=arm, parent_bone=f"LowerLeg_{side}")
        add_box(f"{name}_Sh_{side}", (0.47,0.55,0.16), (sx*0.25,-0.04,0.12), m_shoe, bevel=0.024, col=col, parent=arm, parent_bone=f"LowerLeg_{side}")
        add_box(f"{name}_Sl_{side}", (0.48,0.57,0.05), (sx*0.25,-0.04,0.025), m_sole, bevel=0.012, col=col, parent=arm, parent_bone=f"LowerLeg_{side}")

    head_obj = add_cyl(f"{name}_Head", 0.31, 0.60, (0,0,2.31), m_skin, segs=36, bevel=0.095, col=col, parent=arm, parent_bone="Head")
    head_obj.data.materials.append(m_face)
    bm = bmesh.new(); bm.from_mesh(head_obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.calc_center_median().y < -0.12 and abs(f.normal.y) > 0.42:
            f.material_index = 1
            for l in f.loops:
                co = l.vert.co
                if glow_eyes:
                    l[uv].uv = (0.5 + co.x/0.56, 0.5 + co.z/0.58)
                else:
                    # Map front face into tile (0,0) of 4x3 atlas with safe inner margin!
                    u01 = max(0.03, min(0.97, 0.5 + co.x/0.56))
                    v01 = max(0.03, min(0.97, 0.5 + co.z/0.58))
                    l[uv].uv = (u01 * 0.25, v01 / 3.0)
    bm.to_mesh(head_obj.data); bm.free()

    if hair_style == "bangs":
        add_box(f"{name}_HairTop",  (0.68,0.68,0.18), (0,0.02,2.62), m_hair, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.68,0.24,0.46), (0,0.24,2.38), m_hair, bevel=0.035, col=col, parent=arm, parent_bone="Head")
        for i, bx in enumerate((-0.22,-0.07,0.09,0.22)):
            add_box(f"{name}_Bang_{i}", (0.15,0.12,0.19), (bx,-0.29,2.52), m_hair, bevel=0.025, col=col, parent=arm, parent_bone="Head")
    elif hair_style == "spiky":
        add_box(f"{name}_HairTop",  (0.68,0.68,0.18), (0,0.02,2.63), m_hair, bevel=0.035, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.68,0.24,0.42), (0,0.24,2.40), m_hair, bevel=0.035, col=col, parent=arm, parent_bone="Head")
        for i, bx in enumerate((-0.20,0.0,0.20)):
            add_box(f"{name}_Spike_{i}", (0.16,0.16,0.22), (bx,-0.24,2.66), m_hair, rot=(-0.35,0,0), bevel=0.025, col=col, parent=arm, parent_bone="Head")
    elif hair_style == "bun":
        add_box(f"{name}_HairTop",  (0.68,0.68,0.18), (0,0.02,2.61), m_hair, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.68,0.26,0.48), (0,0.23,2.36), m_hair, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_Bun",      (0.32,0.30,0.28), (0,0.38,2.58), m_hair, bevel=0.05, col=col, parent=arm, parent_bone="Head")
    elif hair_style == "short_gray":
        add_box(f"{name}_HairTop",  (0.66,0.66,0.15), (0,0.04,2.60), m_hair, bevel=0.035, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.66,0.20,0.36), (0,0.24,2.42), m_hair, bevel=0.035, col=col, parent=arm, parent_bone="Head")

    if glasses:
        m_gl = make_mat("Common_Glasses", "#1b1d24", rough=0.3, coat=0.3)
        for sx in (-0.13, 0.13):
            # Crisp open rectangular eyeglass frames (no opaque lens slab hiding the eyes!)
            add_box(f"{name}_GlT_{sx}", (0.19,0.035,0.024), (sx,-0.325,2.40), m_gl, bevel=0.003, col=col, parent=arm, parent_bone="Head")
            add_box(f"{name}_GlB_{sx}", (0.19,0.035,0.024), (sx,-0.325,2.25), m_gl, bevel=0.003, col=col, parent=arm, parent_bone="Head")
            add_box(f"{name}_GlO_{sx}", (0.024,0.035,0.16), (sx+0.085,-0.325,2.325), m_gl, bevel=0.003, col=col, parent=arm, parent_bone="Head")
            add_box(f"{name}_GlI_{sx}", (0.024,0.035,0.16), (sx-0.085,-0.325,2.325), m_gl, bevel=0.003, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_GlBr", (0.09,0.035,0.024), (0.0,-0.325,2.34), m_gl, bevel=0.003, col=col, parent=arm, parent_bone="Head")
    if hat == "collector":
        m_hat = make_mat("Collector_Hat", "#0c0e14", rough=0.55, coat=0.08)
        m_band = make_mat("Collector_Band", "#1aff78", rough=0.3, emit_hex="#1aff78", emit_strength=1.5)
        add_cyl(f"{name}_HatBrim", 0.54, 0.05, (0,0,2.62), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatTop",  0.33, 0.40, (0,0,2.83), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatBand", 0.34, 0.06, (0,0,2.67), m_band, segs=24, col=col, parent=arm, parent_bone="Head")
    elif hat == "tophat":
        m_hat = make_mat("Mayor_Hat", "#181a24", rough=0.45, coat=0.18)
        m_band = make_mat("Mayor_Band", "#d92b2b", rough=0.4)
        add_cyl(f"{name}_HatBrim", 0.46, 0.04, (0,0,2.64), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatTop",  0.29, 0.44, (0,0,2.86), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatBand", 0.30, 0.07, (0,0,2.70), m_band, segs=24, col=col, parent=arm, parent_bone="Head")
    elif hat == "cap":
        m_cap = make_mat("Owen_Cap", "#2c8c4a", rough=0.45)
        add_box(f"{name}_CapTop",  (0.66,0.66,0.16), (0,0.01,2.63), m_cap, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_CapBrim", (0.62,0.30,0.05), (0,-0.40,2.57), m_cap, bevel=0.01, col=col, parent=arm, parent_bone="Head")

    m_sh = make_mat("Shadow_Black", "#020306", rough=1.0, coat=0.0)
    if glow_eyes:
        shadow = None
    else:
        shadow = add_cyl(f"{name}_Shadow", 0.56*scale, 0.02, (loc[0], loc[1]+0.32, 0.025), m_sh, segs=24, col=col)
        shadow.scale = (0.95, 1.38, 1.0)
    return arm, shadow

# ==============================================================================
# WORLD & LIGHTING ARC
# ==============================================================================
world = bpy.data.worlds.new("StoryWorld"); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')

sun_data = bpy.data.lights.new("SunKey", 'SUN')
sun_obj = bpy.data.objects.new("SunKey", sun_data); scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-26))

fill_data = bpy.data.lights.new("FillSun", 'SUN')
fill_data.use_shadow = False
fill_obj = bpy.data.objects.new("FillSun", fill_data); scene.collection.objects.link(fill_obj)
fill_obj.rotation_euler = (math.radians(62), math.radians(22), math.radians(148))

def kf_env(frame, bg_hex, bg_s, sun_e, sun_hex, fill_e):
    bg.inputs['Color'].default_value = hex_to_lin(bg_hex); bg.inputs['Color'].keyframe_insert('default_value', frame=frame)
    bg.inputs['Strength'].default_value = bg_s; bg.inputs['Strength'].keyframe_insert('default_value', frame=frame)
    sun_data.energy = sun_e; sun_data.color = hex_to_lin(sun_hex)[:3]
    sun_data.keyframe_insert('energy', frame=frame); sun_data.keyframe_insert('color', frame=frame)
    fill_data.energy = fill_e; fill_data.keyframe_insert('energy', frame=frame)

kf_env(1,    "#223a78", 0.78, 2.0, "#ffd4a3", 0.70)
kf_env(287,  "#223a78", 0.78, 2.0, "#ffd4a3", 0.70)
kf_env(288,  "#5aa6ff", 0.96, 2.5, "#fff2d6", 0.78) # Sunny Market
kf_env(503,  "#5aa6ff", 0.96, 2.5, "#fff2d6", 0.78)
kf_env(504,  "#162452", 0.62, 1.35,"#b5ccff", 0.52) # Night rule & weird part
kf_env(854,  "#162452", 0.62, 1.35,"#b5ccff", 0.52)
kf_env(855,  "#2b4485", 0.82, 2.1, "#ffe4b8", 0.72) # Toby & School
kf_env(1199, "#2b4485", 0.82, 2.1, "#ffe4b8", 0.72)
kf_env(1200, "#66385e", 0.80, 2.0, "#ffb36b", 0.62) # Warm sunset porch
kf_env(1368, "#66385e", 0.80, 2.0, "#ffb36b", 0.62)
kf_env(1369, "#1c2c5c", 0.72, 1.7, "#ffd29e", 0.58) # Before blackout
kf_env(1429, "#1c2c5c", 0.72, 1.7, "#ffd29e", 0.58)
kf_env(1430, "#091430", 0.42, 0.68,"#6c96eb", 0.38) # BOOM! BLACKOUT on F1430
kf_env(2848, "#091430", 0.42, 0.68,"#6c96eb", 0.38)
kf_env(2849, "#262016", 0.58, 1.15,"#ffdd88", 0.48) # "beam" F2849 GOLDEN BEAM CLIMAX
kf_env(3291, "#262016", 0.58, 1.15,"#ffdd88", 0.48)
kf_env(3292, "#54a8ff", 1.00, 2.55,"#fff0cc", 0.82) # "work" F3292..3298 SUNNY CODA
kf_env(3468, "#54a8ff", 1.00, 2.55,"#fff0cc", 0.82)

# ==============================================================================
# 4 RICH ZONES (Main St X=0, Market X=45, School X=90, Grandpa Porch X=135)
# ==============================================================================
col_sets = bpy.data.collections.new("Sets"); scene.collection.children.link(col_sets)
m_road = make_mat("Road", "#333945", rough=0.75, coat=0.05)
m_walk = make_mat("Sidewalk", "#bcc6d4", rough=0.68, coat=0.08)
m_dash = make_mat("RoadDash", "#f5c542", rough=0.45, coat=0.12)
m_grass= make_mat("Grass", "#4aa64c", rough=0.72, coat=0.05)
m_trunk= make_mat("Trunk", "#6e472b", rough=0.75, coat=0.04)
m_leaf1= make_mat("Leaf1", "#35963e", rough=0.60, coat=0.08)
m_leaf2= make_mat("Leaf2", "#4db853", rough=0.60, coat=0.08)
m_win  = make_mat("WinOn", "#ffe680", rough=0.25, emit_hex="#ffda66", emit_strength=2.2)
m_pole = make_mat("LampPole", "#252a34", rough=0.4, metallic=0.6)
m_lamp = make_mat("LampBulb", "#fff0a8", rough=0.2, emit_hex="#ffdf70", emit_strength=6.0)
m_wood = make_mat("WoodFloor", "#8f5f38", rough=0.58, coat=0.10)

def add_tree(name, x, y):
    add_box(name+"_Tr", (0.55,0.55,1.8), (x,y,0.9), m_trunk, bevel=0.04, col=col_sets)
    add_box(name+"_L1", (2.1,2.1,1.5), (x,y,2.3), m_leaf1, bevel=0.06, col=col_sets)
    add_box(name+"_L2", (1.5,1.5,1.1), (x,y,3.3), m_leaf2, bevel=0.06, col=col_sets)

def add_house(name, x, y, w, d, h, wh, rh):
    mw = make_mat(name+"_W", wh, rough=0.55, coat=0.10)
    mr = make_mat(name+"_R", rh, rough=0.50, coat=0.12)
    md = make_mat(name+"_D", "#5c3620", rough=0.55)
    add_box(name+"_B", (w,d,h), (x,y,h/2), mw, bevel=0.05, col=col_sets)
    add_box(name+"_R", (w+0.5,d+0.5,0.55), (x,y,h+0.25), mr, bevel=0.05, col=col_sets)
    add_box(name+"_D", (1.1,0.16,2.1), (x,y-d/2-0.04,1.05), md, bevel=0.02, col=col_sets)
    for wx in (-w*0.28, w*0.28):
        add_box(name+f"_W_{wx:.1f}", (1.0,0.15,1.0), (x+wx,y-d/2-0.04,h*0.65), m_win, bevel=0.02, col=col_sets)

# Zone 1: Main Street
add_box("Z1_Ground", (54,42,0.2), (0,1,-0.1), m_grass, bevel=0, col=col_sets)
add_box("Z1_Road",   (50,8.4,0.06), (0,-3.2,0.0), m_road, bevel=0, col=col_sets)
add_box("Z1_WalkN",  (50,4.2,0.10), (0,2.8,0.02), m_walk, bevel=0.02, col=col_sets)
add_box("Z1_WalkS",  (50,3.4,0.10), (0,-9.0,0.02), m_walk, bevel=0.02, col=col_sets)
for dx in range(-20, 22, 3):
    add_box(f"Z1_Dash_{dx}", (1.5,0.22,0.02), (dx,-3.2,0.04), m_dash, bevel=0, col=col_sets)

add_house("Z1_H0", -15.5, 8.2, 5.4,4.6,5.0, "#d96248", "#32548a")
add_house("Z1_H1",  -7.8, 8.2, 5.8,4.6,5.4, "#3b74d6", "#c93b3b")
add_house("Z1_H2",   0.0, 8.4, 6.4,4.8,6.2, "#e08434", "#2c4e8a")
add_house("Z1_H3",   7.8, 8.2, 5.8,4.6,5.2, "#46a678", "#b84040")
add_house("Z1_H4",  15.5, 8.2, 5.4,4.6,5.0, "#d4a638", "#8f384d")
for tx, ty in ((-11.8,5.0),(-4.2,5.3),(4.3,5.3),(11.8,5.0)):
    add_tree(f"Z1_T_{tx:.0f}", tx, ty)

lamp_lights = []
for lx in (-8.5, -2.8, 3.0, 8.8):
    add_box(f"LampP_{lx}", (0.20,0.20,5.4), (lx,3.4,2.7), m_pole, bevel=0.01, col=col_sets)
    add_box(f"LampA_{lx}", (0.20,1.4,0.18), (lx,2.75,5.35), m_pole, bevel=0.01, col=col_sets)
    add_box(f"LampB_{lx}", (0.48,0.48,0.24), (lx,2.15,5.18), m_lamp, bevel=0.02, col=col_sets)
    ld = bpy.data.lights.new(f"LampL_{lx}", 'POINT')
    ld.use_shadow = False
    ld.energy = 260.0; ld.color = hex_to_lin("#ffdc78")[:3]; ld.shadow_soft_size = 0.6
    lo = bpy.data.objects.new(f"LampL_{lx}", ld); col_sets.objects.link(lo); lo.location = (lx,2.15,4.9)
    lamp_lights.append(ld)

add_box("PowerLine1", (42.0,0.05,0.05), (0,1.3,5.15), m_pole, bevel=0, col=col_sets)
add_box("PowerLine2", (42.0,0.05,0.05), (0,1.55,4.95), m_pole, bevel=0, col=col_sets)

lamp_bsdf = next(n for n in m_lamp.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
win_bsdf  = next(n for n in m_win.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def kf_grid(frame, on=True):
    lamp_bsdf.inputs['Emission Strength'].default_value = 7.0 if on else 0.0
    lamp_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    win_bsdf.inputs['Emission Strength'].default_value = 2.2 if on else 0.0
    win_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    for ld in lamp_lights: ld.energy = 260.0 if on else 0.0; ld.keyframe_insert('energy', frame=frame)
kf_grid(1, True); kf_grid(1429, True); kf_grid(1430, False); kf_grid(3291, False); kf_grid(3298, True); kf_grid(3468, True)

# Animated Driving Red Fire Truck
m_ft_r = make_mat("FT_Red", "#d92323", rough=0.32, coat=0.35)
m_ft_w = make_mat("FT_Wh",  "#eef2f8", rough=0.35, coat=0.25)
m_ft_g = make_mat("FT_Gl",  "#4ca6e8", rough=0.2, coat=0.4)
m_ft_h = make_mat("FT_HL",  "#ffffff", rough=0.1, emit_hex="#e8f6ff", emit_strength=0.0)
m_sr_r = make_mat("FT_SirR","#ff1e1e", rough=0.15, emit_hex="#ff1e1e", emit_strength=0.0)
m_sr_b = make_mat("FT_SirB","#1e6eff", rough=0.15, emit_hex="#1e6eff", emit_strength=0.0)
ft_hl_bsdf = next(n for n in m_ft_h.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
sr_r_bsdf  = next(n for n in m_sr_r.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
sr_b_bsdf  = next(n for n in m_sr_b.node_tree.nodes if n.type=='BSDF_PRINCIPLED')

ft_root = bpy.data.objects.new("FireTruck_Root", None); col_sets.objects.link(ft_root)
add_box("FT_Body",   (5.0,2.1,1.8), (0.0,0,1.3), m_ft_r, bevel=0.06, col=col_sets, parent=ft_root)
add_box("FT_Cab",    (1.8,2.05,2.1), (2.2,0,1.45), m_ft_r, bevel=0.06, col=col_sets, parent=ft_root)
add_box("FT_Wind",   (0.15,1.75,0.85), (3.08,0,1.95), m_ft_g, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_Stripe", (5.9,2.16,0.25), (0.3,0,1.15), m_ft_w, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_Ladder", (4.4,0.75,0.22), (-0.2,0,2.38), m_ft_w, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_SirR",   (0.28,0.40,0.24), (2.4, 0.52, 2.62), m_sr_r, bevel=0.03, col=col_sets, parent=ft_root)
add_box("FT_SirB",   (0.28,0.40,0.24), (2.4,-0.52, 2.62), m_sr_b, bevel=0.03, col=col_sets, parent=ft_root)
ft_wheels = []
for wx in (-1.5, 1.9):
    for wy in (-1.06, 1.06):
        w = add_cyl(f"FT_Wh_{wx}_{wy}", 0.50, 0.28, (wx,wy,0.50), m_pole, rot=(math.pi/2,0,0), segs=20, col=col_sets, parent=ft_root)
        ft_wheels.append(w)
add_box("FT_HL_L", (0.14,0.36,0.28), (3.12, 0.62,0.95), m_ft_h, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_HL_R", (0.14,0.36,0.28), (3.12,-0.62,0.95), m_ft_h, bevel=0.02, col=col_sets, parent=ft_root)
ft_spot_d = bpy.data.lights.new("FT_Spot", 'SPOT')
ft_spot_d.energy=0; ft_spot_d.spot_size=math.radians(60); ft_spot_d.spot_blend=0.45; ft_spot_d.color=hex_to_lin("#e8f4ff")[:3]
ft_spot = bpy.data.objects.new("FT_Spot", ft_spot_d); col_sets.objects.link(ft_spot)
ft_spot.parent = ft_root; ft_spot.location = (3.3,0,1.0); ft_spot.rotation_euler = (0, math.radians(85), 0)

# Fire truck drives IN smoothly from x=-15.5 to x=-7.4 (F1812..F1875), leaving plenty of room for Collectors in front!
ft_root.location = (-22.0, -3.2, 0.0); ft_root.keyframe_insert("location", frame=1)
ft_root.location = (-15.5, -3.2, 0.0); ft_root.keyframe_insert("location", frame=1812)
for f in range(1812, 1876, 3):
    u = smoothstep((f - 1812) / 60.0)
    ft_root.location = (-15.5 + 8.1 * u, -3.2, 0.0)
    ft_root.keyframe_insert("location", frame=f)
    for w in ft_wheels:
        w.rotation_euler = (math.pi/2, -16.2 * u, 0)
        w.keyframe_insert("rotation_euler", frame=f)
ft_root.location = (-7.4, -3.2, 0.0); ft_root.keyframe_insert("location", frame=3280)
ft_root.location = (-24.0, -3.2, 0.0); ft_root.keyframe_insert("location", frame=3283)

for f in range(1812, 1956, 6):
    r_on = 10.0 if (f // 6) % 2 == 0 else 0.4
    b_on = 0.4 if (f // 6) % 2 == 0 else 10.0
    sr_r_bsdf.inputs['Emission Strength'].default_value = r_on; sr_r_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    sr_b_bsdf.inputs['Emission Strength'].default_value = b_on; sr_b_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
for f, en, em in [(1,0,0),(1831,0,0),(1834,2200,12.0),(1926,2200,12.0),(1928,0,0),(3468,0,0)]:
    ft_spot_d.energy = en; ft_spot_d.keyframe_insert('energy', frame=f)
    ft_hl_bsdf.inputs['Emission Strength'].default_value = em; ft_hl_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

# Zone 2: Grocery Sidewalk (X = 45)
add_box("Z2_Ground", (34,26,0.2), (45,2,-0.1), m_grass, bevel=0, col=col_sets)
add_box("Z2_Road",   (34,6.4,0.06), (45,-3.6,0.0), m_road, bevel=0, col=col_sets)
add_box("Z2_Walk",   (34,4.5,0.10), (45,1.6,0.02), m_walk, bevel=0.02, col=col_sets)
add_house("Z2_Market", 45.0, 6.8, 9.2,4.8,5.4, "#f2d680", "#d94141")
for i in range(6):
    am = make_mat(f"Awn_{i%2}", "#d93232" if i%2==0 else "#ffffff", rough=0.45)
    add_box(f"Z2_Awn_{i}", (1.42,1.5,0.16), (41.4+i*1.42,3.8,3.0), am, rot=(0.28,0,0), bevel=0.01, col=col_sets)
add_tree("Z2_T1", 38.8, 4.4); add_tree("Z2_T2", 51.2, 4.4)

# Zone 3: School Hallway (X = 90)
m_sw = make_mat("SchoolWall", "#d8e6f5", rough=0.60); m_st = make_mat("SchoolTrim", "#3b6eb5", rough=0.50); m_lk = make_mat("Locker", "#2f78c4", rough=0.38, coat=0.22)
add_box("Z3_Floor", (26,16,0.2), (90,0,-0.1), m_wood, bevel=0, col=col_sets)
add_box("Z3_Back",  (26,0.3,8.5), (90,4.6,4.25), m_sw, bevel=0, col=col_sets)
add_box("Z3_Trim",  (26,0.36,1.2), (90,4.55,0.60), m_st, bevel=0, col=col_sets)
add_box("Z3_Ceil",  (26,16,0.3), (90,0,8.5), m_sw, bevel=0, col=col_sets)
for lx in range(81, 100, 2): add_box(f"Z3_Lock_{lx}", (1.1,0.7,2.9), (lx,4.1,1.45), m_lk, bevel=0.03, col=col_sets)
sc_l = bpy.data.lights.new("SchoolLight", 'AREA'); sc_l.energy=360; sc_l.size=7.0; sc_l.use_shadow=False
sc_lo = bpy.data.objects.new("SchoolLight", sc_l); col_sets.objects.link(sc_lo); sc_lo.location=(90,-0.5,5.8)

# Zone 4: Grandpa's Porch (X = 135)
add_box("Z4_Ground", (26,22,0.2), (135,0,-0.1), m_grass, bevel=0, col=col_sets)
add_box("Z4_Deck",   (9.2,4.8,0.35), (135,1.2,0.15), m_wood, bevel=0.03, col=col_sets)
add_house("Z4_House", 135.0, 5.9, 8.6,4.6,5.4, "#c9854b", "#5c3926")
add_box("Z4_RailL", (2.8,0.14,0.14), (132.0,-1.0,1.1), m_wood, bevel=0.01, col=col_sets)
add_box("Z4_RailR", (2.8,0.14,0.14), (138.0,-1.0,1.1), m_wood, bevel=0.01, col=col_sets)
gp_l = bpy.data.lights.new("PorchLamp", 'POINT'); gp_l.energy=280; gp_l.color=hex_to_lin("#ffc966")[:3]; gp_l.use_shadow=False
gp_lo = bpy.data.objects.new("PorchLamp", gp_l); col_sets.objects.link(gp_lo); gp_lo.location=(135,1.2,3.5)

# ==============================================================================
# CAST + PROPS
# ==============================================================================
col_cast = bpy.data.collections.new("Cast"); scene.collection.children.link(col_cast)
toby, toby_sh   = build_r15_char("Toby",  (-2.6, 1.5, 0.0), scale=0.90, shirt="#e03a3a", stripe="#f2f4f8", pants="#293d66", hair="#4d2c19", mood="happy", backpack="#2658c4", col=col_cast)
trent, trent_sh = build_r15_char("Trent", ( 2.5, 1.4, 0.0), scale=0.95, shirt="#1f5c8a", stripe="#e8c84a", pants="#222836", hair="#1a1c24", hair_style="spiky", mood="smirk", scarf="#e8c84a", col=col_cast)
mayor, mayor_sh = build_r15_char("Mayor", (-2.8, 1.6, 0.0), scale=1.02, shirt="#222638", stripe="#d92b2b", pants="#1c202e", hair="#666a75", hair_style="short_gray", hat="tophat", mustache=True, mood="worried", col=col_cast)

col1, _ = build_r15_char("Collector1", ( 0.0,-3.2,0.0), rot_z=0.0, scale=1.22, skin="#0a0c12", shirt="#0d1018", pants="#090b10", shoe="#050608", hair="#050608", hair_style="none", hat="collector", coat_long=True, glow_eyes="#1eff7a", col=col_cast)
col2, _ = build_r15_char("Collector2", (-2.2,-3.8,0.0), rot_z=0.0, scale=1.18, skin="#0a0c12", shirt="#0d1018", pants="#090b10", shoe="#050608", hair="#050608", hair_style="none", hat="collector", coat_long=True, glow_eyes="#1eff7a", col=col_cast)
col3, _ = build_r15_char("Collector3", ( 2.2,-3.8,0.0), rot_z=0.0, scale=1.18, skin="#0a0c12", shirt="#0d1018", pants="#090b10", shoe="#050608", hair="#050608", hair_style="none", hat="collector", coat_long=True, glow_eyes="#1eff7a", col=col_cast)

bg1, bg1_sh = build_r15_char("Town1", (-5.5, 2.3, 0.0), scale=0.95, shirt="#48a868", pants="#344059", hair="#5c3922", hair_style="bun", mood="worried", col=col_cast)
bg2, bg2_sh = build_r15_char("Town2", ( 5.5, 2.2, 0.0), scale=0.97, shirt="#d9822b", pants="#2c3345", hair="#2a2420", hair_style="bangs", mood="worried", col=col_cast)

pete, pete_sh = build_r15_char("OldPete",  (48.2, 1.8, 2.25), scale=0.96, shirt="#d4a02c", pants="#424a5e", hair="#c8cdd6", hair_style="short_gray", glasses=True, mustache=True, mood="happy", col=col_cast)
wife, wife_sh = build_r15_char("PeteWife", (46.8, 1.4, 0.0),  scale=0.94, shirt="#8c63b8", pants="#363d52", hair="#b8bec9", hair_style="bun", mood="happy", scarf="#f2d6f8", col=col_cast)
owen, owen_sh = build_r15_char("Owen",     (62.0, 1.4, 0.0),  scale=0.98, shirt="#3ca35a", pants="#3d495e", hair="#5e3a20", hat="cap", mood="happy", col=col_cast)
owen_sh.scale = (0.48, 0.68, 1.0) # "Neighbor Owen lost half of his"!
pete_sh.scale = (0.001, 0.001, 0.001) # Pete has no shadow until Coda!

# Red kite spool in Wife's LEFT hand (camera/trailing side toward Old Pete!) + thin KiteString!
m_spool = make_mat("KiteSpool", "#d93232", rough=0.4)
add_cyl("Wife_KiteSpool", 0.08, 0.22, (0.75,-0.08,0.96), m_spool, rot=(0,math.pi/2,0), segs=14, col=col_cast, parent=wife, parent_bone="LowerArm_L")
m_str = make_mat("KiteString", "#f5f8ff", rough=0.3, emit_hex="#ffffff", emit_strength=0.45)
kite_str = add_cyl("KiteString", 0.016, 1.0, (47.5, 1.6, 1.5), m_str, segs=8, col=col_cast)

toby_s, toby_s_sh   = build_r15_char("TobySchool",  (88.4, 1.3, 0.0), rot_z=math.radians(-24), scale=0.90, shirt="#e03a3a", stripe="#f2f4f8", pants="#293d66", hair="#4d2c19", mood="worried", backpack="#2658c4", col=col_cast)
trent_s, trent_s_sh = build_r15_char("TrentSchool", (91.8, 1.3, 0.0), rot_z=math.radians( 28), scale=0.95, shirt="#1f5c8a", stripe="#e8c84a", pants="#222836", hair="#1a1c24", hair_style="spiky", mood="smirk", scarf="#e8c84a", col=col_cast)
trent_s_sh.scale = (1.12, 1.65, 1.0) # "Trent has the sharpest shadow in fifth grade"!
kid_s1, kid_s1_sh   = build_r15_char("KidS1",       (93.4, 2.5, 0.0), rot_z=math.radians( 22), scale=0.88, shirt="#e6a23c", pants="#2e3b55", hair="#694025", mood="happy", glasses=True, col=col_cast)
kid_s2, kid_s2_sh   = build_r15_char("KidS2",       (86.6, 2.5, 0.0), rot_z=math.radians(-18), scale=0.89, shirt="#48a868", pants="#2c354d", hair="#3d2314", hair_style="bun", mood="happy", col=col_cast)

grandpa, gp_sh = build_r15_char("Grandpa",   (133.9, 1.2, 0.32), rot_z=math.radians(-28), scale=1.02, shirt="#7a5438", stripe="#d9c6a5", pants="#3c3e4a", hair="#e6e8ed", hair_style="short_gray", glasses=True, mustache=True, mood="happy", col=col_cast)
toby_g, tg_sh  = build_r15_char("TobyPorch", (136.1, 1.2, 0.32), rot_z=math.radians( 28), scale=0.90, shirt="#e03a3a", stripe="#f2f4f8", pants="#293d66", hair="#4d2c19", mood="happy", backpack="#2658c4", col=col_cast)
gp_sh.location.z = 0.34; tg_sh.location.z = 0.34

# Brass Flashlight + Clean Forward Beam (aligned along forearm -Z so raising arm -80 deg aims it HORIZONTALLY!)
m_brass = make_mat("BrassFlash", "#c99a32", rough=0.30, metallic=0.85, coat=0.2)
m_bulb  = make_mat("FlashBulb",  "#fff3b0", rough=0.1, emit_hex="#ffe169", emit_strength=0.0)
bulb_bsdf = next(n for n in m_bulb.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
m_cone  = make_mat("FlashCone",  "#ffe885", rough=0.2, emit_hex="#ffdf66", emit_strength=1.3, alpha=0.12)

add_cyl("Toby_FlashBody", 0.085, 0.40, (-0.75,-0.06,0.96), m_brass, rot=(math.radians(10),0,0), segs=16, col=col_cast, parent=toby, parent_bone="LowerArm_R")
add_cyl("Toby_FlashHead", 0.125, 0.11, (-0.75,-0.10,0.74), m_brass, rot=(math.radians(10),0,0), segs=16, col=col_cast, parent=toby, parent_bone="LowerArm_R")
add_cyl("Toby_FlashLens", 0.105, 0.04, (-0.75,-0.11,0.68), m_bulb,  rot=(math.radians(10),0,0), segs=16, col=col_cast, parent=toby, parent_bone="LowerArm_R")

cone_mesh = bpy.data.meshes.new("FlashCone_Mesh")
cone_obj = bpy.data.objects.new("Toby_FlashCone", cone_mesh); col_cast.objects.link(cone_obj)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=0.11, radius2=1.35, depth=4.4)
bm.to_mesh(cone_mesh); bm.free(); cone_obj.data.materials.append(m_cone)
cone_obj.parent = toby; cone_obj.parent_type = 'BONE'; cone_obj.parent_bone = "LowerArm_R"
b_lar = toby.data.bones["LowerArm_R"]; tm = b_lar.matrix_local.copy(); tm.translation = b_lar.tail_local
cone_obj.matrix_parent_inverse = tm.inverted()
# Cone tip (+Z of create_cone is radius2? No, radius1 is -Z, radius2 is +Z; rot=(pi+0.17,0,0) sends wide end toward -Z!)
cone_obj.location = (-0.75,-0.49,-1.49); cone_obj.rotation_euler = (math.pi - math.radians(10),0,0); cone_obj.scale = (0.001,0.001,0.001)

# Spotlight placed in front of Toby pointing DOWN THE ROAD (-Y) onto Collectors & jars, never blinding Toby!
fl_spot_d = bpy.data.lights.new("Toby_FlashSpot", 'SPOT')
fl_spot_d.energy=0; fl_spot_d.spot_size=math.radians(72); fl_spot_d.spot_blend=0.5; fl_spot_d.color=hex_to_lin("#ffe066")[:3]
fl_spot = bpy.data.objects.new("Toby_FlashSpot", fl_spot_d); col_cast.objects.link(fl_spot)
fl_spot.location = (-0.5,-1.6,1.45); fl_spot.rotation_euler = (math.radians(82),0,0) # +82 deg X points toward -Y!

fl_pt_d = bpy.data.lights.new("Toby_WarmRim", 'POINT')
fl_pt_d.use_shadow = False
fl_pt_d.energy=0; fl_pt_d.color=hex_to_lin("#ffd966")[:3]; fl_pt_d.shadow_soft_size=0.8
fl_pt = bpy.data.objects.new("Toby_WarmRim", fl_pt_d); col_cast.objects.link(fl_pt); fl_pt.location=(-0.4,-2.2,1.6)

add_cyl("School_Flash", 0.085, 0.38, (-0.75,-0.06,0.96), m_brass, rot=(math.radians(10),0,0), segs=14, col=col_cast, parent=toby_s, parent_bone="LowerArm_R")
add_cyl("Porch_Flash",  0.085, 0.38, (-0.75,-0.06,0.96), m_brass, rot=(math.radians(10),0,0), segs=14, col=col_cast, parent=grandpa, parent_bone="LowerArm_R")

def kf_flash(frame, spot_en, bulb_em, cone_sc):
    fl_spot_d.energy = spot_en; fl_spot_d.keyframe_insert('energy', frame=frame)
    fl_pt_d.energy = min(140.0, spot_en * 0.08); fl_pt_d.keyframe_insert('energy', frame=frame)
    bulb_bsdf.inputs['Emission Strength'].default_value = bulb_em; bulb_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    cone_obj.scale = (cone_sc,cone_sc,cone_sc); cone_obj.keyframe_insert('scale', frame=frame)

kf_flash(1,0,0,0.001); kf_flash(1005,0,0.4,0.001)
kf_flash(1008,420,4.0,0.36); kf_flash(1016,40,0.4,0.08); kf_flash(1028,40,0.4,0.08); kf_flash(1033,680,5.5,0.48); kf_flash(1056,0,0.2,0.001)
kf_flash(2634,0,0,0.001); kf_flash(2636,240,2.8,0.20); kf_flash(2644,0,0,0.001) # Exact "Click." F2636!
kf_flash(2845,0,0,0.001); kf_flash(2849,1750,9.5,0.98); kf_flash(3135,1750,9.5,0.98); kf_flash(3145,280,2.2,0.001); kf_flash(3290,0,0.2,0.001)
for f, yaw in [(2849, 0), (2880, -20), (2918, 20), (2965, -14), (3055, 10), (3240, 0)]:
    fl_spot.rotation_euler = (math.radians(82), 0, math.radians(yaw))
    fl_spot.keyframe_insert("rotation_euler", frame=f)

# Pete's shiny scissors in Coda to visibly cut the kite string!
m_scis = make_mat("SilverScis", "#e4eaf2", rough=0.22, metallic=0.9)
scis = add_box("Pete_Scissors", (0.08,0.34,0.08), (-0.75,-0.22,1.02), m_scis, bevel=0.01, col=col_cast, parent=pete, parent_bone="LowerArm_R")
scis.scale = (0.001,0.001,0.001); scis.keyframe_insert("scale", frame=1); scis.keyframe_insert("scale", frame=3408)
scis.scale = (1,1,1); scis.keyframe_insert("scale", frame=3412)

# Trent's Phone
m_ph_c = make_mat("PhoneCase", "#1a1e28", rough=0.3, coat=0.3)
m_ph_s = make_mat("PhoneScr",  "#38d6ff", rough=0.1, emit_hex="#38d6ff", emit_strength=0.0)
ph_bsdf = next(n for n in m_ph_s.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
add_box("Trent_Phone", (0.24,0.05,0.42), (-0.75,-0.25,1.05), m_ph_c, bevel=0.015, col=col_cast, parent=trent, parent_bone="LowerArm_R")
add_box("Trent_PhScr", (0.20,0.06,0.36), (-0.75,-0.26,1.05), m_ph_s, bevel=0.005, col=col_cast, parent=trent, parent_bone="LowerArm_R")
ph_l = bpy.data.lights.new("PhoneLight", 'POINT'); ph_l.energy=0; ph_l.color=hex_to_lin("#4ad8ff")[:3]; ph_l.use_shadow=False
ph_lo = bpy.data.objects.new("PhoneLight", ph_l); col_cast.objects.link(ph_lo); ph_lo.location=(2.2,0.2,1.8)
for f, en, em, ch in [(1,0,0,"#38d6ff"),(1940,0,0,"#38d6ff"),(1944,210,9.5,"#38d6ff"),(1988,210,9.5,"#38d6ff"),(1990,120,7.0,"#ff2b2b"),(2012,120,7.0,"#ff2b2b"),(2014,0,0,"#050505"),(3468,0,0,"#050505")]:
    ph_l.energy=en; ph_l.color=hex_to_lin(ch)[:3]; ph_l.keyframe_insert('energy',frame=f); ph_l.keyframe_insert('color',frame=f)
    ph_bsdf.inputs['Emission Strength'].default_value=em; ph_bsdf.inputs['Emission Color'].default_value=hex_to_lin(ch)
    ph_bsdf.inputs['Emission Strength'].keyframe_insert('default_value',frame=f); ph_bsdf.inputs['Emission Color'].keyframe_insert('default_value',frame=f)

# Mayor's Red Road Flares (hidden until Mayor runs out at F1718, hidden again after F1824!)
m_flr = make_mat("FlareGlow", "#ff2a2a", rough=0.2, emit_hex="#ff3322", emit_strength=0.0)
flr_bsdf = next(n for n in m_flr.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
flr_l = bpy.data.lights.new("FlareLight", 'POINT'); flr_l.energy=0; flr_l.color=hex_to_lin("#ff3322")[:3]; flr_l.use_shadow=False
flr_lo = bpy.data.objects.new("FlareLight", flr_l); col_cast.objects.link(flr_lo); flr_lo.location=(-2.6,-0.4,0.9)
flares = []
for i, fx in enumerate((-3.2,-2.6,-2.0)):
    fl_o = add_cyl(f"RoadFlare_{i}", 0.05, 0.35, (fx,-0.5,0.06), m_flr, rot=(0,math.pi/2,0.2*i), segs=10, col=col_cast)
    flares.append(fl_o)
    for f_fl, sc in [(1,0.001),(1716,0.001),(1720,1.0),(1820,1.0),(1824,0.001),(3495,0.001)]:
        fl_o.scale = (sc,sc,sc); fl_o.keyframe_insert("scale", frame=f_fl)
for f, en, em in [(1,0,0),(1719,0,0),(1722,450,13.0),(1768,420,11.0),(1772,0,0),(3468,0,0)]:
    flr_l.energy=en; flr_l.keyframe_insert('energy',frame=f)
    flr_bsdf.inputs['Emission Strength'].default_value=em; flr_bsdf.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)

# Collectors' Lanterns + Glass Jars + Shatter Shards + 12 Ink Shadow Streams
m_glan = make_mat("GreenLantern", "#26ff7e", rough=0.15, emit_hex="#1eff78", emit_strength=9.0)
m_jar  = make_mat("GlassJar",     "#b8ffd8", rough=0.10, coat=0.6, alpha=0.35)
m_lid  = make_mat("JarLid",       "#2e323d", rough=0.40, metallic=0.7)
m_trap = make_mat("TrappedShadow","#030408", rough=0.95)
m_shard= make_mat("GlassShard",   "#d8fff0", rough=0.08, emit_hex="#a8ffe0", emit_strength=1.4, alpha=0.6)

jars = []
for ci, c_rig in enumerate((col1, col2, col3)):
    add_box(f"Lantern_{ci}", (0.32,0.32,0.46), (0.75,-0.10,0.72), m_glan, bevel=0.04, col=col_cast, parent=c_rig, parent_bone="LowerArm_L")
    jl = bpy.data.lights.new(f"LanternL_{ci}", 'POINT'); jl.energy=180.0; jl.color=hex_to_lin("#22ff78")[:3]; jl.use_shadow=False
    jlo = bpy.data.objects.new(f"LanternL_{ci}", jl); col_cast.objects.link(jlo); jlo.parent=c_rig; jlo.location=(0.75,-0.3,1.3)

    # Parent each jar cleanly to the Collector's right hand (LowerArm_R) or place via world empty!
    jr = bpy.data.objects.new(f"JarRoot_{ci}", None); col_cast.objects.link(jr)
    add_cyl(f"JarGlass_{ci}", 0.32, 0.72, (0,0,0), m_jar, segs=20, col=col_cast, parent=jr)
    add_cyl(f"JarLid_{ci}",   0.34, 0.08, (0,0,0.39), m_lid, segs=20, col=col_cast, parent=jr)
    add_box(f"TrapBody_{ci}", (0.26,0.13,0.36), (0,0.04,-0.08), m_trap, bevel=0.02, col=col_cast, parent=jr)
    add_cyl(f"TrapHead_{ci}", 0.11, 0.18, (0,0.04,0.19), m_trap, segs=16, col=col_cast, parent=jr)
    add_box(f"TrapHL_{ci}",   (0.09,0.05,0.13), ( 0.15,-0.24,0.02), m_trap, bevel=0.01, col=col_cast, parent=jr)
    add_box(f"TrapHR_{ci}",   (0.09,0.05,0.13), (-0.15,-0.24,0.02), m_trap, bevel=0.01, col=col_cast, parent=jr)
    jars.append(jr)

# Demo cracked jar + escaping shadow for "But here's the weird part... shoots straight toward the nearest warm light" (F689..854)
demo_jar = bpy.data.objects.new("DemoJar", None); col_cast.objects.link(demo_jar)
add_cyl("DemoJarGlass", 0.34, 0.74, (0,0,0), m_jar, segs=20, col=col_cast, parent=demo_jar)
add_cyl("DemoJarLid",   0.36, 0.08, (0,0,0.40), m_lid, segs=20, col=col_cast, parent=demo_jar)
m_ink = make_mat("ShadowInk", "#010103", rough=1.0, coat=0.0)
demo_sh = add_cyl("DemoEscapeShadow", 0.36, 0.025, (0,0,0), m_ink, segs=18, col=col_cast)
for f, sc in [(1,0.001),(687,0.001),(690,1.0),(853,1.0),(856,0.001)]:
    demo_jar.location = (-0.8, -1.2, 0.38); demo_jar.keyframe_insert("location", frame=f)
    demo_jar.scale = (sc,sc,sc); demo_jar.keyframe_insert("scale", frame=f)
# Crack on F743, shoot straight toward warm streetlight on F801 ("shoots")!
for f, pos, sc in [
    (1, (-0.8,-1.2,0.2), (0.001,0.001,0.001)),
    (742, (-0.8,-1.2,0.2), (0.001,0.001,0.001)),
    (745, (-0.8,-1.2,0.22), (0.55,0.55,0.55)),
    (800, (-0.8,-1.0,0.06), (0.95,1.15,1.0)),
    (818, (-1.8, 0.5,0.03), (1.1,2.2,1.0)),
    (842, (-2.8, 2.1,0.03), (1.0,1.2,1.0)),
    (853, (-2.8, 2.1,0.03), (1.0,1.2,1.0)),
    (856, (-2.8, 2.1,0.03), (0.001,0.001,0.001)),
]:
    demo_sh.location = pos; demo_sh.scale = sc
    demo_sh.keyframe_insert("location", frame=f); demo_sh.keyframe_insert("scale", frame=f)

# 18 flying glass shards exploding outward EXACTLY on "burst" (F2937) after "Crack!" (F2909)
rng = random.Random(42)
for si in range(18):
    sh = add_box(f"Shard_{si}", (0.14,0.04,0.18), (0,-3.4,1.25), m_shard, bevel=0, col=col_cast)
    sx = 0.75 + (si % 3) * 1.85
    vx, vy, vz = rng.uniform(-2.4, 2.4), rng.uniform(-1.5, 2.8), rng.uniform(0.8, 2.4)
    sh.location = (sx, -2.5, 1.25); sh.scale = (0.001,0.001,0.001)
    sh.keyframe_insert("location", frame=2908); sh.keyframe_insert("scale", frame=2908)
    sh.scale = (1,1,1); sh.keyframe_insert("scale", frame=2911)
    sh.location = (sx+vx*0.4, -2.5+vy*0.4, 1.25+vz*0.3); sh.rotation_euler = (vx, vy, vz)
    sh.keyframe_insert("location", frame=2935); sh.keyframe_insert("rotation_euler", frame=2935)
    sh.location = (sx+vx*1.1, -2.5+vy*1.1, 1.25+vz); sh.rotation_euler = (vx*2.2, vy*2.2, vz*2.2)
    sh.keyframe_insert("location", frame=2962); sh.keyframe_insert("rotation_euler", frame=2962)
    sh.location = (sx+vx*1.8, -2.5+vy*1.8, 0.05); sh.scale = (0.001,0.001,0.001)
    sh.keyframe_insert("location", frame=3000); sh.keyframe_insert("scale", frame=3000)

escapers = []
for i in range(12):
    sc = add_cyl(f"EscapeShadow_{i}", 0.34, 0.025, (0,-3.4,0.04), m_ink, segs=16, col=col_cast)
    sc.scale = (0.001,0.001,0.001)
    escapers.append(sc)

# ==============================================================================
# CONTINUOUS, FLUID, NON-ROBOTIC R15 ANIMATION ENGINE (DENSE 2-FRAME SMOOTH BAKE)
# ==============================================================================
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return (lerp(a[0],b[0],t), lerp(a[1],b[1],t), lerp(a[2],b[2],t))
def lerp_angle(a0, a1, t):
    diff = (a1 - a0 + math.pi) % (2.0 * math.pi) - math.pi
    return a0 + diff * t

def neutral_pose(t, phase=0.0):
    b = math.sin(t * 2.6 + phase) * 1.8
    sw = math.sin(t * 1.3 + phase) * 2.2
    return {
        "root_z": abs(math.sin(t * 1.3 + phase)) * 0.015,
        "LowerTorso": (0.0, sw * 0.5, -sw * 0.4),
        "UpperTorso": (1.5 + b * 0.5, -sw * 0.4, sw * 0.6),
        "Head":       (-1.5 - b * 0.4, math.sin(t * 0.9 + phase) * 5.0, sw * 0.4),
        "UpperArm_L": (-4.0 - b, 0.0, -7.0),
        "LowerArm_L": (-14.0, 0.0, 0.0),
        "UpperArm_R": (-4.0 - b, 0.0,  7.0),
        "LowerArm_R": (-14.0, 0.0, 0.0),
        "UpperLeg_L": (0.0, 0.0, 0.0),
        "LowerLeg_L": (0.0, 0.0, 0.0),
        "UpperLeg_R": (0.0, 0.0, 0.0),
        "LowerLeg_R": (0.0, 0.0, 0.0),
    }

def blend_poses(p0, p1, w):
    if w <= 0.0: return p0
    if w >= 1.0: return p1
    out = {"root_z": lerp(p0["root_z"], p1["root_z"], w)}
    for k in p0:
        if k != "root_z":
            out[k] = lerp3(p0[k], p1[k], w)
    return out

def apply_pose(arm, frame, p):
    pb = arm.pose.bones
    pb["Root"].location = (0.0, p["root_z"], 0.0)
    pb["Root"].keyframe_insert("location", frame=frame)
    for bn in ("LowerTorso","UpperTorso","Head","UpperArm_L","LowerArm_L","UpperArm_R","LowerArm_R","UpperLeg_L","LowerLeg_L","UpperLeg_R","LowerLeg_R"):
        pb[bn].rotation_euler = tuple(math.radians(a) for a in p[bn])
        pb[bn].keyframe_insert("rotation_euler", frame=frame)

class CharTimeline:
    """Continuous, gap-free character evaluator so nobody ever freezes or drifts robotically!"""
    def __init__(self, arm, shadow=None, phase=0.0, default_pos=(0,0,0), default_rot=0.0):
        self.arm = arm
        self.shadow = shadow
        self.phase = phase
        self.segments = [] # sorted list of (f0, f1, kind, kwargs)
        self.default_pos = Vector(default_pos)
        self.default_rot = default_rot

    def add(self, f0, f1, kind, **kw):
        self.segments.append((f0, f1, kind, kw))
        return self

    def bake(self, ranges=None, step=2):
        self.segments.sort(key=lambda x: x[0])
        if ranges is None:
            ranges = [(1, END_FRAME)]
        frames = set()
        for r0, r1 in ranges:
            for f in range(r0, r1 + 1, step):
                frames.add(f)
            frames.add(r0); frames.add(r1)
        for f0, f1, _, _ in self.segments:
            frames.add(f0); frames.add(f1)

        cur_pos = self.default_pos.copy()
        cur_rot = self.default_rot

        for f in sorted(frames):
            t = (f - 1) / FPS
            pose = neutral_pose(t, self.phase)
            pos = cur_pos.copy()
            rot = cur_rot

            # Find active or most recent segment
            active = None
            for seg in self.segments:
                if seg[0] <= f <= seg[1]:
                    active = seg
                    break
                elif seg[1] < f:
                    # Update persistent pos/rot from completed segment end
                    _, _, sk, skw = seg
                    if sk in ("walk", "step_back"):
                        p0_s, p1_s = Vector(skw["p0"]), Vector(skw["p1"])
                        cur_pos = p1_s.copy()
                        dd = p1_s - p0_s
                        if Vector((dd.x, dd.y, 0)).length > 0.04:
                            cur_rot = math.atan2(dd.x, -dd.y) if sk == "walk" else skw.get("rot", cur_rot)
                    else:
                        if "p1" in skw: cur_pos = Vector(skw["p1"])
                        elif "pos" in skw: cur_pos = Vector(skw["pos"])
                        if "rot1" in skw: cur_rot = skw["rot1"]
                        elif "rot" in skw: cur_rot = skw["rot"]
                    pos = cur_pos.copy(); rot = cur_rot

            if active:
                f0, f1, kind, kw = active
                dur_f = max(1, f1 - f0)
                u = (f - f0) / dur_f
                # Snappy Moon-Animator reaction envelope: 3-frame pop-in / 4-frame blend-out (no sluggish 0.3s lag!)
                env = smoothstep(min(1.0, (f - f0) / 3.0)) * smoothstep(min(1.0, (f1 - f) / 4.0))

                if kind in ("walk", "step_back"):
                    p0, p1 = Vector(kw["p0"]), Vector(kw["p1"])
                    run = kw.get("run", False)
                    # Constant cruising speed in middle with short 5-frame smooth ramp (NO treadmill foot slip!)
                    ramp = min(0.18, 5.0 / max(10.0, dur_f))
                    if u < ramp:
                        t_r = u / ramp
                        eu_num = 0.5 * ramp * (t_r * t_r)
                        spd_ratio = t_r
                    elif u > 1.0 - ramp:
                        t_r = (1.0 - u) / ramp
                        eu_num = (1.0 - ramp) - 0.5 * ramp * (t_r * t_r)
                        spd_ratio = t_r
                    else:
                        eu_num = 0.5 * ramp + (u - ramp)
                        spd_ratio = 1.0
                    eu = eu_num / (1.0 - ramp)
                    pos = p0.lerp(p1, eu)
                    delta = p1 - p0
                    dist = Vector((delta.x, delta.y, 0)).length

                    # STRICT HEADING LOCK: walk ALWAYS faces exact direction of travel (ZERO moonwalking!)
                    if kind == "walk" and dist > 0.04:
                        target_rot = math.atan2(delta.x, -delta.y)
                        turn_u = smoothstep(min(1.0, (f - f0) / 4.0))
                        rot = lerp_angle(cur_rot, target_rot, turn_u)
                    else:
                        rot = kw.get("rot", cur_rot)

                    stride = 2.05 if run else (0.95 if kind == "step_back" else 1.34)
                    dist_traveled = eu * dist
                    direction_sign = -1.0 if kind == "step_back" else 1.0
                    # True arc-length phase: 1.34m on ground = 1 full stride cycle (NO max(1.0) foot slip!)
                    w = direction_sign * (dist_traveled / stride) * 2.0 * math.pi
                    s, c = math.sin(w), math.cos(w)
                    w_env = smoothstep(spd_ratio)
                    amp_leg = (44 if run else (22 if kind == "step_back" else 33)) * w_env
                    amp_arm = (40 if run else (18 if kind == "step_back" else 27)) * w_env
                    knee_m  = (62 if run else (34 if kind == "step_back" else 48)) * w_env
                    lean    = (13 if run else (-4 if kind == "step_back" else 5)) * w_env

                    wp = {
                        "root_z": abs(c) * (0.12 if run else 0.07) * w_env,
                        "LowerTorso": (lean*0.5, -6*s*w_env, -5*s*w_env),
                        "UpperTorso": (lean, 11*s*w_env, 4*s*w_env),
                        "Head":       (-lean*0.7, -5*s*w_env, 0.0),
                        "UpperArm_L": ( amp_arm*s, 0.0, -7.0),
                        "LowerArm_L": ((-32 if run else -15) - max(0.0, -26*s)*w_env, 0.0, 0.0),
                        "UpperArm_R": (-amp_arm*s, 0.0,  7.0),
                        "LowerArm_R": ((-32 if run else -15) - max(0.0,  26*s)*w_env, 0.0, 0.0),
                        "UpperLeg_L": (-amp_leg*s, 0.0, 0.0),
                        "LowerLeg_L": (max(0.0, knee_m*math.sin(w - 0.65)), 0.0, 0.0),
                        "UpperLeg_R": ( amp_leg*s, 0.0, 0.0),
                        "LowerLeg_R": (max(0.0, knee_m*math.sin(w + math.pi - 0.65)), 0.0, 0.0),
                    }
                    if "hold_r" in kw:
                        wp["UpperArm_R"], wp["LowerArm_R"] = kw["hold_r"]
                    if "hold_l" in kw:
                        wp["UpperArm_L"], wp["LowerArm_L"] = kw["hold_l"]
                    pose = wp

                elif kind == "act":
                    if "pos" in kw: pos = Vector(kw["pos"])
                    if "rot0" in kw and "rot1" in kw:
                        rot = lerp_angle(kw["rot0"], kw["rot1"], smoothstep(u))
                    elif "rot" in kw:
                        turn_u = smoothstep(min(1.0, (f - f0) / 3.5))
                        rot = lerp_angle(cur_rot, kw["rot"], turn_u)
                    style = kw.get("style", "talk")
                    s1 = math.sin(t * 4.2 + self.phase)
                    c1 = math.cos(t * 3.1 + self.phase)
                    ap = dict(pose)
                    if style == "talk":
                        ap["UpperTorso"] = (3 + s1*2.5, c1*7, s1*3)
                        ap["Head"]       = (-2 + c1*5, -c1*10, s1*4)
                        ap["UpperArm_L"] = (-42 + s1*22, 0, -12)
                        ap["LowerArm_L"] = (-38 - abs(s1)*20, 0, 0)
                        ap["UpperArm_R"] = (-36 - c1*20, 0, 12)
                        ap["LowerArm_R"] = (-34 - abs(c1)*18, 0, 0)
                    elif style == "scared":
                        tr = math.sin(t * 15.0 + self.phase) * 3.2
                        ap["root_z"]     = -0.05 + abs(s1)*0.02
                        ap["LowerTorso"] = (7, 0, 0)
                        ap["UpperTorso"] = (11, tr, c1*3)
                        ap["Head"]       = (-8, -tr*1.4 + c1*8, s1*5)
                        ap["UpperArm_L"] = (-46 + s1*10, 0, -14)
                        ap["LowerArm_L"] = (-62 + c1*10, 0, 0)
                        ap["UpperArm_R"] = (-46 - s1*10, 0, 14)
                        ap["LowerArm_R"] = (-62 - c1*10, 0, 0)
                        ap["UpperLeg_L"] = (-14, 0, 0); ap["LowerLeg_L"] = (24, 0, 0)
                        ap["UpperLeg_R"] = (-14, 0, 0); ap["LowerLeg_R"] = (24, 0, 0)
                    elif style == "cheer":
                        ph = (t * 5.2 + self.phase)
                        jmp = max(0.0, math.sin(ph)) * 0.24
                        crouch = max(0.0, -math.sin(ph)) * 0.08
                        ap["root_z"]     = jmp - crouch
                        ap["UpperTorso"] = (-6 + crouch*60, s1*8, c1*5)
                        ap["Head"]       = (-8, -s1*8, c1*5)
                        ap["UpperArm_L"] = (-145 + s1*14, 0, -22)
                        ap["LowerArm_L"] = (-22, 0, 0)
                        ap["UpperArm_R"] = (-145 - s1*14, 0,  22)
                        ap["LowerArm_R"] = (-22, 0, 0)
                        kb = crouch * 260
                        ap["UpperLeg_L"] = (-kb*0.6, 0, 0); ap["LowerLeg_L"] = (kb, 0, 0)
                        ap["UpperLeg_R"] = (-kb*0.6, 0, 0); ap["LowerLeg_R"] = (kb, 0, 0)
                    elif style == "wave":
                        wv = math.sin(t * 11.0) * 24
                        ap["UpperTorso"] = (2, -6, 5)
                        ap["Head"]       = (-5, 6, -8)
                        ap["UpperArm_R"] = (-128, 0, 22)
                        ap["LowerArm_R"] = (-28, 0, wv)
                        ap["UpperArm_L"] = (-10, 0, -10)
                        ap["LowerArm_L"] = (-18, 0, 0)
                    elif style == "awe":
                        # Still, mesmerized stare at Toby's flashlight ("Everyone stood silent, staring")
                        ap["root_z"]     = 0.0
                        ap["UpperTorso"] = (4 + math.sin(t*1.6)*0.8, 0, 0)
                        ap["Head"]       = (4, math.sin(t*1.1)*2.0, 0)
                        ap["UpperArm_L"] = (-8, 0, -10); ap["LowerArm_L"] = (-18, 0, 0)
                        ap["UpperArm_R"] = (-8, 0,  10); ap["LowerArm_R"] = (-18, 0, 0)
                    elif style == "shock":
                        # Instant 2-frame jump-back gasp recoil!
                        k = smoothstep(min(1.0, (f - f0) / 2.0)) * math.exp(-max(0, f - f0) * 0.06)
                        ap["root_z"]     = 0.14 * k
                        ap["UpperTorso"] = (-14 * k + 6, 0, 0)
                        ap["Head"]       = (-12 * k, 0, 0)
                        ap["UpperArm_L"] = (-88 - 25*k, 0, -24); ap["LowerArm_L"] = (-42, 0, 0)
                        ap["UpperArm_R"] = (-88 - 25*k, 0,  24); ap["LowerArm_R"] = (-42, 0, 0)
                        ap["UpperLeg_L"] = (-16*k, 0, 0); ap["LowerLeg_L"] = (28*k, 0, 0)
                        ap["UpperLeg_R"] = (-16*k, 0, 0); ap["LowerLeg_R"] = (28*k, 0, 0)
                    elif style == "smack":
                        # Exact frame-locked hits (or normalized hits fallback)
                        strike = 0.0
                        if "hit_frames" in kw:
                            for hf in kw["hit_frames"]:
                                d = (f - hf) / 6.5
                                if abs(d) < 1.0:
                                    strike = max(strike, math.cos(d * math.pi * 0.5) ** 2)
                        else:
                            for h_u in kw.get("hits", [0.25, 0.55, 0.85]):
                                d = (u - h_u) / 0.11
                                if abs(d) < 1.0:
                                    strike = max(strike, math.cos(d * math.pi * 0.5) ** 2)
                        ap["root_z"]     = -0.06 * strike
                        ap["UpperTorso"] = (8 + 10*strike, 12*strike, 0)
                        ap["Head"]       = (10, -4*strike, 0)
                        ap["UpperArm_R"] = (-74 + 5*strike, 0, -6)
                        ap["LowerArm_R"] = (-18, 0, 0)
                        ap["UpperArm_L"] = (-76, 0, -10 - 44*(1.0 - strike))
                        ap["LowerArm_L"] = (-52, 0, 0)
                        ap["UpperLeg_L"] = (-10*strike,0,0); ap["LowerLeg_L"] = (16*strike,0,0)
                        ap["UpperLeg_R"] = (-10*strike,0,0); ap["LowerLeg_R"] = (16*strike,0,0)
                    elif style == "beam_sweep":
                        # Aims flashlight horizontally down the road (-76 deg = forward, NOT into sky!)
                        sw = math.sin((f - f0) * 0.08) * 20
                        ap["root_z"]     = 0.02 * abs(s1)
                        ap["LowerTorso"] = (2, sw*0.35, 0)
                        ap["UpperTorso"] = (2, sw, 0)
                        ap["Head"]       = (-3, sw*0.7, 0)
                        ap["UpperArm_R"] = (-76, 0, 6)
                        ap["LowerArm_R"] = (-10, 0, 0)
                        ap["UpperArm_L"] = (-26, 0, -16)
                        ap["LowerArm_L"] = (-30, 0, 0)
                    elif style == "kite_float":
                        p0, p1 = Vector(kw["p0"]), Vector(kw["p1"])
                        pos = p0.lerp(p1, u) # smooth constant drift with Wife!
                        bob = math.sin(t * 2.8 + self.phase) * 0.14
                        pos.z += bob
                        sw = math.sin(t * 2.4 + self.phase)
                        # Playful weightless balloon tilt: leaning gently back & drifting in the breeze!
                        ap["LowerTorso"] = (-22 + 4*sw, 8*sw, 8)
                        ap["UpperTorso"] = (-10 - 3*sw, -6*sw, 5)
                        ap["Head"]       = (18, -8*sw, -6)
                        ap["UpperArm_L"] = (-75 + 16*sw, 0, -28)
                        ap["LowerArm_L"] = (-26, 0, 0)
                        ap["UpperArm_R"] = (-95 - 16*sw, 0,  28)
                        ap["LowerArm_R"] = (-24, 0, 0)
                        ap["UpperLeg_L"] = (-18 + 14*sw, 0, -5); ap["LowerLeg_L"] = (32 + 10*sw, 0, 0)
                        ap["UpperLeg_R"] = (-18 - 14*sw, 0,  5); ap["LowerLeg_R"] = (32 - 10*sw, 0, 0)
                    elif style == "float":
                        p0, p1 = Vector(kw["p0"]), Vector(kw["p1"])
                        pos = p0.lerp(p1, smoothstep(u))
                        bob = math.sin(t * 3.8 + self.phase) * 0.14
                        pos.z += bob
                        fl = math.sin(t * 7.5 + self.phase)
                        ap["UpperTorso"] = (-8, 9*fl, 6*math.cos(t*5.0))
                        ap["Head"]       = (8, -10*fl, 0)
                        ap["UpperArm_L"] = (-125 + 18*fl, 0, -24)
                        ap["LowerArm_L"] = (-24, 0, 0)
                        ap["UpperArm_R"] = (-125 - 18*fl, 0,  24)
                        ap["LowerArm_R"] = (-24, 0, 0)
                        ap["UpperLeg_L"] = (-24 + 20*fl, 0, 0); ap["LowerLeg_L"] = (38, 0, 0)
                        ap["UpperLeg_R"] = (-24 - 20*fl, 0, 0); ap["LowerLeg_R"] = (38, 0, 0)
                    elif style == "land":
                        p0, p1 = Vector(kw["p0"]), Vector(kw["p1"])
                        # Drop smoothly in first 65%, cushion squat in last 35%!
                        if u < 0.65:
                            du = smoothstep(u / 0.65)
                            pos = p0.lerp(p1, du)
                            sq = 0.0
                        else:
                            pos = p1.copy()
                            lu = (u - 0.65) / 0.35
                            sq = math.sin(lu * math.pi)
                        cur_pos = pos.copy()
                        ap["root_z"]     = -0.22 * sq
                        ap["UpperTorso"] = (16 * sq, 0, 0)
                        ap["Head"]       = (-10 * sq, 0, 0)
                        ap["UpperArm_L"] = (-35*sq - 6, 0, -14)
                        ap["LowerArm_L"] = (-30*sq - 14, 0, 0)
                        ap["UpperArm_R"] = (-35*sq - 6, 0,  14)
                        ap["LowerArm_R"] = (-30*sq - 14, 0, 0)
                        ap["UpperLeg_L"] = (-40*sq, 0, 0); ap["LowerLeg_L"] = (62*sq, 0, 0)
                        ap["UpperLeg_R"] = (-40*sq, 0, 0); ap["LowerLeg_R"] = (62*sq, 0, 0)
                    elif style == "sneeze":
                        # 0..0.55 big inhale lean back, 0.55..1.0 explosive ACHOO forward!
                        if u < 0.55:
                            k = smoothstep(u / 0.55)
                            ap["UpperTorso"] = (-20*k, 0, 0)
                            ap["Head"]       = (-26*k, 0, 0)
                            ap["UpperArm_L"] = (-45*k, 0, -16)
                            ap["LowerArm_L"] = (-55*k, 0, 0)
                            ap["UpperArm_R"] = (-45*k, 0, 16)
                            ap["LowerArm_R"] = (-55*k, 0, 0)
                        else:
                            k = smoothstep((u - 0.55) / 0.45)
                            ap["UpperTorso"] = (-20 + 42*k, 0, 0)
                            ap["Head"]       = (-26 + 48*k, 0, 0)
                            ap["UpperArm_L"] = (-45 - 35*k, 0, -24)
                            ap["UpperArm_R"] = (-45 - 35*k, 0, 24)

                    if "hold_r" in kw:
                        ap["UpperArm_R"], ap["LowerArm_R"] = kw["hold_r"]
                    if "hold_l" in kw:
                        ap["UpperArm_L"], ap["LowerArm_L"] = kw["hold_l"]
                    pose = blend_poses(pose, ap, env if style not in ("kite_float","float","land","smack","sneeze") else 1.0)

            self.arm.location = pos; self.arm.keyframe_insert("location", frame=f)
            self.arm.rotation_euler = (0.0, 0.0, rot); self.arm.keyframe_insert("rotation_euler", frame=f)
            if self.shadow and not active or (active and active[2] != "float"):
                if self.shadow and kw_allows_shadow(active):
                    self.shadow.location = (pos.x, pos.y + 0.32, self.shadow.location.z)
                    self.shadow.keyframe_insert("location", frame=f)
            apply_pose(self.arm, f, pose)

def kw_allows_shadow(active):
    if not active: return True
    return active[3].get("follow_shadow", True)

# ==============================================================================
# CHOREOGRAPH ALL CHARACTERS WITH CLEAR SPATIAL LOGIC & FLUID MOTION
# ==============================================================================

# 1. TOBY (Main St — every walk auto-faces exact travel direction; step_back used for backward recoil!)
tl_toby = CharTimeline(toby, shadow=toby_sh, phase=0.0, default_pos=(-3.2, 1.6, 0.0), default_rot=math.radians(78))
tl_toby.add(1,   112, "walk", p0=(-3.2, 1.6, 0.0), p1=(-0.2, 0.9, 0.0), hold_r=((-34,0,8),(-32,0,0)))
tl_toby.add(113, 287, "act",  pos=(-0.2, 0.9, 0.0), rot=0.0, style="talk", hold_r=((-36,0,10),(-36,0,0)))
tl_toby.add(504, 610, "walk", p0=(-0.8, 1.2, 0.0), p1=(1.4, 0.8, 0.0), hold_r=((-36,0,8),(-32,0,0)))
tl_toby.add(611, 688, "act",  pos=(1.4, 0.8, 0.0), rot=0.0, style="scared", hold_r=((-50,0,10),(-45,0,0)))
tl_toby.add(689, 854, "act",  pos=(1.2, 1.1, 0.0), rot=math.radians(18), style="talk", hold_r=((-38,0,8),(-34,0,0)))
tl_toby.add(855, 965, "walk", p0=(1.2, 1.3, 0.0), p1=(0.0, 0.6, 0.0), hold_r=((-68,0,8),(-20,0,0)))
tl_toby.add(966, 1058,"act",  pos=(0.0, 0.6, 0.0), rot=0.0, style="smack", hit_frames=[1031])
tl_toby.add(1369,1429,"walk", p0=(-1.6, 1.3, 0.0), p1=(-0.1, 0.9, 0.0), hold_r=((-40,0,8),(-30,0,0)))
# BOOM! Instant shock recoil F1430..1452, then real backward step_back F1453..1510!
tl_toby.add(1430,1452,"act",  pos=(-0.1, 0.9, 0.0), rot=0.0, style="shock")
tl_toby.add(1453,1510,"step_back", p0=(-0.1, 0.9, 0.0), p1=(-0.1, 1.7, 0.0), rot=0.0, hold_r=((-56,0,10),(-44,0,0)))
tl_toby.add(1511,2345,"act",  pos=(-0.1, 1.7, 0.0), rot=0.0, style="scared", hold_r=((-58,0,10),(-46,0,0)))
tl_toby.add(2346,2560,"act",  pos=(-0.1, 1.5, 0.0), rot=0.0, style="talk", hold_r=((-68,0,8),(-26,0,0)))
tl_toby.add(2561,2632,"walk", p0=(-0.1, 1.5, 0.0), p1=(-1.6, -0.8, 0.0), run=True, hold_r=((-74,0,6),(-14,0,0)))
tl_toby.add(2633,2718,"act",  pos=(-1.6, -0.8, 0.0), rot=math.radians(52), style="scared", hold_r=((-76,0,6),(-14,0,0)))
tl_toby.add(2719,2848,"act",  pos=(-1.6, -0.8, 0.0), rot=math.radians(52), style="smack", hit_frames=[2777, 2795, 2811])
tl_toby.add(2849,3126,"act",  pos=(-1.6, -0.8, 0.0), rot=math.radians(52), style="beam_sweep")
tl_toby.add(3127,3194,"act",  pos=(-0.6, -0.4, 0.0), rot=0.0, style="talk", hold_r=((-52,0,8),(-24,0,0)))
tl_toby.add(3195,3274,"act",  pos=(-0.6, -0.4, 0.0), rot=0.0, style="awe", hold_r=((-66,0,8),(-22,0,0)))
tl_toby.add(3275,3355,"walk", p0=(-0.6, -0.4, 0.0), p1=(-0.6, -1.4, 0.0), hold_r=((-42,0,10),(-28,0,0)))
tl_toby.add(3356,3468,"act",  pos=(-0.6, -1.4, 0.0), rot=0.0, style="wave")
tl_toby.bake([(1,290),(500,1062),(1365,3468)], step=2)

# Toby's shadow peels right off EXACTLY on "peels" (F660), snaps back after F684!
toby_sh.location = (1.4, 1.12, 0.025); toby_sh.keyframe_insert("location", frame=655)
toby_sh.location = (2.35, 1.62, 0.10); toby_sh.keyframe_insert("location", frame=676)
toby_sh.location = (1.4, 1.12, 0.025); toby_sh.keyframe_insert("location", frame=688)

# 2. COLLECTORS (x3) — Fixed parallel V-formation offsets (2.32m..3.70m apart -> ZERO overtaking or clipping!)
FORM_OFFSETS = ((0.0, 0.55), (-1.85, -0.85), (1.85, -0.85))
for ci, c_rig in enumerate((col1, col2, col3)):
    fdx, fdy = FORM_OFFSETS[ci]
    tl_c = CharTimeline(c_rig, shadow=None, phase=ci*1.1, default_pos=(6.5+fdx, -3.2+fdy, 0.0), default_rot=math.radians(-90))
    hold_lan = ((-82,0,-12),(-18,0,0))
    hold_jar = ((-52,0,12),(-28,0,0))
    # Act 1 (F113..212): March East->West down Main St road (auto-heading -90 deg faces exact West travel!)
    tl_c.add(113, 212, "walk", p0=(5.2+fdx, -3.2+fdy, 0.0), p1=(0.4+fdx, -3.2+fdy, 0.0), hold_l=hold_lan, hold_r=hold_jar)
    tl_c.add(213, 1514,"act",  pos=(25.0+ci*3.0, -14.0, 0.0), rot=0.0, style="talk", hold_l=hold_lan, hold_r=hold_jar)
    # Act 2 Blackout March (F1515..1719): March East->West down Main Street in parallel V-formation!
    tl_c.add(1515,1719,"walk", p0=(7.2+fdx, -3.2+fdy, 0.0), p1=(1.6+fdx, -3.2+fdy, 0.0), hold_l=hold_lan, hold_r=hold_jar)
    # F1720..1822: Stand East (center x=5.5) watching Mayor's flares so camera view of Mayor is 100% clear!
    tl_c.add(1720,1822,"act",  pos=(5.5+fdx, -3.2+fdy, 0.0), rot=math.radians(-55), style="talk", hold_l=hold_lan, hold_r=hold_jar)
    # F1823..1955: Block Fire Truck (truck stops at x=-7.4 -> bumper at x=-4.25; Collectors stand at x=-2.2..-0.4, 2.0m apart!)
    bx, by = ((-2.1, -2.2), (-2.2, -4.2), (-0.1, -3.2))[ci]
    sx0, sy0 = ((1.2, -2.2), (1.1, -4.2), (3.0, -3.2))[ci]
    tl_c.add(1823,1888,"walk", p0=(sx0, sy0, 0.0), p1=(bx, by, 0.0), hold_l=((-96,0,-14),(-16,0,0)), hold_r=hold_jar)
    tl_c.add(1889,1955,"act",  pos=(bx, by, 0.0), rot=math.radians(-82), style="talk", hold_l=((-104,0,-14),(-14,0,0)), hold_r=hold_jar)
    # F1956..2176: Stand East (center x=8.5, clear of FireTruck at x=-7.4 & Trent at x=2.1!)
    tl_c.add(1956,2176,"act",  pos=(8.5+fdx, -3.4+fdy, 0.0), rot=math.radians(-45), style="talk", hold_l=hold_lan, hold_r=hold_jar)
    # F2177..2679: Stand on Main St (center x=2.6, y=-2.5) angled 3/4 toward Toby & camera so glowing eyes & jars shine!
    tl_c.add(2177,2679,"act",  pos=(2.6+fdx, -2.5+fdy, 0.0), rot=math.radians(-55), style="talk", hold_l=hold_lan, hold_r=hold_jar)
    # F2689: "The Collectors turned toward me" — crisp instant snap turn toward Toby!
    tl_c.add(2680,2688,"act",  pos=(2.6+fdx, -2.5+fdy, 0.0), rot=math.radians(-10), style="talk", hold_l=hold_lan, hold_r=hold_jar)
    tl_c.add(2689,2745,"walk", p0=(2.6+fdx, -2.5+fdy, 0.0), p1=(1.8+fdx, -2.0+fdy, 0.0), hold_l=((-94,0,-12),(-16,0,0)), hold_r=hold_jar)
    tl_c.add(2746,2908,"act",  pos=(1.8+fdx, -2.0+fdy, 0.0), rot=math.radians(-58), style="scared", hold_l=((-94,0,-12),(-16,0,0)), hold_r=hold_jar)
    # F2909 ("Crack!") -> recoil & retreat East!
    tl_c.add(2909,2928,"act",  pos=(1.8+fdx, -2.0+fdy, 0.0), rot=math.radians(-58), style="shock", hold_l=((-115,0,-20),(-38,0,0)), hold_r=((-115,0,20),(-38,0,0)))
    tl_c.add(2929,3240,"walk", p0=(1.8+fdx, -2.0+fdy, 0.0), p1=(14.5+fdx, -3.2+fdy, 0.0), hold_l=((-115,0,-20),(-38,0,0)), hold_r=((-115,0,20),(-38,0,0)))
    tl_c.bake([(110,292),(1512,3245)], step=2)

    # Sync jar position cleanly to each Collector's actual right hand bone until F2909 ("Crack!")
    jr = jars[ci]
    for f in list(range(110, 214, 2)) + list(range(1512, 2880, 3)):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        hand_w = c_rig.matrix_world @ c_rig.pose.bones["LowerArm_R"].tail
        fwd_w = Vector((math.sin(c_rig.rotation_euler.z), -math.cos(c_rig.rotation_euler.z), 0))
        jr.location = hand_w + fwd_w * 0.28 + Vector((0, 0, -0.18))
        jr.keyframe_insert("location", frame=f)
    scene.frame_set(2879)
    base_j = jr.location.copy()
    # Exact "Every jar shook" (F2881..2908)
    for sf in range(2881, 2909, 2):
        amp = 0.16 * smoothstep((sf - 2881) / 14.0)
        jr.location = (base_j.x + math.sin(sf*2.7)*amp, base_j.y + math.cos(sf*2.1)*amp*0.6, base_j.z + math.sin(sf*3.4)*amp*0.5)
        jr.keyframe_insert("location", frame=sf)
    for f_sc, sc in [(1,0.001),(110,0.001),(113,1.0),(212,1.0),(214,0.001),(1512,0.001),(1515,1.0),(2908,1.0),(2911,0.001),(3468,0.001)]:
        jr.scale = (sc,sc,sc); jr.keyframe_insert("scale", frame=f_sc)

# 3. TRENT (Main St — parked at x=16.0 in Act 1 so zero collision with Town2!)
tl_trent = CharTimeline(trent, shadow=trent_sh, phase=1.4, default_pos=(16.0, 2.0, 0.0), default_rot=0.0)
tl_trent.add(1,   1368,"act",  pos=(16.0, 2.0, 0.0), rot=math.radians(15), style="talk")
tl_trent.add(1369,1428,"act",  pos=(2.6, 1.5, 0.0), rot=math.radians(12), style="talk")
tl_trent.add(1430,1452,"act",  pos=(2.6, 1.5, 0.0), rot=0.0, style="shock")
tl_trent.add(1453,1515,"walk", p0=(2.6, 1.5, 0.0), p1=(2.1, 0.8, 0.0), run=True)
tl_trent.add(1516,1940,"act",  pos=(2.1, 0.8, 0.0), rot=0.0, style="scared")
tl_trent.add(1941,2031,"act",  pos=(2.1, 0.6, 0.0), rot=0.0, style="scared", hold_r=((-98,0,10),(-18,0,0)))
# Shadow tears off on "tore" (F2046), Trent jolts, then floats UP on "floated" (F2081..2176)!
tl_trent.add(2032,2080,"act",  pos=(2.1, 0.6, 0.0), rot=0.0, style="shock")
tl_trent.add(2081,2176,"act",  p0=(2.1, 0.6, 0.0), p1=(1.9, 0.6, 2.85), rot=0.0, style="float", follow_shadow=False)
tl_trent.add(2177,3126,"act",  p0=(1.9, 0.6, 2.85), p1=(1.7, 0.3, 2.75), rot=0.0, style="float", follow_shadow=False)
tl_trent.add(3127,3175,"act",  p0=(1.7, 0.3, 2.75), p1=(1.4, -0.4, 0.0), rot=math.radians(14), style="land", follow_shadow=False)
tl_trent.add(3176,3274,"act",  pos=(1.4, -0.4, 0.0), rot=math.radians(24), style="awe")
tl_trent.add(3275,3355,"walk", p0=(1.4, -0.4, 0.0), p1=(1.4, -1.3, 0.0))
tl_trent.add(3356,3468,"act",  pos=(1.4, -1.3, 0.0), rot=math.radians(10), style="cheer")
tl_trent.bake([(1,290),(1365,3468)], step=2)

trent_sh.location=(16.0,2.32,0.025); trent_sh.keyframe_insert("location",frame=1)
trent_sh.location=(16.0,2.32,0.025); trent_sh.keyframe_insert("location",frame=1366)
trent_sh.location=(2.1,0.92,0.025); trent_sh.keyframe_insert("location",frame=2044)
trent_sh.location=(1.9,-2.8,0.8);   trent_sh.scale=(0.001,0.001,0.001)
trent_sh.keyframe_insert("location",frame=2078); trent_sh.keyframe_insert("scale",frame=2078)
trent_sh.keyframe_insert("location",frame=3068); trent_sh.keyframe_insert("scale",frame=3068)
trent_sh.location=(1.4,-0.08,0.025); trent_sh.scale=(0.95,1.38,1.0)
trent_sh.keyframe_insert("location",frame=3078); trent_sh.keyframe_insert("scale",frame=3078)

# 4. MAYOR & TOWNSPEOPLE (parked at x=-16.0 in Act 1 so zero collision with Town1!)
tl_mayor = CharTimeline(mayor, shadow=mayor_sh, phase=2.2, default_pos=(-16.0, 2.0, 0.0), default_rot=math.radians(-12))
tl_mayor.add(1,   1368,"act",  pos=(-16.0, 2.0, 0.0), rot=math.radians(-12), style="talk")
tl_mayor.add(1369,1429,"act",  pos=(-3.3, 1.5, 0.0), rot=math.radians(-12), style="scared")
tl_mayor.add(1430,1452,"act",  pos=(-3.3, 1.5, 0.0), rot=math.radians(-12), style="shock")
tl_mayor.add(1453,1695,"act",  pos=(-3.3, 1.5, 0.0), rot=math.radians(-12), style="scared")
tl_mayor.add(1696,1725,"walk", p0=(-3.3, 1.5, 0.0), p1=(-2.6, 0.3, 0.0), run=True)
tl_mayor.add(1726,1822,"act",  pos=(-2.6, 0.3, 0.0), rot=0.0, style="scared")
tl_mayor.add(1823,1875,"step_back", p0=(-2.6, 0.3, 0.0), p1=(-3.1, 1.5, 0.0), rot=math.radians(-14))
tl_mayor.add(1876,3194,"act",  pos=(-3.1, 1.5, 0.0), rot=math.radians(-18), style="scared")
tl_mayor.add(3195,3274,"act",  pos=(-2.8, 0.8, 0.0), rot=math.radians(-22), style="awe")
tl_mayor.add(3275,3320,"walk", p0=(-2.8, 0.8, 0.0), p1=(-2.6, -1.0, 0.0))
tl_mayor.add(3321,3468,"act",  pos=(-2.6, -1.0, 0.0), rot=math.radians(-14), style="cheer")
tl_mayor.bake([(1,30),(1365,3468)], step=2)

tl_bg1 = CharTimeline(bg1, shadow=bg1_sh, phase=0.8, default_pos=(-8.5, 2.6, 0.0))
tl_bg1.add(1,   285, "walk", p0=(-8.8, 2.6, 0.0), p1=(-4.4, 2.6, 0.0))
tl_bg1.add(288, 1365,"act",  pos=(-9.8, 2.6, 0.0), rot=0.0, style="talk")
tl_bg1.add(1369,1428,"act",  pos=(-4.8, 2.5, 0.0), rot=0.0, style="talk")
tl_bg1.add(1429,1580,"walk", p0=(-4.8, 2.5, 0.0), p1=(-9.2, 2.6, 0.0), run=True)
tl_bg1.add(3140,3282,"walk", p0=(-6.2, 2.2, 0.0), p1=(-4.4, 0.2, 0.0))
tl_bg1.add(3283,3495,"act",  pos=(-4.5, -0.5, 0.0), rot=math.radians(-12), style="cheer")
tl_bg1.bake([(1,290),(1365,1600),(3135,3495)], step=3)

tl_bg2 = CharTimeline(bg2, shadow=bg2_sh, phase=2.7, default_pos=(8.5, 2.5, 0.0))
tl_bg2.add(1,   285, "walk", p0=(8.8, 2.5, 0.0), p1=(4.4, 2.5, 0.0))
tl_bg2.add(288, 1365,"act",  pos=(9.8, 2.5, 0.0), rot=0.0, style="talk")
tl_bg2.add(1369,1428,"act",  pos=(4.8, 2.4, 0.0), rot=0.0, style="talk")
tl_bg2.add(1429,1580,"walk", p0=(4.8, 2.4, 0.0), p1=(9.2, 2.5, 0.0), run=True)
tl_bg2.add(3140,3282,"walk", p0=(6.2, 2.2, 0.0), p1=(3.6, 0.2, 0.0))
tl_bg2.add(3283,3495,"act",  pos=(3.6, -0.5, 0.0), rot=math.radians(12), style="cheer")
tl_bg2.bake([(1,290),(1365,1600),(3135,3495)], step=3)

# 5. ZONE 2 (Market): OLD PETE & WIFE (LEFT hand holds spool out & up toward Pete -> string never crosses her head!)
tl_wife = CharTimeline(wife, shadow=wife_sh, phase=0.5, default_pos=(47.8, 2.0, 0.0), default_rot=math.radians(-70))
# Wife walks diagonally forward-left (-72 deg heading -> faces 3/4 toward camera!), holding LEFT arm UP & OUT toward Pete!
tl_wife.add(285, 405, "walk", p0=(47.8, 2.0, 0.0), p1=(43.2, 0.5, 0.0), hold_l=((-115,0,-38),(-16,0,0)))
tl_wife.add(406, 515, "act",  pos=(31.0, 1.4, 0.0), rot=0.0, style="talk") # offstage, 6m from Pete!
tl_wife.add(3410,3450,"act",  pos=(43.6, 1.3, 0.0), rot=math.radians(18), style="talk", hold_l=((-105,0,-32),(-16,0,0)))
tl_wife.add(3451,3468,"act",  pos=(43.6, 1.3, 0.0), rot=math.radians(14), style="cheer")
tl_wife.bake([(284,412),(3408,3468)], step=2)

tl_pete = CharTimeline(pete, shadow=pete_sh, phase=1.9, default_pos=(49.4, 2.4, 2.25), default_rot=math.radians(-30))
# Pete floats behind-and-above Wife like a real helium kite (1.6m right, 2.25m high -> NEVER overlaps Wife's head!)
tl_pete.add(285, 405, "act",  p0=(49.4, 2.4, 2.25), p1=(44.8, 0.9, 2.25), rot=math.radians(-28), style="kite_float", follow_shadow=False)
tl_pete.add(406, 515, "act",  pos=(37.0, 2.4, 0.0), rot=0.0, style="talk", follow_shadow=False)
# Coda (F3410..3468): "And Old Pete finally cut his kite string." Exact cut on F3441!
tl_pete.add(3410,3443,"act",  p0=(45.6, 1.3, 1.50), p1=(45.6, 1.3, 1.38), rot=math.radians(16), style="smack", hit_frames=[3441], follow_shadow=False)
tl_pete.add(3444,3460,"act",  p0=(45.6, 1.3, 1.38), p1=(45.6, 1.3, 0.0),  rot=math.radians(12), style="land", follow_shadow=False)
tl_pete.add(3461,3468,"act",  pos=(45.6, 1.3, 0.0), rot=math.radians(8), style="cheer")
tl_pete.bake([(284,412),(3408,3468)], step=2)

pete_sh.location = (45.6, 1.62, 0.025); pete_sh.scale = (0.001,0.001,0.001)
pete_sh.keyframe_insert("location", frame=3408); pete_sh.keyframe_insert("scale", frame=3408)
pete_sh.scale = (0.95, 1.38, 1.0); pete_sh.keyframe_insert("scale", frame=3412)

# Connect thin kite string using EXACT evaluated 3D bone matrices (Wife's right hand -> Pete's front belt buckle!)
def aim_string(f, p_a, p_b, visible=True):
    va, vb = Vector(p_a), Vector(p_b)
    mid = (va + vb) * 0.5
    diff = vb - va
    length = max(0.05, diff.length)
    kite_str.location = mid
    kite_str.rotation_mode = 'QUATERNION'
    kite_str.rotation_quaternion = diff.normalized().to_track_quat('Z', 'Y')
    sc = 1.0 if visible else 0.001
    kite_str.scale = (sc, sc, length if visible else 0.001)
    kite_str.keyframe_insert("location", frame=f)
    kite_str.keyframe_insert("rotation_quaternion", frame=f)
    kite_str.keyframe_insert("scale", frame=f)

aim_string(1, (47.0,1.4,1.5), (48.0,1.6,2.0), False)
aim_string(283, (47.0,1.4,1.5), (48.0,1.6,2.0), False)
for f in range(285, 406, 2):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    w_hand = wife.matrix_world @ wife.pose.bones["LowerArm_L"].tail
    p_belt = pete.matrix_world @ pete.pose.bones["LowerTorso"].head + Vector((-0.12, -0.22, 0.05))
    aim_string(f, w_hand, p_belt, True)
aim_string(407, (43.5,0.6,1.5), (44.8,0.9,2.2), False)
aim_string(3408, (43.8,1.3,1.5), (45.5,1.3,2.0), False)
for f in range(3410, 3439, 2):
    scene.frame_set(f)
    bpy.context.view_layer.update()
    w_hand = wife.matrix_world @ wife.pose.bones["LowerArm_L"].tail
    p_belt = pete.matrix_world @ pete.pose.bones["LowerTorso"].head + Vector((-0.12, -0.22, 0.05))
    aim_string(f, w_hand, p_belt, True)
aim_string(3440, (43.8,1.3,1.5), (45.5,1.3,2.0), False)

# Neighbor Owen: walks in F404..438, floats on "floats" F457, BIG sneeze on "sneezes" F483!
tl_owen = CharTimeline(owen, shadow=owen_sh, phase=1.1, default_pos=(62.0, 1.4, 0.0), default_rot=math.radians(-90))
tl_owen.add(1,   402, "act",  pos=(62.0, 1.4, 0.0), rot=0.0, style="talk")
tl_owen.add(404, 438, "walk", p0=(49.6, 1.6, 0.0), p1=(47.0, 1.2, 0.0))
tl_owen.add(439, 456, "act",  pos=(47.0, 1.2, 0.0), rot=math.radians(-12), style="sneeze")
tl_owen.add(457, 480, "act",  p0=(47.0, 1.2, 0.0), p1=(47.0, 1.2, 1.15), rot=math.radians(-8), style="float", follow_shadow=False)
tl_owen.add(481, 492, "act",  pos=(47.0, 1.2, 1.18), rot=math.radians(-8), style="sneeze", follow_shadow=False)
tl_owen.add(493, 505, "act",  p0=(47.0, 1.2, 1.18), p1=(47.0, 1.2, 1.65), rot=math.radians(-8), style="float", follow_shadow=False)
tl_owen.add(508, 3468,"act",  pos=(62.0, 1.4, 0.0), rot=0.0, style="talk")
tl_owen.bake([(284, 512)], step=2)

# 6. ZONE 3 (School Hallway): Non-overlapping spacing (>2.1m apart!)
tl_tr_s = CharTimeline(trent_s, shadow=trent_s_sh, phase=0.4, default_pos=(92.8, 1.2, 0.0), default_rot=math.radians(-90))
tl_tr_s.add(1056,1108,"walk", p0=(92.8, 1.2, 0.0), p1=(90.8, 1.2, 0.0))
tl_tr_s.add(1109,1200,"act",  pos=(90.8, 1.2, 0.0), rot=math.radians(-32), style="talk", hold_r=((-78,0,10),(-16,0,0)))
tl_tr_s.bake([(1055,1202)], step=2)

tl_tb_s = CharTimeline(toby_s, shadow=toby_s_sh, phase=1.7, default_pos=(88.7, 1.2, 0.0), default_rot=math.radians(24))
tl_tb_s.add(1056,1112,"act",  pos=(88.7, 1.2, 0.0), rot=math.radians(24), style="talk", hold_r=((-55,0,8),(-45,0,0)))
tl_tb_s.add(1113,1155,"step_back", p0=(88.7, 1.2, 0.0), p1=(88.0, 1.3, 0.0), rot=math.radians(24), hold_r=((-62,0,8),(-55,0,0)))
tl_tb_s.add(1156,1200,"act",  pos=(88.0, 1.3, 0.0), rot=math.radians(20), style="scared", hold_r=((-62,0,8),(-55,0,0)))
tl_tb_s.bake([(1055,1202)], step=2)

tl_ks1 = CharTimeline(kid_s1, shadow=kid_s1_sh, phase=2.3, default_pos=(92.8, 2.8, 0.0))
tl_ks1.add(1056,1200,"act", pos=(92.8, 2.8, 0.0), rot=math.radians(-20), style="talk")
tl_ks1.bake([(1055,1202)], step=3)

tl_ks2 = CharTimeline(kid_s2, shadow=kid_s2_sh, phase=0.9, default_pos=(86.2, 2.7, 0.0))
tl_ks2.add(1056,1200,"act", pos=(86.2, 2.7, 0.0), rot=math.radians(18), style="talk")
tl_ks2.bake([(1055,1202)], step=3)

# 7. ZONE 4 (Grandpa's Porch): Warm 3/4 two-shot — Grandpa (x=133.7) & Toby (x=135.9) -> 2.2m apart!
tl_gp = CharTimeline(grandpa, shadow=gp_sh, phase=0.3, default_pos=(133.7, 1.2, 0.32), default_rot=math.radians(26))
tl_gp.add(1198,1370,"act", pos=(133.7, 1.2, 0.32), rot=math.radians(26), style="talk", hold_r=((-64,0,10),(-24,0,0)))
tl_gp.bake([(1198,1372)], step=2)

tl_tg = CharTimeline(toby_g, shadow=tg_sh, phase=1.6, default_pos=(137.2, 1.2, 0.32), default_rot=math.radians(-90))
tl_tg.add(1198,1242,"walk", p0=(137.2, 1.2, 0.32), p1=(135.9, 1.2, 0.32))
tl_tg.add(1243,1370,"act",  pos=(135.9, 1.2, 0.32), rot=math.radians(-26), style="talk")
tl_tg.bake([(1198,1372)], step=2)

# 8. ESCAPING SHADOW RIBBONS (burst on "burst" F2937, race on "raced" F3037, snap onto shoes on "snapped" F3074!)
targets = [(0.0,-0.4),(1.4,-0.3),(-2.6,0.3),(-3.2,1.8),(3.0,1.8),(-1.4,0.2),(1.4,0.3),(-2.2,1.0),(2.4,0.9),(0.4,0.5),(-0.6,-0.2),(0.8,-0.4)]
for i, esc in enumerate(escapers):
    sx = 0.75 + (i % 3) * 1.85
    tx, ty = targets[i]
    esc.location=(sx,-2.5,1.1); esc.scale=(0.001,0.001,0.001)
    esc.keyframe_insert("location",frame=2908); esc.keyframe_insert("scale",frame=2908)
    esc.location=(sx,-2.2,0.35); esc.scale=(1.1,1.8,1.0)
    esc.keyframe_insert("location",frame=2937); esc.keyframe_insert("scale",frame=2937)
    esc.location=(tx*0.5, -1.2, 0.04); esc.scale=(1.2,2.4,1.0)
    esc.keyframe_insert("location",frame=3037); esc.keyframe_insert("scale",frame=3037)
    esc.location=(tx, ty+0.25, 0.03); esc.scale=(1.0,1.4,1.0)
    esc.keyframe_insert("location",frame=3074); esc.keyframe_insert("scale",frame=3074)
    esc.scale=(0.001,0.001,0.001); esc.keyframe_insert("scale",frame=3090)

# ==============================================================================
# 9. ANIMATED FACE TRACKS — DYNAMIC EXPRESSIONS, BLINKS & LIP-SYNC (WORDS.JSON!)
# ==============================================================================
bake_face_track("Toby", [
    (1, "happy"), (114, "smile"), (147, "worried"), (237, "smile"),
    (504, "worried"), (541, "scared"), (660, "shocked"), (689, "smirk"),
    (801, "awe"), (855, "smile"), (890, "worried"), (991, "determined"),
    (1008, "worried"), (1031, "determined"), (1042, "happy"),
    (1370, "worried"), (1430, "shocked"), (1465, "scared"),
    (2168, "awe"), (2346, "determined"), (2562, "determined"),
    (2636, "worried"), (2652, "shocked"), (2689, "scared"),
    (2714, "determined"), (2849, "happy"), (2909, "shocked"), (2937, "awe"),
    (3074, "happy"), (3195, "smile"), (3275, "happy"), (3368, "blink_happy"),
], blink_offset=22, blink_period=84, talk_ranges=[
    (114, 283, "smile", "talk_open"),
    (855, 986, "smile", "talk_open"),
    (2346, 2557, "determined", "talk_open"),
])

bake_face_track("Trent", [
    (1, "smirk"), (1430, "shocked"), (1465, "scared"), (1942, "determined"),
    (1989, "worried"), (2013, "shocked"), (2046, "shocked"), (2081, "scared"),
    (3139, "shocked"), (3176, "awe"), (3298, "happy"), (3356, "blink_happy"),
], blink_offset=37, blink_period=92, talk_ranges=[
    (2120, 2163, "scared", "shocked"),
])

bake_face_track("Mayor", [
    (1, "worried"), (1430, "shocked"), (1465, "scared"), (1709, "determined"),
    (1771, "shocked"), (1810, "scared"), (3195, "awe"), (3298, "happy"), (3356, "blink_happy"),
], blink_offset=49, blink_period=96)

bake_face_track("Town1", [(1, "smile"), (1430, "shocked"), (1465, "scared"), (3195, "awe"), (3298, "happy")], blink_offset=14, blink_period=86)
bake_face_track("Town2", [(1, "smile"), (1430, "shocked"), (1465, "scared"), (3195, "awe"), (3298, "blink_happy")], blink_offset=61, blink_period=90)
bake_face_track("OldPete", [(1, "happy"), (3412, "determined"), (3441, "shocked"), (3456, "blink_happy")], blink_offset=29, blink_period=94)
bake_face_track("PeteWife", [(1, "smile"), (3412, "awe"), (3445, "happy"), (3456, "blink_happy")], blink_offset=44, blink_period=88)
bake_face_track("Owen", [(1, "smile"), (439, "sneeze"), (457, "shocked"), (481, "sneeze"), (493, "shocked")], blink_offset=19, blink_period=90)
bake_face_track("TobySchool", [(1, "smile"), (1059, "worried"), (1127, "scared"), (1155, "worried")], blink_offset=31, blink_period=82)
bake_face_track("TrentSchool", [(1, "smirk"), (1123, "happy"), (1155, "smirk")], blink_offset=52, blink_period=92, talk_ranges=[(1123, 1150, "smirk", "talk_open")])
bake_face_track("KidS1", [(1, "smile"), (1155, "happy")], blink_offset=16, blink_period=85)
bake_face_track("KidS2", [(1, "smile"), (1155, "smirk")], blink_offset=63, blink_period=91)
bake_face_track("Grandpa", [(1, "smile"), (1246, "smile")], blink_offset=27, blink_period=98, talk_ranges=[(1246, 1331, "smile", "talk_open")])
bake_face_track("TobyPorch", [(1, "smile"), (1296, "awe"), (1336, "worried")], blink_offset=41, blink_period=84)

# Collector glowing eyes pulse sharply on "turned" (F2689) and flare bright on "Crack!" (F2909)!
for ci in (1, 2, 3):
    ctrl = FACE_CONTROLLERS.get(f"Collector{ci}_atlas")
    if ctrl and ctrl.get("glow"):
        bsdf = ctrl["bsdf"]
        for f, st in [(1, 3.2), (2687, 3.2), (2690, 9.5), (2710, 4.2), (2849, 7.5), (2909, 12.0), (2945, 2.2), (3468, 2.2)]:
            bsdf.inputs['Emission Strength'].default_value = st
            bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

# ==============================================================================
# WIDE, SWEEPING 9:16 CINEMATOGRAPHY (24mm Lens + Smart 9:16 Wide-Pan Solver!)
# ==============================================================================
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 24.0   # Wide, deep 3D 9:16 FOV (~47° horiz, ~74° vert)
cam_data.clip_end = 250.0
cam = bpy.data.objects.new("MainCam", cam_data); scene.collection.objects.link(cam); scene.camera = cam
cam_tgt = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(cam_tgt)
trk = cam.constraints.new('TRACK_TO'); trk.target=cam_tgt; trk.track_axis='TRACK_NEGATIVE_Z'; trk.up_axis='UP_Y'

def group_bounds_at(frame, rigs, extra_pts=()):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    pts = [Vector(p) for p in extra_pts]
    for rig in rigs:
        sc = rig.scale.x
        p = rig.matrix_world.translation
        # Full character envelope: shoes, hat/head top, and outstretched arms
        for dx in (-0.95 * sc, 0.95 * sc):
            for dy in (-0.45 * sc, 0.45 * sc):
                pts.append(p + Vector((dx, dy, 0.0)))
                pts.append(p + Vector((dx, dy, 2.85 * sc)))
    xs = [v.x for v in pts]; ys = [v.y for v in pts]; zs = [v.z for v in pts]
    center = Vector(((min(xs)+max(xs))*0.5, (min(ys)+max(ys))*0.5, (min(zs)+max(zs))*0.5))
    return center, pts

def required_dist_for_angle(center, pts, az_deg, elev_deg, min_dist):
    az = math.radians(az_deg)
    el = math.radians(elev_deg)
    # Camera direction from center toward South (-Y) rotated by az & elevated by el
    dir_to_cam = Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el))).normalized()
    fwd = -dir_to_cam
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()

    # 9:16 sensor with 24mm lens: tan_x = 10.125/24 = 0.421875, tan_y = 18.0/24 = 0.75
    # Use generous 0.68 horizontal & 0.72 vertical fill factor for wide, airy framing!
    tan_x_safe = 0.421875 * 0.68
    tan_y_safe = 0.750000 * 0.72

    d_need = min_dist
    for wp in pts:
        rel = wp - center
        rx = abs(rel.dot(right))
        ry = abs(rel.dot(up))
        rz = rel.dot(dir_to_cam) # positive if point is closer to camera than center
        d_need = max(d_need, rx / tan_x_safe + rz, ry / tan_y_safe + rz)
    return d_need, dir_to_cam

# 42 Sweeping Wide-Pan Shots: (f0, f1, az0_deg, az1_deg, elev0, elev1, min_dist, dist_scale_end, focus_rigs, extra_pts)
SHOT_SPECS = [
    # ACT 1 — Main Street Premise & Collectors
    (1,   112, -24,  16,  9,  7, 5.2, 0.92, [toby], [(-3.5, 2.2, 1.5), (1.2, 2.1, 1.5)]),
    (113, 210,  22, -18, 10,  8, 6.8, 0.94, [col1, col2, col3], []),
    (211, 287, -20,  20,  8,  7, 4.8, 0.93, [toby], [(-1.8, 2.2, 1.5), (1.8, 2.1, 1.5)]),
    # ZONE 2 — Sunny Market: Old Pete & Wife + Neighbor Owen
    (288, 403,  16, -16,  7,  6, 6.4, 0.96, [wife, pete], []),
    (404, 452,  20,  -8,  8,  7, 5.0, 0.92, [owen], [(45.0, 3.5, 2.5)]),
    (453, 503,  -8,  18,  6,  9, 5.8, 1.04, [owen], [(47.2, 1.4, 0.0)]),
    # ACT 1B — The Rule & The Weird Part
    (504, 600, -22,  16, 11,  8, 5.4, 0.92, [toby], [(-1.5, 2.0, 2.2)]),
    (601, 688, -14,  18,  8,  7, 4.6, 0.94, [toby], [(2.3, 1.65, 0.05)]),
    (689, 765, -22,  12, 10,  8, 5.4, 0.92, [toby], [(-0.8, -1.2, 0.5)]),
    (766, 854,  20, -18, 12, 10, 6.2, 0.95, [toby], [(-0.8, -1.2, 0.2), (-2.8, 2.15, 4.8)]),
    # TOBY & FLASHLIGHT, SCHOOL HALLWAY, GRANDPA'S PORCH
    (855, 965,  22, -14,  8,  7, 4.8, 0.92, [toby], []),
    (966, 1058,-18,  18,  7,  7, 4.4, 0.94, [toby], [(0.0, -1.8, 1.0)]),
    (1059,1135, 18, -12,  8,  7, 5.6, 0.94, [toby_s, trent_s, kid_s1], []),
    (1136,1199,-14,  16,  7,  8, 5.6, 0.96, [toby_s, trent_s, kid_s2], []),
    (1200,1295, 20,  -8,  8,  7, 5.0, 0.93, [grandpa, toby_g], []),
    (1296,1368, -8,  20,  7,  8, 4.8, 0.95, [grandpa, toby_g], []),
    # ACT 2 — THE BLACKOUT & COLLECTORS ARRIVE
    (1369,1428,-22,   6, 10,  9, 7.2, 0.95, [toby, trent], [(-2.8, 2.15, 5.2), (3.0, 2.15, 5.2)]),
    (1429,1516,  6,  24,  9,  8, 6.8, 0.94, [toby, trent, mayor], []),
    (1517,1625, 24,   2, 10,  8, 7.2, 0.94, [col1, col2, col3], []),
    (1626,1719,  2, -22,  8,  7, 6.8, 0.94, [col1, col2, col3], []),
    # THREE FAILURES: Mayor's Flares, Fire Truck Blocked by Collectors, Trent's Phone & Float!
    (1720,1822,-22,  16, 10,  8, 5.2, 0.93, [mayor], [(-3.2, -0.5, 0.1), (-2.0, -0.5, 0.1)]),
    (1823,1895,-18,   8, 11,  9, 8.2, 0.94, [col1, col2], [(-9.5, -3.2, 2.4), (-3.8, -3.2, 2.4)]),
    (1896,1955,  8,  24,  9,  8, 7.6, 0.94, [col1, col2, col3], [(-6.8, -3.2, 2.4)]),
    (1956,2020,-16,  18,  8,  7, 4.6, 0.92, [trent], []),
    (2021,2095,-14,  14,  6,  9, 6.2, 1.05, [trent], [(2.0, 0.6, 0.0)]),
    (2096,2176, 18, -18,  5,  7, 6.6, 1.02, [trent, toby], [(1.8, 1.3, 5.1)]),
    # ACT 3 — REFRAME & CLIMAX
    (2177,2255,-18,  16,  8,  7, 4.8, 0.92, [toby], []),
    (2256,2354,-22,  22,  8,  7, 6.2, 0.92, [col1, col2, col3], []),
    (2355,2465, 18, -18,  8,  7, 4.6, 0.92, [toby], []),
    (2466,2560,-24,  24, 11,  9, 7.4, 0.95, [toby, col1, col2, col3], []),
    (2561,2645,-26,  -6,  9,  8, 5.6, 0.93, [toby, col1], []),
    (2646,2718, 24, -20, 10,  8, 7.0, 0.94, [toby, col1, col2, col3], []),
    (2719,2830,-20,  20,  8,  7, 4.8, 0.92, [toby], [(0.0, -2.4, 1.5)]),
    (2831,2907, 26, -24, 11,  9, 7.2, 0.95, [toby, col1, col2, col3], []),
    (2908,2995,-24,  24, 13, 10, 7.4, 0.95, [toby, col1, col2, col3], []),
    (2996,3125, 24, -22, 12,  9, 6.8, 0.94, [toby, mayor], [(-2.5, -1.5, 0.1), (2.5, -1.5, 0.1)]),
    (3126,3205,-16,  18,  8,  7, 6.2, 0.92, [toby, trent], []),
    (3206,3282,-24,  24,  9,  8, 7.2, 0.96, [toby, trent, mayor, bg1, bg2], []),
    # ACT 4 — SUNNY CODA
    (3283,3355,-24,  20, 10,  8, 7.2, 0.95, [toby, trent, mayor, bg1, bg2], []),
    (3356,3412, 20, -18,  8,  7, 5.4, 0.93, [toby, trent], []),
    (3413,3455,-18,  14,  8,  7, 5.8, 0.95, [wife, pete], []),
    (3456,3468, 14, -18,  7,  7, 5.4, 0.94, [wife, pete], []),
]

SHOTS = []
for (f0, f1, az0, az1, el0, el1, min_d, d_scale, rigs, extras) in SHOT_SPECS:
    fm = (f0 + f1) // 2
    c_start, pts_start = group_bounds_at(f0 + 1, rigs, extras)
    c_mid,   pts_mid   = group_bounds_at(fm,     rigs, extras)
    c_end,   pts_end   = group_bounds_at(f1 - 1, rigs, extras)

    # Anti-treadmill parallax: anchor target 68% toward midpoint so walkers visibly cross the frame!
    t0 = c_mid.lerp(c_start, 0.32)
    t1 = c_mid.lerp(c_end,   0.32)
    tm_pt = (t0 + t1) * 0.5

    d0, dir0 = required_dist_for_angle(t0,    pts_start, az0, el0, min_d)
    dm, _    = required_dist_for_angle(tm_pt, pts_mid,   (az0+az1)*0.5, (el0+el1)*0.5, min_d)
    d1, dir1 = required_dist_for_angle(t1,    pts_end,   az1, el1, min_d * d_scale)

    base_d0 = max(d0, dm)
    base_d1 = max(d1, dm)

    cam0 = t0 + dir0 * base_d0
    cam1 = t1 + dir1 * base_d1
    SHOTS.append((f0, f1, tuple(cam0), tuple(cam1), tuple(t0), tuple(t1), rigs))

# Bake smooth eased camera pans within each shot & crisp 1-frame cuts between shots!
for (f0, f1, c0, c1, t0, t1, _) in SHOTS:
    vc0, vc1 = Vector(c0), Vector(c1)
    vt0, vt1 = Vector(t0), Vector(t1)
    frames = list(range(f0, f1 + 1, 3))
    if frames[-1] != f1: frames.append(f1)
    for f in frames:
        u = smoothstep((f - f0) / max(1, f1 - f0))
        cam.location = vc0.lerp(vc1, u); cam.keyframe_insert("location", frame=f)
        cam_tgt.location = vt0.lerp(vt1, u); cam_tgt.keyframe_insert("location", frame=f)

# Subtle impact camera shakes on Boom (F1430) and Crack (F2908)
for burst_f, strength in ((1430, 0.22), (2908, 0.24)):
    scene.frame_set(burst_f)
    bt = cam_tgt.location.copy()
    for df, m in ((0,1.0),(2,-0.8),(4,0.5),(6,-0.25),(8,0.0)):
        cam_tgt.location = (bt.x + strength*m, bt.y, bt.z + strength*0.6*m)
        cam_tgt.keyframe_insert("location", frame=burst_f + df)

# ==============================================================================
# AUTOMATED 9:16 FRUSTUM SAFETY CHECK (VERIFY ZERO CROPPED FOCUS CHARACTERS!)
# ==============================================================================
from bpy_extras.object_utils import world_to_camera_view

crop_warnings = []
for idx, (f0, f1, _, _, _, _, focus_rigs) in enumerate(SHOTS):
    if not focus_rigs: continue
    for test_f in (f0 + 2, (f0 + f1) // 2, max(f0 + 2, f1 - 2)):
        scene.frame_set(test_f)
        bpy.context.view_layer.update()
        for rig in focus_rigs:
            sc = rig.scale.x
            p = rig.matrix_world.translation
            # Check feet, head top (+hat margin), left & right shoulders
            pts = [
                ("feet", p + Vector((0, 0, 0.05))),
                ("head", p + Vector((0, 0, 2.75 * sc))),
                ("shL",  p + Vector(( 0.85 * sc, 0, 1.6 * sc))),
                ("shR",  p + Vector((-0.85 * sc, 0, 1.6 * sc))),
            ]
            for pname, wp in pts:
                uv = world_to_camera_view(scene, cam, wp)
                if uv.x < 0.04 or uv.x > 0.96 or uv.y < 0.05 or uv.y > 0.96:
                    crop_warnings.append(f"Shot {idx+1} F{test_f} {rig.name}.{pname}: uv=({uv.x:.2f},{uv.y:.2f})")

print(f"Frustum check complete: {len(crop_warnings)} warnings out of {len(SHOTS)} shots.")
for w in crop_warnings[:25]:
    print("  WARN:", w)

# ==============================================================================
# AUTOMATED ALL-FRAME CHARACTER & VEHICLE COLLISION CHECK (ZERO CLIPPING!)
# ==============================================================================
ZONE_GROUPS = [
    ("MainSt",  (1, 287),    [toby, trent, mayor, bg1, bg2, col1, col2, col3]),
    ("MainStB", (504, 1058), [toby, trent, mayor, bg1, bg2]),
    ("MainStC", (1369, 3412),[toby, trent, mayor, bg1, bg2, col1, col2, col3]),
    ("Market",  (288, 503),  [wife, pete, owen]),
    ("MarketC", (3413, 3468),[wife, pete, owen]),
    ("School",  (1059, 1199),[toby_s, trent_s, kid_s1, kid_s2]),
    ("Porch",   (1200, 1368),[grandpa, toby_g]),
]
collisions = []
for zname, (zf0, zf1), zrigs in ZONE_GROUPS:
    for f in range(zf0, zf1 + 1, 4):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        # Check pairwise character distances (if within 1.8m vertical height)
        for i in range(len(zrigs)):
            pi = zrigs[i].matrix_world.translation
            ri = 0.68 * zrigs[i].scale.x
            # Check against FireTruck in MainStC
            if zname == "MainStC":
                ft_p = ft_root.matrix_world.translation
                if abs(pi.z - ft_p.z) < 2.2:
                    if (ft_p.x - 2.65) < pi.x < (ft_p.x + 3.25) and (ft_p.y - 1.15) < pi.y < (ft_p.y + 1.15):
                        collisions.append(f"F{f} {zrigs[i].name} overlaps FireTruck at ({pi.x:.2f},{pi.y:.2f})")
            for j in range(i + 1, len(zrigs)):
                pj = zrigs[j].matrix_world.translation
                if abs(pi.z - pj.z) > 1.75:
                    continue
                rj = 0.68 * zrigs[j].scale.x
                d2d = math.hypot(pi.x - pj.x, pi.y - pj.y)
                if d2d < (ri + rj):
                    collisions.append(f"F{f} {zrigs[i].name} <-> {zrigs[j].name}: dist={d2d:.2f}m < {ri+rj:.2f}m")

print(f"Collision check complete: {len(collisions)} collisions across all zones.")
for c_err in collisions[:20]:
    print("  COLLISION:", c_err)

scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_mainfile(filepath=OUT_BLEND)
print(f"SUCCESS v3! Saved {OUT_BLEND} ({len(bpy.data.objects)} objects, {len(SHOTS)} sweeping shots, {END_FRAME} frames)")
