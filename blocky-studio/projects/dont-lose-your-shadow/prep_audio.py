import json, os, subprocess, wave
import numpy as np, imageio_ffmpeg

PROJ = r"c:\Users\emil-\Downloads\Skill Roblox v3\blocky-studio\projects\dont-lose-your-shadow"
MP3 = os.path.join(PROJ, "audio", "narration_raw.mp3")
META = os.path.join(PROJ, "audio", "tts_boundaries.json")
WAV_OUT = os.path.join(PROJ, "audio", "narration.wav")
WORDS_OUT = os.path.join(PROJ, "words.json")
SR = 48000

# Decode MP3 to 48kHz mono float32
raw = subprocess.run(
    [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", MP3, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
    capture_output=True, check=True
).stdout
samples = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
bounds = json.load(open(META, encoding="utf-8"))

# Tighten long pauses (> 0.28s) down to 0.20s so the Shorts pacing feels fast & punchy!
MAX_GAP = 0.28
TARGET_GAP = 0.18
chunks = []
new_words = []
cursor_in = 0
cursor_out = 0.0

for i, b in enumerate(bounds):
    s_in = int(b["start"] * SR)
    e_in = int(b["end"] * SR)
    prev_end_in = int(bounds[i - 1]["end"] * SR) if i > 0 else 0
    gap = (s_in - prev_end_in) / SR
    if i > 0 and gap > MAX_GAP:
        # Keep half of target gap at end of previous word and half before current word
        keep_pre = int((TARGET_GAP * 0.5) * SR)
        keep_post = int((TARGET_GAP * 0.5) * SR)
        # Take tiny tail after prev_end_in + tiny lead before s_in with smooth 10ms crossfade
        fade = int(0.01 * SR)
        a = samples[cursor_in : prev_end_in + keep_pre].copy()
        c = samples[s_in - keep_post : e_in].copy()
        if len(a) > fade:
            a[-fade:] *= np.linspace(1, 0, fade)
        if len(c) > fade:
            c[:fade] *= np.linspace(0, 1, fade)
        chunks.append(a)
        cursor_out += len(a) / SR
        w_start = cursor_out + (keep_post / SR)
        chunks.append(c)
        cursor_out += len(c) / SR
        w_end = cursor_out
        cursor_in = e_in
    else:
        seg = samples[cursor_in : e_in]
        lead = (s_in - cursor_in) / SR
        chunks.append(seg)
        w_start = cursor_out + lead
        cursor_out += len(seg) / SR
        w_end = cursor_out
        cursor_in = e_in
    new_words.append({"word": b["word"], "start": round(w_start, 3), "end": round(w_end, 3)})

# Append final 0.12s tail after last word
tail = samples[cursor_in : min(len(samples), cursor_in + int(0.12 * SR))]
chunks.append(tail)
out_audio = np.concatenate(chunks)
speech_end = round(len(out_audio) / SR, 3)

with wave.open(WAV_OUT, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(np.clip(out_audio * 32767, -32768, 32767).astype(np.int16).tobytes())

json.dump({"speech_end": speech_end, "words": new_words}, open(WORDS_OUT, "w", encoding="utf-8"), indent=2)
print(f"Tightened WAV: {speech_end:.2f}s ({len(new_words)} words, {len(new_words)/(speech_end/60):.0f} wpm) -> {WAV_OUT}")

# Print sentence-level timing table so we can choreograph EVERY Blender camera cut and animation beat!
script_lines = [l.strip() for l in open(os.path.join(PROJ, "script.txt"), encoding="utf-8") if l.strip()]
import re
def wclean(s): return re.findall(r"[\w']+", s.lower())
wi = 0
print("\n=== SENTENCE TIMING TABLE ===")
for li, line in enumerate(script_lines):
    lw = wclean(line)
    # Match count of words
    start_t = new_words[wi]["start"] if wi < len(new_words) else speech_end
    # Advance wi by matching words loosely
    matched = 0
    while wi < len(new_words) and matched < len(lw):
        wi += 1
        matched += 1
    end_t = new_words[wi - 1]["end"] if wi > 0 else speech_end
    print(f"L{li+1:02d} [{start_t:6.2f}s - {end_t:6.2f}s] (F{int(start_t*30):4d}-F{int(end_t*30):4d}) | {line}")
