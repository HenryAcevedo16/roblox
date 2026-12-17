"""Writes story.json for "Laughing Makes You Float" (54 s Short, reference-B style: 9:16, tight close-ups,
lens zooms and punch-ins, inserts, saturated colour). Run from the studio folder:
    .venv/Scripts/python projects/laughing-float/make_story.py"""
import json, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))["words"]
fr = lambda i: round(W[i]["t"] * 30)
shots, CUE = [], [0]
L = lambda w: fr(w) - fr(CUE[0])          # frame of word w inside the current shot

# ---------------------------------------------------------------- looks
def POST(exposure=1.05, sat=1.35, gain=(1.05, 1.0, 0.94), contrast=1.12, vig=0.12):
    return {"toneMapping": "none", "exposure": exposure, "bloom": {"strength": 0.14, "radius": 0.5, "threshold": 1.02}, "ao": {"radius": 1.3, "intensity": 1.0},
            "grade": {"saturation": sat, "contrast": contrast, "lift": [0, 0, 0], "gain": list(gain), "gamma": 1, "vignette": vig}}
SKY = {"top": "#2f7ae8", "horizon": "#a8d4ff", "gradientHeight": 0.5, "haze": "#d8ecff", "hazeHeight": 0.05, "cloudLight": "#ffffff", "cloudDark": "#b8c8e8", "cloudCover": 0.4, "cloudScale": 1.2, "cloudSeed": 3}
STORM_SKY = {"top": "#3a4658", "horizon": "#7a8898", "gradientHeight": 0.5, "haze": "#8a96a6", "hazeHeight": 0.08, "cloudLight": "#9aa4b4", "cloudDark": "#4a5262", "cloudCover": 0.95, "cloudScale": 0.9, "cloudSeed": 8}
NIGHT_SKY = {"top": "#141c48", "horizon": "#3a4a8a", "gradientHeight": 0.5, "haze": "#4a5a9a", "hazeHeight": 0.06, "cloudLight": "#6a78b0", "cloudDark": "#242c58", "cloudCover": 0.5, "cloudScale": 1.1, "cloudSeed": 5}
DAY = {"sky": SKY, "fog": {"color": "#cfe2ff", "density": 0.003}, "post": POST(),
       "lights": {"hemi": {"sky": "#e8f0ff", "ground": "#8aa070", "intensity": 1.2}, "key": {"color": "#fff4e0", "intensity": 3.2, "from": [0.5, 0.65, 0.65], "shadow": True}}}
STORM = {"sky": STORM_SKY, "fog": {"color": "#7a8696", "density": 0.012}, "post": POST(1.12, 1.15, (0.96, 1.0, 1.05), 1.1, 0.18),
         "lights": {"hemi": {"sky": "#c8d4e8", "ground": "#4a5260", "intensity": 1.7}, "key": {"color": "#e0e8ff", "intensity": 1.6, "from": [0.3, 0.8, 0.5], "shadow": True}}}
NIGHT = {"sky": NIGHT_SKY, "fog": {"color": "#2a3468", "density": 0.006}, "post": POST(1.15, 1.3, (0.96, 1.0, 1.08)),
         "lights": {"hemi": {"sky": "#8a9ae8", "ground": "#2a2a48", "intensity": 1.6}, "key": {"color": "#d8e4ff", "intensity": 2.6, "from": [0.4, 0.6, 0.8], "shadow": True}}}
ROOM_L = {"post": POST(), "lights": {"hemi": {"sky": "#fff0e0", "ground": "#9a7a5a", "intensity": 1.9}, "key": {"color": "#fff0d8", "intensity": 2.2, "from": [0.5, 0.75, 0.7], "shadow": True}}}

# ---------------------------------------------------------------- sets
TOWN = {"place": "town street", "ground": {"color": "#6aa84a", "color2": "#4e8a38", "bumps": 0.5},
        "scenery": [{"kind": "house", "count": 8, "area": [-40, -70, 40, -24], "color": "#f2d8b0", "color2": "#c84a3a"},
                    {"kind": "tree", "count": 6, "area": [-38, -40, 38, -16], "color": "#3fae4a"},
                    {"kind": "mountain", "count": 4, "area": [-160, -320, 160, -260], "color": "#3f9a5a", "color2": "#e8f4ff"},
                    {"kind": "lamp", "at": [[-8, -8], [9, -18]]}, {"kind": "pole", "at": [[-11, -14], [12, -30]]}, {"kind": "plant", "at": [[6, -9], [-6, -12]]}]}
def place(base, name, **kw): d = json.loads(json.dumps(base)); d["place"] = name; d.update(kw); return d
FLAT = {"place": "flooded town", "ground": {"color": "#4e7a3a", "bumps": 0.3},
        "scenery": [{"kind": "mountain", "count": 4, "area": [-160, -320, 160, -260], "color": "#3a6a4a", "color2": "#c8d4e0"},
                    {"kind": "tree", "count": 5, "area": [-60, -90, 60, -60], "color": "#2f8a3a"}]}
