#!/usr/bin/env python3
"""GVSTeams Free Voice & Emotion Engine — 100% Rp 0 (Edge-TTS + FFmpeg DSP + Procedural SFX/BGM)."""
import asyncio, re, subprocess
from pathlib import Path

VOICE_CAST = {
    "ardi_tegas":    ("id-ID-ArdiNeural", 6, -2, "id-ID-ArdiNeural", "Anchor berita & fakta tegas", ""),
    "gadis_cerah":   ("id-ID-GadisNeural", 5, 1, "id-ID-GadisNeural", "Storytelling, tips & produk", ""),
    "andrew_mentor": ("en-US-AndrewMultilingualNeural", 4, -2, "id-ID-ArdiNeural", "Mentor bisnis & uang (hangat)", "equalizer=f=180:t=q:w=1.2:g=2.0"),
    "ava_emosional": ("en-US-AvaMultilingualNeural", 1, 0, "id-ID-GadisNeural", "Empatik, kisah haru & motivasi", "equalizer=f=240:t=q:w=1.2:g=1.8"),
    "brian_santai":  ("en-US-BrianMultilingualNeural", 7, -1, "id-ID-ArdiNeural", "Santai conversational / clipper", ""),
    "emma_enerjik":  ("en-US-EmmaMultilingualNeural", 9, 2, "id-ID-GadisNeural", "Enerjik viral hook / promo cepat", "treble=g=2.0:f=4000"),
    "dimas_deep":    ("id-ID-ArdiNeural", -2, -6, "id-ID-ArdiNeural", "Deep dokumenter / plot twist", "equalizer=f=130:t=q:w=1.0:g=4.0"),
    "siti_story":    ("id-ID-GadisNeural", -3, -2, "id-ID-GadisNeural", "Intimate closing & pesan khas", "equalizer=f=220:t=q:w=1.1:g=2.5"),
}

