"""Writes story.json for 'El episodio de Pokémon que mandó a 685 al hospital'.
usage: .venv/Scripts/python projects/porygon/make_story.py   (run from the studio folder)
No Pokémon designs are drawn: the names only appear on signs. The TV never flashes: red and blue stay fixed."""
import json, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))["words"]
fr = lambda i: round(W[i]["t"] * 30)
shots = []
CUE = [0]
L = lambda w: fr(w) - fr(CUE[0])          # local frame of word w inside the current shot

# ---------------------------------------------------------------- looks
WARM_IN = {"lights": {"hemi": {"sky": "#e6d2bc", "ground": "#7a6050", "intensity": 1.35}, "key": {"color": "#ffd9a8", "intensity": 1.9, "from": [0.5, 0.7, 0.7], "shadow": True}}}
TV_IN = {"lights": {"hemi": {"sky": "#b8c8ff", "ground": "#4a3a48", "intensity": 1.15}, "key": {"color": "#cfe0ff", "intensity": 2.2, "from": [0.1, 0.45, 0.9], "shadow": True}}}
RB_IN = {"lights": {"hemi": {"sky": "#f0a098", "ground": "#3a2028", "intensity": 1.25}, "key": {"color": "#8aa4ff", "intensity": 2.3, "from": [0.4, 0.5, 0.8], "shadow": True}}}
DAY_IN = {"lights": {"hemi": {"sky": "#eef0ff", "ground": "#9a8a7a", "intensity": 1.9}, "key": {"color": "#fff2dc", "intensity": 2.0, "from": [0.5, 0.8, 0.7], "shadow": True}}}
HOSP_IN = {"lights": {"hemi": {"sky": "#e2f0f4", "ground": "#7a8a8a", "intensity": 1.7}, "key": {"color": "#f0f8ff", "intensity": 1.9, "from": [0.4, 0.8, 0.7], "shadow": True}}}
DARK_IN = {"lights": {"hemi": {"sky": "#5a6a9a", "ground": "#1a1a28", "intensity": 0.9}, "key": {"color": "#fff0d0", "intensity": 3.0, "from": [0.2, 0.9, 0.5], "shadow": True}}}
NIGHT_ST = {"lights": {"hemi": {"sky": "#6a7ab0", "ground": "#28283a", "intensity": 1.3}, "key": {"color": "#e8eeff", "intensity": 2.4, "from": [0.4, 0.6, 0.8], "shadow": True}}}
BLUE_SKY = {"top": "#4f86d8", "horizon": "#b4d2f4", "gradientHeight": 0.5, "haze": "#e2edf9", "hazeHeight": 0.06, "cloudLight": "#ffffff", "cloudDark": "#aebcd8", "cloudCover": 0.36, "cloudScale": 1.3, "cloudSeed": 5}
SPRING = {"sky": BLUE_SKY, "fog": {"color": "#cfdcf2", "density": 0.004},
          "lights": {"hemi": {"sky": "#dfe6ff", "ground": "#9a948c", "intensity": 0.95}, "key": {"color": "#fff0d8", "intensity": 3.0, "from": [0.55, 0.62, 0.6], "shadow": True}}}

def POST(exposure=1.0, sat=1.18, gain=(1.07, 1.0, 0.9), contrast=1.06, bloom=0.16):
    return {"toneMapping": "none", "exposure": exposure, "bloom": {"strength": bloom, "radius": 0.5, "threshold": 1.02}, "ao": {"radius": 1.3, "intensity": 1.0},
            "grade": {"saturation": sat, "contrast": contrast, "lift": [0, 0, 0], "gain": list(gain), "gamma": 1, "vignette": 0.18}}
WARM_POST, COOL_POST, RB_POST = POST(), POST(1.0, 1.15, (0.98, 1.0, 1.06)), POST(1.0, 1.12, (1.04, 0.98, 1.0))
def room(place, color, trim, windows=2, win="#1a2440", w=40, d=16, paper="plain", floor="#9a6a42"):
    return {"place": place, "ground": {"color": "#8a6a4a", "color2": "#6e5238", "bumps": 0.2},
            "room": {"color": color, "trim": trim, "height": 16, "width": w, "depth": d, "windows": windows, "windowColor": win,
                     "wallpaper": paper, "wainscot": 3.6, "floor": "wood", "floorColor": floor}}
CITY = lambda place, lit="#ffd98a": {"place": place, "ground": {"color": "#3a3a42", "color2": "#2a2a30", "bumps": 0.2},
        "scenery": [{"kind": "building", "count": 11, "area": [-44, -90, -12, -14], "height": [16, 30], "color2": lit},
                    {"kind": "building", "count": 11, "area": [12, -90, 44, -14], "height": [16, 30], "color2": lit},
                    {"kind": "lamp", "at": [[-9, -6], [9, -16], [-9, -30]]},
                    {"kind": "car", "at": [[-7, -22], [7, -40]], "yaw": 90},
                    {"kind": "pole", "at": [[-11, -4], [-11, -26], [-11, -48], [11, -12], [11, -36]]},
                    {"kind": "vending", "at": [[-12.5, -12], [-12.5, -15.5], [12.5, -24]], "yaw": 90},
                    {"kind": "plant", "at": [[-12, -34], [12, -6]]}]}