ROOM = {"place": "Pip's house", "ground": {"color": "#8a6a4a", "bumps": 0.2},
        "room": {"color": "#f2c27a", "color2": "#e8a85a", "trim": "#f4f0e8", "height": 14, "width": 40, "depth": 16, "windows": 2, "windowColor": "#bfe6ff",
                 "wallpaper": "stripes", "wainscot": 3.6, "floor": "wood", "floorColor": "#b8783a"},
        "scenery": [{"kind": "shelf", "at": [[-14, -14.5]], "color": "#a8683a"}, {"kind": "plant", "at": [[16, -12], [-17.5, -8]]}]}
SCHOOL = {"place": "classroom", "ground": {"color": "#8a7a6a", "bumps": 0.2},
          "room": {"color": "#a8e0c8", "color2": "#8ad0b4", "trim": "#f4f0e8", "height": 10, "width": 40, "depth": 18, "windows": 3, "windowColor": "#bfe6ff",
                   "wallpaper": "plain", "wainscot": 3.2, "floor": "wood", "floorColor": "#c89058"},
          "scenery": [{"kind": "plant", "at": [[17, -14]]}]}
GRANNY = place(ROOM, "Grandma's house"); GRANNY["room"].update(color="#c8a8e0", color2="#b490d0", wallpaper="stripes")
SC = {
    "town":   dict(set="stage", setParams=TOWN, look="DAY_BLUE", lookOverrides=DAY, shadow={"focus": [0, 0, -8], "extent": 40}),
    "plaza":  dict(set="stage", setParams=place(TOWN, "town hall square"), look="DAY_BLUE", lookOverrides=DAY, shadow={"focus": [0, 0, -8], "extent": 40}),
    "roofs":  dict(set="stage", setParams=place(FLAT, "rooftops"), look="DAY_BLUE", lookOverrides=DAY, shadow={"focus": [0, 6, -10], "extent": 44}),
    "school": dict(set="stage", setParams=SCHOOL, look="INTERIOR_NEUTRAL", lookOverrides=ROOM_L, shadow={"focus": [0, 2, -6], "extent": 26}),
    "home":   dict(set="stage", setParams=ROOM, look="INTERIOR_NEUTRAL", lookOverrides=ROOM_L, shadow={"focus": [0, 2, -6], "extent": 26}),
    "granny": dict(set="stage", setParams=GRANNY, look="INTERIOR_NEUTRAL", lookOverrides=ROOM_L, shadow={"focus": [0, 2, -6], "extent": 26}),
    "storm":  dict(set="stage", setParams=place(TOWN, "town in the storm"), look="DAY_BLUE", lookOverrides=STORM, shadow={"focus": [0, 0, -8], "extent": 40}),
    "bridge": dict(set="stage", setParams=place(FLAT, "river bridge"), look="DAY_BLUE", lookOverrides=STORM, shadow={"focus": [0, 0, -8], "extent": 40}),
    "flood":  dict(set="stage", setParams=place(FLAT, "flooded rooftops"), look="DAY_BLUE", lookOverrides=STORM, shadow={"focus": [0, 6, -8], "extent": 40}),
    "hall":   dict(set="stage", setParams=place(FLAT, "town hall roof"), look="DAY_BLUE", lookOverrides=STORM, shadow={"focus": [0, 6, -8], "extent": 40}),
    "piproof": dict(set="stage", setParams=place(FLAT, "Pip's roof"), look="DAY_BLUE", lookOverrides=STORM, shadow={"focus": [0, 6, -6], "extent": 30}),
    "sky":    dict(set="stage", setParams=place(FLAT, "night sky over town"), look="NIGHT_COOL", lookOverrides=NIGHT, shadow={"focus": [0, 6, -8], "extent": 44}),
    "tessroof": dict(set="stage", setParams=place(FLAT, "Tess's roof"), look="NIGHT_COOL", lookOverrides=NIGHT, shadow={"focus": [0, 6, -6], "extent": 30}),
    "sunny":  dict(set="stage", setParams=place(TOWN, "town after the flood"), look="DAY_BLUE", lookOverrides=DAY, shadow={"focus": [0, 0, -8], "extent": 40}),
}
H = 6.0   # roof height of the flat-roofed houses people stand on

# ---------------------------------------------------------------- props
def props(*items): return {"type": "props", "items": [dict(i) for i in items]}
def HOOK(x, z, y=H, s=1.0):
    return [dict(shape="cyl", pos=[x, y + 1.1 * s, z], size=[0.14 * s, 2.2 * s], color="#2a2a30"),
            dict(shape="box", pos=[x + 0.35 * s, y + 2.15 * s, z], size=[0.8 * s, 0.22 * s, 0.22 * s], color="#2a2a30"),
            dict(shape="box", pos=[x + 0.7 * s, y + 1.85 * s, z], size=[0.22 * s, 0.7 * s, 0.22 * s], color="#2a2a30")]
