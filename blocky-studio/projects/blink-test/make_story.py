"""Writes story.json for the 15-20 s test "The TVs Blink At Midnight", in the style of reference B
(9:16, tight low close-ups, lens zooms, jump cuts, inserts, saturated colour). No real flashing: screens hold one colour.
usage: .venv/Scripts/python projects/blink-test/make_story.py   (run from the studio folder)"""
import json, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))["words"]
fr = lambda i: round(W[i]["t"] * 30)
shots, CUE = [], [0]
L = lambda w: fr(w) - fr(CUE[0])

# ---------------------------------------------------------------- colour: B is saturated and contrasty
def POST(exposure=1.05, sat=1.35, gain=(1.05, 1.0, 0.94), contrast=1.12):
    return {"toneMapping": "none", "exposure": exposure, "bloom": {"strength": 0.16, "radius": 0.5, "threshold": 1.02}, "ao": {"radius": 1.3, "intensity": 1.0},
            "grade": {"saturation": sat, "contrast": contrast, "lift": [0, 0, 0], "gain": list(gain), "gamma": 1, "vignette": 0.12}}
SKY = {"top": "#2f7ae8", "horizon": "#a8d4ff", "gradientHeight": 0.5, "haze": "#d8ecff", "hazeHeight": 0.05, "cloudLight": "#ffffff", "cloudDark": "#b8c8e8", "cloudCover": 0.4, "cloudScale": 1.2, "cloudSeed": 3}
DAY = {"sky": SKY, "fog": {"color": "#cfe2ff", "density": 0.003}, "post": POST(),
       "lights": {"hemi": {"sky": "#e8f0ff", "ground": "#8aa070", "intensity": 1.2}, "key": {"color": "#fff4e0", "intensity": 3.2, "from": [0.5, 0.65, 0.65], "shadow": True}}}
NIGHT = {"post": POST(1.1, 1.3, (0.95, 1.0, 1.08)), "fog": {"color": "#1a2450", "density": 0.006},
         "lights": {"hemi": {"sky": "#6a80d8", "ground": "#2a2a48", "intensity": 1.5}, "key": {"color": "#c8d8ff", "intensity": 2.6, "from": [0.4, 0.6, 0.8], "shadow": True}}}
ROOM_N = {"post": POST(1.06, 1.3, (1.02, 1.0, 1.0)),  # warm lamp-lit room: a cool key turned the yellow sweater olive
          "lights": {"hemi": {"sky": "#e8e4ff", "ground": "#7a5a48", "intensity": 1.7}, "key": {"color": "#fff0dc", "intensity": 2.4, "from": [0.3, 0.6, 0.8], "shadow": True}}}
ROOM_D = {"post": POST(),
          "lights": {"hemi": {"sky": "#fff0e0", "ground": "#9a7a5a", "intensity": 1.9}, "key": {"color": "#fff0d8", "intensity": 2.2, "from": [0.5, 0.75, 0.7], "shadow": True}}}

ROOM = {"place": "living room", "ground": {"color": "#8a6a4a", "bumps": 0.2},
        "room": {"color": "#9ad0e8", "color2": "#7ab8d8", "trim": "#f4f0e8", "height": 16, "width": 40, "depth": 16, "windows": 2, "windowColor": "#1a2860",
                 "wallpaper": "stripes", "wainscot": 3.6, "floor": "wood", "floorColor": "#b8783a"},
        "scenery": [{"kind": "shelf", "at": [[-14, -14.5]], "color": "#a8683a"}, {"kind": "plant", "at": [[16, -12], [-17.5, -8]]}]}
ROOM_DAY = json.loads(json.dumps(ROOM)); ROOM_DAY["room"]["windowColor"] = "#bfe6ff"
TOWN = {"place": "town street", "ground": {"color": "#6aa84a", "color2": "#4e8a38", "bumps": 0.5},
        "scenery": [{"kind": "house", "count": 7, "area": [-40, -70, 40, -24], "color": "#f2d8b0", "color2": "#c84a3a"},
                    {"kind": "tree", "count": 6, "area": [-38, -40, 38, -16], "color": "#3fae4a"},
                    {"kind": "mountain", "count": 4, "area": [-160, -320, 160, -260], "color": "#3f9a5a", "color2": "#e8f4ff"},
                    {"kind": "lamp", "at": [[-8, -8], [9, -18]]}, {"kind": "pole", "at": [[-11, -14], [12, -30]]}]}