SCENES = {
    "sala":    dict(set="stage", setParams=room("sala", "#e8d4b0", "#7a5a3a", paper="stripes"), look="INTERIOR_NEUTRAL", lookOverrides={**WARM_IN, "post": WARM_POST}, shadow={"focus": [0, 2, -6], "extent": 26}),
    "salaTV":  dict(set="stage", setParams=room("sala", "#e8d4b0", "#7a5a3a", paper="stripes"), look="INTERIOR_NEUTRAL", lookOverrides={**TV_IN, "post": COOL_POST}, shadow={"focus": [0, 2, -6], "extent": 26}),
    "salaRB":  dict(set="stage", setParams=room("sala", "#e8d4b0", "#7a5a3a", paper="stripes"), look="INTERIOR_NEUTRAL", lookOverrides={**RB_IN, "post": RB_POST}, shadow={"focus": [0, 2, -6], "extent": 26}),
    "salaDia": dict(set="stage", setParams=room("sala", "#e8d4b0", "#7a5a3a", win="#bfe3ff", paper="stripes"), look="INTERIOR_NEUTRAL", lookOverrides={**DAY_IN, "post": WARM_POST}, shadow={"focus": [0, 2, -6], "extent": 26}),
    "calle":   dict(set="stage", setParams=CITY("calle de noche"), look="NIGHT_COOL", lookOverrides={**NIGHT_ST, "post": COOL_POST}, shadow={"focus": [0, 0, -10], "extent": 44}),
    "ciudad":  dict(set="stage", setParams=CITY("ciudad al atardecer"), look="DUSK_MAGENTA", lookOverrides={"post": POST(1.05, 1.2, (1.1, 0.98, 0.9))}, shadow={"focus": [0, 0, -20], "extent": 60}),
    "hospital":dict(set="stage", setParams={**room("hospital", "#d8ece6", "#6a9a90", 2, "#1a2440", floor="#c8ccc4"),
                    "scenery": [{"kind": "bed", "at": [[-10, -12], [-3.5, -12], [3.5, -12], [10, -12]], "color": "#7ab8d8"},
                                  {"kind": "screen", "at": [[-6.8, -13], [6.8, -13]], "color2": "#6af0a0"}, {"kind": "plant", "at": [[-17, -13], [17, -13]]}]},
                    look="INTERIOR_NEUTRAL", lookOverrides={**HOSP_IN, "post": COOL_POST}, shadow={"focus": [0, 2, -8], "extent": 26}),
    "oficina": dict(set="stage", setParams={**room("televisora", "#d6d2c8", "#3a4a6a", 3, "#bfe3ff", floor="#5a5e6a"),
                    "scenery": [{"kind": "shelf", "at": [[-15, -14], [15, -14]]}, {"kind": "screen", "at": [[-8, -12], [-4.5, -12], [4.5, -12], [8, -12]]},
                                  {"kind": "desk", "at": [[-9, -9], [9, -9]]}, {"kind": "plant", "at": [[-18, -10], [18, -10]]}]},
                    look="INTERIOR_NEUTRAL", lookOverrides={**DAY_IN, "post": WARM_POST}, shadow={"focus": [0, 2, -6], "extent": 26}),
    "archivo": dict(set="stage", setParams={**room("archivo", "#2e3448", "#1a1e2a", 0, floor="#4a3a2e"),
                    "scenery": [{"kind": "crate", "count": 10, "area": [-16, -15, 16, -11], "color": "#5a4a3a"}, {"kind": "shelf", "at": [[-14, -14], [-8, -14], [8, -14], [14, -14]], "color2": "#1e1e24"}]},
                    look="NIGHT_COOL", lookOverrides={**DARK_IN, "post": WARM_POST}, shadow={"focus": [0, 2, -8], "extent": 26}),
    "abril":   dict(set="stage", setParams={"place": "barrio en primavera", "ground": {"color": "#7aa85a", "color2": "#5e8a44", "bumps": 0.6},
                    "scenery": [{"kind": "tree", "count": 9, "area": [-36, -50, 36, -14], "color": "#f2a8c8", "height": [8, 12]},
                                {"kind": "house", "count": 5, "area": [-40, -70, 40, -50]}]},
                    look="DAY_BLUE", lookOverrides={**SPRING, "post": POST(1.0, 1.2, (1.04, 1.0, 0.95))}, shadow={"focus": [0, 0, -8], "extent": 40}),
}

# ---------------------------------------------------------------- helpers (from references/long-story-example.py)
TALKERS = {"neutralTalk", "bigHappy", "smug", "angryTalk", "dotSmile", "worried", "deadpan", "happyArcs", "angryFrown", "nervous", "laugh"}
def A(ch, x, z, yaw=0, face="neutralTalk", faces=(), clips=(), **kw):
    a = {"character": ch, "pos": [x, z], **({} if yaw is None else {"yaw": yaw}), "faces": [{"f": 0, "v": face}] + [{"word": w, "v": v} for w, v in faces]}
    if clips: a["clips"] = [({"clip": c, "word": w} if w >= 0 else {"clip": c, "at": w}) for c, w in clips]
    a.update(kw); return a