def HOUSE(x, z, w=9, d=9, color="#f2d8b0", trim="#c84a3a", hook=True, h=H):
    it = [dict(shape="box", pos=[x, h / 2, z], size=[w, h, d], color=color), dict(shape="box", pos=[x, h + 0.15, z], size=[w + 0.6, 0.3, d + 0.6], color=trim)]
    for c in range(2): it.append(dict(shape="box", pos=[x - w / 4 + c * w / 2, h * 0.55, z + d / 2 + 0.05], size=[1.6, 1.8, 0.1], color="#bfe6ff"))
    return it + (HOOK(x + w / 3, z - d / 4, h + 0.3) if hook else [])
COLS = [("#f2d8b0", "#c84a3a"), ("#a8d8f0", "#2f5fc4"), ("#f8c8d8", "#d84a7a"), ("#d8f0a8", "#3f9a4a"), ("#f8e0a0", "#e08a2a")]
def ROOFTOPS(n=7, z0=-14, spread=34, seed=0, skip=()):
    out = []
    for i in range(n):
        if i in skip: continue
        x = -spread / 2 + i * spread / (n - 1); z = z0 - 8 * ((i + seed) % 3); c = COLS[(i + seed) % len(COLS)]
        out += HOUSE(x, z, color=c[0], trim=c[1], h=H + ((i * 7 + seed) % 3) * 0.8)
    return props(*out)
FLOOD = lambda lvl: {"type": "flood", "level": [{"f": 0, "v": lvl}] if not isinstance(lvl, list) else lvl, "size": [200, 200], "pos": [0, 0, -20]}
RAIN = lambda c=[0, 10, -6]: {"type": "particles", "kind": "rain", "centre": c, "box": [40, 26, 34]}
SIGN = lambda text, x=0, z=-6, y=5.2: {"type": "sign", "text": text, "pos": [x, y, z], "size": [6.4, 2.8], "panel": "#d8302a"}
ROCKS = lambda x, y, z: props(*[dict(shape="box", pos=[x + dx, y + 0.18, z + dz], size=[0.5, 0.36, 0.45], color=c, rotY=r)
                                for dx, dz, c, r in ((-0.6, 0, "#7a7a80", 10), (0, 0.2, "#8a8890", -20), (0.6, -0.1, "#6a6a72", 35), (-0.3, -0.5, "#8a8a92", 5), (0.3, -0.5, "#7a7880", 60), (0, 0.7, "#6e6e76", -40))])
TABLE = lambda x, z: props(dict(shape="box", pos=[x, 1.9, z], size=[6, 0.3, 3.4], color="#a8683a"), *[dict(shape="box", pos=[x + sx * 2.6, 0.9, z + sz * 1.4], size=[0.3, 1.8, 0.3], color="#8a5030") for sx in (-1, 1) for sz in (-1, 1)])
DESKS = props(*[dict(shape="box", pos=[x, 1.3, z], size=[2.6, 0.2, 1.8], color="#c89058") for x in (-6, -2, 2, 6) for z in (-4, -8)],
              *[dict(shape="box", pos=[x, 0.65, z], size=[2.2, 1.3, 1.4], color="#8a6a4a") for x in (-6, -2, 2, 6) for z in (-4, -8)],
              dict(shape="box", pos=[0, 5.4, -17.4], size=[12, 4.2, 0.2], color="#2a4a3a"), dict(shape="box", pos=[0, 3.2, -17.3], size=[12.4, 0.3, 0.4], color="#c89058"))
HOME_DRESS = [dict(shape="box", pos=[0, 0.04, -5], size=[16, 0.08, 10], color="#2fb59a"), dict(shape="box", pos=[0, 0.06, -5], size=[13, 0.08, 7.5], color="#f2c230"),
              dict(shape="box", pos=[-9, 1.0, -12.5], size=[8, 2.0, 3.0], color="#d84a3a"), dict(shape="box", pos=[-9, 2.6, -13.7], size=[8, 3.0, 0.8], color="#b83a2e"),
              dict(shape="box", pos=[6, 8.5, -15.7], size=[3.2, 3.2, 0.1], color="#3a7ae8"), dict(shape="box", pos=[6, 8.5, -15.6], size=[2.4, 2.4, 0.1], color="#f2c230"),
              dict(shape="cyl", pos=[0, 12.6, -5], size=[1.2, 0.6, 0.6], color="#f8e8a8")]
BUNTING = props(*[dict(shape="box", pos=[-14 + i * 1.6, 9.2 - 0.6 * math.sin(i / 17 * math.pi), -12], size=[0.9, 0.9, 0.05], color=["#e8402e", "#f2c230", "#2fb59a", "#3a7ae8", "#c84ad8"][i % 5], rotZ=45) for i in range(18)])
def ROPE(a, b, color="#d8b878"):
    """a thin rope between two points"""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; l = math.sqrt(dx * dx + dy * dy + dz * dz)
    rz = -math.degrees(math.atan2(dx, dy)); rx = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return dict(shape="cyl", pos=[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], size=[0.05, l], color=color, rotZ=rz, rotX=rx)

