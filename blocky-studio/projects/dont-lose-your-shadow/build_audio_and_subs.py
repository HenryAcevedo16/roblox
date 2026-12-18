import json, os, subprocess, sys

ROOT = r"c:\Users\emil-\Downloads\Skill Roblox v3"
STUDIO = os.path.join(ROOT, "blocky-studio")
PROJ = os.path.join(STUDIO, "projects", "dont-lose-your-shadow")
WORDS_PATH = os.path.join(PROJ, "words.json")
NARR_WAV = os.path.join(PROJ, "audio", "narration.wav")
SOUNDS_JSON = os.path.join(PROJ, "sounds.json")
MIX_WAV = os.path.join(PROJ, "audio", "final_mix.wav")
ASS_OUT = os.path.join(PROJ, "captions.ass")
SFX_DIR = os.path.join(STUDIO, "sfx")

data = json.load(open(WORDS_PATH, encoding="utf-8"))
words = data["words"]
speech_end = data["speech_end"]

# Build rich, reference-style SFX timeline synced to exact story timestamps!
sounds = [
    # Act 1: Town rule & funny examples
    {"t": 0.05, "type": "pop_soft_in", "gain": -2},
    {"t": 1.15, "type": "clock_tick", "gain": -5},              # "every night at nine"
    {"t": 3.75, "type": "whoosh_quick", "gain": -2},            # cut to Collectors
    {"t": 5.50, "type": "pop_b", "gain": -2},                   # "seal it in a jar"
    {"t": 7.85, "type": "whoosh_short", "gain": -3},            # "Without a shadow"
    {"t": 9.55, "type": "transition", "gain": -2},              # cut to Grocery sidewalk (Old Pete)
    {"t": 11.20, "type": "bell_pop", "gain": -3},               # Pete floating on kite string
    {"t": 13.45, "type": "whoosh_quick", "gain": -3},           # Neighbor Owen
    {"t": 15.60, "type": "pop", "gain": -1},                    # Owen floats up on sneeze!
    {"t": 16.75, "type": "riser", "gain": -3},                  # building to "Never step into total darkness"
    {"t": 18.00, "type": "hit", "gain": 0},                     # "Never step into total darkness"
    {"t": 21.50, "type": "whoosh_quick", "gain": -3},           # shadow peels off
    {"t": 22.95, "type": "pop_c", "gain": -2},                  # "But here's the weird part"
    {"t": 25.00, "type": "click", "gain": -1},                  # jar cracks
    {"t": 26.55, "type": "whoosh_air", "gain": -3},             # shoots toward warm light
    # Narrator Toby, School & Grandpa
    {"t": 28.45, "type": "transition", "gain": -2},             # cut to Toby
    {"t": 30.50, "type": "pop_soft_in", "gain": -2},            # brass flashlight
    {"t": 33.40, "type": "click", "gain": -1},                  # weak bulb flickers
    {"t": 35.25, "type": "whoosh_quick", "gain": -2},           # cut to School Hallway (Trent)
    {"t": 37.40, "type": "pop_b", "gain": -3},                  # "Nightlight"
    {"t": 39.95, "type": "transition", "gain": -2},             # cut to Grandpa's porch
    # Act 2: THE BLACKOUT & DISASTER
    {"t": 44.50, "type": "riser_burst", "gain": -1},            # leads into "Boom!" at 47.66
    {"t": 45.65, "type": "whoosh_short", "gain": -2},           # "Then came the Friday"
    {"t": 47.60, "type": "thunder", "gain": 1},                 # "Boom!" power grid dies!
    {"t": 47.65, "type": "hit", "gain": 2},
    {"t": 48.20, "type": "click", "gain": 0},                   # streetlights snap off
    {"t": 49.60, "type": "riser_fear", "gain": -2},             # dread builds as Collectors arrive
    {"t": 52.80, "type": "crowd_panic", "dur": 19.5, "gain": -2}, # town panic layer during blackout
    {"t": 53.75, "type": "click", "gain": -1},                  # Clink
    {"t": 54.08, "type": "click", "gain": -1},                  # clink
    {"t": 54.42, "type": "click", "gain": -1},                  # clink
    {"t": 57.35, "type": "whoosh_quick", "gain": -2},           # Mayor's flares
    {"t": 57.80, "type": "fire", "dur": 2.4, "gain": -1},       # road flares burning
    {"t": 59.40, "type": "whoosh_air", "gain": -1},             # wind kills flares
    {"t": 60.75, "type": "transition", "gain": -2},             # Fire truck cut
    {"t": 64.20, "type": "pop", "gain": 1},                     # bulbs popped!
    {"t": 64.35, "type": "hiss", "gain": -3},
    {"t": 65.20, "type": "pop_soft_in", "gain": -2},            # Trent's phone screen
    {"t": 67.85, "type": "click", "gain": 0},                   # Zero! phone dies
    {"t": 68.30, "type": "whoosh_air", "gain": -1},             # shadow tears off, Trent floats up!
    # Act 3: REFRAME & CLIMAX
    {"t": 72.55, "type": "whoosh_quick", "gain": -3},           # Toby looks inside jars
    {"t": 78.45, "type": "bell_pop", "gain": -2},               # "That's when I understood"
    {"t": 85.70, "type": "whoosh_short", "gain": -2},           # Toby steps into street
    {"t": 88.95, "type": "click", "gain": 2},                   # "Click."
    {"t": 89.60, "type": "hit", "gain": 0},                     # Collectors turn toward Toby
    {"t": 93.65, "type": "pop_b", "gain": 0},                   # Smack
    {"t": 93.98, "type": "pop_b", "gain": 1},                   # smack
    {"t": 94.32, "type": "pop_b", "gain": 2},                   # smack!
    {"t": 94.68, "type": "riser_burst", "gain": 0},             # warm yellow beam + jars shaking -> Crack!
    {"t": 97.88, "type": "thunder", "gain": 1},                 # "Crack!" jars shatter!
    {"t": 97.92, "type": "hit", "gain": 2},
    {"t": 98.40, "type": "splash", "gain": -2},                 # shadows pour like ink
    {"t": 101.50, "type": "whoosh_air", "gain": -1},            # shadows snap back to shoes
    {"t": 104.60, "type": "pop_soft", "gain": -1},              # Trent drops onto curb
    {"t": 106.80, "type": "crowd_cheer", "dur": 4.5, "gain": -3}, # relieved crowd!
    # Act 4: Coda
    {"t": 109.40, "type": "transition", "gain": -2},            # sunny morning coda
    {"t": 112.80, "type": "bell_pop", "gain": -2},              # Nobody called me Nightlight again
    {"t": 114.60, "type": "camera_shutter", "gain": -2},        # final punchline beat (Old Pete kite string!)
]
json.dump(sounds, open(SOUNDS_JSON, "w", encoding="utf-8"), indent=2)

