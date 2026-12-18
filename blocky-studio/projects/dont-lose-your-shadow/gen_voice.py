import asyncio, json, os, edge_tts

PROJ = r"c:\Users\emil-\Downloads\Skill Roblox v3\blocky-studio\projects\dont-lose-your-shadow"
SCRIPT = os.path.join(PROJ, "script.txt")
AUDIO_DIR = os.path.join(PROJ, "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)
OUT_MP3 = os.path.join(AUDIO_DIR, "narration_raw.mp3")
OUT_META = os.path.join(AUDIO_DIR, "tts_boundaries.json")

async def main():
    text = open(SCRIPT, encoding="utf-8").read().strip()
    # Young energetic American storyteller voice, crisp Shorts pacing
    comm = edge_tts.Communicate(
        text,
        voice="en-US-AndrewNeural",
        rate="+18%",
        pitch="+8Hz",
        boundary="WordBoundary",
    )
    boundaries = []
    with open(OUT_MP3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "word": chunk["text"],
                    "start": chunk["offset"] / 1e7,
                    "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                })
    json.dump(boundaries, open(OUT_META, "w", encoding="utf-8"), indent=2)
    dur = boundaries[-1]["end"] if boundaries else 0
    print(f"Wrote {OUT_MP3} ({len(boundaries)} words, {dur:.2f}s, {len(boundaries)/(dur/60):.0f} wpm)")

asyncio.run(main())