TOWN_N = json.loads(json.dumps(TOWN)); TOWN_N["place"] = "town at night"
SCENES = {
    "room":  dict(set="stage", setParams=ROOM, look="INTERIOR_NEUTRAL", lookOverrides=ROOM_N, shadow={"focus": [0, 2, -6], "extent": 26}),
    "roomD": dict(set="stage", setParams=ROOM_DAY, look="INTERIOR_NEUTRAL", lookOverrides=ROOM_D, shadow={"focus": [0, 2, -6], "extent": 26}),
    "town":  dict(set="stage", setParams=TOWN, look="DAY_BLUE", lookOverrides=DAY, shadow={"focus": [0, 0, -8], "extent": 40}),
    "night": dict(set="stage", setParams=TOWN_N, look="NIGHT_COOL", lookOverrides=NIGHT, shadow={"focus": [0, 0, -10], "extent": 44}),
}

# ---------------------------------------------------------------- props
def props(*items): return {"type": "props", "items": [dict(i) for i in items]}
def TV(x, z, y=0.0, screen="#7ac8f0", glow=1.1, face=1):
    s = z + 0.56 * face
    return props(dict(shape="box", pos=[x, 0.8 + y, z], size=[6.4, 1.6, 2.4], color="#8a5a32"), dict(shape="box", pos=[x, 3.4 + y, z], size=[5.4, 3.6, 1.0], color="#24242c"),
                 dict(shape="cyl", pos=[x - 1.2, 5.9 + y, z], size=[0.06, 2.0], color="#c8c8d0", rotZ=25), dict(shape="cyl", pos=[x + 1.2, 5.9 + y, z], size=[0.06, 2.0], color="#c8c8d0", rotZ=-25),
                 dict(shape="box", pos=[x, 3.4 + y, s], size=[4.6, 2.9, 0.1], color=screen, glow=glow))
CLOCK = lambda x, y, z, r=2.2: props(dict(shape="cyl", pos=[x, y, z], size=[r, 0.3], color="#f4f2e8", rotX=90), dict(shape="cyl", pos=[x, y, z - 0.1], size=[r + 0.25, 0.25], color="#3a2a20", rotX=90),
                                     dict(shape="box", pos=[x, y + r * 0.42, z + 0.2], size=[0.18, r * 0.85, 0.1], color="#141414"), dict(shape="box", pos=[x + 0.05, y + r * 0.3, z + 0.25], size=[0.14, r * 0.6, 0.1], color="#141414", rotZ=-8))
def DOG(x, z, yaw=0):
    c = "#d89a48"; s, k = math.sin(math.radians(yaw)), math.cos(math.radians(yaw)); P = lambda dx, y, dz: [x + dx * k + dz * s, y, z - dx * s + dz * k]
    return props(dict(shape="box", pos=P(0, 1.4, 0), size=[1.4, 1.2, 2.6], color=c, rotY=yaw), dict(shape="box", pos=P(0, 2.3, 1.5), size=[1.3, 1.2, 1.2], color=c, rotY=yaw),
                 dict(shape="box", pos=P(0, 2.0, 2.2), size=[0.7, 0.5, 0.5], color="#f2e0c0", rotY=yaw), dict(shape="box", pos=P(0, 2.15, 2.47), size=[0.3, 0.22, 0.1], color="#141414", rotY=yaw),
                 dict(shape="box", pos=P(-0.45, 3.05, 1.5), size=[0.35, 0.5, 0.3], color="#a86a30", rotY=yaw), dict(shape="box", pos=P(0.45, 3.05, 1.5), size=[0.35, 0.5, 0.3], color="#a86a30", rotY=yaw),
                 dict(shape="box", pos=P(-0.3, 2.5, 2.11), size=[0.32, 0.07, 0.05], color="#141414", rotY=yaw), dict(shape="box", pos=P(0.3, 2.5, 2.11), size=[0.32, 0.07, 0.05], color="#141414", rotY=yaw),   # eyes shut
                 *[dict(shape="box", pos=P(dx, 0.45, dz), size=[0.4, 0.9, 0.4], color=c, rotY=yaw) for dx in (-0.45, 0.45) for dz in (-0.9, 0.9)],
                 dict(shape="box", pos=P(0, 1.9, -1.5), size=[0.25, 0.25, 0.9], color=c, rotX=-35, rotY=yaw))
