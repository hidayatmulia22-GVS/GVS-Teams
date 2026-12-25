#!/usr/bin/env python3
"""GVSTeams Studio Pro v2.0 — Frame-Exact Sync, Broadcast Voice Mastering, Smooth 2.5D Ken Burns & ASS Karaoke."""
import asyncio, base64, hashlib, json, os, re, shutil, subprocess, urllib.parse
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None

ROOT = Path(__file__).resolve().parent.parent
SKRIP_PATH = ROOT / "skrip.json"
WORK = ROOT / "work_studio"
OUT_MP4 = ROOT / "out.mp4"
FPS = 30
W, H = 1080, 1920
XFADE_SEC = 0.25
PAD_SEC = 0.16

STYLE_ANCHORS = {
    "cinematic": "cinematic editorial photography, moody golden hour rim lighting, 35mm lens f/1.8 shallow depth of field, rich film color grading, ultra realistic texture, vertical 9:16 framing, clean dark lower third negative space, no text, no letters, no logo, no watermark",
    "news": "modern broadcast documentary photography, crisp studio contrast, dramatic editorial lighting, sharp focus, realistic photojournalism, vertical 9:16 framing, clean dark lower third negative space, no text, no letters, no watermark",
    "fact": "stunning National Geographic macro and wide editorial photography, vivid high contrast natural lighting, hyper detailed, vertical 9:16 composition, dark negative space at bottom, no text, no words, no watermark",
}

def run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"CMD GAGAL ({' '.join(cmd[:4])}): {p.stderr[-500:]}")
    return p

def ffprobe_duration(path: Path) -> float:
    p = run_cmd(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], check=False)
    try: return max(0.5, float(p.stdout.strip()))
    except Exception: return 3.5

def clean_vo_text(txt: str) -> str:
    txt = re.sub(r"[*_`#\[\]<>]", "", (txt or "").strip())
    return re.sub(r"\s+", " ", txt) or "Simak fakta penting berikut ini."

def _tts_elevenlabs(text: str, out_raw: Path) -> bool:
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key or requests is None: return False
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip() or "pNInz6obpgDQGcFmaJgB"
    try:
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
            json={"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35, "use_speaker_boost": True}},
            timeout=35,
        )
        if r.status_code == 200 and len(r.content) > 1500:
            out_raw.write_bytes(r.content); return True
    except Exception as exc: print(f"[TTS][ElevenLabs skip] {exc}")
    return False

