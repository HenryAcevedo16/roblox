import os, shutil, subprocess, sys, time

PROJ = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(PROJ, "..", ".."))
ROOT = os.path.abspath(os.path.join(STUDIO, ".."))
BLEND = os.path.join(ROOT, "dont_lose_your_shadow.blend")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
FFMPEG = shutil.which("ffmpeg")

CHUNKS = [
    (0, 1,    867),
    (1, 868,  1734),
    (2, 1735, 2601),
    (3, 2602, 3468),
]

chunk_dir = os.path.join(PROJ, "chunks")
os.makedirs(chunk_dir, exist_ok=True)
for fn in os.listdir(chunk_dir):
    try: os.remove(os.path.join(chunk_dir, fn))
    except OSError: pass

t0 = time.time()
procs = []
chunk_files = []

for idx, s_f, e_f in CHUNKS:
    out_mp4 = os.path.join(chunk_dir, f"part_{idx}.mp4")
    log_p = os.path.join(chunk_dir, f"part_{idx}.log")
    chunk_files.append(out_mp4)
    py_expr = (
        "import bpy; s=bpy.context.scene; "
        "s.eevee.taa_render_samples=3; "
        "s.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'; "
        "s.render.ffmpeg.ffmpeg_preset='REALTIME'; "
        f"s.render.filepath=r'{out_mp4}'"
    )
    cmd = [
        BLENDER, "--background", BLEND,
        "--python-expr", py_expr,
        "-s", str(s_f), "-e", str(e_f), "-a"
    ]
    lf = open(log_p, "w", encoding="utf-8")
    p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT)
    procs.append((idx, s_f, e_f, p, lf, log_p))
    print(f"Started worker {idx}: frames {s_f}..{e_f}")

# Monitor workers cleanly every 15s
while True:
    alive = 0
    progress = []
    for idx, s_f, e_f, p, lf, log_p in procs:
        rc = p.poll()
        if rc is None:
            alive += 1
        # Check last rendered frame in log
        last_f = s_f
        try:
            with open(log_p, "r", encoding="utf-8", errors="ignore") as rf:
                for line in rf:
                    if "Video append frame " in line:
                        last_f = int(line.split("Video append frame ")[-1].strip())
        except Exception:
            pass
        done = max(0, last_f - s_f + (1 if rc == 0 else 0))
        tot = e_f - s_f + 1
        progress.append(f"W{idx}:{done}/{tot}")
    elapsed = time.time() - t0
    print(f"[{elapsed:5.0f}s] " + " | ".join(progress), flush=True)
    if alive == 0:
        break
    time.sleep(15)

for idx, s_f, e_f, p, lf, log_p in procs:
    lf.close()
    if p.returncode != 0:
        raise RuntimeError(f"Worker {idx} failed with exit code {p.returncode}; check {log_p}")

# Concatenate 4 chunks into render_raw.mp4
concat_txt = os.path.join(chunk_dir, "concat.txt")
with open(concat_txt, "w", encoding="utf-8") as cf:
    for mp4 in chunk_files:
        # Blender may append frame range if use_file_extension is on; find actual file starting with part_idx
        actual = mp4
        if not os.path.exists(actual):
            pref = os.path.splitext(os.path.basename(mp4))[0]
            matches = [os.path.join(chunk_dir, x) for x in os.listdir(chunk_dir) if x.startswith(pref) and x.endswith(".mp4")]
            if not matches:
                raise RuntimeError(f"Missing output for {mp4}")
            actual = matches[0]
        cf.write(f"file '{actual.replace(chr(92), '/')}'\n")

raw_vid = os.path.join(PROJ, "render_raw.mp4")
subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_vid], check=True)
print(f"Concatenated 3495 frames -> {raw_vid} in {time.time()-t0:.1f}s!")

# Run final mux + burned-caption verification sheet!
subprocess.run([sys.executable, os.path.join(PROJ, "mux_final.py")], check=True)
print(f"ALL DONE in {time.time()-t0:.1f}s!")
