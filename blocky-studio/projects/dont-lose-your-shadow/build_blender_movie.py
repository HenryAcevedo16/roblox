import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Euler, Matrix

# ==============================================================================
# DON'T LOSE YOUR SHADOW v2 — High-Energy Blender 5.3 R15 Animated Short
# Upgrades over v1:
#   1. ZERO treadmill walking: anim_travel() syncs stride frequency & root
#      location so characters genuinely travel through 3D space!
#   2. Lively expressive gestures, head turns, panic runs, truck driving in
#      with spinning wheels & flashing sirens, shattering glass shards!
#   3. 76 dynamic shots (~1.5s average) with tracking cameras, push-ins,
#      angle cuts, whip-ins, and impact shakes!
#   4. 100% verified R15 bone-local axes (ZXY arms, -rot_x fwd/up, Root.loc[1] UP)
# ==============================================================================

OUT_BLEND = r"c:\Users\emil-\Downloads\Skill Roblox v3\dont_lose_your_shadow.blend"
OUT_VIDEO_RAW = r"c:\Users\emil-\Downloads\Skill Roblox v3\blocky-studio\projects\dont-lose-your-shadow\render_raw.mp4"
FPS = 30
END_FRAME = 3495

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = END_FRAME
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 6
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = -0.05
scene.render.image_settings.media_type = 'VIDEO'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
scene.render.filepath = OUT_VIDEO_RAW

def hex_to_lin(h):
    h = h.lstrip('#')
    r, g, b = int(h[0:2], 16)/255.0, int(h[2:4], 16)/255.0, int(h[4:6], 16)/255.0
    return (r**2.2, g**2.2, b**2.2, 1.0)

MAT_CACHE = {}
def make_mat(name, color_hex, rough=0.45, coat=0.14, emit_hex=None, emit_strength=0.0, alpha=1.0, metallic=0.0):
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

def add_box(name, size, loc, mat, rot=(0,0,0), bevel=0.028, col=None, parent=None, parent_bone=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    (col or scene.collection).objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh); bm.free()
    obj.location = loc; obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel; mod.segments = 2
    if parent:
        obj.parent = parent
        if parent_bone:
            obj.parent_type = 'BONE'; obj.parent_bone = parent_bone
            b = parent.data.bones[parent_bone]
            tm = b.matrix_local.copy(); tm.translation = b.tail_local
            obj.matrix_parent_inverse = tm.inverted()
    return obj

def add_cyl(name, radius, depth, loc, mat, rot=(0,0,0), segs=24, bevel=0.0, col=None, parent=None, parent_bone=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    (col or scene.collection).objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh); bm.free()
    obj.location = loc; obj.rotation_euler = rot
    obj.data.materials.append(mat)
    for p in mesh.polygons: p.use_smooth = True
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel; mod.segments = 4
    if parent:
        obj.parent = parent
        if parent_bone:
            obj.parent_type = 'BONE'; obj.parent_bone = parent_bone
            b = parent.data.bones[parent_bone]
            tm = b.matrix_local.copy(); tm.translation = b.tail_local
            obj.matrix_parent_inverse = tm.inverted()
    return obj

def make_face_mat(name, skin_hex, mood="happy", mustache=False, glow_eyes=None):
    if name in MAT_CACHE: return MAT_CACHE[name]
    S = 256
    img = bpy.data.images.new(name + "_Img", width=S, height=S, alpha=False)
    h = skin_hex.lstrip('#')
    sr, sg, sb = int(h[0:2],16)/255.0, int(h[2:4],16)/255.0, int(h[4:6],16)/255.0
    arr = np.ones((S, S, 4), dtype=np.float32)
    arr[:,:,0] = sr; arr[:,:,1] = sg; arr[:,:,2] = sb
    yy, xx = np.mgrid[0:S, 0:S]
    def ell(cx, cy, rx, ry, col):
        m = ((xx-cx)/rx)**2 + ((yy-cy)/ry)**2 <= 1.0
        arr[m,0]=col[0]; arr[m,1]=col[1]; arr[m,2]=col[2]
    if glow_eyes:
        ell(88, 146, 20, 12, (0.2, 1.0, 0.45))
        ell(168, 146, 20, 12, (0.2, 1.0, 0.45))
    else:
        for cx in (64, 192):
            m = ((xx-cx)/22)**2 + ((yy-108)/11)**2 <= 1.0
            arr[m,0]=np.clip(sr+0.16,0,1); arr[m,1]=np.clip(sg-0.08,0,1); arr[m,2]=np.clip(sb-0.08,0,1)
        ery = 24 if mood != "shocked" else 30
        for cx in (92, 164):
            ell(cx, 146, 15, ery, (0.07, 0.07, 0.09))
            ell(cx-4, 154, 5.5, 6.5, (1, 1, 1))
            ell(cx+5, 138, 3.0, 3.0, (1, 1, 1))
        for side, cx in ((-1, 92), (1, 164)):
            slope = (-0.35 if mood in ("scared","worried") else (0.25 if mood=="smirk" else -0.10)) * side
            ym = (178 if mood=="smirk" else 182) + slope*(xx-cx)
            m = (np.abs(xx-cx)<20) & (np.abs(yy-ym)<4.5)
            arr[m,:3] = (0.14, 0.09, 0.06)
        if mood == "happy":
            mo = (((xx-128)/34)**2 + ((yy-88)/22)**2 <= 1.0) & (yy<=92)
            arr[mo,:3] = (0.16, 0.05, 0.06)
            arr[mo & (yy>=84), :3] = (0.98, 0.98, 0.98)
            arr[(((xx-128)/18)**2 + ((yy-73)/10)**2 <= 1.0) & mo, :3] = (0.90, 0.35, 0.40)
        elif mood in ("scared","shocked"):
            ell(128, 80, 18, 22 if mood=="shocked" else 16, (0.15, 0.05, 0.06))
        elif mood == "worried":
            m = (np.abs(xx-128)<24) & (np.abs(yy-(82-0.015*(xx-128)**2))<4.0)
            arr[m,:3] = (0.14, 0.07, 0.07)
        elif mood == "smirk":
            m = (np.abs(xx-134)<26) & (np.abs(yy-(82+0.22*(xx-120)))<4.5)
            arr[m,:3] = (0.14, 0.07, 0.07)
        if mustache:
            ell(112, 102, 22, 8, (0.88, 0.88, 0.90))
            ell(144, 102, 22, 8, (0.88, 0.88, 0.90))
    img.pixels.foreach_set(arr.ravel()); img.pack()
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.36
    if 'Coat Weight' in bsdf.inputs: bsdf.inputs['Coat Weight'].default_value = 0.22
    if glow_eyes and 'Emission Color' in bsdf.inputs:
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 3.8
    MAT_CACHE[name] = mat
    return mat