BUNTING = props(*[dict(shape="box", pos=[-14 + i * 1.6, 9.2 - 0.6 * math.sin(i / 17 * math.pi), -12], size=[0.9, 0.9, 0.05], color=["#e8402e", "#f2c230", "#2fb59a", "#3a7ae8", "#c84ad8"][i % 5], rotZ=45) for i in range(18)])
ROOM_DRESS = [dict(shape="box", pos=[0, 0.04, -5], size=[16, 0.08, 10], color="#d84a3a"), dict(shape="box", pos=[0, 0.06, -5], size=[13, 0.08, 7.5], color="#f2c230"),
              dict(shape="box", pos=[-9, 1.0, -12.5], size=[8, 2.0, 3.0], color="#3a7ae8"), dict(shape="box", pos=[-9, 2.6, -13.7], size=[8, 3.0, 0.8], color="#2f5fc4"),
              dict(shape="box", pos=[6, 10, -15.7], size=[3.2, 3.2, 0.1], color="#f2c230"), dict(shape="box", pos=[6, 10, -15.6], size=[2.4, 2.4, 0.1], color="#3a7ae8"),
              dict(shape="box", pos=[-3, 11, -15.7], size=[2.4, 1.8, 0.1], color="#e8402e"), dict(shape="box", pos=[-3, 11, -15.6], size=[1.9, 1.3, 0.1], color="#fbf3dc")]
FACADE = lambda col="#3a6aff", lit=1.3: props(dict(shape="box", pos=[0, 9, -24], size=[24, 18, 4], color="#c8a078"), dict(shape="box", pos=[0, 18.6, -24], size=[26, 1.4, 5], color="#a83a2e"),
                                               *[dict(shape="box", pos=[-8 + c * 4, 3.5 + r * 4.4, -21.9], size=[2.4, 2.6, 0.1], color=col, glow=lit) for r in range(3) for c in range(5)])

# ---------------------------------------------------------------- actors and cameras
TALKERS = {"neutralTalk"}
def A(ch, x, z, yaw=0, face="neutralTalk", faces=(), clips=(), **kw):
    a = {"character": ch, "pos": [x, z], "yaw": yaw, "faces": [{"f": 0, "v": face}] + [{"word": w, "v": v} if w >= 0 else {"f": -w, "v": v} for w, v in faces]}
    if clips: a["clips"] = [({"clip": c, "word": w} if w >= 0 else {"clip": c, "at": w}) for c, w in clips]
    a.update(kw); return a
def cam(target, pos, fov0=47, fov1=40, drift=0.6, to=None, ease="linear", keys=None):
    """B's steady lens zoom: the camera barely moves, the lens closes in"""
    p1 = list(to) if to else [pos[0] + drift, pos[1], pos[2]]
    return {"fov": fov0, "keys": keys or [{"u": 0, "pos": list(pos), "target": list(target), "fov": fov0}, {"u": 1, "pos": p1, "target": list(target), "fov": fov1, "ease": ease}]}
def punch(target, pos, at, fov0=44, fov1=32):
    """punch-in on a word: hold, then the lens snaps in over 3 frames"""
    return {"fov": fov0, "keys": [{"f": 0, "pos": list(pos), "target": list(target), "fov": fov0}, {"f": max(1, at), "pos": list(pos), "target": list(target), "fov": fov0},
                                  {"f": max(1, at) + 3, "pos": list(pos), "target": list(target), "fov": fov1, "ease": "easeOutCubic"}, {"u": 1, "pos": list(pos), "target": list(target), "fov": fov1 - 2}]}
