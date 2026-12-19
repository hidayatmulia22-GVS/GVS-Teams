import asyncio, json, os, subprocess, urllib.parse, urllib.request
from pathlib import Path
import edge_tts

VOICE = "id-ID-ArdiNeural"
RATE = "+15%"
HF_TTS_URL = os.environ.get("HF_TTS_URL", "").strip()
ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
ELEVEN_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()

STYLE_CFG = {
    "cinematic": {
        "prompt_suffix": ", cinematic lighting, moody atmosphere, ultra detailed, 8k, vertical 9:16 composition, no text",
        "sub_primary": "&H0000E5FF",  # Kuning emas (BGR)
        "sub_outline": "&H00000000",
        "banner_bg": None,
        "label": "",
    },
    "news": {
        "prompt_suffix": ", photojournalism style, realistic editorial photography, sharp focus, vertical 9:16, no text",
        "sub_primary": "&H00FFFFFF",
        "sub_outline": "&H0018181B",
        "banner_bg": "0xDC2626@0.92",
        "label": "BREAKING NEWS",
    },
    "fact": {
        "prompt_suffix": ", modern 3d isometric illustration, vibrant studio lighting, clean aesthetic, vertical 9:16, no text",
        "sub_primary": "&H0000FFD4",  # Electric Lime (BGR)
        "sub_outline": "&H0009090B",
        "banner_bg": "0x0F172A@0.88",
        "label": "TAHUKAH KAMU?",
    },
}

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
    subprocess.run(["ffmpeg", "-y", "-i", raw_wav, "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Path(raw_wav).unlink(missing_ok=True)

def gen_elevenlabs(text, out_mp3):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}"
    payload = json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"xi-api-key": ELEVEN_KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        Path(out_mp3).write_bytes(resp.read())

async def gen_tts(text, out_mp3):
    words = []
    used = False
    if HF_TTS_URL:
        try:
            gen_hf_tts(text, out_mp3)
            used = True
        except Exception as e:
            print(f"HF TTS fallback: {e}")
    if not used and ELEVEN_KEY:
        try:
            gen_elevenlabs(text, out_mp3)
            used = True
        except Exception as e:
            print(f"ElevenLabs fallback: {e}")
    if not used:
        try:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
        except TypeError:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE)
        with open(out_mp3, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({"text": chunk["text"], "start": chunk["offset"] / 1e7, "end": (chunk["offset"] + chunk["duration"]) / 1e7})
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

def download_ai_image(prompt, out_jpg, seed):
    q = urllib.parse.quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{q}?width=1080&height=1920&nologo=true&seed={seed}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = resp.read()
            if len(data) > 5000:
                Path(out_jpg).write_bytes(data)
                return True
    except Exception as e:
        print(f"Image fallback (seed {seed}): {e}")
    # Fallback visual gelap modern jika API gambar sedang sibuk
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x111827:s=1080x1920:d=1",
        "-frames:v", "1", str(out_jpg)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return False

def fmt_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def build_ass(words, style_name, out_ass):
    st = STYLE_CFG.get(style_name, STYLE_CFG["cinematic"])
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,68,{st['sub_primary']},&H00FFFFFF,{st['sub_outline']},&H96000000,-1,0,0,0,100,100,1,0,1,5,3,2,60,60,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    chunk = 3
    for i in range(0, len(words), chunk):
        grp = words[i:i + chunk]
        if not grp:
            continue
        t_start = fmt_ass_time(grp[0]["start"])
        t_end = fmt_ass_time(grp[-1]["end"])
        txt = " ".join(w["text"] for w in grp).upper()
        lines.append(f"Dialogue: 0,{t_start},{t_end},Default,,0,0,0,,{txt}\n")
    Path(out_ass).write_text("".join(lines), encoding="utf-8")

async def main():
    cfg = json.loads(Path("skrip.json").read_text(encoding="utf-8"))
    style_name = cfg.get("style", "cinematic")
    st = STYLE_CFG.get(style_name, STYLE_CFG["cinematic"])

    work = Path("story_tmp")
    work.mkdir(exist_ok=True)
    Path("out").mkdir(exist_ok=True)

    all_words, audio_list, clip_list = [], [], []
    offset = 0.0

    for idx, sc in enumerate(cfg["scenes"]):
        mp3 = work / f"a_{idx}.mp3"
        img = work / f"img_{idx}.jpg"
        clip = work / f"c_{idx}.mp4"

        words, dur = await gen_tts(sc["vo_text"], mp3)
        for w in words:
            all_words.append({"text": w["text"], "start": offset + w["start"], "end": offset + w["end"]})
        audio_list.append(f"file '{mp3.name}'")

        prompt = (sc.get("image_prompt") or sc["vo_text"]) + st["prompt_suffix"]
        download_ai_image(prompt, img, seed=100 + idx * 17)

        fps = 30
        frames = max(15, int(round(dur * fps)))
        # 4 Variasi gerak kamera Ken Burns (tanpa koma di dalam rumus agar anti-error)
        motions = [
            f"z='1+0.14*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
            f"z='1.14-0.14*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
            f"z='1.12':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)'",
            f"z='1.12':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)'",
        ]
        m_expr = motions[idx % 4]
        vf_parts = [
            "scale=1080:1920:force_original_aspect_ratio=increase",
            "crop=1080:1920",
            "setsar=1",
            f"zoompan={m_expr}:d={frames}:s=1080x1920:fps={fps}",
            "vignette=PI/5",
        ]

        # Tambah header berita / badge fakta jika mode news atau fact
        headline = (sc.get("headline") or "").replace(":", " ").replace("'", "").strip()[:36].upper()
        if st["banner_bg"] and (headline or st["label"]):
            tag = st["label"] if style_name == "news" else f"FAKTA #{idx+1}"
            vf_parts.append(f"drawbox=x=0:y=110:w=1080:h=160:color={st['banner_bg']}:t=fill")
            vf_parts.append(f"drawtext=text='{tag}':fontcolor=white:fontsize=34:x=60:y=132")
            if headline:
                vf_parts.append(f"drawtext=text='{headline}':fontcolor=0xFDE047:fontsize=46:x=60:y=185")

        subprocess.run([
            "ffmpeg", "-y", "-i", str(img),
            "-vf", ",".join(vf_parts),
            "-t", f"{dur:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
            str(clip)
        ], check=True)
        clip_list.append(f"file '{clip.name}'")
        offset += dur

    # Gabung semua klip video & audio
    (work / "vlist.txt").write_text("\n".join(clip_list), encoding="utf-8")
    (work / "alist.txt").write_text("\n".join(audio_list), encoding="utf-8")

    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "vlist.txt", "-c", "copy", "raw_vid.mp4"], cwd=work, check=True)
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "alist.txt", "-c", "copy", "raw_aud.mp3"], cwd=work, check=True)

    # Mix BGM opsional jika ada public/bgm.mp3
    bgm = Path("public/bgm.mp3")
    if bgm.exists():
        subprocess.run([
            "ffmpeg", "-y", "-i", str(work / "raw_aud.mp3"), "-stream_loop", "-1", "-i", str(bgm),
            "-filter_complex", "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[v];[1:a]volume=0.14[b];[v][b]amix=inputs=2:duration=first:normalize=0[out]",
            "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", str(work / "final_aud.mp3")
        ], check=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-i", str(work / "raw_aud.mp3"),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "libmp3lame", "-b:a", "192k", str(work / "final_aud.mp3")
        ], check=True)

    # Burn subtitle .ass + gabung audio -> out/video.mp4
    ass_path = work / "subs.ass"
    build_ass(all_words, style_name, ass_path)

    subprocess.run([
        "ffmpeg", "-y", "-i", str(work / "raw_vid.mp4"), "-i", str(work / "final_aud.mp3"),
        "-vf", f"ass={ass_path}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "out/video.mp4"
    ], check=True)
    print(f"✅ Story video ({style_name}) selesai! Durasi: {offset:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