# ---------------------------------------------------------------- actors and cameras
def A(ch, x, z, yaw=0, face="neutralTalk", faces=(), clips=(), **kw):
    a = {"character": ch, "pos": [x, z], "yaw": yaw, "faces": [{"f": 0, "v": face}] + [{"word": w, "v": v} if w >= 0 else {"f": -w, "v": v} for w, v in faces]}
    if clips: a["clips"] = [({"clip": c, "word": w} if w >= 0 else {"clip": c, "at": -w}) for c, w in clips]
    a.update(kw); return a
def up(*keys): return [{"f": f, "v": v} for f, v in keys]          # lift keys in shot frames
def cam(target, pos, fov0=47, fov1=40, drift=0.6, to=None, ease="linear"):
    p1 = list(to) if to else [pos[0] + drift, pos[1], pos[2]]
    return {"fov": fov0, "keys": [{"u": 0, "pos": list(pos), "target": list(target), "fov": fov0}, {"u": 1, "pos": p1, "target": list(target), "fov": fov1, "ease": ease}]}
def tilt(t0, t1, pos, fov0=47, fov1=44, ease="easeInOutQuad"):
    return {"fov": fov0, "keys": [{"u": 0, "pos": list(pos), "target": list(t0), "fov": fov0}, {"u": 1, "pos": [pos[0], pos[1] + (t1[1] - t0[1]) * 0.5, pos[2]], "target": list(t1), "fov": fov1, "ease": ease}]}
def punch(target, pos, at, fov0=44, fov1=36):
    at = max(1, at)
    return {"fov": fov0, "keys": [{"f": 0, "pos": list(pos), "target": list(target), "fov": fov0}, {"f": at, "pos": list(pos), "target": list(target), "fov": fov0},
                                  {"f": at + 3, "pos": list(pos), "target": list(target), "fov": fov1, "ease": "easeOutCubic"}, {"u": 1, "pos": list(pos), "target": list(target), "fov": fov1 - 2}]}
# close-ups that keep the face in the top 40 % of a 9:16 frame (caption at 66 %); y0 = height of the floor they stand on
def kidCU(x, z, side=0.8, dist=4.6, y0=0.0): return ([x, 3.55 + y0, z], [x + side, 3.05 + y0, z + dist])
def adultCU(x, z, side=0.9, dist=5.8, y0=0.0): return ([x, 4.5 + y0, z], [x + side, 3.9 + y0, z + dist])

LENS = 23   # degrees added to every lens: B is shot on a wide ~70 deg lens close to the subject, not a 47 deg telephoto
def widen(camera):
    """open the lens by LENS degrees and move the camera toward its target so the subject keeps its size:
    same framing on the subject, much more 3D set behind it (strong perspective, as in a vertical game capture)"""
    for k in camera["keys"]:
        f0 = k.get("fov", camera.get("fov", 47)); f1 = min(88, f0 + LENS)
        r = math.tan(math.radians(f0 / 2)) / math.tan(math.radians(f1 / 2))
        k["pos"] = [t + (p - t) * r for p, t in zip(k["pos"], k["target"])]; k["fov"] = f1
    camera["fov"] = min(88, camera.get("fov", 47) + LENS)
    return camera
def fit(camera, half=2.2):
    """nobody cut at the sides: at its target, every key of the shot must show at least 2*half studs of width
    (an adult with arms is 4 wide). If not, move the whole move back from its targets by the same factor."""
    aspect = 9 / 16
    hw = lambda k: math.dist(k["pos"], k["target"]) * math.tan(math.radians(k["fov"] / 2)) * aspect
    s = max(1.0, max(half / hw(k) for k in camera["keys"]))
    for k in camera["keys"]: k["pos"] = [t + (p - t) * s for p, t in zip(k["pos"], k["target"])]
    return camera
def S(id, cue, scene, actors, camera, vfx=(), crowds=(), sound=None, sfx=(), half=2.2):
    camera = fit(widen(camera), half)
    s = {"id": f"{len(shots) + 1:02d}_{id}", "cue": cue, **json.loads(json.dumps(SC[scene])), "actors": actors, "camera": camera}
    v = list(vfx) + ([props(*HOME_DRESS)] if scene in ("home", "granny") else []) + ([BUNTING] if scene in ("town", "sunny") else []) + ([DESKS] if scene == "school" else [])
    if scene in ("storm", "bridge", "flood", "hall", "piproof"): v.append(RAIN())
    if v: s["vfx"] = v
    if crowds: s["crowds"] = list(crowds)
    if sound: s["sound"] = sound
    if sfx: s["sfx"] = [dict(x) for x in sfx]
    shots.append(s)
