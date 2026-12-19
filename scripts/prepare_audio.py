import asyncio, json, os, subprocess, urllib.request
from pathlib import Path
import edge_tts

VOICE = "id-ID-ArdiNeural"
RATE = "+18%"
PITCH = "-2Hz"
ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
ELEVEN_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip() # Adam (default)

def get_dur(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(r.stdout.strip())

def trim_silence(in_mp3, out_mp3):
    # Potong jeda kosong di awal/tengah/akhir agar ritme bicara cepat & padat
    subprocess.run([
        "ffmpeg", "-y", "-i", str(in_mp3),
        "-af", "silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.18:stop_threshold=-40dB,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def gen_elevenlabs(text, out_mp3):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}"
    payload = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35}
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "xi-api-key": ELEVEN_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg"
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        Path(out_mp3).write_bytes(resp.read())

async def gen_tts(text, out_mp3):
    raw_mp3 = str(out_mp3) + ".raw.mp3"
    used_eleven = False
    if ELEVEN_KEY:
        try:
            gen_elevenlabs(text, raw_mp3)
            used_eleven = True
        except Exception as e:
            print(f"ElevenLabs fallback ke Edge-TTS: {e}")

    if not used_eleven:
        comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
        await comm.save(raw_mp3)

    trim_silence(raw_mp3, out_mp3)
    Path(raw_mp3).unlink(missing_ok=True)
    dur = get_dur(out_mp3)

    # Estimasi timing kata presisi proporsional terhadap panjang karakter
    toks = text.split()
    total_chars = sum(max(len(t), 2) for t in toks) or 1
    words = []
    cur = 0.0
    for tok in toks:
        w_dur = dur * (max(len(tok), 2) / total_chars)
        words.append({"text": tok, "start": cur, "end": cur + w_dur})
        cur += w_dur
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

    # Generate subtle modern lo-fi pulse BGM (volume sangat tipis di belakang suara)
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i",
        f"aevalsrc=0.035*sin(2*PI*110*t)*(0.5+0.5*sin(2*PI*2*t))+0.015*sin(2*PI*220*t)*(0.5+0.5*sin(2*PI*4*t)):d={offset+0.5}:s=44100",
        "_bgm.wav"
    ], cwd=pub, check=True)

    subprocess.run([
        "ffmpeg", "-y", "-i", "_voice.mp3", "-i", "_bgm.wav",
        "-filter_complex", "[0:a]volume=1.05[v];[1:a]lowpass=f=450,volume=0.35[b];[v][b]amix=inputs=2:duration=first:normalize=0[out]",
        "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", "audio.mp3"
    ], cwd=pub, check=True)

    for f in list(pub.glob("_part_*.mp3")) + [pub / "_list.txt", pub / "_voice.mp3", pub / "_bgm.wav"]:
        f.unlink(missing_ok=True)

    data = {
        "use_avatar": bool(cfg.get("use_avatar", False)),
        "has_avatar_img": (pub / "avatar.jpg").exists(),
        "totalDuration": round(offset, 3),
        "scenes": scenes_out,
        "words": all_words,
    }
    (pub / "render_data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"V5 Audio siap! Total durasi: {offset:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