EMOTION_FX = {
    "shock":     (4, 1, "equalizer=f=3500:t=q:w=1.4:g=3.5,acompressor=threshold=-16dB:ratio=3.2:attack=4:release=50", "boom"),
    "urgent":    (4, 1, "equalizer=f=3500:t=q:w=1.4:g=3.5,acompressor=threshold=-16dB:ratio=3.2:attack=4:release=50", "boom"),
    "tension":   (-5, -3, "equalizer=f=140:t=q:w=1.0:g=3.5,aecho=0.8:0.88:35:0.18", "riser"),
    "mystery":   (-5, -3, "equalizer=f=140:t=q:w=1.0:g=3.5,aecho=0.8:0.88:35:0.18", "riser"),
    "empathy":   (-4, -1, "equalizer=f=260:t=q:w=1.2:g=2.2,aecho=0.8:0.85:28:0.14", "whoosh"),
    "emotional": (-4, -1, "equalizer=f=260:t=q:w=1.2:g=2.2,aecho=0.8:0.85:28:0.14", "whoosh"),
    "hype":      (5, 2, "treble=g=3.0:f=4200,acompressor=threshold=-17dB:ratio=3.0:attack=4:release=55", "pop"),
    "excited":   (5, 2, "treble=g=3.0:f=4200,acompressor=threshold=-17dB:ratio=3.0:attack=4:release=55", "pop"),
    "authority": (2, -1, "equalizer=f=190:t=q:w=1.2:g=2.4,acompressor=threshold=-18dB:ratio=3.5:attack=5:release=60", "news_sting"),
    "news":      (2, -1, "equalizer=f=190:t=q:w=1.2:g=2.4,acompressor=threshold=-18dB:ratio=3.5:attack=5:release=60", "news_sting"),
    "signature": (-3, -2, "equalizer=f=200:t=q:w=1.1:g=2.8,aecho=0.8:0.86:32:0.16,acompressor=threshold=-19dB:ratio=2.6:attack=6:release=80", "signature_chime"),
    "closing":   (-3, -2, "equalizer=f=200:t=q:w=1.1:g=2.8,aecho=0.8:0.86:32:0.16,acompressor=threshold=-19dB:ratio=2.6:attack=6:release=80", "signature_chime"),
    "neutral":   (0, 0, "equalizer=f=200:t=q:w=1.2:g=2.0,equalizer=f=3000:t=q:w=1.4:g=2.2,acompressor=threshold=-18dB:ratio=2.8:attack=5:release=60", "whoosh"),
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

def resolve_persona(name: str, default: str = "ardi_tegas") -> tuple[str, tuple]:
    key = (name or "").strip().lower()
    if key in VOICE_CAST: return key, VOICE_CAST[key]
    for k, v in VOICE_CAST.items():
        if key and (key == v[0].lower() or key in k): return k, v
    return default, VOICE_CAST[default]

def clamp_prosody(rate_val: int, pitch_val: int) -> tuple[str, str]:
    r = max(-20, min(25, int(rate_val)))
    p = max(-12, min(10, int(pitch_val)))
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
    candidates = [voice] + ([fallback_voice] if fallback_voice != voice else [])
    for v in candidates:
        for _ in range(2):
            try:
                ok, words = await _edge_stream(text, out_mp3, v, rate, pitch)
                if ok: return True, words, v
            except Exception as exc:
                print(f"[TTS][Edge retry {v}] {exc}")
                await asyncio.sleep(0.4)
    p = subprocess.run(["edge-tts", "--voice", fallback_voice, f"--rate={rate}", f"--pitch={pitch}", "--text", text, "--write-media", str(out_mp3)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return (p.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 800), [], fallback_voice

def synthesize_scene(idx: int, text: str, speaker: str, emotion: str, work_dir: Path, pad_sec: float = 0.16) -> dict:
    txt = clean_text(text)
    pkey, (voice, br, bp, fb_voice, _desc, p_eq) = resolve_persona(speaker)
    ekey = (emotion or "neutral").strip().lower()
    er, ep, e_dsp, def_sfx = EMOTION_FX.get(ekey, EMOTION_FX["neutral"])
    if ekey not in EMOTION_FX: ekey = "neutral"
    rate_s, pitch_s = clamp_prosody(br + er, bp + ep)

    raw_mp3, master_wav, pad_wav = work_dir / f"vo_raw_{idx:02d}.mp3", work_dir / f"vo_m_{idx:02d}.wav", work_dir / f"vo_p_{idx:02d}.wav"
    ok, words, used_voice = asyncio.run(_edge_with_fallback(txt, raw_mp3, voice, fb_voice, rate_s, pitch_s))
    if not ok:
        run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "2.8", str(pad_wav)])
        return {"wav": pad_wav, "speech_dur": 2.6, "total_dur": 2.8, "words": [], "persona": pkey, "voice": "Silence", "emotion": ekey, "sfx": def_sfx}

    # Trim trailing silence ONLY so WordBoundary t=0 stays frame-exact & natural pauses stay intact
    parts = ["areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-45dB,areverse", "highpass=f=85,lowpass=f=12000"]
    if p_eq: parts.append(p_eq)
    parts.extend([e_dsp, "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100"])
    run_cmd(["ffmpeg", "-y", "-i", str(raw_mp3), "-af", ",".join(parts), "-ac", "2", "-ar", "44100", str(master_wav)])
    sp_dur = ffprobe_dur(master_wav)
    run_cmd(["ffmpeg", "-y", "-i", str(master_wav), "-af", f"apad=pad_dur={pad_sec}", "-ac", "2", "-ar", "44100", str(pad_wav)])
    return {"wav": pad_wav, "speech_dur": sp_dur, "total_dur": ffprobe_dur(pad_wav), "words": words, "persona": pkey, "voice": used_voice, "emotion": ekey, "sfx": def_sfx}

def gen_sfx(kind: str, out_wav: Path) -> Path:
    k = (kind or "whoosh").strip().lower()
    if k == "boom":
        src = "aevalsrc='0.75*sin(2*PI*(115*exp(-2.8*t))*t)*exp(-4.2*t)':s=44100:d=0.55"
        af = "lowpass=f=320,aformat=channel_layouts=stereo"
    elif k == "pop":
        src = "aevalsrc='0.55*sin(2*PI*880*t)*exp(-22*t)+0.25*sin(2*PI*1760*t)*exp(-30*t)':s=44100:d=0.16"
        af = "aformat=channel_layouts=stereo"
    elif k == "news_sting":
        src = "aevalsrc='0.45*(lt(t,0.10)*sin(2*PI*880*t)+between(t,0.14,0.24)*sin(2*PI*880*t)+gte(t,0.28)*sin(2*PI*1175*t)*exp(-4*(t-0.28)))':s=44100:d=0.65"
        af = "highpass=f=220,aformat=channel_layouts=stereo"
    elif k == "riser":
        src = "aevalsrc='0.35*sin(2*PI*(160+420*t*t)*t)*(t/0.75)':s=44100:d=0.75"
        af = "lowpass=f=2400,afade=t=out:st=0.68:d=0.07,aformat=channel_layouts=stereo"
    elif k == "signature_chime":
        src = "aevalsrc='0.30*sin(2*PI*523.25*t)*exp(-2.2*t)+0.26*gte(t,0.12)*sin(2*PI*659.25*(t-0.12))*exp(-2.2*(t-0.12))+0.24*gte(t,0.24)*sin(2*PI*783.99*(t-0.24))*exp(-1.8*(t-0.24))+0.18*gte(t,0.36)*sin(2*PI*1046.5*(t-0.36))*exp(-1.5*(t-0.36))':s=44100:d=1.40"
        af = "aecho=0.8:0.85:45:0.20,aformat=channel_layouts=stereo"
    else:
        src = "anoisesrc=c=pink:r=44100:d=0.30"
        af = "bandpass=f=950:w=700,afade=t=in:st=0:d=0.13,afade=t=out:st=0.14:d=0.16,volume=0.35,aformat=channel_layouts=stereo"
    run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", src, "-af", af, "-ar", "44100", "-ac", "2", str(out_wav)])
    return out_wav

def build_bgm(total_dur: float, mood: str, root_dir: Path, out_wav: Path) -> Path:
    m = (mood or "cinematic").strip().lower()
    for cand in (root_dir / "assets" / f"bgm_{m}.mp3", root_dir / "assets" / "bgm.mp3"):
        if cand.exists() and cand.stat().st_size > 10_000:
            run_cmd(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(cand), "-t", f"{total_dur:.3f}", "-af", "volume=0.22,aresample=44100", "-ac", "2", str(out_wav)])
            return out_wav
    d, fo = max(1.0, total_dur), max(0.3, total_dur - 1.3)
    if m == "news":
        expr = "0.20*sin(2*PI*110*t)*(0.55+0.45*sin(2*PI*2.2*t))+0.12*sin(2*PI*220*t)*lt(mod(t,0.5),0.06)"
        lpf, vol = 950, 0.08
    elif m in ("drama", "dark"):
        expr = "0.35*sin(2*PI*65.41*t)+0.22*sin(2*PI*98*t)*(0.6+0.4*sin(2*PI*0.8*t))+0.15*sin(2*PI*130.81*t)*exp(-4*mod(t,1.25))"
        lpf, vol = 420, 0.11
    elif m in ("emotional", "empathy"):
        expr = "0.26*sin(2*PI*220*t)+0.20*sin(2*PI*261.63*t)+0.18*sin(2*PI*329.63*t)+0.14*sin(2*PI*392*t)*(0.6+0.4*sin(2*PI*0.25*t))"
        lpf, vol = 680, 0.07
    elif m in ("hype", "kinetic"):
        expr = "0.26*sin(2*PI*130.81*t)*(0.4+0.6*exp(-6*mod(t,0.45)))+0.16*sin(2*PI*261.63*t)*exp(-9*mod(t+0.22,0.45))+0.12*sin(2*PI*392*t)"
        lpf, vol = 1100, 0.085
    else:
        expr = "0.28*sin(2*PI*110*t)+0.22*sin(2*PI*164.81*t)+0.16*sin(2*PI*220*t)+0.12*sin(2*PI*246.94*t)*(0.5+0.5*sin(2*PI*0.2*t))"
        lpf, vol = 520, 0.075
    run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={d:.2f}", "-af", f"lowpass=f={lpf},volume={vol},afade=t=in:st=0:d=1.0,afade=t=out:st={fo:.2f}:d=1.2,aformat=channel_layouts=stereo", "-t", f"{d:.3f}", str(out_wav)])
    return out_wav