def at(c): CUE[0] = c; return c
def crowd(area, n, facing=0, seed=1, **kw): return {"palette": "water", "count": n, "area": list(area), "facing": facing, "cheer": 0, "seed": seed, **kw}

# ================================================================ 1-3: the law, how it works, the rule
# hook: movement from frame 0. Pip shoots up off the ground and the camera cranes up with him while pushing in
S("town", at(0), "town", [A("pip", 0, -6, 0, "laugh", lift=up((0, 0.8), (24, 3.2)), clips=[("armsUp", 0)])],
  {"fov": 47, "keys": [{"u": 0, "pos": [2.6, 2.4, 3.6], "target": [0, 4.2, -6], "fov": 47},
                       {"u": 1, "pos": [0.6, 6.4, 1.2], "target": [0, 6.6, -6], "fov": 40, "ease": "easeOutCubic"}]},
  crowds=[crowd([-12, -22, 12, -6], 26, 0, 2, mood="deadpan", walk=0.5, bothWays=True)], sfx=[{"type": "whoosh_air", "at": 0}])
S("float", at(3), "town", [A("pip", 0, -4, 0, "laugh", lift=up((0, 0), (L(5), 0), (L(7) + 6, 1.8)), clips=[("armsUp", 5)])],
  cam([0, 4.0, -4], [0.8, 2.6, 4.2], 47, 38), sfx=[{"type": "pop_soft_in", "word": 7}])
S("giggle", at(8), "town", [A("mom", 0, -5, 0, "happyArcs", faces=[(11, "laugh")], lift=up((0, 0), (L(12), 0), (L(12) + 6, 0.35)))],
  cam([0, 3.0, -5], [0.6, 2.2, 3.2], 46, 40), sfx=[{"type": "pop_b", "word": 12}], half=2.6)          # low on the feet: an inch off the pavement
S("belly", at(16), "town", [A("dad", 0, -6, 0, "laugh", lift=up((0, 0), (L(19), 0), (L(23) + 4, 8.5)), clips=[("armsUp", 17)])],
  tilt([0, 4.5, -6], [0, 12.5, -6], [0.8, 3.2, 6], 47, 47), vfx=[props(*HOUSE(-6.5, -10, h=9, hook=False))], sound="whoosh", half=3.0)
S("rule", at(24), "plaza", [], punch([0, 5.2, -6], [0.6, 4.8, 4.5], L(27), 47, 40), vfx=[SIGN(["NO LAUGHING", "OUTSIDE"]), props(dict(shape="cyl", pos=[0, 2, -6.2], size=[0.15, 4], color="#3a3a40"))],
  sfx=[{"type": "bell_pop", "word": 28}], half=3.8)
S("never", at(29), "plaza", [A("mayor", 0, -5, 0, "angryTalk", clips=[("pointUp", 29)])], cam(*adultCU(0, -5), 46, 40), crowds=[crowd([-10, -16, 10, -9], 10, 0, 3, mood="deadpan")])
# 4: the odd detail
S("weird", at(32), "town", [A("pip", 0, -4, 0, "angryTalk")], punch(*kidCU(0, -4, side=-0.7), L(35), 46, 38))
S("hook", at(37), "roofs", [], cam([2.3, H + 1.9, -14.2], [4.8, H + 2.8, -9.2], 44, 34), vfx=[props(*HOUSE(-1, -12, color="#a8d8f0", trim="#2f5fc4"))], sfx=[{"type": "click", "word": 43}], half=1.0)
S("allroofs", at(44), "roofs", [], cam([0, H, -22], [4, H + 9, 10], 36, 47, ease="easeOutQuad"), vfx=[ROOFTOPS(8, -14, 44, 1)], sound="whoosh")
# 5: the narrator
S("pip", at(47), "town", [A("pip", 0, -4, 0, "bigHappy", clips=[("wave", 48)])], cam(*kidCU(0, -4, dist=5.4), 47, 40), sfx=[{"type": "pop_soft", "word": 50}])
S("laughs", at(51), "town", [A("pip", 0, -4, 0, "laugh", lift=up((0, 0), (L(54), 0.3), (L(57) + 6, 0.9)))], punch(*kidCU(0, -4, side=-0.6), L(57), 44, 34),
  sfx=[{"type": "pop_c", "word": 57}])
S("catching", at(58), "school", [A("pip", 0, -2, 0, "laugh", lift=up((0, 0), (L(62), 3.2)))],
  cam([0, 5, -8], [1, 5.5, 9], 47, 42), crowds=[crowd([-8, -10, 8, -3], 14, 0, 5, mood="laugh", lift=up((0, 0), (L(60), 0), (L(62) + 8, 4.0)))],
  sfx=[{"type": "crowd_cheer", "word": 60, "dur": "shot", "gain": -10}])