def cam(target, frm, push=0.22, shake=None, fov=47, whip=None, to=None):
    t, p0 = list(target), list(frm)
    near = math.dist(p0, t) < 8.5
    p1 = list(to) if to else [p0[i] + (t[i] - p0[i]) * (min(push, 0.06) if near else push) for i in range(3)]
    if not to: p1[0] += (1.5 if near else 1.0) * (1 if len(shots) % 2 else -1)
    keys = ([{"f": -1, "pos": p0, "target": [t[0] + whip, t[1], t[2]]}, {"f": 4, "pos": p0, "target": t, "ease": "easeOutCubic"}] if whip
            else [{"u": 0, "pos": p0, "target": t}]) + [{"u": 1, "pos": p1, "target": t, "ease": "linear"}]
    c = {"fov": fov, "keys": keys}
    if shake: c["shake"] = shake
    return c
def kidclose(x, z, side=1.2, dist=6.2, **kw): return cam([x, 3.35, z], [x + side, 3.5, z + dist], **kw)
def close(x, z, side=1.6, dist=8.0, **kw): return cam([x, 4.7, z], [x + side, 4.8, z + dist], **kw)
def med(x, z, side=2.5, dist=12, ty=3.6, h=4.4, **kw): return cam([x, ty, z], [x + side, h, z + dist], **kw)
def wide(x, z, side=6, dist=30, h=9, ty=5, **kw): return cam([x, ty, z], [x + side, h, z + dist], **kw)
IMPACT = lambda f=0: [{"f0": f, "f1": f + 10, "ampDeg": [0.5, 0.5], "mode": "alt", "decay": 0.75}]
TREMBLE = lambda f=0, n=25: [{"f0": f, "f1": f + n, "ampDeg": [0.25, 0.35], "mode": "random"}]

def props(*items): return {"type": "props", "items": [dict(i) for i in items]}
def sign(text, pos, size=(6, 3.2), panel="#b3261e", ink="#ffffff", **kw): return {"type": "sign", "text": text, "pos": list(pos), "size": list(size), "panel": panel, "ink": ink, "post": False, **kw}
def crowd(area, n, pal="water", facing=0, seed=1, **kw): return {"palette": pal, "count": n, "area": list(area), "facing": facing, "cheer": 0, "seed": seed, **kw}

def TV(x, z, screen="cartoon", face=1, y0=0.0):
    """a 1997 TV on a low cabinet; face=1 looks toward +Z (the camera), -1 toward -Z. The picture is never animated."""
    s = z + 0.56 * face
    it = [dict(shape="box", pos=[x, 0.8, z], size=[6.4, 1.6, 2.4], color="#6a4a32"),
          dict(shape="box", pos=[x, 3.4 + y0, z], size=[5.4, 3.6, 1.0], color="#1c1c22"),
          dict(shape="cyl", pos=[x - 1.2, 5.9, z], size=[0.06, 2.0], color="#9a9aa2", rotZ=25), dict(shape="cyl", pos=[x + 1.2, 5.9, z], size=[0.06, 2.0], color="#9a9aa2", rotZ=-25)]
    if screen == "split":
        it += [dict(shape="box", pos=[x - 1.2, 3.4, s], size=[2.3, 2.9, 0.1], color="#ff2a2a", glow=1.4), dict(shape="box", pos=[x + 1.2, 3.4, s], size=[2.3, 2.9, 0.1], color="#2a5aff", glow=1.4)]
    elif screen == "off":
        it += [dict(shape="box", pos=[x, 3.4, s], size=[4.6, 2.9, 0.1], color="#2a2e34")]
    elif screen == "bolt":   # a lightning bolt and three missiles: no character is drawn
        it += [dict(shape="box", pos=[x, 3.4, s], size=[4.6, 2.9, 0.1], color="#3a8ae0", glow=0.9)]
        it += [dict(shape="box", pos=[x - 1.0 + k * 0.5, 3.9 - k * 0.45, s + 0.06 * face], size=[0.7, 0.18, 0.05], color="#ffe23a", glow=1.6, rotZ=-35 if k % 2 else 35) for k in range(4)]
        it += [dict(shape="cyl", pos=[x + 1.4, 3.0 + k * 0.45, s + 0.06 * face], size=[0.12, 0.8], color="#d8d8dc", glow=0.3, rotZ=90) for k in range(3)]
    else:
        it += [dict(shape="box", pos=[x, 3.4, s], size=[4.6, 2.9, 0.1], color="#7ac8f0", glow=1.0),
               dict(shape="box", pos=[x, 2.6, s + 0.06 * face], size=[4.6, 1.1, 0.05], color="#6ac86a", glow=0.8)]
    return props(*it)
SOFA = lambda x, z: props(dict(shape="box", pos=[x, 1.0, z], size=[9, 2.0, 3.2], color="#8a3a3a"), dict(shape="box", pos=[x, 2.6, z - 1.3], size=[9, 3.2, 0.8], color="#7a3232"),
                          dict(shape="box", pos=[x - 4.4, 1.8, z], size=[0.8, 1.6, 3.2], color="#7a3232"), dict(shape="box", pos=[x + 4.4, 1.8, z], size=[0.8, 1.6, 3.2], color="#7a3232"))