def mix_master_audio(vo_full: Path, bgm_wav: Path, sfx_events: list[tuple[float, str, float]], work_dir: Path, out_m4a: Path) -> Path:
    cache: dict[str, Path] = {}
    inputs = ["-i", str(vo_full), "-i", str(bgm_wav)]
    # Duck BGM against VO FIRST so SFX stay punchy on top and never duck the speaker
    flt = ["[0:a]asplit=2[vm][vs]", "[1:a][vs]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=280[bd]", "[vm][bd]amix=inputs=2:duration=first:normalize=0:dropout_transition=1[base]"]
    mix_lbls = ["[base]"]
    idx = 2
    for t_sec, kind, gain in sfx_events[:18]:
        k = (kind or "whoosh").strip().lower()
        if k == "none": continue
        if k not in cache:
            cache[k] = gen_sfx(k, work_dir / f"sfx_{k}.wav")
        inputs.extend(["-i", str(cache[k])])
        ms = max(0, int(round(t_sec * 1000)))
        lbl = f"[sx{idx}]"
        flt.append(f"[{idx}:a]adelay={ms}|{ms},volume={gain:.2f}{lbl}")
        mix_lbls.append(lbl); idx += 1
    if len(mix_lbls) > 1:
        flt.append(f"{''.join(mix_lbls)}amix=inputs={len(mix_lbls)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[aout]")
    else:
        flt.append("[base]loudnorm=I=-14:TP=-1.5:LRA=9[aout]")
    ext = ["-c:a", "libmp3lame", "-b:a", "192k"] if out_m4a.suffix.lower() == ".mp3" else ["-c:a", "aac", "-b:a", "192k"]
    run_cmd(["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(flt), "-map", "[aout]"] + ext + [str(out_m4a)])
    return out_m4a