S("mom", at(63), "home", [A("mom", 0, -6, 0, "dotSmile")], cam(*adultCU(0, -6), 46, 40), vfx=[TABLE(0, -3)])
S("rocks", at(66), "home", [], punch([0, 2.2, -3], [0.4, 4.0, 1.0], 2, 44, 34), vfx=[TABLE(0, -3), ROCKS(0, 2.05, -3)], sfx=[{"type": "pop", "at": 2}], half=1.2)
# 6: the cost
S("tess", at(70), "school", [A("tess", 0, -4, 0, "angryFrown")], punch(*kidCU(0, -4, side=0.7), 2, 46, 38))
S("balloon", at(73), "school", [A("tess", 0, -4, 0, "angryTalk", clips=[("pointUp", 74)])], cam(*kidCU(0, -4, side=-0.7), 44, 40))
S("pipsigh", at(76), "school", [A("pip", 0, -4, 0, "angryFrown")], punch(*kidCU(0, -4), 1, 44, 34), sfx=[{"type": "pop_b", "at": 1}])
# 7: the keepsake
S("grandma", at(77), "granny", [A("grandma", 0, -5, 0, "dotSmile")], cam(*adultCU(0, -5, dist=6.5), 47, 41),
  vfx=[props(dict(shape="cyl", pos=[5, 0.6, -8], size=[1.0, 1.2], color="#d8b878"), dict(shape="cyl", pos=[5, 1.25, -8], size=[0.7, 0.1], color="#c8a868"))])
S("saying", at(82), "granny", [A("grandma", 0, -5, 0, "happyArcs", talk=True)], cam(*adultCU(0, -5, side=-0.6, dist=5.2), 44, 34))
# 8: the turn
S("rain", at(90), "storm", [], cam([0, 6, -20], [2, 5, 10], 40, 47, ease="easeOutQuad"), crowds=[crowd([-12, -20, 12, -8], 18, 0, 6, mood="worried")],
  sound="hit", sfx=[{"type": "thunder", "at": 0}, {"type": "rain_heavy", "at": 0, "dur": "shot", "gain": -8}])
# 9: everyone else fails
BRIDGE = props(dict(shape="box", pos=[0, 2.4, -10], size=[26, 0.6, 5], color="#8a6a4a"), *[dict(shape="box", pos=[x, 1.2, -10], size=[0.8, 2.4, 0.8], color="#6a5040") for x in (-10, 0, 10)])
S("bridge", at(94), "bridge", [], cam([0, 2.5, -10], [6, 6.5, 5], 44, 38), vfx=[BRIDGE, FLOOD([{"f": 0, "v": 0.6}, {"f": 38, "v": 2.6}])],
  sfx=[{"type": "splash", "word": 96}, {"type": "rain_heavy", "at": 0, "dur": "shot", "gain": -10}])
S("climb", at(99), "flood", [A("dad", -3.5, -12.5, 10, "worried", lift=up((0, H + 0.3))), A("mom", -5.5, -12.5, 20, "worried", lift=up((0, H + 0.3))),
                              A("fireman", 7.5, -20.5, -20, "worried", lift=up((0, H + 0.3)))],
  cam([-3.5, H + 2.6, -12.5], [0.5, H + 4.4, -2.5], 46, 40), vfx=[ROOFTOPS(6, -12, 30, 2), FLOOD([{"f": 0, "v": 3}, {"f": 60, "v": 4.5}])], half=3.0)
S("mayor", at(104), "hall", [A("mayor", 0, -6, 0, "neutralTalk", talk=True, lift=up((0, H + 0.3)), clips=[("shrugOut", 106)])],
  cam(*adultCU(0, -6, y0=H + 0.3, dist=6.5), 46, 40), vfx=[props(*HOUSE(0, -8, 12, 8, "#e8e0d0", "#8a3a2e")), FLOOD(4.6)])
S("nobody", at(109), "flood", [], cam([0, H + 2.4, -16], [1, H + 3.5, 4], 44, 36),
  vfx=[ROOFTOPS(6, -14, 28, 3), FLOOD(4.6)], crowds=[crowd([-12, -18, 12, -12], 16, 0, 9, mood="deadpan", lift=up((0, H + 0.4)))])
S("tickle", at(111), "flood", [A("dad", 1.4, -5.5, -40, "bigHappy", lift=up((0, H + 0.3)), clips=[("reachForward", 111)]),
                               A("mom", -1.0, -5.0, 30, "deadpan", faces=[(113, "mouthSmall")], lift=up((0, H + 0.3), (L(113), H + 0.3), (L(113) + 5, H + 0.6), (L(114) + 2, H + 0.3)))],
  cam([0.2, H + 3.6, -5.2], [0.8, H + 3.2, 2.8], 46, 41), vfx=[props(*HOUSE(0, -6, 10, 8, "#f8c8d8", "#d84a7a", hook=False)), FLOOD(4.8)], half=3.4)
S("nothing", at(114), "flood", [A("mom", 0, -5, 0, "blank", lift=up((0, H + 0.3)))], punch(*adultCU(0, -5, y0=H + 0.3), 2, 44, 36),
  vfx=[props(*HOUSE(0, -6, 10, 8, "#f8c8d8", "#d84a7a", hook=False)), FLOOD(4.8)], sfx=[{"type": "drip", "at": 2}])