# tight, slightly low close-ups that keep the face in the top 40 % of a 9:16 frame (caption at 66 %)
def kidCU(x, z, side=0.8, dist=4.6, k=1.0): return ([x, 3.55, z], [x + side, 3.05, z + dist * k])
def adultCU(x, z, side=0.9, dist=5.8, k=1.0): return ([x, 4.5, z], [x + side, 3.9, z + dist * k])

def S(id, cue, scene, actors, camera, vfx=(), crowds=(), sound=None, sfx=(), **over):
    s = {"id": f"{len(shots) + 1:02d}_{id}", "cue": cue, **json.loads(json.dumps(SCENES[scene])), "actors": actors, "camera": camera}
    v = list(vfx) + ([props(*ROOM_DRESS)] if scene in ("room", "roomD") else []) + ([BUNTING] if scene == "town" else [])
    if v: s["vfx"] = v
    if crowds: s["crowds"] = list(crowds)
    if sound: s["sound"] = sound
    if sfx: s["sfx"] = [dict(x) for x in sfx]
    s.update(over); shots.append(s)
def at(c): CUE[0] = c; return c
def crowd(area, n, pal="water", facing=0, seed=1, **kw): return {"palette": pal, "count": n, "area": list(area), "facing": facing, "cheer": 0, "seed": seed, **kw}

# ================================================================ the story
S("tv", at(0), "room", [], cam([0, 3.8, -9], [0.3, 3.9, -1.8], 47, 40), vfx=[TV(0, -9), CLOCK(5.2, 8.2, -15.6, 1.6)],
  sfx=[{"type": "pop_soft_in", "at": 0}, {"type": "clock_tick", "at": 0, "gain": -6}])
S("street", at(3), "night", [], cam([0, 8, -24], [3, 5, 8], 30, 47, ease="easeOutQuad"), vfx=[FACADE()],
  crowds=[crowd([-12, -18, 12, -6], 14, "water", 0, 3)], sound="whoosh", sfx=[{"type": "bell_pop", "word": 5}])
S("eyes", at(8), "night", [A("mom", -1.5, -6, 15, "eyesShut"), A("dad", 1.5, -6.4, -15, "eyesClosedTalk")],
  cam([0, 4.4, -6], [0.5, 3.9, 6.5], 47, 41), vfx=[FACADE()], crowds=[crowd([-12, -20, 12, -10], 18, "water", 0, 4)])
S("moms", at(16), "night", [A("mom", 0, -6, 0, "eyesShut")], punch(*adultCU(0, -6), 2, 46, 38), vfx=[FACADE()], sfx=[{"type": "pop_c", "at": 0}])
S("dads", at(17), "night", [A("dad", 0, -6, 0, "eyesShut")], punch(*adultCU(0, -6, side=-0.9), 2, 46, 38), vfx=[FACADE()], sfx=[{"type": "pop_b", "at": 0}])
S("dog", at(18), "night", [], cam([0, 2.0, -5], [0.6, 1.6, 0.8], 44, 36), vfx=[DOG(0, -6, 0), FACADE()], sfx=[{"type": "pop_soft", "word": 19}])
S("me", at(20), "room", [A("flicker", 0, -4, 0, "blank", faces=[(22, "bigHappy")], look=[0, -0.02])],
  cam(*kidCU(0, -4, k=1.15), 47, 40), vfx=[TV(5.5, 1.5, face=-1)], sound="whoosh")