LAMP_SHELF = props(dict(shape="box", pos=[-14, 3.5, -14.5], size=[5, 7, 1.6], color="#7a5a3c"), dict(shape="box", pos=[-14, 4.6, -13.8], size=[4.6, 0.2, 0.2], color="#4a3424"),
                   dict(shape="cyl", pos=[12, 2.5, -13], size=[0.18, 5], color="#3a3a40"), dict(shape="cyl", pos=[12, 5.3, -13], size=[1.0, 1.2], color="#ffd98a", glow=0.9),
                   dict(shape="box", pos=[6, 7.5, -15.8], size=[3.6, 2.6, 0.2], color="#c8a070"), dict(shape="box", pos=[6, 7.5, -15.65], size=[3.0, 2.0, 0.1], color="#5a8ab0"))

def AMBULANCE(x, z, from_dx=-40, arrive=0, leave=None, leave_dx=40):
    """white van with a red stripe and a light bar; drives in along X"""
    it = [dict(shape="box", pos=[0, 2.2, 0], size=[8.5, 3.6, 3.8], color="#f4f4f2"), dict(shape="box", pos=[4.9, 1.6, 0], size=[1.6, 2.4, 3.6], color="#f4f4f2"),
          dict(shape="box", pos=[5.2, 2.4, 0], size=[1.0, 1.0, 3.7], color="#2a3a50"), dict(shape="box", pos=[0, 2.0, 0], size=[8.6, 0.5, 3.9], color="#d83a32"),
          dict(shape="box", pos=[-1.5, 3.0, 1.95], size=[1.2, 0.4, 0.05], color="#d83a32"), dict(shape="box", pos=[-1.5, 3.0, 1.95], size=[0.4, 1.2, 0.05], color="#d83a32"),
          dict(shape="box", pos=[-0.6, 4.2, 0], size=[1.4, 0.5, 1.2], color="#ff2a2a", glow=2.0), dict(shape="box", pos=[0.8, 4.2, 0], size=[1.4, 0.5, 1.2], color="#3a6aff", glow=2.0)]
    it += [dict(shape="cyl", pos=[wx, 0.7, wz], size=[0.7, 0.5], color="#1a1a1e", rotX=90) for wx in (-2.8, 3.4) for wz in (-1.9, 1.9)]
    keys = [{"f": arrive - 40, "pos": [from_dx, 0, 0]}, {"f": arrive, "pos": [0, 0, 0]}]
    if leave is not None: keys += [{"f": leave, "pos": [0, 0, 0]}, {"f": leave + 45, "pos": [leave_dx, 0, 0]}]
    return {"type": "mover", "pos": [x, 0, z], "items": it, "keys": keys}

LIVING = [dict(shape="box", pos=[0, 0.04, -5], size=[16, 0.08, 10], color="#8a3a3a"), dict(shape="box", pos=[0, 0.06, -5], size=[14, 0.08, 8], color="#c8a070"),
          dict(shape="box", pos=[-9, 0.6, -10], size=[2, 1.2, 2], color="#c8504a"), dict(shape="box", pos=[-6.8, 0.6, -10.6], size=[2, 1.2, 2], color="#3f7ab8"),
          dict(shape="cyl", pos=[-9, 9.5, -15.6], size=[1.2, 0.2], color="#f4f2ee", rotX=90), dict(shape="box", pos=[-9, 9.7, -15.4], size=[0.15, 0.9, 0.1], color="#1a1a1e"),
          dict(shape="box", pos=[13, 2.6, -15.2], size=[4, 5.2, 1.4], color="#6a4a32"), dict(shape="box", pos=[13, 5.6, -15.2], size=[3.0, 0.8, 0.9], color="#3f7ab8"),
          dict(shape="cyl", pos=[17, 0.6, -12], size=[0.8, 1.2], color="#b8643a"), dict(shape="box", pos=[17, 2.4, -12], size=[1.8, 2.6, 1.8], color="#3f8a4a", rotY=30),
          dict(shape="box", pos=[-10, 1.0, -12.5], size=[8, 2.0, 3.0], color="#8a3a3a"), dict(shape="box", pos=[-10, 2.6, -13.7], size=[8, 3.0, 0.8], color="#7a3232"),
          dict(shape="box", pos=[-2.5, 11, -15.7], size=[2.4, 1.8, 0.1], color="#e8b84a"), dict(shape="box", pos=[-2.5, 11, -15.6], size=[2.0, 1.4, 0.1], color="#4f9a62")]
HOSPITAL = [dict(shape="box", pos=[x, 5.2, -14.5], size=[0.15, 8, 4], color="#9ac8d8") for x in (-6.8, 0, 6.8)] + \
           [dict(shape="cyl", pos=[x, 3, -9], size=[0.08, 6], color="#c8ccd0") for x in (-12, 12)] + [dict(shape="box", pos=[x, 5.6, -9], size=[0.7, 1.0, 0.3], color="#e8f4ff", glow=0.4) for x in (-12, 12)]
ARCHIVE = [dict(shape="cyl", pos=[0, 14, -10], size=[0.05, 4], color="#1a1a1e"), dict(shape="cyl", pos=[0, 12, -10], size=[1.4, 0.8], color="#fff0c0", glow=1.2),
           *[dict(shape="box", pos=[-12 + k * 2.6, 0.7 + (k % 2) * 1.4, -9 - (k % 3)], size=[1.6, 1.4, 1.2], color="#6a5a46", rotY=k * 17) for k in range(10)]]