# 10: the reframe
S("understood", at(115), "piproof", [A("pip", 0, -5, 0, "worried", faces=[(118, "blank")], lift=up((0, H + 0.3)))], cam(*kidCU(0, -5, y0=H + 0.3), 46, 36),
  vfx=[props(*HOUSE(0, -7, 10, 8, "#d8f0a8", "#3f9a4a", hook=False)), FLOOD(5.0)], sfx=[{"type": "riser", "word": 120, "lead": 0.8}])
S("hooks", at(119), "piproof", [], punch([3.5, H + 1.9, -14], [5.6, H + 2.8, -9.2], 2, 42, 32), vfx=[props(*HOUSE(0, -12, 10, 8, "#d8f0a8", "#3f9a4a")), FLOOD(5.0)],
  sfx=[{"type": "click", "at": 2}], half=1.0)
S("save", at(121), "piproof", [A("pip", 0, -5, 0, "blank", faces=[(127, "smug")], lift=up((0, H + 0.3)))], cam(*kidCU(0, -5, side=-0.6, y0=H + 0.3, dist=4.0), 44, 32),
  vfx=[props(*HOUSE(0, -7, 10, 8, "#d8f0a8", "#3f9a4a", hook=False)), FLOOD(5.0)])
S("built", at(129), "flood", [], cam([0, H + 2, -18], [3, H + 10, 12], 34, 47, ease="easeOutQuad"), vfx=[ROOFTOPS(8, -14, 44, 4), FLOOD(5.0)], sound="whoosh")
# 11: the act
S("dropped", at(135), "piproof", [A("pip", 0, -5, 0, "angryFrown", lift=up((0, H + 0.3)), clips=[("castForward", 136)])], cam(*kidCU(0, -5, side=0.8, y0=H + 0.3, dist=5.4), 46, 40),
  vfx=[props(*HOUSE(0, -7, 10, 8, "#d8f0a8", "#3f9a4a", hook=False)), FLOOD(5.0)])
def plop(k, w):
    S(f"plop{k}", at(w), "piproof", [], cam([0, 5.0, 0], [0.6 + k * 0.3, 7.4 - k * 0.5, 4.5 - k * 0.8], 44 - k * 3, 40 - k * 3),
      vfx=[FLOOD(5.0), {"type": "mover", "items": [dict(shape="box", size=[0.6, 0.45, 0.55], color="#7a7a80")], "pos": [0, 7.5, 0],
                        "keys": [{"f": 0, "pos": [0, 0, 0]}, {"f": 4, "pos": [0, -2.6, 0]}, {"f": 5, "pos": [0, -2.6, 0], "show": False}]}],
      sfx=[{"type": "splash", "at": 4}], half=1.2)
plop(0, 139); plop(1, 140); plop(2, 141)
S("snort", at(142), "piproof", [A("pip", 0, -5, 0, "laugh", lift=up((0, H + 0.3), (L(144) + 2, H + 0.3), (L(144) + 22, H + 2.4)))],
  punch(*kidCU(0, -5, y0=H + 0.6), L(144), 46, 34), vfx=[props(*HOUSE(0, -7, 10, 8, "#d8f0a8", "#3f9a4a", hook=False)), FLOOD(5.0)], sfx=[{"type": "pop_c", "word": 144}])
S("dadup", at(145), "flood", [A("dad", 0, -5, 0, "laugh", lift=up((0, H + 0.3), (L(147) + 4, H + 3.0)), clips=[("armsUp", 145)])],
  tilt([0, H + 4.2, -5], [0, H + 7.6, -5], [0.8, H + 3.6, 4.0], 47, 44), vfx=[props(*HOUSE(0, -7, 10, 8, "#f8c8d8", "#d84a7a", hook=False)), FLOOD(5.0)], half=3.0)
S("momup", at(148), "flood", [A("mom", 0, -5, 0, "laugh", lift=up((0, H + 0.3), (12, H + 2.6)), clips=[("armsUp", 148)])],
  tilt([0, H + 4.2, -5], [0, H + 7.2, -5], [-0.8, H + 3.6, 4.0], 47, 44), vfx=[props(*HOUSE(0, -7, 10, 8, "#f8c8d8", "#d84a7a", hook=False)), FLOOD(5.0)], half=3.0)
S("townup", at(150), "sky", [], tilt([0, H + 1, -16], [0, H + 7, -16], [3, H + 2, 10], 44, 47),
  vfx=[ROOFTOPS(7, -14, 36, 5), FLOOD(5.0)], crowds=[crowd([-14, -22, 14, -10], 40, 0, 11, mood="laugh", lift=up((0, H + 0.4), (40, H + 6)))],
  sfx=[{"type": "crowd_cheer", "word": 151, "dur": "shot", "gain": -6}, {"type": "riser_burst", "word": 152}])
