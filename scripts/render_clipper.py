#!/usr/bin/env python3
"""GVSTeams Viral Clipper & AI Video Editor v3.0 — Free Multi-Voice Hook, Whisper Karaoke & Smart 9:16 Framing."""
import array, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_engine as ve
import render_story as rs

ROOT = Path(__file__).resolve().parent.parent
SKRIP_PATH, WORK, OUT_MP4 = ROOT / "skrip.json", ROOT / "work_studio", ROOT / "out.mp4"
SUMMARY_TXT = WORK / "render_summary.txt"
FPS, W, H = 30, 1080, 1920

def parse_time(val, default: float | None = None) -> float | None:
    if val is None or str(val).strip() == "": return default
    s = str(val).strip()
    if re.match(r"^\d+(\.\d+)?$", s): return float(s)
    parts = [float(p) for p in s.split(":") if p.strip()]
    if len(parts) == 2: return parts[0] * 60 + parts[1]
    if len(parts) == 3: return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return default

def ingest_source(source_url: str, dst: Path) -> Path:
    u = (source_url or "").strip()
    if not u: raise SystemExit("source_url kosong! Isi URL publik atau gdrive:GVSTeams_Raw/file.mp4")
    if Path(u).exists():
        shutil.copy2(u, dst); return dst
    if u.startswith("gdrive:"):
        remote = u[7:].lstrip("/")
        if "/" not in remote: remote = f"GVSTeams_Raw/{remote}"
        ve.run_cmd(["rclone", "copyto", f"gdrive:{remote}", str(dst)])
        if not dst.exists() or dst.stat().st_size < 10_000: raise SystemExit(f"Gagal unduh gdrive:{remote}")
        return dst
    if re.match(r"^https?://", u, re.I):
        cmd = ["yt-dlp", "--no-playlist", "--merge-output-format", "mp4", "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]/best", "--extractor-args", "youtube:player_client=android,tv", "-o", str(dst)]
        cookies = Path.home() / ".yt_cookies.txt"
        if cookies.exists() and cookies.stat().st_size > 20: cmd.extend(["--cookies", str(cookies)])
        cmd.append(u)
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if p.returncode != 0 or not dst.exists():
            err = (p.stderr or p.stdout)[-400:]
            raise SystemExit(f"Gagal unduh source URL ({err}). Tips: upload video ke Google Drive folder GVSTeams_Raw/ lalu pakai gdrive:GVSTeams_Raw/nama.mp4!")
        return dst
    raise SystemExit(f"Format source_url tidak dikenali: {u}")

def find_best_moment(src: Path, total_dur: float, win_sec: float = 45.0) -> tuple[float, float]:
    if total_dur <= max(60.0, win_sec + 5.0): return 0.0, min(total_dur, 60.0)
    raw_pcm = WORK / "scan.pcm"
    scan_cap = min(600.0, total_dur)
    ve.run_cmd(["ffmpeg", "-y", "-i", str(src), "-t", f"{scan_cap:.1f}", "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", str(raw_pcm)])
    data = array.array("h"); data.frombytes(raw_pcm.read_bytes())
    raw_pcm.unlink(missing_ok=True)
    block = 8000 * 5
    scores = []
    for i in range(0, len(data) - block, block):
        seg = data[i:i+block]
        rms = (sum(x * x for x in seg[::4]) / max(1, len(seg[::4]))) ** 0.5
        scores.append((i / 8000.0, rms))
    if not scores: return 0.0, min(total_dur, win_sec)
    n_blocks = max(1, int(win_sec // 5))
    best_st, best_sc = 0.0, -1.0
    for i in range(max(1, len(scores) - n_blocks + 1)):
        sc = sum(x[1] for x in scores[i:i+n_blocks])
        if sc > best_sc: best_sc, best_st = sc, scores[i][0]
    return best_st, min(total_dur, best_st + win_sec)

def has_audio_stream(path: Path) -> bool:
    p = ve.run_cmd(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)], check=False)
    return "audio" in (p.stdout or "").lower()

def transcribe_words(wav_path: Path, lang: str = "") -> list[dict]:
    try:
        from faster_whisper import WhisperModel
        mdl = WhisperModel("base", device="cpu", compute_type="int8")
        segs, _ = mdl.transcribe(str(wav_path), language=(lang or None), word_timestamps=True, vad_filter=True)
        words = []
        for sg in segs:
            for w in (sg.words or []):
                wt = (w.word or "").strip()
                if wt: words.append({"text": wt, "start": float(w.start), "end": max(float(w.start) + 0.05, float(w.end))})
        print(f"[WHISPER] {len(words)} kata ditranskrip gratis (CPU int8).")
        return words
    except Exception as exc:
        print(f"[WHISPER skip] {exc}")
        return []