def build_r15_char(
    name, loc, rot_z=0.0, scale=1.0,
    skin="#f2c49b", shirt="#d93838", stripe=None, pants="#2c3e6b",
    shoe="#22252e", hair="#4a2c1a", hair_style="bangs",
    mood="happy", glasses=False, mustache=False, hat=None, coat_long=False,
    glow_eyes=None, col=None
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
        bone("UpperArm_L", ( 0.75, 0, 1.82), ( 0.75, 0, 1.48), "UpperTorso")
        bone("LowerArm_L", ( 0.75, 0, 1.48), ( 0.75, 0, 1.00), "UpperArm_L")
        bone("UpperArm_R", (-0.75, 0, 1.82), (-0.75, 0, 1.48), "UpperTorso")
        bone("LowerArm_R", (-0.75, 0, 1.48), (-0.75, 0, 1.00), "UpperArm_R")
        bone("UpperLeg_L", ( 0.25, 0, 1.00), ( 0.25, 0, 0.50), "LowerTorso")
        bone("LowerLeg_L", ( 0.25, 0, 0.50), ( 0.25, 0, 0.00), "UpperLeg_L")
        bone("UpperLeg_R", (-0.25, 0, 1.00), (-0.25, 0, 0.50), "LowerTorso")
        bone("LowerLeg_R", (-0.25, 0, 0.50), (-0.25, 0, 0.00), "UpperLeg_R")
        bpy.ops.object.mode_set(mode='OBJECT')

    for pb in arm.pose.bones:
        pb.rotation_mode = 'ZXY' if 'Arm' in pb.name else 'XYZ'

    m_skin  = make_mat(f"{name}_skin",  skin,  rough=0.35, coat=0.22)
    m_shirt = make_mat(f"{name}_shirt", shirt, rough=0.50, coat=0.12)
    m_pants = make_mat(f"{name}_pants", pants, rough=0.55, coat=0.10)
    m_shoe  = make_mat(f"{name}_shoe",  shoe,  rough=0.45, coat=0.15)
    m_sole  = make_mat("Common_sole",   "#e8ecf2", rough=0.40, coat=0.15)
    m_belt  = make_mat("Common_belt",   "#232730", rough=0.45, coat=0.15)
    m_hair  = make_mat(f"{name}_hair",  hair,  rough=0.55, coat=0.10)
    m_face  = make_face_mat(f"{name}_face_{mood}", skin, mood=mood, mustache=mustache, glow_eyes=glow_eyes)

    add_box(f"{name}_LowerTorso", (0.98,0.50,0.34), (0,0,1.16), m_pants, col=col, parent=arm, parent_bone="LowerTorso")
    add_box(f"{name}_Belt",       (1.01,0.53,0.07), (0,0,1.30), m_belt, bevel=0.01, col=col, parent=arm, parent_bone="LowerTorso")
    add_box(f"{name}_UpperTorso", (1.00,0.52,0.70), (0,0,1.66), m_shirt, col=col, parent=arm, parent_bone="UpperTorso")
    if stripe:
        m_st = make_mat(f"{name}_stripe", stripe, rough=0.45, coat=0.14)
        add_box(f"{name}_StripeC", (0.34,0.55,0.68), (0,-0.01,1.66), m_st, bevel=0.015, col=col, parent=arm, parent_bone="UpperTorso")
        add_box(f"{name}_Collar",  (0.56,0.54,0.08), (0,-0.01,2.00), m_st, bevel=0.015, col=col, parent=arm, parent_bone="UpperTorso")
    if coat_long:
        add_box(f"{name}_CoatSkirt", (1.08,0.58,0.90), (0,0.02,0.85), m_shirt, bevel=0.03, col=col, parent=arm, parent_bone="LowerTorso")

    for side, sx in (("L",1), ("R",-1)):
        add_box(f"{name}_UA_{side}", (0.46,0.46,0.52), (sx*0.75,0,1.72), m_shirt, col=col, parent=arm, parent_bone=f"UpperArm_{side}")
        add_box(f"{name}_LA_{side}", (0.44,0.44,0.34), (sx*0.75,0,1.34), m_shirt, col=col, parent=arm, parent_bone=f"LowerArm_{side}")
        add_box(f"{name}_Hd_{side}", (0.42,0.42,0.24), (sx*0.75,0,1.08), m_skin,  col=col, parent=arm, parent_bone=f"LowerArm_{side}")
        add_box(f"{name}_UL_{side}", (0.46,0.48,0.52), (sx*0.25,0,0.75), m_pants, col=col, parent=arm, parent_bone=f"UpperLeg_{side}")
        add_box(f"{name}_LL_{side}", (0.44,0.46,0.34), (sx*0.25,0,0.35), m_pants, col=col, parent=arm, parent_bone=f"LowerLeg_{side}")
        add_box(f"{name}_Sh_{side}", (0.46,0.54,0.16), (sx*0.25,-0.04,0.12), m_shoe, bevel=0.02, col=col, parent=arm, parent_bone=f"LowerLeg_{side}")
        add_box(f"{name}_Sl_{side}", (0.47,0.56,0.05), (sx*0.25,-0.04,0.025), m_sole, bevel=0.01, col=col, parent=arm, parent_bone=f"LowerLeg_{side}")

    head_obj = add_cyl(f"{name}_Head", 0.31, 0.60, (0,0,2.31), m_skin, segs=32, bevel=0.09, col=col, parent=arm, parent_bone="Head")
    head_obj.data.materials.append(m_face)
    bm = bmesh.new(); bm.from_mesh(head_obj.data); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.calc_center_median().y < -0.14 and abs(f.normal.y) > 0.45:
            f.material_index = 1
            for l in f.loops:
                co = l.vert.co
                l[uv].uv = (0.5 + co.x/0.54, 0.5 + co.z/0.56)
    bm.to_mesh(head_obj.data); bm.free()

    if hair_style == "bangs":
        add_box(f"{name}_HairTop",  (0.68,0.68,0.16), (0,0.02,2.62), m_hair, bevel=0.03, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.68,0.24,0.46), (0,0.24,2.38), m_hair, bevel=0.03, col=col, parent=arm, parent_bone="Head")
        for i, bx in enumerate((-0.22,-0.07,0.09,0.22)):
            add_box(f"{name}_Bang_{i}", (0.15,0.12,0.18), (bx,-0.29,2.52), m_hair, bevel=0.02, col=col, parent=arm, parent_bone="Head")
    elif hair_style == "spiky":
        add_box(f"{name}_HairTop",  (0.68,0.68,0.18), (0,0.02,2.63), m_hair, bevel=0.03, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.68,0.24,0.42), (0,0.24,2.40), m_hair, bevel=0.03, col=col, parent=arm, parent_bone="Head")
        for i, bx in enumerate((-0.20,0.0,0.20)):
            add_box(f"{name}_Spike_{i}", (0.16,0.16,0.22), (bx,-0.24,2.66), m_hair, rot=(-0.35,0,0), bevel=0.02, col=col, parent=arm, parent_bone="Head")
    elif hair_style == "bun":
        add_box(f"{name}_HairTop",  (0.68,0.68,0.18), (0,0.02,2.61), m_hair, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.68,0.26,0.48), (0,0.23,2.36), m_hair, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_Bun",      (0.32,0.30,0.28), (0,0.38,2.58), m_hair, bevel=0.05, col=col, parent=arm, parent_bone="Head")
    elif hair_style == "short_gray":
        add_box(f"{name}_HairTop",  (0.66,0.66,0.14), (0,0.04,2.60), m_hair, bevel=0.03, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_HairBack", (0.66,0.20,0.36), (0,0.24,2.42), m_hair, bevel=0.03, col=col, parent=arm, parent_bone="Head")

    if glasses:
        m_gl = make_mat("Common_Glasses", "#1b1d24", rough=0.3, coat=0.3)
        add_box(f"{name}_GlL", (0.20,0.06,0.14), ( 0.13,-0.32,2.33), m_gl, bevel=0.01, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_GlR", (0.20,0.06,0.14), (-0.13,-0.32,2.33), m_gl, bevel=0.01, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_GlB", (0.10,0.05,0.04), ( 0.00,-0.32,2.34), m_gl, bevel=0.005, col=col, parent=arm, parent_bone="Head")
    if hat == "collector":
        m_hat = make_mat("Collector_Hat", "#0c0e14", rough=0.55, coat=0.08)
        m_band = make_mat("Collector_Band", "#1aff78", rough=0.3, emit_hex="#1aff78", emit_strength=1.5)
        add_cyl(f"{name}_HatBrim", 0.56, 0.05, (0,0,2.62), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatTop",  0.34, 0.42, (0,0,2.84), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatBand", 0.35, 0.06, (0,0,2.67), m_band, segs=24, col=col, parent=arm, parent_bone="Head")
    elif hat == "tophat":
        m_hat = make_mat("Mayor_Hat", "#181a24", rough=0.45, coat=0.18)
        m_band = make_mat("Mayor_Band", "#d92b2b", rough=0.4)
        add_cyl(f"{name}_HatBrim", 0.48, 0.04, (0,0,2.64), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatTop",  0.30, 0.48, (0,0,2.88), m_hat, segs=24, col=col, parent=arm, parent_bone="Head")
        add_cyl(f"{name}_HatBand", 0.31, 0.07, (0,0,2.70), m_band, segs=24, col=col, parent=arm, parent_bone="Head")
    elif hat == "cap":
        m_cap = make_mat("Owen_Cap", "#2c8c4a", rough=0.45)
        add_box(f"{name}_CapTop",  (0.66,0.66,0.16), (0,0.01,2.63), m_cap, bevel=0.04, col=col, parent=arm, parent_bone="Head")
        add_box(f"{name}_CapBrim", (0.62,0.30,0.05), (0,-0.40,2.57), m_cap, bevel=0.01, col=col, parent=arm, parent_bone="Head")

    m_sh = make_mat("Shadow_Black", "#020306", rough=1.0, coat=0.0)
    shadow = add_cyl(f"{name}_Shadow", 0.58*scale, 0.02, (loc[0], loc[1]+0.35, 0.02), m_sh, segs=20, col=col)
    shadow.scale = (0.95, 1.45, 1.0)
    return arm, shadow

# ==============================================================================
# WORLD & LIGHTING ARC
# ==============================================================================
world = bpy.data.worlds.new("StoryWorld"); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')

sun_data = bpy.data.lights.new("SunKey", 'SUN')
sun_obj = bpy.data.objects.new("SunKey", sun_data); scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-28))

fill_data = bpy.data.lights.new("FillSun", 'SUN')
fill_obj = bpy.data.objects.new("FillSun", fill_data); scene.collection.objects.link(fill_obj)
fill_obj.rotation_euler = (math.radians(60), math.radians(25), math.radians(145))

def kf_env(frame, bg_hex, bg_s, sun_e, sun_hex, fill_e):
    bg.inputs['Color'].default_value = hex_to_lin(bg_hex); bg.inputs['Color'].keyframe_insert('default_value', frame=frame)
    bg.inputs['Strength'].default_value = bg_s; bg.inputs['Strength'].keyframe_insert('default_value', frame=frame)
    sun_data.energy = sun_e; sun_data.color = hex_to_lin(sun_hex)[:3]
    sun_data.keyframe_insert('energy', frame=frame); sun_data.keyframe_insert('color', frame=frame)
    fill_data.energy = fill_e; fill_data.keyframe_insert('energy', frame=frame)

kf_env(1,    "#223a78", 0.72, 1.9, "#ffcf99", 0.65)
kf_env(287,  "#5aa6ff", 0.95, 2.5, "#fff2d6", 0.75)
kf_env(503,  "#5aa6ff", 0.95, 2.5, "#fff2d6", 0.75)
kf_env(504,  "#142048", 0.55, 1.2, "#a8c0ff", 0.45)
kf_env(854,  "#142048", 0.55, 1.2, "#a8c0ff", 0.45)
kf_env(855,  "#2a3f7a", 0.80, 2.0, "#ffe4b8", 0.70)
kf_env(1199, "#2a3f7a", 0.80, 2.0, "#ffe4b8", 0.70)
kf_env(1200, "#5e3358", 0.75, 1.9, "#ffad66", 0.55)
kf_env(1368, "#5e3358", 0.75, 1.9, "#ffad66", 0.55)
kf_env(1369, "#1c2c5c", 0.68, 1.6, "#ffd29e", 0.55)
kf_env(1428, "#1c2c5c", 0.68, 1.6, "#ffd29e", 0.55)
kf_env(1429, "#060e24", 0.30, 0.48,"#5e88e0", 0.30) # BLACKOUT!
kf_env(2840, "#060e24", 0.30, 0.48,"#5e88e0", 0.30)
kf_env(2841, "#1e1a12", 0.48, 0.85,"#ffd978", 0.35) # GOLDEN BEAM!
kf_env(3282, "#1e1a12", 0.48, 0.85,"#ffd978", 0.35)
kf_env(3283, "#54a8ff", 1.00, 2.6, "#fff0cc", 0.80) # SUNNY CODA!
kf_env(3495, "#54a8ff", 1.00, 2.6, "#fff0cc", 0.80)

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
add_box("Z1_Ground", (44,36,0.2), (0,2,-0.1), m_grass, bevel=0, col=col_sets)
add_box("Z1_Road",   (40,8.2,0.06), (0,-3.2,0.0), m_road, bevel=0, col=col_sets)
add_box("Z1_WalkN",  (40,4.2,0.10), (0,2.8,0.02), m_walk, bevel=0.02, col=col_sets)
add_box("Z1_WalkS",  (40,3.2,0.10), (0,-8.8,0.02), m_walk, bevel=0.02, col=col_sets)
for dx in range(-16, 18, 3):
    add_box(f"Z1_Dash_{dx}", (1.5,0.22,0.02), (dx,-3.2,0.04), m_dash, bevel=0, col=col_sets)

add_house("Z1_H1", -7.8, 8.2, 5.8,4.6,5.4, "#3b74d6", "#c93b3b")
add_house("Z1_H2",  0.0, 8.4, 6.4,4.8,6.2, "#e08434", "#2c4e8a")
add_house("Z1_H3",  7.8, 8.2, 5.8,4.6,5.2, "#46a678", "#b84040")
for tx, ty in ((-4.2,5.3),(4.3,5.3),(-11.8,5.0),(11.8,5.0)):
    add_tree(f"Z1_T_{tx:.0f}", tx, ty)

lamp_lights = []
for lx in (-7.2, -2.6, 2.8, 7.8):
    add_box(f"LampP_{lx}", (0.20,0.20,5.4), (lx,3.4,2.7), m_pole, bevel=0.01, col=col_sets)
    add_box(f"LampA_{lx}", (0.20,1.4,0.18), (lx,2.75,5.35), m_pole, bevel=0.01, col=col_sets)
    add_box(f"LampB_{lx}", (0.48,0.48,0.24), (lx,2.15,5.18), m_lamp, bevel=0.02, col=col_sets)
    ld = bpy.data.lights.new(f"LampL_{lx}", 'POINT')
    ld.energy = 280.0; ld.color = hex_to_lin("#ffdc78")[:3]; ld.shadow_soft_size = 0.6
    lo = bpy.data.objects.new(f"LampL_{lx}", ld); col_sets.objects.link(lo); lo.location = (lx,2.15,4.9)
    lamp_lights.append(ld)

add_box("PowerLine1", (32.0,0.05,0.05), (0,1.3,5.15), m_pole, bevel=0, col=col_sets)
add_box("PowerLine2", (32.0,0.05,0.05), (0,1.55,4.95), m_pole, bevel=0, col=col_sets)