OFFICE = [dict(shape="box", pos=[x, 11, -15.6], size=[3.2, 2.2, 0.2], color="#1c1c22") for x in (-10, -6.5, 6.5, 10)] + \
         [dict(shape="box", pos=[x, 11, -15.45], size=[2.8, 1.8, 0.1], color=c, glow=0.9) for x, c in ((-10, "#7ac8f0"), (-6.5, "#e8c43a"), (6.5, "#6ac86a"), (10, "#e86a8a"))]
DRESS = {"sala": LIVING, "salaTV": LIVING, "salaRB": LIVING, "salaDia": LIVING, "hospital": HOSPITAL, "archivo": ARCHIVE, "oficina": OFFICE}

def S(id, cue, scene, actors, camera, vfx=(), crowds=(), sound=None, sfx=(), **over):
    if scene in DRESS: vfx = list(vfx) + [props(*DRESS[scene])]
    for i, a in enumerate(actors):
        if a.get("talk") is False: del a["talk"]
    s = {"id": f"{len(shots) + 1:02d}_{id}", "cue": cue, **json.loads(json.dumps(SCENES[scene])), "actors": actors, "camera": camera}
    if vfx: s["vfx"] = list(vfx)
    if crowds: s["crowds"] = list(crowds)
    if sound: s["sound"] = sound
    if sfx: s["sfx"] = [dict(x) for x in sfx]
    s.update(over)
    shots.append(s)
def at(cue): CUE[0] = cue; return cue

# ================================================================ hook (0-16)
S("hook", at(0), "salaTV", [A("kenta", 0, -4, 0, "bigHappy", faces=[(9, "hollowShock")], look=[0, 0.02], talk=[0, 8])],
  kidclose(0, -4), vfx=[TV(0, 3.2, "cartoon", face=-1), LAMP_SHELF], sfx=[{"type": "pop_soft_in", "at": 0}, {"type": "riser", "word": 9, "lead": 1.84}])
S("ambulancia", at(9), "calle", [A("medico", 6, -2, -30, "worried", faces=[(12, "nervous")], clips=[("runLeaning", -10)], path=[{"u": 0, "pos": [9, -1]}, {"u": 1, "pos": [4, -4]}])],
  med(2, -6, side=-3, dist=15, ty=3.4, push=0.15, shake=IMPACT(8)), vfx=[AMBULANCE(-2, -8, arrive=8)], sound="hit",
  sfx=[{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -8}])
S("noche", at(13), "calle", [A("mama", -3, -10, 20, "scream", clips=[("armsUp", 0)]), A("papa", 2, -10, -20, "hollowShock")],
  wide(0, -12, side=5, dist=26, h=8), vfx=[AMBULANCE(-8, -20, arrive=-1), AMBULANCE(9, -30, from_dx=0, arrive=0)],
  crowds=[crowd([-14, -40, 14, -18], 30, "water", 0, 2, mood="panic", walk=0.3, bothWays=True)], sfx=[{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -4}])

# ================================================================ when and where (17-44)
S("fecha", at(17), "sala", [A("kenta", -4, -6, 20, "neutralTalk", faces=[(19, "happyArcs")], look=[0.04, -0.03])],
  med(-1, -9, side=2, dist=13, ty=4.6, h=5.0), vfx=[sign(["16 DIC", "1997"], (-1, 8.4, -15.4), (6, 3.8), panel="#f4f2ee", ink="#c8261e"), LAMP_SHELF],
  sound="whoosh", sfx=[{"type": "transition", "at": 0}, {"type": "camera_shutter", "word": 21}])
S("japon", at(22), "ciudad", [], wide(0, -30, side=4, dist=34, h=14, ty=10, push=0.2),
  vfx=[sign("6:30 PM", (0, 15, -16), (8, 3), panel="#1a1e2a", ink="#ffd23a")], sfx=[{"type": "clock_tick", "at": 0, "gain": -4}])
S("hogares", at(27), "ciudad", [], cam([0, 6, -40], [2, 30, 18], push=0.25),
  crowds=[crowd([-10, -40, 10, -8], 24, "water", 0, 4, walk=0.5, bothWays=True)], sfx=[{"type": "pop_c", "word": 28}])
S("canal", at(32), "ciudad", [], cam([0, 12, -20], [3, 4, 6], push=0.15),
  vfx=[sign(["TV TOKYO"], (0, 10, -16), (10, 3.2), panel="#1f2a48", ink="#ffffff"),
       props(dict(shape="box", pos=[0, 12, -18], size=[0.6, 24, 0.6], color="#c8c8d0"), dict(shape="cyl", pos=[0, 24.5, -18], size=[0.4, 1], color="#ff3a3a", glow=2.0))],
  sfx=[{"type": "pop_b", "word": 35}])
S("familia", at(37), "salaTV", [A("kenta", -1.8, -4, 8, "bigHappy", faces=[(42, "happyArcs")]), A("hana", 1.6, -4, -8, "happyArcs", faces=[(41, "bigHappy")])],
  cam([0, 3.0, -4], [1.2, 3.6, 7.5], push=0.12), vfx=[TV(4.8, 2.0, "cartoon", face=-1), LAMP_SHELF], sfx=[{"type": "pop_soft", "word": 41}])

