import asyncio, json, os, subprocess, urllib.request
from pathlib import Path
import edge_tts

VOICE = "id-ID-ArdiNeural"
RATE = "+18%"
HF_TTS_URL = os.environ.get("HF_TTS_URL", "").strip()
ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
ELEVEN_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()

def get_dur(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(r.stdout.strip())

def gen_hf_tts(text, out_mp3):
    payload = json.dumps({"text": text, "language": "id"}).encode("utf-8")
    req = urllib.request.Request(HF_TTS_URL, data=payload, headers={"Content-Type": "application/json"})
    raw_wav = str(out_mp3) + ".wav"
    with urllib.request.urlopen(req, timeout=90) as resp:
        Path(raw_wav).write_bytes(resp.read())
    subprocess.run(
        ["ffmpeg", "-y", "-i", raw_wav, "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    Path(raw_wav).unlink(missing_ok=True)

def gen_elevenlabs(text, out_mp3):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}"
    payload = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35}
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "xi-api-key": ELEVEN_KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        Path(out_mp3).write_bytes(resp.read())

async def gen_tts(text, out_mp3):
    words = []
    used_custom = False

    if HF_TTS_URL:
        try:
            gen_hf_tts(text, out_mp3)
            used_custom = True
        except Exception as e:
            print(f"HF TTS fallback: {e}")

    if not used_custom and ELEVEN_KEY:
        try:
            gen_elevenlabs(text, out_mp3)
            used_custom = True
        except Exception as e:
            print(f"ElevenLabs fallback: {e}")

    if not used_custom:
        try:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
        except TypeError:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE)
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
        total_c = sum(max(len(t), 2) for t in toks) or 1
        cur = 0.0
        for tok in toks:
            wd = dur * (max(len(tok), 2) / total_c)
            words.append({"text": tok, "start": cur, "end": cur + wd})
            cur += wd
    return words, dur

async def main():
    cfg = json.loads(Path("skrip.json").read_text(encoding="utf-8"))
    pub = Path("public")
    pub.mkdir(exist_ok=True)

    all_words, scenes_out, audio_files = [], [], []
    offset = 0.0

    for i, sc in enumerate(cfg["scenes"]):
        mp3 = pub / f"_part_{i}.mp3"
        words, dur = await gen_tts(sc["vo_text"], mp3)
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

    bgm_file = pub / "bgm.mp3"
    if bgm_file.exists():
        subprocess.run([
            "ffmpeg", "-y", "-i", "_voice.mp3", "-stream_loop", "-1", "-i", "bgm.mp3",
            "-filter_complex", "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[v];[1:a]volume=0.14[b];[v][b]amix=inputs=2:duration=first:normalize=0[out]",
            "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", "audio.mp3"
        ], cwd=pub, check=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-i", "_voice.mp3",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "libmp3lame", "-b:a", "192k", "audio.mp3"
        ], cwd=pub, check=True)

    for f in list(pub.glob("_part_*.mp3")) + [pub / "_list.txt", pub / "_voice.mp3"]:
        f.unlink(missing_ok=True)

    data = {
        "use_avatar": bool(cfg.get("use_avatar", False)),
        "has_avatar_img": (pub / "avatar.jpg").exists(),
        "totalDuration": round(offset, 3),
        "scenes": scenes_out,
        "words": all_words,
    }
    (pub / "render_data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Audio siap! Total durasi: {offset:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