async def _tts_edge_async(text: str, out_raw: Path, vtt_path: Path, voice: str, rate: str, pitch: str) -> bool:
    try:
        import edge_tts
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
        submaker = edge_tts.SubMaker()
        with open(out_raw, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio": f.write(chunk["data"])
                elif chunk["type"] in ("WordBoundary", "SentenceBoundary"): submaker.feed(chunk)
        try:
            vtt_text = submaker.get_srt() if hasattr(submaker, "get_srt") else submaker.generate_subs()
            vtt_path.write_text(vtt_text or "", encoding="utf-8")
        except Exception: pass
        return out_raw.exists() and out_raw.stat().st_size > 800
    except Exception as exc:
        print(f"[TTS][Edge CLI fallback] {exc}")
        p = subprocess.run(["edge-tts", "--voice", voice, f"--rate={rate}", f"--pitch={pitch}", "--text", text, "--write-media", str(out_raw), "--write-subtitles", str(vtt_path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return p.returncode == 0 and out_raw.exists() and out_raw.stat().st_size > 800

def synthesize_scene_audio(idx: int, text: str, voice: str, rate: str, pitch: str) -> tuple[Path, float, float]:
    raw_mp3, vtt_file = WORK / f"vo_raw_{idx:02d}.mp3", WORK / f"vo_{idx:02d}.vtt"
    master_wav, padded_wav = WORK / f"vo_master_{idx:02d}.wav", WORK / f"vo_pad_{idx:02d}.wav"
    ok = _tts_elevenlabs(text, raw_mp3) or asyncio.run(_tts_edge_async(text, raw_mp3, vtt_file, voice, rate, pitch))
    if not ok:
        run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "3.0", str(padded_wav)])
        return padded_wav, 2.8, 3.0
    af = (
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB:"
        "stop_periods=-1:stop_duration=0.22:stop_threshold=-42dB,"
        "highpass=f=85,lowpass=f=11500,"
        "equalizer=f=210:t=q:w=1.2:g=2.5,equalizer=f=3200:t=q:w=1.5:g=2.8,"
        "acompressor=threshold=-18dB:ratio=3:attack=5:release=60,"
        "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100"
    )
    run_cmd(["ffmpeg", "-y", "-i", str(raw_mp3), "-af", af, "-ac", "2", "-ar", "44100", str(master_wav)])
    speech_dur = ffprobe_duration(master_wav)
    run_cmd(["ffmpeg", "-y", "-i", str(master_wav), "-af", f"apad=pad_dur={PAD_SEC}", "-ac", "2", "-ar", "44100", str(padded_wav)])
    return padded_wav, speech_dur, ffprobe_duration(padded_wav)

def fetch_scene_visual(idx: int, prompt: str, style: str, project_seed: int, allow_broll: bool) -> tuple[Path, bool]:
    img_path, vid_path = WORK / f"scene_{idx:02d}.png", WORK / f"broll_{idx:02d}.mp4"
    full_prompt = f"{prompt.strip()}, {STYLE_ANCHORS.get(style, STYLE_ANCHORS['cinematic'])}"

    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    if allow_broll and pexels_key and requests is not None:
        try:
            q = " ".join(re.findall(r"[A-Za-z]{3,}", prompt)[:4]) or "cinematic city"
            r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": pexels_key}, params={"query": q, "orientation": "portrait", "per_page": 3}, timeout=12)
            if r.status_code == 200:
                for v in r.json().get("videos", []):
                    files = sorted(v.get("video_files", []), key=lambda x: abs((x.get("width") or 0) - 1080))
                    if files and files[0].get("link"):
                        vr = requests.get(files[0]["link"], timeout=25)
                        if vr.status_code == 200 and len(vr.content) > 50_000:
                            vid_path.write_bytes(vr.content); return vid_path, True
        except Exception as exc: print(f"[BROLL][skip #{idx}] {exc}")

    hf_tok = os.getenv("HF_TOKEN", "").strip()
    if hf_tok and requests is not None:
        for model in ("black-forest-labs/FLUX.1-schnell", "stabilityai/stable-diffusion-xl-base-1.0"):
            try:
                r = requests.post(f"https://router.huggingface.co/hf-inference/models/{model}", headers={"Authorization": f"Bearer {hf_tok}"}, json={"inputs": full_prompt, "parameters": {"width": 768, "height": 1344}}, timeout=55)
                if r.status_code == 200 and "image" in r.headers.get("Content-Type", "") and len(r.content) > 10_000:
                    img_path.write_bytes(r.content); return img_path, False
            except Exception as exc: print(f"[IMG][HF {model} skip] {exc}")

    cf_acc, cf_tok = os.getenv("CF_ACCOUNT_ID", "").strip(), os.getenv("CF_API_TOKEN", "").strip()
    if cf_acc and cf_tok and requests is not None:
        try:
            r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/ai/run/@cf/black-forest-labs/flux-1-schnell", headers={"Authorization": f"Bearer {cf_tok}"}, json={"prompt": full_prompt}, timeout=45)
            if r.status_code == 200:
                if "json" in r.headers.get("Content-Type", ""):
                    if (b64 := r.json().get("result", {}).get("image")): img_path.write_bytes(base64.b64decode(b64)); return img_path, False
                elif len(r.content) > 10_000: img_path.write_bytes(r.content); return img_path, False
        except Exception as exc: print(f"[IMG][CF skip] {exc}")

    if requests is not None:
        try:
            url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(full_prompt[:450])}?width=768&height=1344&model=flux&seed={project_seed + idx}&nologo=true"
            r = requests.get(url, timeout=65)
            if r.status_code == 200 and len(r.content) > 10_000:
                img_path.write_bytes(r.content); return img_path, False
        except Exception as exc: print(f"[IMG][Pollinations skip] {exc}")

    palettes = ("0x0f172a", "0x1e1b4b", "0x14281d", "0x271515", "0x172554", "0x1f192f")
    run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={palettes[idx % len(palettes)]}:s={W}x{H}:d=1", "-frames:v", "1", str(img_path)])
    return img_path, False

def render_scene_clip(idx: int, media_path: Path, is_video: bool, clip_dur: float) -> Path:
    out_clip = WORK / f"clip_{idx:02d}.mp4"
    frames = max(15, int(round(clip_dur * FPS)))
    scrim = f"drawbox=x=0:y={int(H*0.64)}:w={W}:h={int(H*0.36)}:color=black@0.42:t=fill"
    grade = "eq=contrast=1.06:saturation=1.12,unsharp=3:3:0.5,format=yuv420p"
    if is_video:
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS},{scrim},{grade}"
        run_cmd(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(media_path), "-t", f"{clip_dur:.3f}", "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out_clip)])
        return out_clip
    ow, oh, rig = W * 2, H * 2, idx % 4
    if rig == 0: zp = f"zoompan=z='1+0.12*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
    elif rig == 1: zp = f"zoompan=z='1.12-0.12*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
    elif rig == 2: zp = f"zoompan=z='1.10':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
    else: zp = f"zoompan=z='1.10':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
    vf = f"scale={ow}:{oh}:force_original_aspect_ratio=increase:flags=lanczos,crop={ow}:{oh},{zp},{scrim},{grade}"
    run_cmd(["ffmpeg", "-y", "-i", str(media_path), "-vf", vf, "-t", f"{clip_dur:.3f}", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out_clip)])
    return out_clip