# ================================================================ the episode (45-71)
S("rayo", at(45), "salaTV", [], cam([0, 3.4, -9], [0.6, 3.6, -1.5], push=0.3),
  vfx=[TV(0, -9, "bolt", face=1), LAMP_SHELF], sfx=[{"type": "whoosh_quick", "word": 49}, {"type": "pop_c", "word": 51}])
S("parpadea", at(55), "salaRB", [A("kenta", 0, -4, 0, "blank", faces=[(58, "worried")], talk=False)],
  kidclose(0, -4), vfx=[TV(0, 3.2, "split", face=-1)], sfx=[{"type": "riser_fear", "at": 0, "gain": -3}])
S("rojoazul", at(61), "salaRB", [], cam([0, 3.4, -9], [0.4, 3.6, 0], push=0.35), vfx=[TV(0, -9, "split", face=1)])
FACADE = props(dict(shape="box", pos=[0, 11, -22], size=[22, 22, 4], color="#3a3e4a"),
               *[dict(shape="box", pos=[-8 + c * 4, 4 + r * 4.2, -19.9], size=[2.4, 2.4, 0.1], color=("#ff3a3a" if (r + c) % 2 else "#3a6aff"), glow=1.3) for r in range(4) for c in range(5)])
S("doce", at(65), "calle", [], cam([0, 11, -22], [2, 6, 6], push=0.2), vfx=[FACADE], sound="whoosh", sfx=[{"type": "click", "word": 65}])
S("cuatro", at(69), "salaRB", [], cam([0, 7, -15], [0, 6.5, -4], push=0.2),
  vfx=[sign("0:04", (0, 7, -15.4), (7, 3.6), panel="#111116", ink="#ff4a4a")], sfx=[{"type": "clock_tick", "at": 0, "gain": -4}])

# ================================================================ it goes wrong (72-88)
S("nada", at(72), "sala", [A("papa", -10, -10.6, 10, "deadpan", faces=[(73, "blank")], talk=False), A("mama", -6.4, -9.5, -20, "neutralTalk", talk=False)],
  med(-8.5, -10, side=2, dist=11, ty=4.0, h=4.6), vfx=[LAMP_SHELF], sfx=[{"type": "pop_soft_in", "at": 0}])
S("casas", at(74), "calle", [], cam([0, 11, -22], [-6, 5, 10], push=0.25, shake=TREMBLE(30, 30)), vfx=[FACADE],
  sound="whoosh", sfx=[{"type": "riser_fear", "at": 0, "gain": -2}])
S("mareados", at(83), "salaRB", [A("kenta", 0, -4, 0, "worried", faces=[(84, "nervous")], talk=False, look=[0.04, 0.03])],
  kidclose(0, -4, shake=TREMBLE(0, 30)), vfx=[TV(0, 3.2, "split", face=-1)])
S("borrosa", at(85), "salaRB", [A("hana", 0, -4, 0, "blank", faces=[(86, "hollowShock")], talk=False)],
  kidclose(0, -4, side=-1.2, shake=TREMBLE(0, 25)), vfx=[TV(0, 3.2, "split", face=-1)], sfx=[{"type": "whoosh_short", "at": 0}])
S("nauseas", at(87), "salaRB", [A("kenta", 0, -4, 0, "disgust", talk=False)], kidclose(0, -4, side=1.6), vfx=[TV(0, 3.2, "split", face=-1)])
S("convulsiones", at(88), "salaRB", [A("mama", 0, -5, 0, "scream", clips=[("armsUp", 2)], talk=False), A("kenta", -3.5, -3, 25, "hollowShock", talk=False)],
  med(-1, -4, side=2, dist=11, ty=3.8, shake=IMPACT(0)), vfx=[TV(5, 2.2, "split", face=-1)], sound="hit")

# ================================================================ the night (89-100)
S("ambulancias", at(89), "calle", [A("medico", 4, -3, None, "worried", clips=[("runLeaning", -10)], path=[{"u": 0, "pos": [6, 0]}, {"u": 1, "pos": [-2, -8]}], talk=False)],
  wide(0, -10, side=8, dist=24, h=6, ty=3.5, push=0.2), vfx=[AMBULANCE(-4, -12, arrive=20, leave=L(94), leave_dx=-50)],
  sound="whoosh", sfx=[{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -6}, {"type": "whoosh_air", "word": 94}])
S("685", at(96), "calle", [], cam([0, 4, -24], [6, 22, 20], push=0.15),
  vfx=[AMBULANCE(-10, -14, arrive=-1), AMBULANCE(4, -26, arrive=-1), AMBULANCE(14, -40, arrive=-1)],
  crowds=[crowd([-16, -50, 16, -6], 40, "water", 0, 6, mood="worried", walk=0.4, bothWays=True)], sound="hit",
  sfx=[{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -3}])
S("hospital", at(98), "hospital", [A("doctora", -1, -7, 15, "worried", faces=[(99, "neutralTalk")], talk=False), A("kenta", 3.5, -11.5, -20, "blank", talk=False)],
  med(0, -8, side=3, dist=13, ty=3.8, h=5), vfx=[sign("208", (0, 9, -15.4), (5, 2.6), panel="#2a6a8a")], sound="whoosh", sfx=[{"type": "transition", "at": 0}, {"type": "pop_b", "word": 98}])