# the floaters tied to hooks with ropes
FLOATERS = [("dad", -5, -12, 14.5), ("mom", 4, -14, 13.0), ("mayor", 12, -20, 15.0), ("grandma", -12, -18, 13.5)]
def tied(lift_extra=0.0):
    acts, ropes = [], []
    for ch, x, z, h in FLOATERS:
        acts.append(A(ch, x, z, 0, "laugh", lift=up((0, h - 6 + lift_extra)), clips=[("cheerLoop", 0)]))
        ropes.append(ROPE([x + 1.6, H + 2.4, z - 2.0], [x + 0.5, h - 6 + lift_extra + 2.0, z]))
    return acts, props(*ropes)
acts, ropes = tied()
S("upupup", at(154), "sky", acts, cam([0, 10, -14], [2, 4, 12], 36, 47, ease="easeOutQuad"), vfx=[ropes, FLOOD(5.0), props(*sum((HOUSE(x - 1.6, z - 1.8, 7, 7, *COLS[i % 5]) for i, (_, x, z, _) in enumerate(FLOATERS)), []))],
  sfx=[{"type": "pop_b", "word": 155}, {"type": "pop_c", "word": 156}])
S("tied", at(157), "sky", [A("dad", 0, -6, 0, "laugh", lift=up((0, H + 3.0)), clips=[("reachForward", 0)])], cam([0.4, H + 6.6, -7.0], [3.6, H + 6.2, 0.5], 46, 40),
  vfx=[props(*HOUSE(1.4, -11, 8, 7, "#f8c8d8", "#d84a7a"), ROPE([4.07, H + 2.4, -12.75], [-1.0, H + 5.0, -6.0])), FLOOD(5.0)], half=3.2)
S("tessdown", at(161), "tessroof", [A("tess", 0, -5, 0, "worried", lift=up((0, H + 0.3)))], cam([0, H + 3.0, -5], [1.2, H + 3.4, 3.5], 46, 40),
  vfx=[props(*HOUSE(0, -7, 10, 8, "#a8d8f0", "#2f5fc4", hook=False)), FLOOD([{"f": 0, "v": H - 0.2}, {"f": 40, "v": H + 0.9}])], half=2.6)
S("inface", at(165), "tessroof", [A("pip", 0.2, -2.4, 180, "laugh", lift=up((0, H + 1.4))), A("tess", 0, -5, 0, "angryFrown", faces=[(169, "nervous")], lift=up((0, H + 0.3)))],
  cam([0.1, H + 4.5, -3.7], [10.0, H + 4.6, -3.2], 44, 38), vfx=[props(*HOUSE(0, -7, 10, 8, "#a8d8f0", "#2f5fc4", hook=False)), FLOOD(H + 0.9)], sfx=[{"type": "pop_c", "word": 166}], half=3.4)
S("tessup", at(171), "tessroof", [A("tess", 0, -5, 0, "laugh", lift=up((0, H + 0.3), (L(173), H + 0.3), (L(174) + 10, H + 3.2)), clips=[("armsUp", 173)])],
  tilt([0, H + 4.0, -5], [0, H + 8.2, -5], [0.8, H + 3.8, 4.5], 47, 46), vfx=[props(*HOUSE(0, -7, 10, 8, "#a8d8f0", "#2f5fc4", hook=False)), FLOOD(H + 0.9)],
  sfx=[{"type": "whoosh_quick", "word": 173}], half=3.0)
# 12: coda
S("jokeday", at(175), "sunny", [], cam([0, 7, -14], [3, 5, 9], 40, 47, ease="easeOutQuad"),
  crowds=[crowd([-12, -20, 12, -8], 26, 0, 13, mood="laugh", lift=up((0, 2.5)))], vfx=[RAIN([0, 10, -12]), {"type": "particles", "kind": "confetti", "centre": [0, 10, -12], "count": 200}],
  sound="whoosh", sfx=[{"type": "rain_light", "at": 0, "dur": "shot", "gain": -12}])
S("still", at(182), "sunny", [A("tess", 0, -4, 0, "bigHappy", lift=up((0, 2.4)), talk=True)], cam(*kidCU(0, -4, side=-0.7, y0=2.4), 46, 40))
S("floating", at(188), "sunny", [A("pip", -1.3, -4, 15, "blank", faces=[(190, "bigHappy")], lift=up((0, 2.4))), A("tess", 1.3, -4, -15, "laugh", lift=up((0, 2.6)))],
  cam([0, 5.4, -4], [0.6, 4.6, 5.5], 44, 47, ease="easeOutQuad"), sfx=[{"type": "pop_soft_in", "word": 190}], half=3.6)

story = {"audio": "audio/laughing-float.wav", "names": ["Pip", "Tess"], "sfx": [], "endHoldFrames": 32, "shots": shots}
json.dump(story, open(os.path.join(HERE, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(shots), "shots")