def _ass_ts(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec//3600)}:{int((sec%3600)//60):02d}:{sec%60:05.2f}"

def _esc_ass(txt: str) -> str:
    return txt.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ").strip()

def build_ass_subtitles(scenes_meta: list[dict], ass_path: Path) -> None:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,64,&H00FFFFFF,&H0000D7FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,3,2,70,70,380,1
Style: Head,DejaVu Sans,54,&H0000D7FF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,4,2,8,70,70,180,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for sm in scenes_meta:
        t0, sp_dur = sm["start"], sm["speech_dur"]
        head = _esc_ass(sm.get("headline", "")).upper()
        if head:
            events.append(f"Dialogue: 1,{_ass_ts(t0)},{_ass_ts(t0 + min(sp_dur, 2.2))},Head,,0,0,0,,{{\\fad(120,180)}}{head}")
        words = _esc_ass(sm["vo_text"]).split()
        if not words: continue
        chunks = [words[i:i+3] for i in range(0, len(words), 3)]
        total_chars = max(1, sum(len("".join(c)) for c in chunks))
        cur = t0
        for ci, ch_words in enumerate(chunks):
            end = (t0 + sp_dur) if ci == len(chunks) - 1 else min(t0 + sp_dur, cur + sp_dur * max(0.12, len("".join(ch_words)) / total_chars))
            hi = max(range(len(ch_words)), key=lambda j: len(ch_words[j]))
            styled = " ".join(f"{{\\c&H00D7FF&}}{w.upper()}{{\\c&H00FFFFFF&}}" if j == hi else w.upper() for j, w in enumerate(ch_words))
            events.append(f"Dialogue: 0,{_ass_ts(cur)},{_ass_ts(max(cur + 0.15, end))},Cap,,0,0,0,,{styled}")
            cur = end
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")

def build_bgm_track(total_dur: float, out_bgm: Path) -> Path:
    custom_bgm = ROOT / "assets" / "bgm.mp3"
    if custom_bgm.exists() and custom_bgm.stat().st_size > 10_000:
        run_cmd(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(custom_bgm), "-t", f"{total_dur:.3f}", "-af", "volume=0.22,aresample=44100", "-ac", "2", str(out_bgm)])
        return out_bgm
    fade_out = max(0.5, total_dur - 1.5)
    flt = f"sine=f=110:d={total_dur:.2f}:r=44100[s1];sine=f=164.81:d={total_dur:.2f}:r=44100[s2];sine=f=220:d={total_dur:.2f}:r=44100[s3];[s1][s2][s3]amix=inputs=3:normalize=0,lowpass=f=600,volume=0.055,afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out:.2f}:d=1.4,aformat=channel_layouts=stereo"
    run_cmd(["ffmpeg", "-y", "-filter_complex", flt, "-t", f"{total_dur:.3f}", str(out_bgm)])
    return out_bgm