# Run mix_audio.py
subprocess.run([
    sys.executable,
    os.path.join(STUDIO, "scripts", "mix_audio.py"),
    NARR_WAV, WORDS_PATH, MIX_WAV,
    "--sounds", SOUNDS_JSON,
    "--sfx-dir", SFX_DIR,
    "--music-db", "-31",
], check=True)

# Generate ASS subtitles: 2-3 word chunks, active word highlighted in bright yellow (#FFE600 -> &H00E6FF in ASS BGR!)
# Positioned at 66% height (MarginV = 34% of 1280 = 435 px from bottom) so faces stay completely clear!
def fmt_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

# Group words into punchy 2-3 word display chunks (splitting on punctuation or >16 chars)
chunks = []
cur = []
cur_len = 0
for w in words:
    txt = w["word"]
    if cur and (len(cur) >= 3 or (len(cur) >= 2 and cur_len + len(txt) > 14)):
        chunks.append(cur)
        cur = []
        cur_len = 0
    cur.append(w)
    cur_len += len(txt) + 1
    if txt.endswith((".", "!", "?", ",")):
        chunks.append(cur)
        cur = []
        cur_len = 0
if cur:
    chunks.append(cur)

ass_header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Poppins,56,&H00FFFFFF,&H0000E6FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,3,2,36,36,410,1
Style: Title,Poppins,68,&H0000E6FF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,7,4,8,36,36,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

events = []
# Opening title card overlay for the first 2.4s (like reference video 1 "Don't Breathe"!)
events.append(f"Dialogue: 1,{fmt_ass_time(0.05)},{fmt_ass_time(2.45)},Title,,0,0,0,,DON'T LOSE\\NYOUR SHADOW")

for ci, ch in enumerate(chunks):
    next_chunk_start = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else speech_end
    for wi, w in enumerate(ch):
        t0 = w["start"]
        t1 = ch[wi + 1]["start"] if wi + 1 < len(ch) else min(w["end"] + 0.16, next_chunk_start)
        if t1 <= t0:
            t1 = t0 + 0.08
        parts = []
        for j, item in enumerate(ch):
            clean = item["word"].upper().replace("{", "").replace("}", "")
            if j == wi:
                # Active word: bright yellow (&H0000E6FF in BGR) + slight pop scale
                parts.append(r"{\c&H0000E6FF&\fscx110\fscy110}" + clean + r"{\c&H00FFFFFF&\fscx100\fscy100}")
            else:
                parts.append(clean)
        line = " ".join(parts)
        events.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},Default,,0,0,0,,{line}")

with open(ASS_OUT, "w", encoding="utf-8") as f:
    f.write(ass_header + "\n".join(events) + "\n")

print(f"Wrote {ASS_OUT} ({len(chunks)} caption chunks, {len(events)} dialogue events)")
