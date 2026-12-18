import os, shutil, subprocess

PROJ = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(PROJ, "..", ".."))
ROOT = os.path.abspath(os.path.join(STUDIO, ".."))

RAW_VID   = os.path.join(PROJ, "render_raw.mp4")
AUDIO     = os.path.join(PROJ, "audio", "final_mix.wav")
ASS       = os.path.join(PROJ, "captions.ass")
FONTS     = os.path.join(STUDIO, "public", "fonts")
FINAL_MP4 = os.path.join(ROOT, "dont_lose_your_shadow.mp4")
OUT_COPY  = os.path.join(STUDIO, "out", "dont-lose-your-shadow.mp4")
os.makedirs(os.path.dirname(OUT_COPY), exist_ok=True)

ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise RuntimeError("ffmpeg not found on PATH")

def esc_filter(p):
    return p.replace("\\", "/").replace(":", "\\:")

vf = f"ass='{esc_filter(ASS)}':fontsdir='{esc_filter(FONTS)}'"
cmd = [
    ffmpeg, "-y",
    "-i", RAW_VID,
    "-i", AUDIO,
    "-vf", vf,
    "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-shortest",
    "-movflags", "+faststart",
    FINAL_MP4,
]
print("Running FFmpeg mux...")
subprocess.run(cmd, check=True)
shutil.copy2(FINAL_MP4, OUT_COPY)
sz_mb = os.path.getsize(FINAL_MP4) / (1024 * 1024)
print(f"SUCCESS: {FINAL_MP4} ({sz_mb:.2f} MB)")

# Extract 9 burned-caption verification frames into previews/final_verify_v4.png using FFmpeg tile filter!
verify_path = os.path.join(PROJ, "previews", "final_verify_v4.png")
select_expr = "+".join([f"eq(n\\,{f})" for f in (45, 340, 483, 662, 1033, 1432, 2015, 2865, 3462)])
vf_tile = f"select='{select_expr}',scale=360:640,tile=3x3"
subprocess.run([
    ffmpeg, "-y", "-i", FINAL_MP4,
    "-vf", vf_tile, "-frames:v", "1", "-fps_mode", "vfr", "-update", "1",
    verify_path
], check=True)
print("Wrote burned-caption verification sheet:", verify_path)