def main() -> None:
    if not SKRIP_PATH.exists(): raise SystemExit("skrip.json tidak ditemukan!")
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True, exist_ok=True)
    data = json.loads(SKRIP_PATH.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    if not scenes: raise SystemExit("skrip.json tidak memiliki scenes!")
    style, voice = str(data.get("style", "cinematic")).lower(), str(data.get("voice", "id-ID-ArdiNeural"))
    rate, pitch = ("+8%", "-2Hz") if "Ardi" in voice else ("+6%", "+1Hz")
    seed = int(hashlib.md5(json.dumps(scenes, sort_keys=True).encode()).hexdigest()[:6], 16) % 100000

    print(f"[STUDIO PRO] Render {len(scenes)} scene | style={style} | voice={voice}")
    audio_files, clip_files, scenes_meta, cursor, n = [], [], [], 0.0, len(scenes)
    for idx, sc in enumerate(scenes):
        vo_txt = clean_vo_text(sc.get("vo_text") or sc.get("text") or "")
        head = str(sc.get("headline") or sc.get("banner") or "").strip()
        img_prompt = str(sc.get("image_prompt") or f"cinematic scene representing {head or vo_txt[:60]}")
        wav_path, speech_dur, total_dur = synthesize_scene_audio(idx, vo_txt, voice, rate, pitch)
        clip_dur = total_dur + (XFADE_SEC if idx < n - 1 else 0.0)
        media_path, is_vid = fetch_scene_visual(idx, img_prompt, style, seed, allow_broll=(idx % 2 == 1))
        clip_path = render_scene_clip(idx, media_path, is_vid, clip_dur)
        audio_files.append(wav_path); clip_files.append(clip_path)
        scenes_meta.append({"start": cursor, "speech_dur": speech_dur, "total_dur": total_dur, "vo_text": vo_txt, "headline": head})
        print(f"  Scene {idx+1}/{n}: speech={speech_dur:.2f}s | slot={total_dur:.2f}s | start={cursor:.2f}s")
        cursor += total_dur

    a_list = WORK / "audio_list.txt"
    a_list.write_text("\n".join(f"file '{p.resolve()}'" for p in audio_files) + "\n", encoding="utf-8")
    vo_full, bgm_wav, final_audio = WORK / "vo_full.wav", build_bgm_track(cursor, WORK / "bgm.wav"), WORK / "audio_final.m4a"
    run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(a_list), "-c:a", "pcm_s16le", str(vo_full)])
    run_cmd([
        "ffmpeg", "-y", "-i", str(vo_full), "-i", str(bgm_wav),
        "-filter_complex", "[0:a]asplit=2[vo_main][vo_sc];[1:a][vo_sc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=280[bgm_duck];[vo_main][bgm_duck]amix=inputs=2:duration=first:dropout_transition=1,loudnorm=I=-14:TP=-1.5:LRA=9[aout]",
        "-map", "[aout]", "-c:a", "aac", "-b:a", "192k", str(final_audio),
    ])

    vid_merged = WORK / "video_merged.mp4"
    if n == 1:
        shutil.copy2(clip_files[0], vid_merged)
    else:
        inputs = [x for cf in clip_files for x in ("-i", str(cf))]
        transitions, flt_parts, prev_lbl, offset = ("fade", "wipeleft", "smoothleft", "dissolve", "slideright"), [], "[0:v]", 0.0
        for i in range(1, n):
            offset += scenes_meta[i - 1]["total_dur"]
            out_lbl = f"[v{i}]"
            flt_parts.append(f"{prev_lbl}[{i}:v]xfade=transition={transitions[(i-1)%len(transitions)]}:duration={XFADE_SEC:.2f}:offset={offset:.3f}{out_lbl}")
            prev_lbl = out_lbl
        run_cmd(["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(flt_parts), "-map", prev_lbl, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(vid_merged)])

    ass_path = WORK / "captions.ass"
    build_ass_subtitles(scenes_meta, ass_path)
    ass_escaped = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")
    run_cmd([
        "ffmpeg", "-y", "-i", str(vid_merged), "-i", str(final_audio),
        "-vf", f"ass='{ass_escaped}'", "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-b:v", "10M",
        "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(OUT_MP4),
    ])
    print(f"[STUDIO PRO OK] {OUT_MP4} | Durasi={ffprobe_duration(OUT_MP4):.2f}s (target={cursor:.2f}s) | {OUT_MP4.stat().st_size/1024/1024:.2f}MB")

if __name__ == "__main__":
    main()