# blinking: the face alternates open and shut every few frames (one frame of each is a blink, not a flash)
blinks = [{"f": f, "v": v} for f, v in ((0, "neutralTalk"), (5, "eyesShut"), (8, "neutralTalk"), (14, "eyesShut"), (17, "neutralTalk"), (24, "eyesShut"), (27, "smug"))]
S("blink", at(23), "town", [A("flicker", 0, -4, 0, "neutralTalk", blink=False, talk=True)], cam(*kidCU(0, -4, side=-0.6, k=0.9), 44, 38))
shots[-1]["actors"][0]["faces"] = blinks
S("name", at(28), "town", [A("flicker", 0, -4, 0, "deadpan", talk=False), A("mom", -3.4, -7, 20, "laugh", talk=False, clips=[("pointUp", 29)]), A("dad", 3.6, -7.5, -25, "laugh", talk=False, clips=[("armsUp", 30)])],
  cam([0, 4.2, -5.5], [0.8, 3.6, 7.5], 47, 41), sfx=[{"type": "pop_b", "word": 31}])
S("midnight", at(32), "room", [], cam([0, 8.2, -15.6], [0.3, 8.0, -7.5], 44, 36), vfx=[CLOCK(0, 8.2, -15.6, 2.4)], sound="whoosh",
  sfx=[{"type": "transition", "at": 0}, {"type": "riser", "word": 39, "lead": 1.84}])
S("stare", at(35), "night", [A("mom", -3.2, -8, 15, "blank"), A("dad", 3.2, -8, -15, "blank"), A("flicker", 0, -6.5, 0, "worried")],
  cam([0, 4.0, -7.5], [0.6, 3.8, 4.5], 47, 40), vfx=[FACADE()])
S("red", at(39), "room", [], punch([0, 3.4, -9], [0, 3.6, -1.5], 2, 46, 36), vfx=[TV(0, -9, screen="#e83a32", glow=0.9)], sound="hit")
S("blue", at(40), "room", [], punch([0, 3.4, -9], [0.8, 3.0, -2.5], 2, 44, 34), vfx=[TV(0, -9, screen="#2f6ae8", glow=0.9)], sound="hit")
S("froze", at(41), "night", [], cam([0, 3.4, -12], [4, 6, 12], 40, 47, ease="easeOutQuad"), vfx=[FACADE("#2f6ae8", 0.9)],
  crowds=[crowd([-12, -22, 12, -4], 34, "water", 0, 7, mood="stunned")], sfx=[{"type": "crowd_panic", "at": 0, "dur": "shot", "gain": -10}])
S("back", at(43), "room", [A("flicker", 0, -4, 0, "angryFrown", faces=[(45, "grittedAngry")], talk=False)], cam(*kidCU(0, -4, k=1.0), 46, 40), vfx=[TV(5.5, 1.5, screen="#2f6ae8", glow=0.6, face=-1)])
S("once", at(47), "room", [A("flicker", 0, -4, 0, "eyesClosedTalk", talk=False, blink=False)], punch(*kidCU(0, -4, side=0.5, k=0.95), 1, 44, 38), sfx=[{"type": "click", "at": 1}])
S("twice", at(48), "room", [A("flicker", 0, -4, 0, "eyesClosedTalk", talk=False, blink=False)], punch(*kidCU(0, -4, side=-0.5, k=0.85), 1, 40, 34), sfx=[{"type": "click", "at": 1}])
S("dark", at(49), "night", [], cam([0, 8, -24], [2, 6, 6], 34, 47, ease="easeOutQuad"), vfx=[FACADE("#1a1e2a", 0)],
  crowds=[crowd([-12, -20, 12, -6], 30, "water", 0, 8, mood="cheer")], sound="hit", sfx=[{"type": "crowd_cheer", "word": 51, "dur": "shot", "gain": -6}])
S("first", at(53), "roomD", [A("flicker", 0.3, -4, 10, "smug", faces=[(56, "bigHappy")], talk=True)],
  cam([1.0, 3.6, -5], [1.4, 3.3, 5.0], 47, 41), vfx=[TV(4.0, -7.5, screen="#2fb59a", glow=0.8)], sound="whoosh", sfx=[{"type": "pop_soft_in", "word": 56}])

story = {"audio": "audio/blink-test.wav", "names": ["Flicker", "TV", "TVs"], "sfx": [], "endHoldFrames": 32, "shots": shots}
json.dump(story, open(os.path.join(HERE, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(shots), "shots")
