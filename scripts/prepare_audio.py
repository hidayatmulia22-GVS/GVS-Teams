import asyncio, json, subprocess
from pathlib import Path
import edge_tts

VOICE = "id-ID-ArdiNeural"
RATE = "+15%"

def get_dur(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(r.stdout.strip())

async def gen_tts(text, out_mp3):
    try:
        comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    except TypeError:
        comm = edge_tts.Communicate(text, VOICE, rate=RATE)
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / 1e7,
                    "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                })
    dur = get_dur(out_mp3)
    if not words:
        toks = text.split()
        step = dur / max(len(toks), 1)
        words = [{"text": tok, "start": i * step, "end": (i + 1) * step} for i, tok in enumerate(toks)]
    return words, dur

async def main():
    cfg = json.loads(Path("skrip.json").read_text(encoding="utf-8"))
    pub = Path("public")
    pub.mkdir(exist_ok=True)

    all_words = []
    scenes_out = []
    audio_files = []
    scene_starts = []
    offset = 0.0

    for i, sc in enumerate(cfg["scenes"]):
        mp3 = pub / f"_part_{i}.mp3"
        words, dur = await gen_tts(sc["vo_text"], mp3)
        scene_starts.append(offset)
        for w in words:
            all_words.append({"text": w["text"], "start": round(offset + w["start"], 3), "end": round(offset + w["end"], 3)})
        sc_copy = dict(sc)
        sc_copy["start"] = round(offset, 3)
        sc_copy["duration"] = round(dur, 3)
        scenes_out.append(sc_copy)
        audio_files.append(f"file '{mp3.name}'")
        offset += dur

    (pub / "_list.txt").write_text("\n".join(audio_files), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "_list.txt", "-c", "copy", "_voice.mp3"], cwd=pub, check=True)

    # Generate subtle pop SFX for scene transitions using FFmpeg
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i",
        "aevalsrc=0.22*sin(2*PI*(320+900*t)*t)*exp(-22*t):d=0.14:s=44100",
        "_pop.wav"
    ], cwd=pub, check=True)

    # Mix voice + transition pops at each scene start
    inputs = ["-i", "_voice.mp3"]
    filter_parts = ["[0:a]volume=1.0[v0]"]
    mix_labels = "[v0]"
    for idx, st in enumerate(scene_starts):
        inputs += ["-i", "_pop.wav"]
        ms = int(st * 1000)
        lbl = f"p{idx}"
        filter_parts.append(f"[{idx+1}:a]adelay={ms}|{ms},volume=0.45[{lbl}]")
        mix_labels += f"[{lbl}]"
    n_mix = 1 + len(scene_starts)
    filter_parts.append(f"{mix_labels}amix=inputs={n_mix}:duration=first:normalize=0[out]")

    subprocess.run(
        ["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(filter_parts), "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", "audio.mp3"],
        cwd=pub, check=True
    )

    for f in list(pub.glob("_part_*.mp3")) + [pub / "_list.txt", pub / "_voice.mp3", pub / "_pop.wav"]:
        if f.exists():
            f.unlink()

    data = {
        "use_avatar": bool(cfg.get("use_avatar", False)),
        "has_avatar_img": (pub / "avatar.jpg").exists(),
        "totalDuration": round(offset, 3),
        "scenes": scenes_out,
        "words": all_words,
    }
    (pub / "render_data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Audio + SFX & render_data.json siap! Total durasi: {offset:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