def build_clipper_ass(hook_txt: str, hook_dur: float, words: list[dict], main_start: float, main_dur: float, sig_txt: str, sig_start: float, sig_dur: float, brand: str, layout: str, ass_path: Path) -> None:
    cap_mv = 790 if layout == "split_broll" else 310
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,66,&H00FFFFFF,&H0000D7FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,3,2,65,65,{cap_mv},1
Style: Hook,DejaVu Sans,62,&H0000D7FF,&H00FFFFFF,&H00000000,&HB0000000,-1,0,0,0,100,100,0,0,3,18,0,8,70,70,210,1
Style: Sig,DejaVu Sans,52,&H00FFFFFF,&H0000D7FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3,2,5,115,115,0,1
Style: SigTag,DejaVu Sans,34,&H0000D7FF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,2,0,5,115,115,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if hook_txt:
        ht = rs._esc(hook_txt).upper()
        ev.append(f"Dialogue: 2,{rs._ts(0)},{rs._ts(hook_dur if hook_dur > 0 else min(main_dur, 4.0))},Hook,,0,0,0,,{{\\fad(90,180)}}{ht}")
    if words:
        for i in range(0, len(words), 3):
            grp = words[i:i+3]
            gs, ge = main_start + grp[0]["start"], main_start + min(main_dur, grp[-1]["end"] + 0.08)
            for j in range(len(grp)):
                ws = main_start + grp[j]["start"]
                we = main_start + min(main_dur, grp[j+1]["start"] if j+1 < len(grp) else grp[j]["end"] + 0.08)
                st = " ".join(f"{{\\c&H00D7FF&}}{rs._esc(g['text']).upper()}{{\\c&H00FFFFFF&}}" if k == j else rs._esc(g["text"]).upper() for k, g in enumerate(grp))
                ev.append(f"Dialogue: 0,{rs._ts(max(gs, ws))},{rs._ts(max(ws + 0.08, min(ge, we)))},Cap,,0,0,0,,{st}")
    if sig_txt and sig_dur > 0:
        ev.append(f"Dialogue: 2,{rs._ts(sig_start)},{rs._ts(sig_start+sig_dur)},SigTag,,0,0,0,,{{\\pos(540,710)\\fad(180,220)}}PESAN KHAS  •  {rs._esc(brand).upper()}")
        ev.append(f"Dialogue: 2,{rs._ts(sig_start)},{rs._ts(sig_start+sig_dur)},Sig,,0,0,0,,{{\\pos(540,950)\\fad(220,250)}}\"{rs._esc(sig_txt)}\"")
        ev.append(f"Dialogue: 2,{rs._ts(sig_start)},{rs._ts(sig_start+sig_dur)},SigTag,,0,0,0,,{{\\pos(540,1210)\\fad(260,250)}}SIMPAN & BAGIKAN")
    ass_path.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")

