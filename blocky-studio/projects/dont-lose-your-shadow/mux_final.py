import os, subprocess, cv2, numpy as np, imageio_ffmpeg

ROOT = r"c:\Users\emil-\Downloads\Skill Roblox v3"
STUDIO = os.path.join(ROOT, "blocky-studio")
PROJ = os.path.join(STUDIO, "projects", "dont-lose-your-shadow")
RAW_VID = os.path.join(PROJ, "render_raw.mp4")
AUDIO   = os.path.join(PROJ, "audio", "final_mix.wav")
ASS     = os.path.join(PROJ, "captions.ass")
FONTS   = os.path.join(STUDIO, "public", "fonts")
FINAL_MP4 = os.path.join(ROOT, "dont_lose_your_shadow.mp4")
OUT_COPY  = os.path.join(STUDIO, "out", "dont-lose-your-shadow.mp4")
os.makedirs(os.path.dirname(OUT_COPY), exist_ok=True)

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
# Escape Windows paths for ffmpeg libass filter: forward slashes + escaped colon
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
    "-movflags", "+faststart",
    FINAL_MP4,
]
print("Running FFmpeg mux...")
subprocess.run(cmd, check=True)

# Copy to blocky-studio/out as well
import shutil
shutil.copy2(FINAL_MP4, OUT_COPY)
sz_mb = os.path.getsize(FINAL_MP4) / (1024 * 1024)
print(f"SUCCESS: {FINAL_MP4} ({sz_mb:.2f} MB)")

# Verify final video by extracting 9 frames WITH BURNED CAPTIONS into final_verify.png!
cap = cv2.VideoCapture(FINAL_MP4)
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print(f"Final MP4 stats: {w}x{h} @ {fps:.2f} fps, {total} frames ({total/fps:.2f}s)")

sample_frames = [35, 360, 480, 1110, 1260, 1680, 2130, 2865, 3440]
imgs = []
for f in sample_frames:
    cap.set(cv2.CAP_PROP_POS_FRAMES, f)
    ok, frame = cap.read()
    if ok:
        frame = cv2.resize(frame, (360, 640))
        imgs.append(frame)
cap.release()
rows = [np.hstack(imgs[i:i+3]) for i in range(0, 9, 3)]
verify_path = os.path.join(PROJ, "previews", "final_verify.png")
cv2.imwrite(verify_path, np.vstack(rows))
print("Wrote final verification sheet:", verify_path)