# ================================================================ off the air (101-133)
S("apagada", at(101), "sala", [A("kenta", 0, -4, 0, "worried", faces=[(106, "nervous")], talk=False)],
  kidclose(0, -4), vfx=[TV(0, 3.2, "off", face=-1), LAMP_SHELF], sfx=[{"type": "click", "at": 0}])
S("meses", at(106), "sala", [], cam([0, 3.4, -9], [0.4, 3.8, 0], push=0.2),
  vfx=[TV(0, -9, "off", face=1), sign(["SIN", "POKÉMON"], (0, 3.4, -8.3), (4.4, 2.6), panel="#2a2e34", ink="#ffffff"), sign("4 MESES", (0, 7.4, -15.4), (5.6, 1.9), panel="#f4f2ee", ink="#c8261e"), LAMP_SHELF],
  sfx=[{"type": "clock_tick", "at": 0, "gain": -5}])
S("vuelve", at(109), "abril", [A("kenta", -2, -4, 15, "bigHappy", clips=[("cheerLoop", 5)]), A("hana", 2, -4, -15, "laugh", clips=[("armsUp", 8)])],
  med(0, -4, side=2, dist=12, ty=3.2, h=4.0), vfx=[sign(["ABRIL", "1998"], (0, 8, -14), (6, 3.6), panel="#e85a8a"), {"type": "particles", "kind": "leaves", "count": 140, "box": [30, 16, 20], "centre": [0, 8, -6], "color": "#f7b8d0"}],
  sound="whoosh", sfx=[{"type": "transition", "at": 0}, {"type": "crowd_cheer", "at": 6, "dur": "shot", "gain": -10}])
S("reglas", at(116), "oficina", [A("jefe", 0, -6, 0, "angryTalk", faces=[(119, "angryFrown")], talk=True)],
  med(0, -6, side=2.5, dist=12, ty=4.4, h=5.0), vfx=[sign(["REGLAS", "NUEVAS"], (0, 8.6, -15.4), (8, 4), panel="#1f2a48"),
                                                      props(dict(shape="box", pos=[0, 1.4, -3.2], size=[7, 2.8, 2.4], color="#5a3a26"))],
  sound="whoosh", sfx=[{"type": "transition", "at": 0}, {"type": "pop_c", "word": 121}])
S("limite", at(123), "oficina", [A("jefe", 0, -6, 0, "angryTalk", faces=[(127, "smug"), (131, "angryTalk")], clips=[("pointUp", 124)], talk=True)],
  close(0, -6), vfx=[sign(["LÍMITE DE", "PARPADEO"], (0, 10.2, -15.4), (6.4, 3.2), panel="#c8261e")], sfx=[{"type": "click", "word": 124}])

# ================================================================ the scapegoat (134-162)
S("castigado", at(134), "archivo", [A("kenta", 0, -5, 180, "worried", faces=[(141, "nervous")], talk=False)],
  cam([0, 5, -12], [2, 4.5, 6], push=0.2), vfx=[sign("???", (0, 7, -15.4), (6, 3), panel="#1a1e2a", ink="#9aa8c8")],
  sound="whoosh", sfx=[{"type": "transition", "at": 0}, {"type": "riser", "word": 144, "lead": 1.84}])
S("porygon", at(144), "archivo", [], cam([0, 6.4, -15], [1, 6.4, 1], push=0.2),
  vfx=[sign("PORYGON", (0, 7, -15.4), (8, 2.6), panel="#1f3fb0", ink="#e8ecff")], sound="hit", sfx=[{"type": "bell_pop", "at": 0}])
STAMP = {"type": "mover", "pos": [0, 7, -15.0], "items": [dict(shape="box", pos=[0, 0, 0], size=[9, 0.8, 0.2], color="#e8261e", glow=0.3, rotZ=-18)],
         "keys": [{"f": 0, "show": False, "scale": 3}, {"f": 9, "show": True, "scale": 3}, {"f": 13, "show": True, "scale": 1}]}
S("prohibido", at(149), "archivo", [A("kenta", 0, -6, 0, "hollowShock", faces=[(153, "worried")], talk=False)],
  cam([0, 5.6, -10], [1.5, 4.6, 6.5], push=0.15, shake=IMPACT(13)),
  vfx=[sign("PORYGON", (0, 7, -15.4), (8, 2.6), panel="#1f3fb0", ink="#e8ecff"), STAMP, sign("PROHIBIDO", (0, 10.2, -15.3), (6.4, 1.9), panel="#c8261e")],
  sfx=[{"type": "pop_c", "at": 13}])
S("pikachu", at(157), "archivo", [A("kenta", 0, -4, 0, "smug", faces=[(161, "deadpan")], talk=False, look=[-0.04, -0.02])],
  kidclose(0, -4, side=-1.2), vfx=[sign("¿PIKACHU?", (0, 6.6, -9), (4.6, 1.7), panel="#f2c230", ink="#1a1a1e")],
  sfx=[{"type": "whoosh_short", "at": 0}, {"type": "pop_b", "word": 162}])

# ================================================================ ending (163-190)
S("luces", at(163), "salaRB", [A("kenta", -1.8, -4, 6, "hollowShock", talk=False), A("hana", 1.6, -4, -6, "blank", talk=False)],
  cam([2, 3.4, -1], [-2, 4.4, 14], push=0.2), vfx=[TV(4.8, 2.0, "split", face=-1)], sfx=[{"type": "clock_tick", "at": 0, "gain": -5}])
