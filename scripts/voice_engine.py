#!/usr/bin/env python3
"""GVSTeams Clean Studio Voice Engine v3.1 — 100% Free, Zero Desis/Static, Real Royalty-Free BGM & Pure Indonesian Voices."""
import asyncio, re, subprocess, urllib.request
from pathlib import Path

VOICE_CAST = {
    "ardi_studio":  ("id-ID-ArdiNeural",  2, -1, "id-ID-ArdiNeural",  "Pria broadcast jernih & tegas (Berita/Bisnis)", ""),
    "ardi_deep":    ("id-ID-ArdiNeural", -2, -3, "id-ID-ArdiNeural",  "Pria dokumenter dalam & sinematik (Satelit/Drama)", "equalizer=f=150:t=q:w=1.1:g=2.2"),
    "ardi_enerjik": ("id-ID-ArdiNeural",  6,  0, "id-ID-ArdiNeural",  "Pria semangat & cepat (Promo/Fakta/Kinetic)", ""),
    "gadis_hangat": ("id-ID-GadisNeural", 1,  0, "id-ID-GadisNeural", "Wanita hangat & natural (Story/Produk/Tips)", ""),
    "gadis_tegas":  ("id-ID-GadisNeural", 5,  0, "id-ID-GadisNeural", "Wanita lugas & cepat (Berita/Review)", ""),
    "gadis_tenang": ("id-ID-GadisNeural",-3, -2, "id-ID-GadisNeural", "Wanita lembut & emosional (Motivasi/Renungan)", "equalizer=f=210:t=q:w=1.2:g=1.8"),
}

VOICE_ALIASES = {
    "ardi_tegas": "ardi_studio", "andrew_mentor": "ardi_studio", "dimas_deep": "ardi_deep",
    "brian_santai": "ardi_enerjik", "gadis_cerah": "gadis_hangat", "ava_emosional": "gadis_tenang",
    "emma_enerjik": "gadis_tegas", "siti_story": "gadis_tenang",
    "id-id-ardineural": "ardi_studio", "id-id-gadisneural": "gadis_hangat",
}

EMOTION_FX = {
    "shock":     (3, 0, "sub_thump"),
    "urgent":    (3, 0, "sub_thump"),
    "hype":      (3, 0, "none"),
    "excited":   (3, 0, "none"),
    "authority": (1, 0, "none"),
    "news":      (2, 0, "none"),
    "tension":   (-3, 0, "none"),
    "mystery":   (-3, 0, "none"),
    "empathy":   (-3, 0, "none"),
    "emotional": (-3, 0, "none"),
    "signature": (-4, 0, "soft_chime"),
    "closing":   (-4, 0, "soft_chime"),
    "neutral":   (0, 0, "none"),
}

BGM_URLS = {
    "cinematic": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Impact%20Moderato.mp3",
    "emotional": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Touching%20Moments%20Two%20-%20Higher.mp3",
    "empathy":   "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Touching%20Moments%20Two%20-%20Higher.mp3",
    "news":      "https://incompetech.com/music/royalty-free/mp3-royaltyfree/NewsSting.mp3",
    "hype":      "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Voxel%20Revolution.mp3",
    "kinetic":   "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Voxel%20Revolution.mp3",
    "drama":     "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Darkest%20Child.mp3",
    "dark":      "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Darkest%20Child.mp3",
}

def run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"CMD GAGAL ({' '.join(cmd[:4])}): {p.stderr[-600:]}")
    return p

def ffprobe_dur(path: Path) -> float:
    p = run_cmd(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], check=False)
    try: return max(0.2, float(p.stdout.strip()))
    except Exception: return 3.0