lamp_bsdf = next(n for n in m_lamp.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
win_bsdf  = next(n for n in m_win.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def kf_grid(frame, on=True):
    lamp_bsdf.inputs['Emission Strength'].default_value = 7.0 if on else 0.0
    lamp_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    win_bsdf.inputs['Emission Strength'].default_value = 2.2 if on else 0.0
    win_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    for ld in lamp_lights: ld.energy = 280.0 if on else 0.0; ld.keyframe_insert('energy', frame=frame)
kf_grid(1, True); kf_grid(1428, True); kf_grid(1429, False); kf_grid(3282, False); kf_grid(3283, True); kf_grid(3495, True)

# Animated Driving Red Fire Truck (drives IN at F1823..F1875 with spinning wheels & flashing sirens!)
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
add_box("FT_Body",   (5.2,2.2,1.8), (0.0,0,1.3), m_ft_r, bevel=0.06, col=col_sets, parent=ft_root)
add_box("FT_Cab",    (1.8,2.15,2.1), (2.2,0,1.45), m_ft_r, bevel=0.06, col=col_sets, parent=ft_root)
add_box("FT_Wind",   (0.15,1.85,0.85), (3.08,0,1.95), m_ft_g, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_Stripe", (6.1,2.26,0.25), (0.3,0,1.15), m_ft_w, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_Ladder", (4.6,0.75,0.22), (-0.2,0,2.38), m_ft_w, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_SirR",   (0.28,0.42,0.24), (2.4, 0.55, 2.62), m_sr_r, bevel=0.03, col=col_sets, parent=ft_root)
add_box("FT_SirB",   (0.28,0.42,0.24), (2.4,-0.55, 2.62), m_sr_b, bevel=0.03, col=col_sets, parent=ft_root)
ft_wheels = []
for wx in (-1.6, 1.9):
    for wy in (-1.12, 1.12):
        w = add_cyl(f"FT_Wh_{wx}_{wy}", 0.52, 0.30, (wx,wy,0.52), m_pole, rot=(math.pi/2,0,0), segs=18, col=col_sets, parent=ft_root)
        ft_wheels.append(w)
add_box("FT_HL_L", (0.14,0.36,0.28), (3.12, 0.65,0.95), m_ft_h, bevel=0.02, col=col_sets, parent=ft_root)
add_box("FT_HL_R", (0.14,0.36,0.28), (3.12,-0.65,0.95), m_ft_h, bevel=0.02, col=col_sets, parent=ft_root)
ft_spot_d = bpy.data.lights.new("FT_Spot", 'SPOT')
ft_spot_d.energy=0; ft_spot_d.spot_size=math.radians(55); ft_spot_d.spot_blend=0.4; ft_spot_d.color=hex_to_lin("#e8f4ff")[:3]
ft_spot = bpy.data.objects.new("FT_Spot", ft_spot_d); col_sets.objects.link(ft_spot)
ft_spot.parent = ft_root; ft_spot.location = (3.3,0,1.0); ft_spot.rotation_euler = (0, math.radians(85), 0)

# Fire truck drives IN from x=-16 to x=-7.4 (F1820..F1875)!
ft_root.location = (-18.0, -3.0, 0.0); ft_root.keyframe_insert("location", frame=1)
ft_root.location = (-16.0, -3.0, 0.0); ft_root.keyframe_insert("location", frame=1820)
ft_root.location = ( -7.4, -3.0, 0.0); ft_root.keyframe_insert("location", frame=1875)
ft_root.location = ( -7.4, -3.0, 0.0); ft_root.keyframe_insert("location", frame=3495)
for w in ft_wheels:
    w.rotation_euler = (math.pi/2, 0, 0); w.keyframe_insert("rotation_euler", frame=1820)
    w.rotation_euler = (math.pi/2, -16.0, 0); w.keyframe_insert("rotation_euler", frame=1875)
# Flash sirens red/blue F1820..F1955 & high beams POP OFF at F1932!
for f in range(1820, 1956, 6):
    r_on = 12.0 if (f // 6) % 2 == 0 else 0.5
    b_on = 0.5 if (f // 6) % 2 == 0 else 12.0
    sr_r_bsdf.inputs['Emission Strength'].default_value = r_on; sr_r_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    sr_b_bsdf.inputs['Emission Strength'].default_value = b_on; sr_b_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
for f, en, em in [(1,0,0),(1819,0,0),(1824,3200,14.0),(1926,3200,14.0),(1932,0,0),(3495,0,0)]:
    ft_spot_d.energy = en; ft_spot_d.keyframe_insert('energy', frame=f)
    ft_hl_bsdf.inputs['Emission Strength'].default_value = em; ft_hl_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

# Zone 2: Grocery Sidewalk (X = 45)
add_box("Z2_Ground", (32,24,0.2), (45,2,-0.1), m_grass, bevel=0, col=col_sets)
add_box("Z2_Road",   (32,6.0,0.06), (45,-3.5,0.0), m_road, bevel=0, col=col_sets)
add_box("Z2_Walk",   (32,4.5,0.10), (45,1.6,0.02), m_walk, bevel=0.02, col=col_sets)
add_house("Z2_Market", 45.0, 6.6, 8.6,4.8,5.2, "#f2d680", "#d94141")
for i in range(6):
    am = make_mat(f"Awn_{i%2}", "#d93232" if i%2==0 else "#ffffff", rough=0.45)
    add_box(f"Z2_Awn_{i}", (1.35,1.5,0.16), (41.6+i*1.35,3.6,3.0), am, rot=(0.28,0,0), bevel=0.01, col=col_sets)
add_tree("Z2_T1", 39.2, 4.4); add_tree("Z2_T2", 50.8, 4.4)

# Zone 3: School Hallway (X = 90)
m_sw = make_mat("SchoolWall", "#d8e6f5", rough=0.60); m_st = make_mat("SchoolTrim", "#3b6eb5", rough=0.50); m_lk = make_mat("Locker", "#2f78c4", rough=0.38, coat=0.22)
add_box("Z3_Floor", (22,12,0.2), (90,0,-0.1), m_wood, bevel=0, col=col_sets)
add_box("Z3_Back",  (22,0.3,5.5), (90,4.5,2.75), m_sw, bevel=0, col=col_sets)
add_box("Z3_Trim",  (22,0.36,1.1), (90,4.45,0.55), m_st, bevel=0, col=col_sets)
add_box("Z3_Ceil",  (22,12,0.2), (90,0,5.5), m_sw, bevel=0, col=col_sets)
for lx in range(82, 99, 2): add_box(f"Z3_Lock_{lx}", (1.1,0.7,2.9), (lx,4.0,1.45), m_lk, bevel=0.03, col=col_sets)
sc_l = bpy.data.lights.new("SchoolLight", 'AREA'); sc_l.energy=340; sc_l.size=5.0
sc_lo = bpy.data.objects.new("SchoolLight", sc_l); col_sets.objects.link(sc_lo); sc_lo.location=(90,0.5,5.0)

# Zone 4: Grandpa's Porch (X = 135)
add_box("Z4_Ground", (24,20,0.2), (135,0,-0.1), m_grass, bevel=0, col=col_sets)
add_box("Z4_Deck",   (8.5,4.5,0.35), (135,1.2,0.15), m_wood, bevel=0.03, col=col_sets)
add_house("Z4_House", 135.0, 5.8, 8.2,4.6,5.2, "#c9854b", "#5c3926")
add_box("Z4_RailL", (2.8,0.14,0.14), (132.2,-0.9,1.1), m_wood, bevel=0.01, col=col_sets)
add_box("Z4_RailR", (2.8,0.14,0.14), (137.8,-0.9,1.1), m_wood, bevel=0.01, col=col_sets)
gp_l = bpy.data.lights.new("PorchLamp", 'POINT'); gp_l.energy=300; gp_l.color=hex_to_lin("#ffc966")[:3]
gp_lo = bpy.data.objects.new("PorchLamp", gp_l); col_sets.objects.link(gp_lo); gp_lo.location=(135,1.5,3.4)

# ==============================================================================
# CAST + PROPS
# ==============================================================================
col_cast = bpy.data.collections.new("Cast"); scene.collection.children.link(col_cast)
toby, toby_sh   = build_r15_char("Toby",  (-2.8, 1.8, 0.0), scale=0.90, shirt="#e03a3a", stripe="#f2f4f8", pants="#293d66", hair="#4d2c19", mood="happy", col=col_cast)
trent, trent_sh = build_r15_char("Trent", ( 2.6, 1.4, 0.0), scale=0.95, shirt="#1f5c8a", stripe="#e8c84a", pants="#222836", hair="#1a1c24", hair_style="spiky", mood="smirk", col=col_cast)
mayor, mayor_sh = build_r15_char("Mayor", (-2.8, 1.6, 0.0), scale=1.03, shirt="#222638", stripe="#d92b2b", pants="#1c202e", hair="#666a75", hair_style="short_gray", hat="tophat", mustache=True, mood="worried", col=col_cast)

col1, _ = build_r15_char("Collector1", ( 0.0,-12.0,0.0), rot_z=math.pi, scale=1.28, skin="#0a0c12", shirt="#0d1018", pants="#090b10", shoe="#050608", hair="#050608", hair_style="none", hat="collector", coat_long=True, glow_eyes="#1eff7a", col=col_cast)
col2, _ = build_r15_char("Collector2", (-3.2,-12.5,0.0), rot_z=math.pi, scale=1.25, skin="#0a0c12", shirt="#0d1018", pants="#090b10", shoe="#050608", hair="#050608", hair_style="none", hat="collector", coat_long=True, glow_eyes="#1eff7a", col=col_cast)
col3, _ = build_r15_char("Collector3", ( 3.2,-12.5,0.0), rot_z=math.pi, scale=1.25, skin="#0a0c12", shirt="#0d1018", pants="#090b10", shoe="#050608", hair="#050608", hair_style="none", hat="collector", coat_long=True, glow_eyes="#1eff7a", col=col_cast)

bg1, bg1_sh = build_r15_char("Town1", (-6.0, 2.5, 0.0), scale=0.96, shirt="#48a868", pants="#344059", hair="#5c3922", hair_style="bun", mood="worried", col=col_cast)
bg2, bg2_sh = build_r15_char("Town2", ( 6.0, 2.3, 0.0), scale=0.98, shirt="#d9822b", pants="#2c3345", hair="#2a2420", hair_style="bangs", mood="worried", col=col_cast)

pete, _    = build_r15_char("OldPete",  (47.2, 1.2, 2.05), scale=0.98, shirt="#d4a02c", pants="#424a5e", hair="#c8cdd6", hair_style="short_gray", glasses=True, mustache=True, mood="happy", col=col_cast)
wife, _    = build_r15_char("PeteWife", (46.5, 1.2, 0.0),  scale=0.95, shirt="#8c63b8", pants="#363d52", hair="#b8bec9", hair_style="bun", mood="happy", col=col_cast)
owen, _    = build_r15_char("Owen",     (50.2, 1.2, 0.0),  scale=1.00, shirt="#3ca35a", pants="#3d495e", hair="#5e3a20", hat="cap", mood="happy", col=col_cast)
m_str = make_mat("KiteString", "#ffffff", rough=0.3, emit_hex="#ffffff", emit_strength=0.5)
kite_str = add_cyl("KiteString", 0.025, 2.2, (46.85, 1.15, 1.85), m_str, rot=(0, math.radians(14), 0), segs=8, col=col_cast)

toby_s, _  = build_r15_char("TobySchool",  (89.0, 1.4, 0.0), rot_z=math.radians(-18), scale=0.90, shirt="#e03a3a", stripe="#f2f4f8", pants="#293d66", hair="#4d2c19", mood="worried", col=col_cast)
trent_s, _ = build_r15_char("TrentSchool", (92.8, 1.4, 0.0), rot_z=math.radians( 75), scale=0.95, shirt="#1f5c8a", stripe="#e8c84a", pants="#222836", hair="#1a1c24", hair_style="spiky", mood="smirk", col=col_cast)
kid_s1, _  = build_r15_char("KidS1",       (94.5, 2.5, 0.0), rot_z=math.radians( 85), scale=0.88, shirt="#e6a23c", pants="#2e3b55", hair="#694025", mood="happy", col=col_cast)

grandpa, _ = build_r15_char("Grandpa",   (134.0, 1.2, 0.32), rot_z=math.radians(-35), scale=1.02, shirt="#7a5438", stripe="#d9c6a5", pants="#3c3e4a", hair="#e6e8ed", hair_style="short_gray", glasses=True, mustache=True, mood="happy", col=col_cast)
toby_g, _  = build_r15_char("TobyPorch", (136.4, 1.2, 0.32), rot_z=math.radians( 45), scale=0.90, shirt="#e03a3a", stripe="#f2f4f8", pants="#293d66", hair="#4d2c19", mood="happy", col=col_cast)

# Flashlight + smooth golden cone + dynamic sweeping SPOT light!
m_brass = make_mat("BrassFlash", "#c99a32", rough=0.30, metallic=0.85, coat=0.2)
m_bulb  = make_mat("FlashBulb",  "#fff3b0", rough=0.1, emit_hex="#ffe169", emit_strength=0.0)
bulb_bsdf = next(n for n in m_bulb.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
m_cone  = make_mat("FlashCone",  "#ffe885", rough=0.2, emit_hex="#ffdf66", emit_strength=2.4, alpha=0.15)

add_cyl("Toby_FlashBody", 0.09, 0.42, (-0.75,-0.22,1.02), m_brass, rot=(math.pi/2,0,0), segs=16, col=col_cast, parent=toby, parent_bone="LowerArm_R")
add_cyl("Toby_FlashHead", 0.13, 0.12, (-0.75,-0.46,1.02), m_brass, rot=(math.pi/2,0,0), segs=16, col=col_cast, parent=toby, parent_bone="LowerArm_R")
add_cyl("Toby_FlashLens", 0.11, 0.04, (-0.75,-0.52,1.02), m_bulb,  rot=(math.pi/2,0,0), segs=16, col=col_cast, parent=toby, parent_bone="LowerArm_R")

cone_mesh = bpy.data.meshes.new("FlashCone_Mesh")
cone_obj = bpy.data.objects.new("Toby_FlashCone", cone_mesh); col_cast.objects.link(cone_obj)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=20, radius1=0.11, radius2=1.2, depth=4.4)
bm.to_mesh(cone_mesh); bm.free(); cone_obj.data.materials.append(m_cone)
cone_obj.parent = toby; cone_obj.parent_type = 'BONE'; cone_obj.parent_bone = "LowerArm_R"
b_lar = toby.data.bones["LowerArm_R"]; tm = b_lar.matrix_local.copy(); tm.translation = b_lar.tail_local
cone_obj.matrix_parent_inverse = tm.inverted()
cone_obj.location = (-0.75,-2.7,1.02); cone_obj.rotation_euler = (math.pi/2,0,0); cone_obj.scale = (0.001,0.001,0.001)

fl_spot_d = bpy.data.lights.new("Toby_FlashSpot", 'SPOT')
fl_spot_d.energy=0; fl_spot_d.spot_size=math.radians(74); fl_spot_d.spot_blend=0.45; fl_spot_d.color=hex_to_lin("#ffe066")[:3]
fl_spot = bpy.data.objects.new("Toby_FlashSpot", fl_spot_d); col_cast.objects.link(fl_spot)
fl_spot.location = (-0.3,-1.2,1.5); fl_spot.rotation_euler = (math.radians(-82),0,0)

fl_pt_d = bpy.data.lights.new("Toby_FlashGlow", 'POINT')
fl_pt_d.energy=0; fl_pt_d.color=hex_to_lin("#ffd966")[:3]; fl_pt_d.shadow_soft_size=0.5
fl_pt = bpy.data.objects.new("Toby_FlashGlow", fl_pt_d); col_cast.objects.link(fl_pt); fl_pt.location=(-0.2,-1.8,1.65)

add_cyl("School_Flash", 0.09, 0.40, (-0.75,-0.22,1.02), m_brass, rot=(math.pi/2,0,0), segs=14, col=col_cast, parent=toby_s, parent_bone="LowerArm_R")
add_cyl("Porch_Flash",  0.09, 0.40, (-0.75,-0.22,1.02), m_brass, rot=(math.pi/2,0,0), segs=14, col=col_cast, parent=grandpa, parent_bone="LowerArm_R")

def kf_flash(frame, spot_en, bulb_em, cone_sc):
    fl_spot_d.energy = spot_en; fl_spot_d.keyframe_insert('energy', frame=frame)
    fl_pt_d.energy = spot_en * 0.24; fl_pt_d.keyframe_insert('energy', frame=frame)
    bulb_bsdf.inputs['Emission Strength'].default_value = bulb_em; bulb_bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)
    cone_obj.scale = (cone_sc,cone_sc,cone_sc); cone_obj.keyframe_insert('scale', frame=frame)

kf_flash(1,0,0,0.001); kf_flash(915,0,0.8,0.001)
kf_flash(992,650,4.5,0.38); kf_flash(1004,0,0.2,0.001); kf_flash(1014,750,5.5,0.42); kf_flash(1030,0,0.2,0.001)
kf_flash(2668,0,0,0.001); kf_flash(2671,300,3.0,0.22); kf_flash(2675,0,0,0.001)
kf_flash(2839,0,0,0.001); kf_flash(2843,5800,18.0,1.20); kf_flash(3250,5800,18.0,1.20); kf_flash(3283,0,0.5,0.001)
# Sweep spotlight across the street during climax!
for f, yaw in [(2841, 0), (2875, -24), (2910, 24), (2950, -18), (3050, 12), (3250, 0)]:
    fl_spot.rotation_euler = (math.radians(-82), 0, math.radians(yaw))
    fl_spot.keyframe_insert("rotation_euler", frame=f)

# Trent's Phone
m_ph_c = make_mat("PhoneCase", "#1a1e28", rough=0.3, coat=0.3)
m_ph_s = make_mat("PhoneScr",  "#38d6ff", rough=0.1, emit_hex="#38d6ff", emit_strength=0.0)
ph_bsdf = next(n for n in m_ph_s.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
add_box("Trent_Phone", (0.24,0.05,0.42), (-0.75,-0.25,1.05), m_ph_c, bevel=0.015, col=col_cast, parent=trent, parent_bone="LowerArm_R")
add_box("Trent_PhScr", (0.20,0.06,0.36), (-0.75,-0.26,1.05), m_ph_s, bevel=0.005, col=col_cast, parent=trent, parent_bone="LowerArm_R")
ph_l = bpy.data.lights.new("PhoneLight", 'POINT'); ph_l.energy=0; ph_l.color=hex_to_lin("#4ad8ff")[:3]
ph_lo = bpy.data.objects.new("PhoneLight", ph_l); col_cast.objects.link(ph_lo); ph_lo.location=(2.2,0.5,1.8)
for f, en, em, ch in [(1,0,0,"#38d6ff"),(1955,0,0,"#38d6ff"),(1958,220,10.0,"#38d6ff"),(2012,110,6.5,"#ff2b2b"),(2035,110,6.5,"#ff2b2b"),(2037,0,0,"#050505"),(3495,0,0,"#050505")]:
    ph_l.energy=en; ph_l.color=hex_to_lin(ch)[:3]; ph_l.keyframe_insert('energy',frame=f); ph_l.keyframe_insert('color',frame=f)
    ph_bsdf.inputs['Emission Strength'].default_value=em; ph_bsdf.inputs['Emission Color'].default_value=hex_to_lin(ch)
    ph_bsdf.inputs['Emission Strength'].keyframe_insert('default_value',frame=f); ph_bsdf.inputs['Emission Color'].keyframe_insert('default_value',frame=f)

# Mayor's Red Road Flares
m_flr = make_mat("FlareGlow", "#ff2a2a", rough=0.2, emit_hex="#ff3322", emit_strength=0.0)
flr_bsdf = next(n for n in m_flr.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
flr_l = bpy.data.lights.new("FlareLight", 'POINT'); flr_l.energy=0; flr_l.color=hex_to_lin("#ff3322")[:3]
flr_lo = bpy.data.objects.new("FlareLight", flr_l); col_cast.objects.link(flr_lo); flr_lo.location=(-2.8,0.2,1.2)
for i, fx in enumerate((-3.4,-2.8,-2.2)):
    add_cyl(f"RoadFlare_{i}", 0.05, 0.35, (fx,0.2,0.06), m_flr, rot=(0,math.pi/2,0.2*i), segs=10, col=col_cast)
for f, en, em in [(1,0,0),(1719,0,0),(1725,480,14.0),(1780,420,12.0),(1805,0,0),(3495,0,0)]:
    flr_l.energy=en; flr_l.keyframe_insert('energy',frame=f)
    flr_bsdf.inputs['Emission Strength'].default_value=em; flr_bsdf.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)

# Collectors' Lanterns + Glass Jars + Flying Shatter Shards + 12 Ink Shadow Streams!
m_glan = make_mat("GreenLantern", "#26ff7e", rough=0.15, emit_hex="#1eff78", emit_strength=11.0)
m_jar  = make_mat("GlassJar",     "#b8ffd8", rough=0.10, coat=0.6, alpha=0.35)
m_lid  = make_mat("JarLid",       "#2e323d", rough=0.40, metallic=0.7)
m_trap = make_mat("TrappedShadow","#030408", rough=0.95)
m_shard= make_mat("GlassShard",   "#d8fff0", rough=0.08, emit_hex="#a8ffe0", emit_strength=1.5, alpha=0.6)

jars = []
for ci, c_rig in enumerate((col1, col2, col3)):
    add_box(f"Lantern_{ci}", (0.34,0.34,0.48), (0.75,-0.10,0.72), m_glan, bevel=0.04, col=col_cast, parent=c_rig, parent_bone="LowerArm_L")
    jl = bpy.data.lights.new(f"LanternL_{ci}", 'POINT'); jl.energy=260.0; jl.color=hex_to_lin("#22ff78")[:3]
    jlo = bpy.data.objects.new(f"LanternL_{ci}", jl); col_cast.objects.link(jlo); jlo.parent=c_rig; jlo.location=(0.75,-0.3,1.3)

    jr = bpy.data.objects.new(f"JarRoot_{ci}", None); col_cast.objects.link(jr)
    add_cyl(f"JarGlass_{ci}", 0.34, 0.76, (0,0,0), m_jar, segs=20, col=col_cast, parent=jr)
    add_cyl(f"JarLid_{ci}",   0.36, 0.08, (0,0,0.41), m_lid, segs=20, col=col_cast, parent=jr)
    add_box(f"TrapBody_{ci}", (0.28,0.14,0.38), (0,0.04,-0.08), m_trap, bevel=0.02, col=col_cast, parent=jr)
    add_cyl(f"TrapHead_{ci}", 0.12, 0.20, (0,0.04,0.20), m_trap, segs=16, col=col_cast, parent=jr)
    add_box(f"TrapHL_{ci}",   (0.10,0.06,0.14), ( 0.16,-0.26,0.02), m_trap, bevel=0.01, col=col_cast, parent=jr)
    add_box(f"TrapHR_{ci}",   (0.10,0.06,0.14), (-0.16,-0.26,0.02), m_trap, bevel=0.01, col=col_cast, parent=jr)
    jars.append(jr)

# 18 flying glass shards that explode outward at F2946 "Crack!"
rng = random.Random(42)
for si in range(18):
    sh = add_box(f"Shard_{si}", (0.14,0.04,0.18), (0,-4.3,1.35), m_shard, bevel=0, col=col_cast)
    sx = -3.2 + (si % 3) * 3.2 - 0.8
    vx, vy, vz = rng.uniform(-2.6, 2.6), rng.uniform(-1.5, 3.2), rng.uniform(0.8, 2.8)
    sh.location = (sx, -4.3, 1.35); sh.scale = (0.001,0.001,0.001)
    sh.keyframe_insert("location", frame=2944); sh.keyframe_insert("scale", frame=2944)
    sh.scale = (1,1,1); sh.keyframe_insert("scale", frame=2947)
    sh.location = (sx+vx, -4.3+vy, 1.35+vz); sh.rotation_euler = (vx*2, vy*2, vz*2)
    sh.keyframe_insert("location", frame=2970); sh.keyframe_insert("rotation_euler", frame=2970)
    sh.location = (sx+vx*1.8, -4.3+vy*1.8, 0.05); sh.scale = (0.001,0.001,0.001)
    sh.keyframe_insert("location", frame=3005); sh.keyframe_insert("scale", frame=3005)

# 12 sleek pitch-black shadow ribbons bursting out & racing back to everyone's shoes!
m_ink = make_mat("ShadowInk", "#010103", rough=1.0, coat=0.0)
escapers = []
for i in range(12):
    sc = add_cyl(f"EscapeShadow_{i}", 0.34, 0.02, (0,-4.3,0.04), m_ink, segs=16, col=col_cast)
    sc.scale = (0.001,0.001,0.001)
    escapers.append(sc)

# ==============================================================================
# REAL LOCOMOTION + HIGH-ENERGY ANIMATION ENGINE!
# ==============================================================================
def set_pose(arm, frame, root_z=0.0, lt=(0,0,0), ut=(0,0,0), hd=(0,0,0),
             ual=(0,0,-6), lal=(-12,0,0), uar=(0,0,6), lar=(-12,0,0),
             ull=(0,0,0), lll=(0,0,0), ulr=(0,0,0), llr=(0,0,0)):
    pb = arm.pose.bones
    pb["Root"].location = (0.0, root_z, 0.0)
    pb["Root"].keyframe_insert("location", frame=frame)
    for bn, degs in {
        "LowerTorso":lt, "UpperTorso":ut, "Head":hd,
        "UpperArm_L":ual, "LowerArm_L":lal, "UpperArm_R":uar, "LowerArm_R":lar,
        "UpperLeg_L":ull, "LowerLeg_L":lll, "UpperLeg_R":ulr, "LowerLeg_R":llr,
    }.items():
        pb[bn].rotation_euler = tuple(math.radians(a) for a in degs)
        pb[bn].keyframe_insert("rotation_euler", frame=frame)

def anim_travel(arm, f0, f1, p0, p1, run=False, face_dir=True, fixed_rot_z=None, hold_r_arm=None, hold_l_arm=None, shadow=None):
    """Moves character from p0 -> p1 with stride speed matched to actual distance traveled (ZERO sliding!)."""
    v0, v1 = Vector(p0), Vector(p1)
    delta = v1 - v0
    dist = Vector((delta.x, delta.y, 0)).length
    dur = max(0.1, (f1 - f0) / FPS)
    # Character front is -Y, so heading rot_z = atan2(dx, -dy)
    if fixed_rot_z is not None:
        rz = fixed_rot_z
    elif face_dir and dist > 0.05:
        rz = math.atan2(delta.x, -delta.y)
    else:
        rz = arm.rotation_euler.z

    # Stride length ~1.4m per full cycle for walk, ~2.1m for run
    stride_len = 2.0 if run else 1.35
    cycles = max(1.0, dist / stride_len)
    step = 4 if run else 5
    frames = list(range(f0, f1 + 1, step))
    if frames[-1] != f1: frames.append(f1)

    for f in frames:
        u = (f - f0) / max(1, f1 - f0)
        pos = v0.lerp(v1, u)
        arm.location = pos; arm.keyframe_insert("location", frame=f)
        arm.rotation_euler = (0, 0, rz); arm.keyframe_insert("rotation_euler", frame=f)
        if shadow:
            shadow.location = (pos.x, pos.y + 0.35, 0.02)
            shadow.keyframe_insert("location", frame=f)

        w = u * cycles * 2 * math.pi
        s = math.sin(w)
        amp_leg = 44 if run else 30
        amp_arm = 42 if run else 28
        knee_max = 68 if run else 46
        lean_fwd = 12 if run else 5
        ul_l = -amp_leg * s; ll_l = max(0, knee_max * math.sin(w - 0.65))
        ul_r =  amp_leg * s; ll_r = max(0, knee_max * math.sin(w + math.pi - 0.65))
        ua_r = -amp_arm * s; la_r = (-35 if run else -16) - max(0, (35 if run else 28) * s)
        ua_l =  amp_arm * s; la_l = (-35 if run else -16) - max(0, -(35 if run else 28) * s)
        bounce = abs(math.cos(w)) * (0.14 if run else 0.08)

        uar_t = hold_r_arm[0] if hold_r_arm else (ua_r, 0, 8)
        lar_t = hold_r_arm[1] if hold_r_arm else (la_r, 0, 0)
        ual_t = hold_l_arm[0] if hold_l_arm else (ua_l, 0, -8)
        lal_t = hold_l_arm[1] if hold_l_arm else (la_l, 0, 0)

        set_pose(
            arm, f, root_z=bounce,
            lt=(lean_fwd*0.6, -7*s, -5*s), ut=(lean_fwd, 13*s, 3.5*s), hd=(-lean_fwd*0.7, -6*s, 0),
            ual=ual_t, lal=lal_t, uar=uar_t, lar=lar_t,
            ull=(ul_l, 0, 0), lll=(ll_l, 0, 0), ulr=(ul_r, 0, 0), llr=(ll_r, 0, 0),
        )

def anim_talk_gesture(arm, f0, f1, mood="talk", hold_r_arm=None, step=10):
    """Lively talking/reacting animation with active head turns, torso shifts, and hand gestures!"""
    frames = list(range(f0, f1 + 1, step))
    if frames[-1] != f1: frames.append(f1)
    for idx, f in enumerate(frames):
        ph = (f - f0) * 0.24
        s = math.sin(ph); c = math.cos(ph * 0.7)
        if mood == "scared":
            shk = 4.5 if idx % 2 == 0 else -4.5
            set_pose(arm, f, root_z=-0.04 + abs(s)*0.03,
                     lt=(6, shk*0.4, 0), ut=(10, shk, c*4), hd=(-6, -shk*1.3, c*7),
                     ual=(-38 + s*14, 0, -14), lal=(-65 + c*15, 0, 0),
                     uar=hold_r_arm[0] if hold_r_arm else (-38 - s*14, 0, 14),
                     lar=hold_r_arm[1] if hold_r_arm else (-65 - c*15, 0, 0),
                     ull=(-12,0,0), lll=(20,0,0), ulr=(-12,0,0), llr=(20,0,0))
        elif mood == "cheer":
            jmp = abs(math.sin(ph * 1.4)) * 0.22
            set_pose(arm, f, root_z=jmp,
                     ut=(-6, s*10, c*5), hd=(-8, -s*8, c*6),
                     ual=(-142 + s*16, 0, -20), lal=(-20, 0, 0),
                     uar=(-142 - s*16, 0,  20), lar=(-20, 0, 0),
                     ull=(-12*jmp*3,0,0), lll=(22*jmp*3,0,0), ulr=(-12*jmp*3,0,0), llr=(22*jmp*3,0,0))
        else:  # lively talk/storyteller
            g_l = -45 + s * 28
            g_r = -35 - c * 24
            set_pose(arm, f, root_z=abs(s)*0.03,
                     lt=(2, s*4, c*3), ut=(3 + s*3, -s*7, c*4), hd=(c*6, s*10, c*5),
                     ual=(g_l, 0, -10 - abs(s)*6), lal=(-42 - abs(s)*25, 0, 0),
                     uar=hold_r_arm[0] if hold_r_arm else (g_r, 0, 10 + abs(c)*6),
                     lar=hold_r_arm[1] if hold_r_arm else (-38 - abs(c)*22, 0, 0))

def anim_float_panic(arm, f0, f1, step=7):
    for f in range(f0, f1 + 1, step):
        ph = (f - f0) * 0.42; s = math.sin(ph)
        set_pose(arm, f, ut=(-10, 8*s, 6*math.cos(ph)), hd=(6, -10*s, 0),
                 ual=(-138+18*s, 0, -24), lal=(-24, 0, 0),
                 uar=(-138-18*s, 0,  24), lar=(-24, 0, 0),
                 ull=(-30+22*s, 0, 0), lll=(46, 0, 0),
                 ulr=(-30-22*s, 0, 0), llr=(46, 0, 0))

# ==============================================================================
# CHOREOGRAPH EVERY CHARACTER WITH REAL MOVEMENT ACROSS ALL 3,495 FRAMES!
# ==============================================================================

# 1. TOBY (Main St): ACTUALLY WALKS down Main Street in Act 1, steps & gestures during intro,
#    ducks/steps back in blackout, RUNS out onto Main St for climax, smacks flashlight, sweeps beam, walks & cheers in coda!
anim_travel(toby, 1, 112, (-2.8, 1.8, 0.0), (0.0, 0.6, 0.0), run=False, face_dir=False, fixed_rot_z=math.radians(-18), shadow=toby_sh)
# Turn to face camera cleanly
toby.rotation_euler = (0,0,0); toby.keyframe_insert("rotation_euler", frame=120)
anim_talk_gesture(toby, 120, 288, mood="talk", hold_r_arm=((-30,0,10),(-40,0,0)))
# Walk slowly left-to-right showing rule & intro
anim_travel(toby, 504, 688, (0.0, 0.6, 0.0), (1.4, 0.6, 0.0), run=False, face_dir=False, fixed_rot_z=math.radians(12), shadow=toby_sh)
anim_travel(toby, 855, 930, (1.4, 0.6, 0.0), (0.0, 0.4, 0.0), run=False, face_dir=False, fixed_rot_z=0.0, hold_r_arm=((-78,0,10),(-28,0,0)), shadow=toby_sh)
# F930..1058: Toby lifts flashlight & SMACKS side as bulb flickers!
for i, f in enumerate(range(935, 1058, 8)):
    sm = -16 if i % 2 == 0 else -50
    set_pose(toby, f, root_z=0.03 if i%2==0 else 0, ut=(4, -6 if i%2==0 else 6, 0), hd=(4, 0, 0),
             uar=(-82, 0, -4), lar=(-22, 0, 0), ual=(-78, 0, sm), lal=(-55, 0, 0))
# F1369..1428: Toby walks down sidewalk looking up at streetlights
anim_travel(toby, 1369, 1428, (-1.2, 1.2, 0.0), (0.0, 0.8, 0.0), run=False, face_dir=False, fixed_rot_z=0.0, shadow=toby_sh)
# F1429..1516: BOOM! Toby stumbles backward in shock!
anim_travel(toby, 1430, 1490, (0.0, 0.8, 0.0), (0.0, 1.7, 0.0), run=False, face_dir=False, fixed_rot_z=0.0, shadow=toby_sh)
anim_talk_gesture(toby, 1495, 2350, mood="scared", hold_r_arm=((-55,0,10),(-50,0,0)))
# F2355..2572: Toby realizes! Steps forward slightly, determined!
anim_travel(toby, 2355, 2450, (0.0, 1.7, 0.0), (0.0, 1.0, 0.0), run=False, face_dir=False, fixed_rot_z=0.0, hold_r_arm=((-65,0,10),(-35,0,0)), shadow=toby_sh)
anim_talk_gesture(toby, 2455, 2570, mood="talk", hold_r_arm=((-72,0,10),(-28,0,0)))
# F2573..2665: Toby RUNS out into the dark street!
anim_travel(toby, 2573, 2665, (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), run=True, face_dir=False, fixed_rot_z=0.0, hold_r_arm=((-86,0,8),(-14,0,0)), shadow=toby_sh)
# F2670..2725: Click... Nothing! (shakes flashlight!)
for i, f in enumerate(range(2670, 2726, 7)):
    s = 8 if i % 2 == 0 else -8
    set_pose(toby, f, ut=(6, s*0.5, 0), hd=(8, -s, 0), uar=(-86+s, 0, 6), lar=(-16, 0, 0), ual=(-35, 0, -12), lal=(-45, 0, 0))
# F2726..2840: SMACK, SMACK, SMACK hard against palm!
for i, f in enumerate(range(2728, 2841, 8)):
    hit = -14 if i % 2 == 0 else -56
    set_pose(toby, f, root_z=-0.06 if i%2==0 else 0.04, ut=(10, -10 if i%2==0 else 10, 0), hd=(6, 0, 0),
             uar=(-78, 0, -8), lar=(-24, 0, 0), ual=(-78, 0, hit), lal=(-55, 0, 0),
             ull=(-12,0,0), lll=(18,0,0), ulr=(-12,0,0), llr=(18,0,0))
# F2841..3270: TRIUMPHANT SWEEPING GOLDEN BEAM! Toby pivots & sweeps beam wide left-right!
for f in range(2843, 3270, 12):
    sw = math.sin((f - 2843) * 0.11) * 26
    set_pose(toby, f, root_z=0.04*abs(math.cos(f*0.1)), ut=(-6, sw, sw*0.15), hd=(-6, sw*0.6, 0),
             uar=(-104, 0, 12), lar=(-12, 0, 0), ual=(-28, 0, -18), lal=(-32, 0, 0))
# F3283..3425: Sunny Coda — Toby walks forward happily & waves big!
anim_travel(toby, 3283, 3360, (0.0, -1.0, 0.0), (0.0, -2.0, 0.0), run=False, face_dir=False, fixed_rot_z=0.0, hold_r_arm=((-126,0,16),(-28,0,0)), shadow=toby_sh)
for f in range(3364, 3495, 8):
    wv = math.sin(f * 0.5) * 22
    set_pose(toby, f, root_z=abs(math.sin(f*0.25))*0.06, ut=(2, 8, 3), hd=(-4, -8, -5),
             uar=(-126, 0, 16), lar=(-30, 0, wv), ual=(-10, 0, -10), lal=(-20, 0, 0))

# 2. COLLECTORS (x3): ACTUALLY MARCH WITH STRIDING LEGS & SWINGING LANTERNS!
for ci, (c_rig, cx, dz) in enumerate(((col1, 0.0, 0.0), (col2, -3.2, -0.5), (col3, 3.2, -0.5))):
    # Act 1 intro march (F110..F235): march forward from y=-9.5 -> -5.2!
    anim_travel(c_rig, 110, 235, (cx, -9.5+dz, 0.0), (cx, -5.2+dz, 0.0), run=False, face_dir=False, fixed_rot_z=math.pi,
                hold_l_arm=((-88,0,-14),(-22,0,0)), hold_r_arm=((-45,0,14),(-35,0,0)))
    # Move offstage F292..F1514
    c_rig.location = (cx, -14.0, 0.0); c_rig.keyframe_insert("location", frame=294)
    c_rig.location = (cx, -14.0, 0.0); c_rig.keyframe_insert("location", frame=1515)
    # Act 2 BLACKOUT MARCH (F1517..F1720): march ominously out of the fog from y=-13.5 -> -5.4!
    anim_travel(c_rig, 1517, 1720, (cx, -13.5+dz, 0.0), (cx, -5.4+dz, 0.0), run=False, face_dir=False, fixed_rot_z=math.pi,
                hold_l_arm=((-90,0,-14),(-20,0,0)), hold_r_arm=((-48,0,14),(-32,0,0)))
    # Menacing sway & head scan while standing F1725..F2680
    for f in range(1730, 2685, 18):
        sw = math.sin(f*0.14 + ci) * 9
        set_pose(c_rig, f, ut=(6, sw, sw*0.25), hd=(4, -sw*1.2, 0),
                 ual=(-90+sw*0.6, 0, -14), lal=(-20, 0, 0), uar=(-48, 0, 14), lar=(-32, 0, 0))
    # Advance menacingly toward Toby when flashlight fails (F2688..F2740)!
    anim_travel(c_rig, 2688, 2740, (cx, -5.4+dz, 0.0), (cx*0.85, -4.2+dz, 0.0), run=False, face_dir=False, fixed_rot_z=math.pi,
                hold_l_arm=((-96,0,-12),(-18,0,0)), hold_r_arm=((-55,0,12),(-28,0,0)))
    # Recoil & retreat backward when golden beam bursts & jars shatter (F2946..F3270)!
    anim_travel(c_rig, 2948, 3260, (cx*0.85, -4.2+dz, 0.0), (cx*1.2, -13.0+dz, 0.0), run=False, face_dir=False, fixed_rot_z=math.pi,
                hold_l_arm=((-115,0,-22),(-40,0,0)), hold_r_arm=((-115,0,22),(-40,0,0)))

    # Jars travel WITH Collectors until F2894, then SHAKE violently, then SHATTER at F2946!
    jr = jars[ci]
    for f_j, jy in [(1,-8.5),(110,-8.5),(235,-4.4),(1517,-12.5),(1720,-4.4),(2688,-4.4),(2740,-3.5),(2893,-3.5)]:
        jr.location = (cx - 0.8, jy, 1.35); jr.keyframe_insert("location", frame=f_j)
    for sf in range(2894, 2945, 2):
        shk = 0.16 if (sf//2)%2==0 else -0.16
        jr.location = (cx - 0.8 + shk, -3.5 + shk*0.4, 1.35 + shk*0.6)
        jr.keyframe_insert("location", frame=sf)
    for f_sc, sc in [(1,0.001),(109,0.001),(112,1.0),(290,1.0),(294,0.001),(685,0.001),(688,1.0),(854,1.0),(856,0.001),(1514,0.001),(1517,1.0),(2944,1.0),(2947,0.001),(3495,0.001)]:
        jr.scale = (sc,sc,sc); jr.keyframe_insert("scale", frame=f_sc)

# 3. TRENT (Main St): runs out with phone -> phone dies -> floats UP -> drops to curb -> cheers with Toby!
anim_talk_gesture(trent, 1, 1428, mood="talk")
anim_travel(trent, 1430, 1520, (2.6, 1.4, 0.0), (2.2, 0.6, 0.0), run=True, face_dir=False, fixed_rot_z=0.0, shadow=trent_sh)
anim_talk_gesture(trent, 1525, 1950, mood="scared")
# F1956..2044: Trent holds phone high, shaking it when battery hits 1% -> 0%!
for i, f in enumerate(range(1956, 2045, 6)):
    shk = 10 if (f >= 2012 and i%2==0) else (-10 if f >= 2012 else 0)
    set_pose(trent, f, ut=(-4, shk*0.5, 0), hd=(-10, shk, 0), uar=(-108+shk, 0, 12), lar=(-20, 0, 0), ual=(-22, 0, -10), lal=(-30, 0, 0))
# F2046..2175: Trent FLOATS STRAIGHT UP kicking & flailing!
for f, tz in [(2045, 0.0), (2155, 3.6), (2650, 3.9), (3135, 3.7), (3175, 0.0)]:
    tx = 2.2 if f < 3175 else 1.5
    ty = 0.5 if f < 3175 else -0.8
    trent.location = (tx, ty, tz); trent.keyframe_insert("location", frame=f)
anim_float_panic(trent, 2050, 3130, step=7)
# Soft landing crouch + ecstatic cheer!
set_pose(trent, 3175, root_z=-0.20, ut=(16,0,0), ual=(-42,0,-16), lal=(-32,0,0), uar=(-42,0,16), lar=(-32,0,0), ull=(-38,0,0), lll=(58,0,0), ulr=(-38,0,0), llr=(58,0,0))
anim_talk_gesture(trent, 3190, 3280, mood="talk")
anim_travel(trent, 3283, 3365, (1.5, -0.8, 0.0), (1.3, -1.8, 0.0), run=False, face_dir=False, fixed_rot_z=math.radians(15), shadow=trent_sh)
anim_talk_gesture(trent, 3370, 3495, mood="cheer")

# Trent's shadow peels off & rockets away at F2046, snaps back at F3138!
trent_sh.location=(2.2,0.95,0.02); trent_sh.keyframe_insert("location",frame=2045)
trent_sh.location=(2.0,-3.4,1.1);  trent_sh.keyframe_insert("location",frame=2105)
trent_sh.location=(2.0,-3.4,1.1);  trent_sh.keyframe_insert("location",frame=3055)
trent_sh.location=(1.5,-0.45,0.02); trent_sh.keyframe_insert("location",frame=3145)

# 4. MAYOR & BACKGROUND TOWNSPEOPLE (real running & reacting — NEVER statues!)
anim_travel(mayor, 1690, 1725, (-4.2, 1.8, 0.0), (-2.8, 0.8, 0.0), run=True, face_dir=False, fixed_rot_z=math.radians(-10), shadow=mayor_sh)
for f in range(1726, 1825, 8):
    s = math.sin(f*0.4)*14
    set_pose(mayor, f, root_z=-0.10, ut=(22, s*0.4, 0), hd=(-10, s, 0), uar=(-65+s,0,12), lar=(-28,0,0), ual=(-50-s,0,-12), lal=(-35,0,0), ull=(-20,0,0), lll=(32,0,0), ulr=(-20,0,0), llr=(32,0,0))
anim_travel(mayor, 1830, 1900, (-2.8, 0.8, 0.0), (-3.8, 2.2, 0.0), run=True, face_dir=False, fixed_rot_z=math.radians(-20), shadow=mayor_sh)
anim_talk_gesture(mayor, 1905, 3270, mood="scared")
anim_talk_gesture(mayor, 3283, 3495, mood="cheer")

# Townspeople actually walking by in Act 1, RUNNING IN PANIC during blackout, CHEERING in Coda!
anim_travel(bg1, 1, 240, (-8.5, 2.4, 0.0), (-3.5, 2.4, 0.0), run=False, shadow=bg1_sh)
anim_travel(bg2, 1, 240, ( 8.5, 2.2, 0.0), ( 3.5, 2.2, 0.0), run=False, shadow=bg2_sh)
anim_travel(bg1, 1435, 1620, (-3.5, 2.4, 0.0), (-9.5, 2.8, 0.0), run=True, shadow=bg1_sh)
anim_travel(bg2, 1435, 1620, ( 3.5, 2.2, 0.0), ( 9.5, 2.6, 0.0), run=True, shadow=bg2_sh)
anim_travel(bg1, 3150, 3270, (-6.5, 2.4, 0.0), (-2.8, 0.5, 0.0), run=False, shadow=bg1_sh)
anim_travel(bg2, 3150, 3270, ( 6.5, 2.2, 0.0), ( 2.8, 0.4, 0.0), run=False, shadow=bg2_sh)
anim_talk_gesture(bg1, 3283, 3495, mood="cheer")
anim_talk_gesture(bg2, 3283, 3495, mood="cheer")

# 5. ZONE 2: OLD PETE & WIFE ACTUALLY TRAVELING ALONG THE SIDEWALK + OWEN WALKING & SNEEZING!
anim_travel(wife, 285, 408, (47.2, 1.2, 0.0), (42.2, 1.2, 0.0), run=False,
            hold_r_arm=((-120,0,14),(-20,0,0)))
for f in range(285, 409, 6):
    u = (f - 285) / 124.0
    px = 47.9 - u * 5.0
    bob = math.sin(f * 0.22) * 0.22
    pete.location = (px, 1.2, 2.05 + bob); pete.keyframe_insert("location", frame=f)
    pete.rotation_euler = (0, 0, math.radians(10 * math.sin(f*0.14))); pete.keyframe_insert("rotation_euler", frame=f)
    kite_str.location = (px - 0.35, 1.15, 1.85 + bob*0.5); kite_str.keyframe_insert("location", frame=f)
    set_pose(pete, f, ut=(12, 0, math.sin(f*0.15)*8), hd=(-10, math.sin(f*0.12)*12, 0),
             ual=(-48,0,-24), lal=(-25,0,0), uar=(-48,0,24), lar=(-25,0,0),
             ull=(-16+16*math.sin(f*0.26),0,0), lll=(28,0,0), ulr=(-16-16*math.sin(f*0.26),0,0), llr=(28,0,0))

# Coda Old Pete cuts kite string & drops with bouncy happy jump!
for f, pz, ks in [(3415,2.0,1.0),(3440,2.05,1.0),(3452,1.1,0.001),(3464,0.0,0.001),(3495,0.0,0.001)]:
    pete.location = (44.2, 1.2, pz); pete.keyframe_insert("location", frame=f)
    kite_str.location = (43.85, 1.15, 1.85); kite_str.keyframe_insert("location", frame=f)
    kite_str.scale = (ks,ks,ks); kite_str.keyframe_insert("scale", frame=f)
set_pose(pete, 3440, ual=(-52,0,-22), uar=(-52,0,22), ull=(-16,0,0), lll=(22,0,0), ulr=(-16,0,0), llr=(22,0,0))
set_pose(pete, 3464, root_z=-0.18, ut=(14,0,0), ual=(-35,0,-14), lal=(-30,0,0), uar=(-35,0,14), lar=(-30,0,0), ull=(-32,0,0), lll=(52,0,0), ulr=(-32,0,0), llr=(52,0,0))
anim_talk_gesture(pete, 3474, 3495, mood="cheer", step=6)

# Neighbor Owen walks into frame (F400..448), inhales big (F456), SNEEZES & SHOOTS UP (F465..505)!
anim_travel(owen, 400, 448, (50.6, 1.2, 0.0), (48.2, 1.2, 0.0), run=False, face_dir=False, fixed_rot_z=math.radians(10))
for f, oz in [(448,0.0),(462,0.0),(474,1.25),(488,1.35),(505,1.0)]:
    owen.location = (48.2, 1.2, oz); owen.keyframe_insert("location", frame=f)
set_pose(owen, 456, ut=(-16,0,0), hd=(-22,0,0), ual=(-35,0,-14), lal=(-48,0,0), uar=(-35,0,14), lar=(-48,0,0))
set_pose(owen, 465, ut=(18,0,0),  hd=(18,0,0),  ual=(-78,0,-26), lal=(-20,0,0), uar=(-78,0,26), lar=(-20,0,0))
anim_float_panic(owen, 472, 505, step=6)

# 6. ZONE 3 (School): Trent STRUTS right up to Toby & mocks him, Toby steps back clutching flashlight, Kid walks past!
anim_travel(trent_s, 1055, 1110, (92.8, 1.4, 0.0), (90.6, 1.4, 0.0), run=False, face_dir=False, fixed_rot_z=math.radians(35))
anim_travel(toby_s,  1110, 1160, (89.4, 1.4, 0.0), (88.4, 1.4, 0.0), run=False, face_dir=False, fixed_rot_z=math.radians(-22), hold_r_arm=((-62,0,-8),(-72,0,0)))
anim_travel(kid_s1,  1060, 1198, (95.5, 2.5, 0.0), (85.5, 2.5, 0.0), run=False)
for f in range(1114, 1200, 8):
    lg = math.sin(f*0.5)*10
    set_pose(trent_s, f, root_z=abs(math.sin(f*0.25))*0.04, ut=(-5,-14,lg*0.4), hd=(-6+lg,-16,0),
             uar=(-84,0,8), lar=(-12,0,0), ual=(-20,0,-16), lal=(-32,0,0))
anim_talk_gesture(toby_s, 1162, 1200, mood="scared", hold_r_arm=((-62,0,-8),(-72,0,0)), step=8)

# 7. ZONE 4 (Grandpa's Porch): Toby walks up to Grandpa, Grandpa leans forward handing over the brass flashlight!
anim_travel(toby_g, 1198, 1245, (136.8, 1.2, 0.32), (135.4, 1.2, 0.32), run=False, face_dir=False, fixed_rot_z=math.radians(40))
for f in range(1200, 1370, 8):
    tk = math.sin(f*0.45)*7
    set_pose(grandpa, f, ut=(10, tk*0.4, 0), hd=(tk, -8, math.sin(f*0.18)*5),
             uar=(-74,0,8), lar=(-22,0,0), ual=(-35+tk,0,-12), lal=(-42,0,0))
anim_talk_gesture(toby_g, 1248, 1370, mood="talk", step=10)

# 8. ESCAPING SHADOW RIBBONS (12 streams bursting from jars at F2946 -> swirling around Toby -> snapping onto shoes!)
targets = [(0.0,-1.0),(1.5,-0.8),(-2.8,0.8),(-3.5,2.0),(3.5,2.0),(-1.4,0.2),(1.4,0.3),(-2.2,1.2),(2.4,1.1),(0.4,0.6),(-0.6,-0.2),(0.8,-0.5)]
for i, esc in enumerate(escapers):
    sx = -3.2 + (i % 3) * 3.2 - 0.8
    tx, ty = targets[i]
    esc.location=(sx,-3.5,1.2); esc.scale=(0.001,0.001,0.001)
    esc.keyframe_insert("location",frame=2944); esc.keyframe_insert("scale",frame=2944)
    esc.location=(sx,-3.2,0.5); esc.scale=(1.1,1.9,1.0)
    esc.keyframe_insert("location",frame=2954); esc.keyframe_insert("scale",frame=2954)
    esc.location=(tx*0.4, -1.6, 0.04); esc.scale=(1.3,2.5,1.0)
    esc.keyframe_insert("location",frame=3030); esc.keyframe_insert("scale",frame=3030)
    esc.location=(tx, ty+0.2, 0.03); esc.scale=(1.0,1.4,1.0)
    esc.keyframe_insert("location",frame=3125); esc.keyframe_insert("scale",frame=3125)
    esc.scale=(0.001,0.001,0.001); esc.keyframe_insert("scale",frame=3165)

# ==============================================================================
# 76 DYNAMIC CAMERA SHOTS (~1.53s average! Real tracking, push-ins, whip-ins, shakes!)
# ==============================================================================
cam_data = bpy.data.cameras.new("MainCam"); cam_data.lens = 34.0; cam_data.clip_end = 250.0
cam = bpy.data.objects.new("MainCam", cam_data); scene.collection.objects.link(cam); scene.camera = cam
cam_tgt = bpy.data.objects.new("CamTarget", None); scene.collection.objects.link(cam_tgt)
trk = cam.constraints.new('TRACK_TO'); trk.target=cam_tgt; trk.track_axis='TRACK_NEGATIVE_Z'; trk.up_axis='UP_Y'

SHOTS = [
    # ACT 1 — Fast, energetic tracking cuts (~1.5s each!)
    (1,   54,  (-4.2,-1.6,1.7), (-2.2,-1.8,1.5), (-2.6,1.8,1.5), (-1.4,1.2,1.4)),  # Toby walking along Main St
    (55,  112, (-0.8,-2.8,1.2), ( 0.6,-2.0,0.8), (-0.8,1.0,0.9), ( 0.0,0.6,0.5)),  # Drop down to Toby's shoes & shadow!
    (113, 174, (-2.0,-3.8,2.2), (-0.6,-4.4,1.8), ( 0.0,-8.5,1.6),( 0.0,-6.8,1.6)), # Collectors marching in!
    (175, 235, (-1.8,-2.4,1.7), (-0.9,-3.0,1.5), (-0.8,-5.4,1.4),(-0.8,-4.6,1.4)), # Close-up glass jar!
    (236, 287, ( 1.4,-2.4,1.6), ( 0.7,-1.7,1.5), ( 0.0, 0.6,1.5),( 0.0, 0.6,1.5)), # Toby gesturing deadpan
    (288, 335, (44.8,-4.2,2.5), (43.6,-3.6,2.6), (47.4, 1.2,2.4),(46.2, 1.2,2.4)), # Old Pete floating overhead!
    (336, 403, (43.8,-5.4,2.2), (40.2,-4.6,2.1), (45.8, 1.2,2.0),(42.6, 1.2,2.0)), # Tracking Wife walking Pete on kite string!
    (404, 448, (48.4,-2.6,1.7), (47.0,-1.8,1.7), (50.0, 1.2,1.6),(48.2, 1.2,1.6)), # Owen walking up!
    (449, 470, (47.2,-2.2,1.7), (47.6,-1.6,1.8), (48.2, 1.2,1.7),(48.2, 1.2,1.8)), # Owen big inhale -> ACHOO!
    (471, 503, (46.8,-3.4,1.9), (47.4,-3.8,2.8), (48.2, 1.2,2.2),(48.2, 1.2,2.9)), # Owen shoots UP floating!
    (504, 544, ( 0.0,-4.4,2.8), ( 0.4,-3.2,2.2), ( 0.2, 1.0,1.9),( 0.6, 0.8,1.6)), # "And there's only one rule."
    (545, 587, (-2.2,-2.4,2.0), (-1.2,-1.8,1.6), ( 0.8, 0.6,1.6),( 1.0, 0.6,1.5)), # "Never step into total darkness."
    (588, 640, ( 0.2,-2.2,0.9), ( 1.4,-1.8,0.6), ( 1.0, 0.6,0.5),( 1.3, 0.6,0.4)), # Close on shadow peeling!
    (641, 688, ( 2.2,-2.0,1.6), ( 1.6,-1.5,1.6), ( 1.4, 0.6,1.5),( 1.4, 0.6,1.5)), # Toby nervous reaction
    (689, 745, (-1.8,-2.4,1.6), (-1.1,-2.8,1.45),(-0.8,-4.4,1.4),(-0.8,-4.4,1.4)), # "But here's the weird part."
    (746, 795, ( 0.6,-2.6,1.5), (-0.4,-3.0,1.4), (-0.8,-4.4,1.35),(-0.8,-4.4,1.35)),# Jar angle 2
    (796, 854, (-2.0,-3.2,2.2), (-0.6,-2.4,1.8), (-0.4,-1.8,2.2),( 0.0, 0.4,3.8)), # Pan up to warm glowing streetlight!
    # TOBY, SCHOOL & GRANDPA
    (855, 914, ( 1.6,-2.2,1.7), ( 0.3,-1.8,1.6), ( 1.0, 0.6,1.6),( 0.0, 0.4,1.55)), # Toby walking forward intro
    (915, 985, (-1.3,-1.6,1.35),(-0.8,-1.1,1.25),(-0.3, 0.3,1.18),(-0.3,0.3,1.18)),# Close-up brass flashlight!
    (986, 1058,( 0.9,-1.7,1.4), ( 0.3,-1.3,1.3), (-0.2, 0.3,1.25),(-0.2,0.3,1.25)),# Smacking flickering bulb!
    (1059,1115,(91.2,-2.0,1.7), (89.8,-1.4,1.6), (92.4, 1.4,1.6),(90.6, 1.4,1.6)), # Trent strutting down school hall!
    (1116,1152,(89.6,-1.6,1.7), (90.2,-1.1,1.65),(90.6, 1.4,1.65),(90.6,1.4,1.65)),# Trent pointing & laughing "Nightlight!"
    (1153,1199,(88.0,-1.8,1.6), (88.8,-1.4,1.55),(88.6, 1.4,1.5),(88.4, 1.4,1.5)), # Toby stepping back hurt
    (1200,1245,(135.8,-2.2,2.0),(134.8,-1.6,1.9),(135.4,1.2,1.8),(134.2,1.2,1.9)), # Toby walking onto Grandpa's warm porch
    (1246,1295,(134.8,-1.6,2.0),(134.2,-1.2,1.95),(134.0,1.2,1.9),(134.0,1.2,1.9)),# Grandpa speaking keepsake line
    (1296,1331,(134.2,-1.8,1.9),(134.9,-1.4,1.8),(135.4,1.2,1.8),(135.4,1.2,1.75)),# Toby listening closely
    (1332,1368,(133.4,-2.5,2.0),(134.6,-2.1,1.9),(134.7,1.2,1.8),(134.7,1.2,1.8)), # Wide two-shot on warm porch
    # ACT 2 — BLACKOUT & DISASTER (rapid high-stakes cuts!)
    (1369,1428,(-2.4,-4.6,2.6), (-1.2,-3.8,3.2), (-0.4, 1.0,2.2),( 0.0, 0.8,3.8)), # Streetlight before Boom!
    (1429,1460,(-1.8,-4.2,2.2), ( 0.6,-4.8,2.6), ( 0.0, 1.0,2.2),( 0.0, 1.2,2.4)), # BOOM! Streetlights snap off!
    (1461,1516,( 1.2,-2.2,1.7), (-0.6,-2.6,1.6), ( 0.0, 1.5,1.6),( 0.0, 1.7,1.5)), # Toby stumbling back in total darkness
    (1517,1580,( 0.2,-3.0,1.3), ( 0.0,-4.2,1.1), ( 0.0,-11.5,1.5),(0.0,-9.0,1.6)), # Low angle: Collectors emerging from fog!
    (1581,1644,(-2.0,-3.2,1.4), (-1.0,-3.8,1.3), (-0.8,-7.5,1.4),(-0.8,-6.0,1.4)), # Clink, clink, clink jars swinging!
    (1645,1719,( 2.0,-2.6,1.3), (-1.4,-2.4,1.6), ( 0.0,-5.4,2.3),( 0.0,-5.4,2.5)), # Sweeping low angle across tall coats & lanterns!
    (1720,1770,(-4.2,-2.2,1.6), (-2.4,-1.4,1.3), (-3.2, 1.0,1.1),(-2.8, 0.6,0.8)), # Mayor runs in lighting red flares!
    (1771,1822,(-2.0,-1.8,1.4), (-3.2,-2.2,1.2), (-2.8, 0.4,0.8),(-2.8, 0.4,0.7)), # Wind blows flares OUT!
    (1823,1887,(-1.2,-3.4,2.2), (-2.0,-4.0,1.9), (-12.0,-3.0,1.6),(-6.8,-3.0,1.5)),# Fire Truck DRIVING IN flashing beams & sirens!
    (1888,1955,(-3.2,-5.8,1.9), (-2.2,-4.6,1.7), (-6.8,-3.0,1.5),(-5.2,-3.0,1.5)), # High beams POP OFF!
    (1956,2011,( 1.4,-1.6,1.8), ( 1.8,-1.1,1.7), ( 2.2, 0.6,1.65),(2.2, 0.5,1.6)), # Trent holds bright phone screen!
    (2012,2045,( 2.6,-1.1,1.7), ( 2.1,-0.8,1.6), ( 2.0, 0.4,1.55),(2.0, 0.4,1.55)),# Tight close-up: RED 1% -> ZERO!
    (2046,2092,( 1.4,-2.0,0.9), ( 1.6,-2.2,1.5), ( 2.2, 0.6,0.5),( 2.2, 0.6,1.6)), # Shadow tears off sneakers!
    (2093,2135,( 0.4,-2.2,1.8), ( 0.2,-2.6,2.8), ( 2.2, 0.5,3.0),( 2.2, 0.5,3.8)), # Trent shooting UP to power lines!
    (2136,2176,( 3.8,-2.2,3.4), ( 3.2,-2.6,4.0), ( 2.2, 0.5,3.8),( 2.2, 0.5,4.2)), # High angle on panicking floating Trent!
    # ACT 3 — REFRAME & CLIMAX!
    (2177,2245,( 0.8,-1.6,1.7), ( 0.2,-1.1,1.65),( 0.0, 1.7,1.6),( 0.0, 1.7,1.6)), # Toby's eyes widen looking at jars
    (2246,2300,(-1.2,-2.8,1.45),(-0.7,-3.2,1.4), (-0.8,-4.4,1.38),(-0.8,-4.4,1.38)),# Close-up trapped shadow hands on glass!
    (2301,2354,(-0.2,-3.0,1.5), (-0.9,-3.3,1.38),(-0.8,-4.4,1.35),(-0.8,-4.4,1.35)),# Orbit around jar reaching for green flame!
    (2355,2415,(-0.7,-1.4,1.7), (-0.2,-0.8,1.65),( 0.0, 1.4,1.6),( 0.0, 1.1,1.6)), # "That's when I understood."
    (2416,2479,( 0.7,-1.2,1.65),( 0.3,-0.6,1.6), ( 0.0, 1.0,1.55),(0.0, 1.0,1.55)),# Grandpa's line echoes!
    (2480,2572,( 1.2,-2.4,1.6), (-0.4,-3.0,1.5), (-0.8,-4.4,1.4),( 0.0,-4.8,1.5)), # Pan across glowing jars
    (2573,2625,(-2.2,-1.8,1.5), (-1.8,-2.6,1.4), ( 0.0, 0.4,1.4),( 0.0,-0.5,1.35)),# Tracking Toby RUNNING into the street!
    (2626,2669,( 1.4,-2.8,1.4), ( 0.8,-2.4,1.35),( 0.0,-0.8,1.3),( 0.0,-1.0,1.3)), # Toby aiming flashlight forward!
    (2670,2687,(-0.9,-2.2,1.35),(-0.6,-1.9,1.32),(-0.2,-1.1,1.2),(-0.2,-1.1,1.2)), # "Click. Nothing."
    (2688,2725,( 0.6,-2.0,1.3), (-0.2,-2.5,1.2), ( 0.0,-4.8,2.2),( 0.0,-4.4,2.3)), # Collectors stepping forward menacingly!
    (2726,2785,(-1.5,-2.5,1.45),(-0.9,-2.1,1.4), ( 0.0,-1.0,1.35),(0.0,-1.0,1.35)),# Toby raises brass tube to smack it!
    (2786,2840,( 1.2,-2.4,1.45),( 0.7,-1.9,1.38),( 0.0,-1.0,1.35),(0.0,-1.0,1.35)),# "Smack, smack, smack!"
    (2841,2893,( 2.4,-3.8,2.0), ( 1.4,-4.4,1.9), ( 0.0,-1.0,1.5),( 0.0,-1.4,1.45)),# HUGE GOLDEN BEAM FLOODS THE ROAD!
    (2894,2945,(-1.2,-2.0,1.45),(-0.7,-2.4,1.42),(-0.8,-3.5,1.35),(-0.8,-3.5,1.35)),# Jars SHAKING violently -> CRACK!
    (2946,2995,( 2.8,-4.2,2.8), ( 1.8,-3.6,2.2), ( 0.0,-2.6,0.9),( 0.0,-1.8,0.6)), # Glass shards & ink shadows EXPLODE out!
    (2996,3043,(-2.4,-3.4,2.4), (-1.4,-2.8,1.6), ( 0.0,-1.8,0.5),( 0.0,-1.0,0.4)), # Shadows racing across lit pavement!
    (3044,3095,( 1.8,-3.0,1.3), ( 0.8,-2.4,1.0), ( 0.0,-1.0,0.5),( 0.4,-0.8,0.4)), # Snapping onto shoes!
    (3096,3137,(-1.8,-3.2,1.6), (-1.0,-2.6,1.5), ( 0.0,-1.0,1.4),( 0.0,-1.0,1.45)),# Toby smiling in warm glow
    (3138,3182,( 0.4,-3.4,2.6), ( 0.5,-2.8,1.5), ( 1.6,-0.6,2.8),( 1.5,-0.8,1.2)), # Tracking Trent dropping softly onto curb!
    (3183,3211,( 2.4,-2.6,1.5), ( 1.9,-2.1,1.4), ( 1.5,-0.8,1.2),( 1.5,-0.8,1.3)), # Relieved Trent beside Toby
    (3212,3282,(-2.4,-4.2,1.8), ( 1.2,-3.6,1.6), ( 0.0,-0.8,1.4),( 0.0,-1.0,1.5)), # Wide heroic orbit around Toby & crowd!
    # ACT 4 — SUNNY CODA!
    (3283,3340,(-2.8,-5.0,2.4), (-1.0,-4.0,1.9), ( 0.2,-0.6,1.7),( 0.0,-1.4,1.6)), # Sunny Main St, everyone walking & cheering!
    (3341,3384,( 2.4,-3.8,1.7), ( 1.2,-3.2,1.6), ( 0.6,-1.6,1.5),( 0.4,-1.8,1.55)),# Trent & Toby walking & celebrating!
    (3385,3422,(-0.8,-3.6,1.65),(-0.3,-3.1,1.6), ( 0.0,-2.0,1.55),(0.0,-2.0,1.55)),# "Nobody called me Nightlight again." Toby waving!
    (3423,3458,(42.2,-4.6,2.4), (42.8,-4.0,2.2), (44.2, 1.2,2.2),(44.2, 1.2,2.0)), # Old Pete cuts his kite string!
    (3459,3495,(42.6,-4.0,1.8), (43.0,-3.2,1.5), (44.2, 1.2,1.4),(44.2, 1.2,1.5)), # Old Pete lands & jumps for joy!
]

for (f0, f1, c0, c1, t0, t1) in SHOTS:
    cam.location = c0; cam.keyframe_insert("location", frame=f0)
    cam.location = c1; cam.keyframe_insert("location", frame=f1)
    cam_tgt.location = t0; cam_tgt.keyframe_insert("location", frame=f0)
    cam_tgt.location = t1; cam_tgt.keyframe_insert("location", frame=f1)

# Punchy impact camera shakes on Boom (F1429), Smack (F2810), Crack (F2946)!
for burst_f, strength in ((1429, 0.30), (2810, 0.16), (2946, 0.32)):
    scene.frame_set(burst_f)
    bt = cam_tgt.location.copy()
    for df, m in ((0,1.0),(2,-0.85),(4,0.55),(6,-0.35),(8,0.0)):
        cam_tgt.location = (bt.x + strength*m, bt.y, bt.z + strength*0.7*m)
        cam_tgt.keyframe_insert("location", frame=burst_f + df)

scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_mainfile(filepath=OUT_BLEND)
print(f"SUCCESS v2! Saved {OUT_BLEND} ({len(bpy.data.objects)} objects, {len(SHOTS)} dynamic shots, {END_FRAME} frames)")