S("final685", at(169), "calle", [], cam([0, 3, -12], [3, 4, 2], to=[6, 20, 24], push=0),
  vfx=[AMBULANCE(-4, -12, arrive=-1), AMBULANCE(8, -28, arrive=-1)], crowds=[crowd([-14, -46, 14, -18], 30, "water", 0, 8, mood="worried")],
  sound="hit", sfx=[{"type": "whoosh_air", "at": 0}])
S("envia", at(176), "salaDia", [A("kenta", 0, -4, 0, "bigHappy", faces=[(181, "happyArcs")], clips=[("wave", 176)], talk=True)],
  kidclose(0, -4, dist=7), vfx=[TV(5, -8, "cartoon", face=1), LAMP_SHELF], sound="whoosh", sfx=[{"type": "transition", "at": 0}])
S("culpas", at(184), "salaDia", [A("kenta", 0, -4, 0, "smug", faces=[(187, "neutralTalk"), (190, "smug")], clips=[("shrugOut", 185)], talk=True)],
  med(0, -4, side=0, dist=11, ty=3.6, h=4.2, push=0.12),
  vfx=[sign("PORYGON", (-2.9, 7.4, -10), (4.6, 1.6), panel="#1f3fb0"), sign("PIKACHU", (2.9, 7.4, -10), (4.6, 1.6), panel="#f2c230", ink="#1a1a1e"), LAMP_SHELF],
  sfx=[{"type": "pop_soft_in", "word": 187}, {"type": "pop_c", "word": 190}])

def walkers(seed): return [crowd([-9, -70, 9, -16], 26, "water", 0, seed, walk=0.6, bothWays=True), crowd([-9, -70, 9, -16], 18, "fire", 0, seed + 5, walk=0.6, bothWays=True)]
for k, sh in enumerate(shots):
    if sh["setParams"].get("place") in ("calle de noche", "ciudad al atardecer") and "crowds" not in sh: sh["crowds"] = walkers(k)

def angle(camk, deg, k=0.82):
    """the same subject from another side: rotate the camera about its target and move in"""
    t, p = camk["target"], camk["pos"]; a = math.radians(deg); dx, dz = p[0] - t[0], p[2] - t[2]
    return [t[0] + (dx * math.cos(a) - dz * math.sin(a)) * k, t[1] + (p[1] - t[1]) * 0.95, t[2] + (dx * math.sin(a) + dz * math.cos(a)) * k]
out, ends = [], [sh["cue"] for sh in shots[1:]] + [len(W)]
for k, (sh, end) in enumerate(zip(shots, ends)):
    dur = W[end - 1]["end"] - W[sh["cue"]]["t"]
    moving = any(v["type"] == "mover" for v in sh.get("vfx", [])) or any("path" in a or "to" in a for a in sh["actors"])
    if dur < 1.9 or moving or end - sh["cue"] < 4: out.append(sh); continue
    mid = W[sh["cue"]]["t"] + dur / 2   # cut on the word nearest the middle, preferring one after a comma
    cands = range(sh["cue"] + 2, end - 1)
    m = min(cands, key=lambda i: abs(W[i]["t"] - mid) - (0.4 if W[i - 1]["w"].endswith(",") else 0))
    b = json.loads(json.dumps(sh)); b["id"] = sh["id"] + "b"; b["cue"] = m
    k0 = sh["camera"]["keys"][-1]; t = k0["target"]; p0 = angle(k0, 22 if k % 2 else -22, 0.93 if any(v["type"] == "sign" for v in sh.get("vfx", [])) else 0.82)
    p1 = [p0[i] + (t[i] - p0[i]) * 0.08 for i in range(3)]; p1[0] += 1.2 if k % 2 else -1.2
    b["camera"] = {"fov": sh["camera"].get("fov", 47), "keys": [{"f": -1, "pos": p0, "target": [t[0] + (7 if k % 2 else -7), t[1], t[2]]},
                   {"f": 4, "pos": p0, "target": t, "ease": "easeOutCubic"}, {"u": 1, "pos": p1, "target": t, "ease": "linear"}]}
    b["sfx"] = [x for x in sh.get("sfx", []) if "word" in x and x["word"] >= m and "lead" not in x] + [{"type": "whoosh_short" if k % 2 else "whoosh_air", "at": 0, "gain": -4}]
    sh["sfx"] = [x for x in sh.get("sfx", []) if not ("word" in x and x["word"] >= m)]
    for key in ("sound",): b.pop(key, None)
    for a in b["actors"]: a["faces"] = [f for f in a["faces"] if "word" in f and f["word"] >= m] or [a["faces"][-1]]; a["faces"][0] = {"f": 0, "v": a["faces"][0]["v"]}
    out += [sh, b]
shots[:] = out
for k, sh in enumerate(shots): sh["id"] = f"{k + 1:02d}_" + sh["id"].split("_", 1)[1]

story = {"audio": "audio/porygon.wav", "names": ["Pokémon", "Pikachu", "Porygon", "Japón", "TV", "Tokyo"], "sfx": [], "endHoldFrames": 32, "shots": shots}
json.dump(story, open(os.path.join(HERE, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(shots), "shots")