def frame_clip_916(src: Path, out_mp4: Path, layout: str, broll_prompt: str, dur: float, seed: int) -> None:
    if layout == "center_zoom":
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},eq=contrast=1.06:saturation=1.10,drawbox=x=0:y={int(H*0.66)}:w={W}:h={int(H*0.34)}:color=black@0.42:t=fill,fps={FPS},format=yuv420p"
        ve.run_cmd(["ffmpeg", "-y", "-i", str(src), "-t", f"{dur:.3f}", "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out_mp4)])
    elif layout == "split_broll":
        bp, b_vid, _ = rs.fetch_visual("clipbot", broll_prompt or "dynamic urban neon timelapse", "kinetic", seed + 77, allow_broll=True, used=set())
        bot_vf = rs._clip_vf(W, 844, b_vid, 1, max(15, int(round(dur * FPS))), "kinetic", "hype", False)
        in_b = ["-stream_loop", "-1", "-i", str(bp)] if b_vid else ["-i", str(bp)]
        flt = f"[0:v]scale={W}:1076:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:1076,fps={FPS},format=yuv420p[vt];[1:v]{bot_vf}[vb];[vt][vb]vstack=inputs=2,drawbox=x=0:y=1072:w={W}:h=8:color=0xFFD700@0.95:t=fill,drawbox=x=0:y=980:w={W}:h=240:color=black@0.42:t=fill,format=yuv420p[vo]"
        ve.run_cmd(["ffmpeg", "-y", "-i", str(src)] + in_b + ["-filter_complex", flt, "-map", "[vo]", "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out_mp4)])
    else:
        flt = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:4,eq=brightness=-0.16[bg];[0:v]scale={W}:1240:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-90,drawbox=x=0:y=1300:w={W}:h=620:color=black@0.44:t=fill,fps={FPS},format=yuv420p[vo]"
        ve.run_cmd(["ffmpeg", "-y", "-i", str(src), "-t", f"{dur:.3f}", "-filter_complex", flt, "-map", "[vo]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out_mp4)])

def norm_audio(src: Path, out_wav: Path, dur: float, gain: float = 1.0) -> None:
    if has_audio_stream(src):
        ve.run_cmd(["ffmpeg", "-y", "-i", str(src), "-t", f"{dur:.3f}", "-af", f"volume={gain:.2f},highpass=f=80,acompressor=threshold=-18dB:ratio=2.5,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100", "-ac", "2", "-ar", "44100", str(out_wav)])
    else:
        ve.run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}", str(out_wav)])

def main() -> None:
    if not SKRIP_PATH.exists(): raise SystemExit("skrip.json tidak ditemukan!")
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(SKRIP_PATH.read_text(encoding="utf-8"))
    mode = str(cfg.get("mode", "clipper")).lower()
    layout = str(cfg.get("layout", "blur_stack")).lower()
    if layout not in ("blur_stack", "center_zoom", "split_broll"): layout = "blur_stack"
    brand = str(cfg.get("brand_signoff") or "GVSTeams").strip()
    hook_txt = str(cfg.get("hook_text") or "").strip()
    hook_spk = str(cfg.get("voice_persona") or "emma_enerjik")
    sig_txt = str(cfg.get("signature_message") or "").strip()
    sig_spk = str(cfg.get("signature_speaker") or "siti_story")
    lang = str(cfg.get("language") or "id").strip()
    seed = int(hashlib.md5(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:6], 16) % 100000

    print(f"[CLIPPER/AI-EDIT v3.0] mode={mode} | layout={layout}")
    raw_src = ingest_source(str(cfg.get("source_url") or ""), WORK / "source.mp4")
    src_dur = ve.ffprobe_dur(raw_src)
    st = parse_time(cfg.get("start_sec"))
    en = parse_time(cfg.get("end_sec"))
    if st is None or en is None or en <= st:
        st, en = find_best_moment(raw_src, src_dur, 45.0)
    st = max(0.0, min(st, max(0.0, src_dur - 1.0)))
    clip_dur = max(2.0, min(90.0, en - st, src_dur - st))

    trimmed = WORK / "trimmed.mp4"
    ve.run_cmd(["ffmpeg", "-y", "-ss", f"{st:.2f}", "-i", str(raw_src), "-t", f"{clip_dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(trimmed)])
    clip_dur = ve.ffprobe_dur(trimmed)

    main_vid = WORK / "main_916.mp4"
    frame_clip_916(trimmed, main_vid, layout, str(cfg.get("broll_prompt") or ""), clip_dur, seed)
    main_aud = WORK / "main_aud.wav"
    norm_audio(trimmed, main_aud, clip_dur, gain=(0.22 if (mode == "ai_edit" and cfg.get("ai_vo_scenes")) else 1.0))

    segs_v, segs_a, sfx_ev, words = [], [], [], []
    hook_dur, main_start, sig_start, sig_dur = 0.0, 0.0, 0.0, 0.0

    # Optional 0-3s AI Hook Intro
    if hook_txt:
        hres = ve.synthesize_scene(0, hook_txt, hook_spk, "shock", WORK, pad_sec=0.14)
        hook_dur = hres["total_dur"]
        teaser = WORK / "teaser_frame.png"
        ve.run_cmd(["ffmpeg", "-y", "-i", str(trimmed), "-frames:v", "1", str(teaser)])
        hv = rs.render_clip(90, teaser, False, hook_dur, "kinetic", "shock", False)
        segs_v.append(hv); segs_a.append(hres["wav"]); sfx_ev.append((0.0, "boom", 0.50))
        main_start = hook_dur

    # Main clip (+ Whisper karaoke OR AI commentary voiceover)
    ai_vos = cfg.get("ai_vo_scenes") or []
    if mode == "ai_edit" and ai_vos:
        vo_wavs, off_vo, all_wb = [], 0.0, []
        for idx, sc in enumerate(ai_vos, 1):
            vr = ve.synthesize_scene(idx, str(sc.get("vo_text") or sc.get("text") or ""), str(sc.get("speaker") or hook_spk), str(sc.get("emotion") or "neutral"), WORK, pad_sec=0.14)
            vo_wavs.append(vr["wav"]); sfx_ev.append((main_start + off_vo, str(sc.get("sfx") or vr["sfx"]), 0.34))
            for w in vr["words"]: all_wb.append({"text": w["text"], "start": off_vo + w["start"], "end": off_vo + w["end"]})
            off_vo += vr["total_dur"]
        al = WORK / "aivo.txt"; al.write_text("\n".join(f"file '{p.resolve()}'" for p in vo_wavs) + "\n", encoding="utf-8")
        aivo_full = WORK / "aivo_full.wav"
        ve.run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(al), "-c:a", "pcm_s16le", str(aivo_full)])
        blended = WORK / "main_blend.wav"
        ve.run_cmd(["ffmpeg", "-y", "-i", str(main_aud), "-i", str(aivo_full), "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[ao]", "-map", "[ao]", "-ac", "2", "-ar", "44100", str(blended)])
        main_aud, words = blended, all_wb
    else:
        tr_wav = WORK / "whisper_in.wav"
        if has_audio_stream(trimmed):
            ve.run_cmd(["ffmpeg", "-y", "-i", str(trimmed), "-vn", "-ac", "1", "-ar", "16000", str(tr_wav)])
            words = transcribe_words(tr_wav, lang)
    segs_v.append(main_vid); segs_a.append(main_aud)

    # Optional Signature Message Outro Card
    if sig_txt:
        sres = ve.synthesize_scene(99, sig_txt, sig_spk, "signature", WORK, pad_sec=0.45)
        sig_dur, sig_start = sres["total_dur"], main_start + clip_dur
        sf = WORK / "sig_frame.png"
        ve.run_cmd(["ffmpeg", "-y", "-sseof", "-0.5", "-i", str(trimmed), "-frames:v", "1", str(sf)])
        if not sf.exists(): ve.run_cmd(["ffmpeg", "-y", "-i", str(trimmed), "-frames:v", "1", str(sf)])
        sv = rs.render_clip(99, sf, False, sig_dur, "drama", "signature", True)
        segs_v.append(sv); segs_a.append(sres["wav"]); sfx_ev.append((sig_start, "signature_chime", 0.55))

    total_dur = main_start + clip_dur + sig_dur
    ins, flt = [], []
    for k, (vp, ap) in enumerate(zip(segs_v, segs_a)):
        ins.extend(["-i", str(vp), "-i", str(ap)])
        flt.append(f"[{2*k}:v]fps={FPS},scale={W}:{H},setsar=1,format=yuv420p[v{k}];[{2*k+1}:a]aresample=44100,aformat=channel_layouts=stereo[a{k}]")
    pairs = "".join(f"[v{k}][a{k}]" for k in range(len(segs_v)))
    flt.append(f"{pairs}concat=n={len(segs_v)}:v=1:a=1[vc][ac]")
    merged_v, merged_a = WORK / "merged_v.mp4", WORK / "merged_a.wav"
    ve.run_cmd(["ffmpeg", "-y"] + ins + ["-filter_complex", ";".join(flt), "-map", "[vc]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(merged_v), "-map", "[ac]", "-c:a", "pcm_s16le", str(merged_a)])

    bgm = ve.build_bgm(total_dur, "drama" if mode == "ai_edit" else "hype", ROOT, WORK / "bgm.wav")
    afinal = WORK / "audio_final.m4a"
    ve.mix_master_audio(merged_a, bgm, sfx_ev, WORK, afinal)

    ass = WORK / "clipper.ass"
    build_clipper_ass(hook_txt, hook_dur, words, main_start, clip_dur, sig_txt, sig_start, sig_dur, brand, layout, ass)
    ae = str(ass.resolve()).replace("\\", "/").replace(":", "\\:")
    fc = f"[0:v]ass='{ae}'[va];[va][2:v]overlay=x='-W+(W*t/{max(0.5,total_dur):.3f})':y=0:shortest=1[vout]"
    ve.run_cmd(["ffmpeg", "-y", "-i", str(merged_v), "-i", str(afinal), "-f", "lavfi", "-i", f"color=c=0xFFD700:s={W}x10:d={total_dur+1:.2f}", "-filter_complex", fc, "-map", "[vout]", "-map", "1:a:0", "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-b:v", "10M", "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(OUT_MP4)])
    s = f"ViralClipper v3.0 [{mode}/{layout}] | {ve.ffprobe_dur(OUT_MP4):.1f}s | {OUT_MP4.stat().st_size/1024/1024:.1f}MB | cut={st:.0f}-{st+clip_dur:.0f}s | words={len(words)}"
    SUMMARY_TXT.write_text(s, encoding="utf-8")
    print(f"[CLIPPER OK] {OUT_MP4} | {s}")

if __name__ == "__main__":
    main()