def clean_text(txt: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`#\[\]<>]", "", (txt or "").strip())) or "Simak fakta penting berikut ini."

def resolve_persona(name: str, default: str = "ardi_studio") -> tuple[str, tuple]:
    raw = (name or "").strip().lower().split("|")[0].strip()
    key = VOICE_ALIASES.get(raw, raw)
    if key in VOICE_CAST: return key, VOICE_CAST[key]
    for k in VOICE_CAST:
        if key and key in k: return k, VOICE_CAST[k]
    return default, VOICE_CAST[default]

def clamp_prosody(rate_val: int, pitch_val: int) -> tuple[str, str]:
    r = max(-12, min(14, int(rate_val)))
    p = max(-4, min(3, int(pitch_val)))
    return f"{r:+d}%", f"{p:+d}Hz"

async def _edge_stream(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> tuple[bool, list[dict]]:
    import edge_tts
    words: list[dict] = []
    try: comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError: comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    with open(out_mp3, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                st = ch["offset"] / 1e7
                words.append({"text": ch["text"], "start": st, "end": max(st + 0.05, (ch["offset"] + ch["duration"]) / 1e7)})
    return out_mp3.exists() and out_mp3.stat().st_size > 800, words

async def _edge_with_fallback(text: str, out_mp3: Path, voice: str, fallback_voice: str, rate: str, pitch: str) -> tuple[bool, list[dict], str]:
    for v in ([voice] + ([fallback_voice] if fallback_voice != voice else [])):
        for _ in range(3):
            try:
                ok, words = await _edge_stream(text, out_mp3, v, rate, pitch)
                if ok: return True, words, v
            except Exception as exc:
                print(f"[TTS][Edge retry {v}] {exc}")
                await asyncio.sleep(0.6)
    p = subprocess.run(["edge-tts", "--voice", fallback_voice, f"--rate={rate}", f"--pitch={pitch}", "--text", text, "--write-media", str(out_mp3)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return (p.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 800), [], fallback_voice

def synthesize_scene(idx: int, text: str, speaker: str, emotion: str, work_dir: Path, pad_sec: float = 0.18) -> dict:
    txt = clean_text(text)
    pkey, (voice, br, bp, fb_voice, _desc, p_eq) = resolve_persona(speaker)
    ekey = (emotion or "neutral").strip().lower().split("|")[0].strip()
    er, ep, def_sfx = EMOTION_FX.get(ekey, EMOTION_FX["neutral"])
    if ekey not in EMOTION_FX: ekey = "neutral"
    rate_s, pitch_s = clamp_prosody(br + er, bp + ep)

    raw_mp3, master_wav, pad_wav = work_dir / f"vo_raw_{idx:02d}.mp3", work_dir / f"vo_m_{idx:02d}.wav", work_dir / f"vo_p_{idx:02d}.wav"
    ok, words, used_voice = asyncio.run(_edge_with_fallback(txt, raw_mp3, voice, fb_voice, rate_s, pitch_s))
    if not ok:
        run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "2.8", str(pad_wav)])
        return {"wav": pad_wav, "speech_dur": 2.6, "total_dur": 2.8, "words": [], "persona": pkey, "voice": "Silence", "emotion": ekey, "sfx": "none"}

    parts = [
        "highpass=f=85",
        "lowpass=f=7600",
        "equalizer=f=180:t=q:w=1.2:g=1.6",
        "equalizer=f=6500:t=q:w=1.4:g=-4.5",
    ]
    if p_eq: parts.append(p_eq)
    parts.extend([
        "acompressor=threshold=-20dB:ratio=2.2:attack=10:release=90",
        "loudnorm=I=-15:TP=-1.5:LRA=8",
        "aresample=44100",
    ])
    run_cmd(["ffmpeg", "-y", "-i", str(raw_mp3), "-af", ",".join(parts), "-ac", "2", "-ar", "44100", str(master_wav)])
    sp_dur = ffprobe_dur(master_wav)
    run_cmd(["ffmpeg", "-y", "-i", str(master_wav), "-af", f"apad=pad_dur={pad_sec}", "-ac", "2", "-ar", "44100", str(pad_wav)])
    return {"wav": pad_wav, "speech_dur": sp_dur, "total_dur": ffprobe_dur(pad_wav), "words": words, "persona": pkey, "voice": used_voice, "emotion": ekey, "sfx": def_sfx}

def gen_sfx(kind: str, out_wav: Path) -> Path | None:
    k = (kind or "none").strip().lower()
    if k in ("sub_thump", "boom"):
        src = "aevalsrc='0.45*sin(2*PI*(82*exp(-2.6*t))*t)*exp(-4.8*t)':s=44100:d=0.45"
        af = "lowpass=f=180,afade=t=in:st=0:d=0.015,afade=t=out:st=0.30:d=0.15,aformat=channel_layouts=stereo"
    elif k in ("soft_chime", "signature_chime"):
        src = "aevalsrc='0.22*sin(2*PI*392*t)*exp(-2.8*t)+0.18*gte(t,0.14)*sin(2*PI*523.25*(t-0.14))*exp(-2.4*(t-0.14))+0.14*gte(t,0.28)*sin(2*PI*659.25*(t-0.28))*exp(-2.0*(t-0.28))':s=44100:d=1.20"
        af = "lowpass=f=1800,afade=t=in:st=0:d=0.02,afade=t=out:st=0.85:d=0.35,aformat=channel_layouts=stereo"
    else:
        return None
    run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", src, "-af", af, "-ar", "44100", "-ac", "2", str(out_wav)])
    return out_wav

def build_bgm(total_dur: float, mood: str, root_dir: Path, out_wav: Path) -> Path:
    m = (mood or "cinematic").strip().lower().split("|")[0].strip()
    d, fo = max(1.0, total_dur), max(0.3, total_dur - 1.5)
    for cand in (root_dir / "assets" / f"bgm_{m}.mp3", root_dir / "assets" / "bgm.mp3"):
        if cand.exists() and cand.stat().st_size > 10_000:
            run_cmd(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(cand), "-t", f"{d:.3f}", "-af", f"lowpass=f=4800,volume=0.16,afade=t=in:st=0:d=1.0,afade=t=out:st={fo:.2f}:d=1.4,aresample=44100", "-ac", "2", str(out_wav)])
            return out_wav
    url = BGM_URLS.get(m, BGM_URLS["cinematic"])
    dl_mp3 = out_wav.parent / f"bgm_real_{m}.mp3"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GVSTeamsStudio/3.1"})
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
        if len(raw) > 30_000:
            dl_mp3.write_bytes(raw)
            run_cmd(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(dl_mp3), "-t", f"{d:.3f}", "-af", f"lowpass=f=4500,volume=0.15,afade=t=in:st=0:d=1.2,afade=t=out:st={fo:.2f}:d=1.4,aresample=44100", "-ac", "2", str(out_wav)])
            print(f"[BGM] Musik instrumen asli dimuat ({m}, {len(raw)//1024}KB)")
            return out_wav
    except Exception as exc:
        print(f"[BGM skip -> clean silence] {exc}")
    run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{d:.3f}", str(out_wav)])
    return out_wav

def mix_master_audio(vo_full: Path, bgm_wav: Path, sfx_events: list[tuple[float, str, float]], work_dir: Path, out_m4a: Path) -> Path:
    cache: dict[str, Path] = {}
    inputs = ["-i", str(vo_full), "-i", str(bgm_wav)]
    flt = ["[0:a]asplit=2[vm][vs]", "[1:a][vs]sidechaincompress=threshold=0.015:ratio=7:attack=15:release=320[bd]", "[vm][bd]amix=inputs=2:duration=first:normalize=0:dropout_transition=1[base]"]
    mix_lbls, idx = ["[base]"], 2
    for t_sec, kind, gain in sfx_events[:8]:
        k = (kind or "none").strip().lower()
        if k not in ("sub_thump", "boom", "soft_chime", "signature_chime"): continue
        if k not in cache:
            p = gen_sfx(k, work_dir / f"sfx_{k}.wav")
            if p is None: continue
            cache[k] = p
        inputs.extend(["-i", str(cache[k])])
        ms = max(0, int(round(t_sec * 1000)))
        lbl = f"[sx{idx}]"
        flt.append(f"[{idx}:a]adelay={ms}|{ms},volume={min(0.26, gain):.2f}{lbl}")
        mix_lbls.append(lbl); idx += 1
    if len(mix_lbls) > 1:
        flt.append(f"{''.join(mix_lbls)}amix=inputs={len(mix_lbls)}:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=8[aout]")
    else:
        flt.append("[base]loudnorm=I=-15:TP=-1.5:LRA=8[aout]")
    ext = ["-c:a", "libmp3lame", "-b:a", "192k"] if out_m4a.suffix.lower() == ".mp3" else ["-c:a", "aac", "-b:a", "192k"]
    run_cmd(["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(flt), "-map", "[aout]"] + ext + [str(out_m4a)])
    return out_m4a
