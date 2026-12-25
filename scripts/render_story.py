#!/usr/bin/env python3
"""GVSTeams Viral Studio v3.0 — 5 Non-Remotion Styles, Free Multi-Voice, Emotion SFX & Signature Card."""
import base64, hashlib, json, os, re, shutil, sys, urllib.parse
from collections import Counter
from pathlib import Path
try: import requests
except ImportError: requests = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_engine as ve

ROOT = Path(__file__).resolve().parent.parent
SKRIP_PATH, WORK, OUT_MP4 = ROOT / "skrip.json", ROOT / "work_studio", ROOT / "out.mp4"
SUMMARY_TXT = WORK / "render_summary.txt"
FPS, W, H, XFADE_SEC, PAD_SEC = 30, 1080, 1920, 0.25, 0.16
UA = {"User-Agent": "GVSTeamsViralStudio/3.0 (+https://github.com/hidayatmulia22-GVS/GVS-Teams)"}

STYLE_ANCHORS = {
    "cinematic": "cinematic editorial photography, moody golden hour rim lighting, 35mm f/1.8 shallow depth of field, rich film color grading, vertical 9:16, dark lower third negative space, no text, no watermark",
    "news": "modern broadcast photojournalism, crisp studio contrast, dramatic documentary lighting, sharp focus, vertical 9:16, dark lower third negative space, no text, no watermark",
    "split": "vivid high-energy vertical photography, crisp contrast, dynamic action subject, ultra realistic, no text, no watermark",
    "kinetic": "hyper vivid punchy commercial photography, dramatic high contrast rim light, ultra sharp modern aesthetic, vertical 9:16, no text, no watermark",
    "drama": "moody low-key cinematic still frame, chiaroscuro lighting, deep shadows, emotional atmosphere, 35mm film grain, no text, no watermark",
}
STOPWORDS = {"ultra","realistic","cinematic","lighting","high","resolution","style","shot","view","scene","showing","about","with","from","into","over","under","clean","aesthetic","professional","dramatic","massive","beautiful","epic","scale","background","modern","soft","natural","vertical","framing","depth","field","bokeh","tones","dark","bright"}

def _save_img(stem: Path, data: bytes) -> Path | None:
    if len(data) < 12_000: return None
    ext = ".jpg" if data[:3] == b"\xff\xd8\xff" else (".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else (".webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else ""))
    if not ext: return None
    out = stem.with_suffix(ext); out.write_bytes(data); return out

def _keywords(prompt: str, n: int = 4) -> str:
    clean = re.sub(r"'[^']*'|\"[^\"]*\"", " ", prompt or "")
    words = list(dict.fromkeys(w for w in re.findall(r"[A-Za-z]{3,}", clean) if w.lower() not in STOPWORDS))
    return " ".join(words[:n]) or "cinematic city"

def _free_photo(query: str, stem: Path, used: set[str]):
    if requests is None: return None, ""
    try:
        r = requests.get("https://api.openverse.org/v1/images/", params={"q": query, "page_size": 8, "mature": "false"}, headers=UA, timeout=15)
        if r.status_code == 200:
            for it in r.json().get("results", []):
                u = it.get("url") or ""
                if not u or u in used or (it.get("width") or 999) < 600 or (it.get("height") or 999) < 500: continue
                try:
                    ir = requests.get(u, headers=UA, timeout=16)
                    if ir.status_code == 200 and (sv := _save_img(stem, ir.content)): used.add(u); return sv, "Openverse"
                except Exception: continue
    except Exception as exc: print(f"[IMG][Openverse skip] {exc}")
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", params={"action":"query","generator":"search","gsrnamespace":"6","gsrsearch":f"{query} filetype:bitmap","gsrlimit":"8","prop":"imageinfo","iiprop":"url|size|mime","iiurlwidth":"1280","format":"json"}, headers=UA, timeout=15)
        if r.status_code == 200:
            for pg in (r.json().get("query", {}).get("pages") or {}).values():
                inf = (pg.get("imageinfo") or [{}])[0]
                if inf.get("mime") not in ("image/jpeg", "image/png", "image/webp") or int(inf.get("width") or 0) < 600: continue
                u = inf.get("thumburl") or inf.get("url") or ""
                if not u or u in used: continue
                try:
                    ir = requests.get(u, headers=UA, timeout=18)
                    if ir.status_code == 200 and (sv := _save_img(stem, ir.content)): used.add(u); return sv, "Wikimedia"
                except Exception: continue
    except Exception as exc: print(f"[IMG][Wikimedia skip] {exc}")
    return None, ""

def fetch_visual(tag: str, prompt: str, style: str, seed: int, allow_broll: bool, used: set[str]):
    stem, vid_path = WORK / f"vis_{tag}", WORK / f"broll_{tag}.mp4"
    full_prompt = f"{prompt.strip()}, {STYLE_ANCHORS.get(style, STYLE_ANCHORS['cinematic'])}"
    kw = _keywords(prompt, 4)
    has_ai = any(os.getenv(k, "").strip() for k in ("HF_TOKEN", "CF_API_TOKEN", "NVIDIA_API_KEY"))

    pk = os.getenv("PEXELS_API_KEY", "").strip()
    if (allow_broll or not has_ai) and pk and requests is not None:
        try:
            r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": pk}, params={"query": kw, "orientation": "portrait", "per_page": 5}, timeout=14)
            if r.status_code == 200:
                for v in r.json().get("videos", []):
                    fs = sorted(v.get("video_files", []), key=lambda x: abs((x.get("width") or 0) - 1080))
                    u = fs[0].get("link") if fs else ""
                    if u and u not in used:
                        vr = requests.get(u, timeout=26)
                        if vr.status_code == 200 and len(vr.content) > 50_000: used.add(u); vid_path.write_bytes(vr.content); return vid_path, True, "Pexels"
        except Exception as exc: print(f"[BROLL][Pexels skip {tag}] {exc}")

    hf = os.getenv("HF_TOKEN", "").strip()
    if hf and requests is not None:
        for mdl, pay in (("black-forest-labs/FLUX.1-schnell", {"inputs": full_prompt, "parameters": {"width": 768, "height": 1344}}), ("stabilityai/stable-diffusion-xl-base-1.0", {"inputs": full_prompt})):
            try:
                r = requests.post(f"https://router.huggingface.co/hf-inference/models/{mdl}", headers={"Authorization": f"Bearer {hf}"}, json=pay, timeout=55)
                if r.status_code == 200 and (sv := _save_img(stem, r.content)): return sv, False, f"HF-{mdl.split('/')[-1][:8]}"
            except Exception as exc: print(f"[IMG][HF skip {tag}] {exc}")

    cfa, cft = os.getenv("CF_ACCOUNT_ID", "").strip(), os.getenv("CF_API_TOKEN", "").strip()
    if cfa and cft and requests is not None:
        try:
            r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{cfa}/ai/run/@cf/black-forest-labs/flux-1-schnell", headers={"Authorization": f"Bearer {cft}"}, json={"prompt": full_prompt[:800], "steps": 4}, timeout=45)
            if r.status_code == 200:
                raw = base64.b64decode(r.json().get("result", {}).get("image", "")) if "json" in r.headers.get("Content-Type", "") else r.content
                if (sv := _save_img(stem, raw)): return sv, False, "CF-FLUX"
        except Exception as exc: print(f"[IMG][CF skip {tag}] {exc}")

    nv = os.getenv("NVIDIA_API_KEY", "").strip()
    if nv and requests is not None:
        try:
            r = requests.post("https://ai.api.nvidia.com/v1/genai/stabilityai/stable-diffusion-3-medium", headers={"Authorization": f"Bearer {nv}", "Accept": "application/json"}, json={"prompt": full_prompt[:900], "cfg_scale": 5, "aspect_ratio": "9:16", "seed": seed, "steps": 30}, timeout=60)
            if r.status_code == 200 and (b64 := r.json().get("image")) and (sv := _save_img(stem, base64.b64decode(b64))): return sv, False, "NVIDIA-SD3"
        except Exception as exc: print(f"[IMG][NVIDIA skip {tag}] {exc}")

    for q in (kw, " ".join(kw.split()[:2]) or kw):
        sv, prov = _free_photo(q, stem, used)
        if sv: return sv, False, prov

    if requests is not None:
        try:
            r = requests.get(f"https://image.pollinations.ai/prompt/{urllib.parse.quote(full_prompt[:420])}?width=768&height=1344&model=flux&seed={seed}&nologo=true", headers=UA, timeout=35)
            if r.status_code == 200 and (sv := _save_img(stem, r.content)): return sv, False, "Pollinations"
        except Exception as exc: print(f"[IMG][Pollinations skip {tag}] {exc}")

    fb = stem.with_suffix(".png")
    pal = ("0x0f172a", "0x1e1b4b", "0x14281d", "0x271515", "0x172554", "0x1f192f")
    ve.run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={pal[seed % len(pal)]}:s={W}x{H}:d=1", "-frames:v", "1", str(fb)])
    return fb, False, "Fallback"

def _clip_vf(media_w: int, media_h: int, is_vid: bool, rig: int, frames: int, style: str, emotion: str, is_sig: bool) -> str:
    if is_vid:
        base = f"scale={media_w}:{media_h}:force_original_aspect_ratio=increase:flags=lanczos,crop={media_w}:{media_h},fps={FPS}"
    else:
        ow, oh = media_w * 2, media_h * 2
        z_amt = 0.16 if emotion in ("shock", "urgent", "hype", "excited") or style == "kinetic" else 0.11
        zps = (
            f"zoompan=z='1+{z_amt}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={media_w}x{media_h}:fps={FPS}",
            f"zoompan=z='{1+z_amt}-{z_amt}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={media_w}x{media_h}:fps={FPS}",
            f"zoompan=z='1.10':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s={media_w}x{media_h}:fps={FPS}",
            f"zoompan=z='1.10':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s={media_w}x{media_h}:fps={FPS}",
        )
        base = f"scale={ow}:{oh}:force_original_aspect_ratio=increase:flags=lanczos,crop={ow}:{oh},{zps[rig % 4]}"
    if is_sig:
        return base + ",boxblur=10:2,eq=brightness=-0.25:contrast=1.08:saturation=0.85,format=yuv420p"
    if style == "news":
        return base + ",eq=contrast=1.08:saturation=1.08,unsharp=3:3:0.6,format=yuv420p"
    if style == "kinetic":
        return base + ",eq=contrast=1.12:saturation=1.22,unsharp=3:3:0.7,format=yuv420p"
    if style == "drama":
        return base + ",eq=contrast=1.10:brightness=-0.05:saturation=0.88,vignette=PI/3.5,format=yuv420p"
    return base + ",eq=contrast=1.06:saturation=1.12,unsharp=3:3:0.5,format=yuv420p"

def render_clip(idx: int, media: Path, is_vid: bool, dur: float, style: str, emotion: str, is_sig: bool, media_bot: Path | None = None, bot_vid: bool = False) -> Path:
    out, frames = WORK / f"clip_{idx:02d}.mp4", max(15, int(round(dur * FPS)))
    if style == "split" and not is_sig and media_bot is not None:
        top_vf = _clip_vf(W, 1076, is_vid, idx, frames, style, emotion, False)
        bot_vf = _clip_vf(W, 844, bot_vid, idx + 1, frames, style, emotion, False)
        in_t = ["-stream_loop", "-1", "-i", str(media)] if is_vid else ["-i", str(media)]
        in_b = ["-stream_loop", "-1", "-i", str(media_bot)] if bot_vid else ["-i", str(media_bot)]
        flt = f"[0:v]{top_vf}[vt];[1:v]{bot_vf}[vb];[vt][vb]vstack=inputs=2,drawbox=x=0:y=1072:w={W}:h=8:color=0xFFD700@0.95:t=fill,drawbox=x=0:y=980:w={W}:h=240:color=black@0.42:t=fill,format=yuv420p[vout]"
        ve.run_cmd(["ffmpeg", "-y"] + in_t + in_b + ["-filter_complex", flt, "-map", "[vout]", "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out)])
        return out

    vf = _clip_vf(W, H, is_vid, idx, frames, style, emotion, is_sig)
    if is_sig:
        vf += f",drawbox=x=70:y=620:w={W-140}:h=660:color=0x090D16@0.82:t=fill,drawbox=x=70:y=620:w={W-140}:h=660:color=0xFFD700@0.90:t=5"
    elif style == "news":
        vf += f",drawbox=x=0:y=78:w={W}:h=92:color=0xB91C1C@0.92:t=fill,drawbox=x=0:y=1530:w={W}:h=180:color=0x0F172A@0.90:t=fill,drawbox=x=0:y=1530:w={W}:h=8:color=0xEF4444@0.98:t=fill"
    elif style == "drama":
        vf += f",drawbox=x=0:y=0:w={W}:h=130:color=black@0.95:t=fill,drawbox=x=0:y={H-130}:w={W}:h=130:color=black@0.95:t=fill,drawbox=x=0:y={int(H*0.64)}:w={W}:h={int(H*0.36)}:color=black@0.40:t=fill"
    else:
        vf += f",drawbox=x=0:y={int(H*0.64)}:w={W}:h={int(H*0.36)}:color=black@0.44:t=fill"

    in_args = ["-stream_loop", "-1", "-i", str(media)] if is_vid else ["-i", str(media)]
    ve.run_cmd(["ffmpeg", "-y"] + in_args + ["-vf", vf, "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(out)])
    return out

def _ts(s: float) -> str:
    s = max(0.0, s); return f"{int(s//3600)}:{int((s%3600)//60):02d}:{s%60:05.2f}"
def _esc(t: str) -> str:
    return (t or "").replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ").strip()

def build_ass(meta: list[dict], style: str, total_dur: float, ticker: str, brand: str, ass_path: Path) -> None:
    cap_mv = 780 if style == "split" else (440 if style == "news" else 360)
    head_mv = 100 if style == "news" else (185 if style == "drama" else 175)
    head_sz = 46 if style == "news" else (62 if style == "kinetic" else 54)
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,66,&H00FFFFFF,&H0000D7FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,3,2,68,68,{cap_mv},1
Style: Head,DejaVu Sans,{head_sz},&H0000D7FF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,4,2,8,60,60,{head_mv},1
Style: NewsBar,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,2,0,8,40,40,104,1
Style: Ticker,DejaVu Sans,38,&H00FFFFFF,&H0000D7FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,1,0,0,260,1
Style: Sig,DejaVu Sans,52,&H00FFFFFF,&H0000D7FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3,2,5,115,115,0,1
Style: SigTag,DejaVu Sans,34,&H0000D7FF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,2,0,5,115,115,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if style == "news":
        ev.append(f"Dialogue: 2,{_ts(0)},{_ts(total_dur)},NewsBar,,0,0,0,,LIVE  •  BREAKING NEWS  •  {_esc(brand).upper()}")
        tk_txt = _esc(ticker or "UPDATE TERBARU  •  TONTON SAMPAI AKHIR UNTUK PESAN PENTING").upper()
        for k in range(int(total_dur // 9) + 1):
            st, en = k * 9.0, min(total_dur, (k + 1) * 9.0 + 0.2)
            ev.append(f"Dialogue: 2,{_ts(st)},{_ts(en)},Ticker,,0,0,0,,{{\\move(1120,1625,-1400,1625)}}{tk_txt}   •   {tk_txt}")

    for sm in meta:
        t0, sp = sm["start"], sm["speech_dur"]
        if sm.get("is_sig"):
            q = _esc(sm["vo_text"])
            ev.append(f"Dialogue: 2,{_ts(t0)},{_ts(t0 + sm['total_dur'])},SigTag,,0,0,0,,{{\\pos(540,710)\\fad(180,220)}}PESAN KHAS  •  {_esc(brand).upper()}")
            ev.append(f"Dialogue: 2,{_ts(t0)},{_ts(t0 + sm['total_dur'])},Sig,,0,0,0,,{{\\pos(540,950)\\fad(220,250)}}\"{q}\"")
            ev.append(f"Dialogue: 2,{_ts(t0)},{_ts(t0 + sm['total_dur'])},SigTag,,0,0,0,,{{\\pos(540,1210)\\fad(260,250)}}SIMPAN & BAGIKAN VIDEO INI")
            continue
        if (hd := _esc(sm.get("headline", "")).upper()) and style != "news":
            ev.append(f"Dialogue: 1,{_ts(t0)},{_ts(t0 + min(sp, 2.3))},Head,,0,0,0,,{{\\fad(100,180)}}{hd}")
        elif hd and style == "news":
            ev.append(f"Dialogue: 2,{_ts(t0)},{_ts(t0 + min(sp, 3.0))},Head,,0,0,0,,{{\\pos(540,220)\\fad(100,180)}}{hd}")
        if (wb := sm.get("words") or []):
            for i in range(0, len(wb), 3):
                grp = wb[i:i+3]
                gs, ge = t0 + min(sp - 0.1, grp[0]["start"]), t0 + min(sp, grp[-1]["end"] + 0.06)
                for j in range(len(grp)):
                    ws = t0 + min(sp - 0.05, grp[j]["start"])
                    we = max(ws + 0.08, t0 + min(sp, (grp[j+1]["start"] if j+1 < len(grp) else grp[j]["end"] + 0.06)))
                    st = " ".join(f"{{\\c&H00D7FF&}}{_esc(g['text']).upper()}{{\\c&H00FFFFFF&}}" if k == j else _esc(g["text"]).upper() for k, g in enumerate(grp))
                    ev.append(f"Dialogue: 0,{_ts(max(gs, ws))},{_ts(min(ge, we))},Cap,,0,0,0,,{st}")
            continue
        words = _esc(sm["vo_text"]).split()
        if not words: continue
        chunks = [words[i:i+3] for i in range(0, len(words), 3)]
        tc, cur = max(1, sum(len("".join(c)) for c in chunks)), t0
        for ci, cw in enumerate(chunks):
            en = (t0 + sp) if ci == len(chunks) - 1 else min(t0 + sp, cur + sp * max(0.12, len("".join(cw)) / tc))
            hi = max(range(len(cw)), key=lambda j: len(cw[j]))
            st = " ".join(f"{{\\c&H00D7FF&}}{w.upper()}{{\\c&H00FFFFFF&}}" if j == hi else w.upper() for j, w in enumerate(cw))
            ev.append(f"Dialogue: 0,{_ts(cur)},{_ts(max(cur + 0.15, en))},Cap,,0,0,0,,{st}"); cur = en
    ass_path.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")

def main() -> None:
    if not SKRIP_PATH.exists(): raise SystemExit("skrip.json tidak ditemukan!")
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True, exist_ok=True)
    data = json.loads(SKRIP_PATH.read_text(encoding="utf-8"))
    scenes = list(data.get("scenes", []))
    if not scenes: raise SystemExit("skrip.json kosong!")

    style = str(data.get("style", "cinematic")).lower()
    if style not in STYLE_ANCHORS: style = "cinematic"
    def_voice = str(data.get("voice_persona") or data.get("voice") or ("ardi_tegas" if style == "news" else "andrew_mentor"))
    bgm_mood = str(data.get("bgm_mood") or ("news" if style == "news" else ("drama" if style == "drama" else ("hype" if style == "kinetic" else "cinematic"))))
    brand = str(data.get("brand_signoff") or "GVSTeams").strip()
    sig_msg = str(data.get("signature_message", "Simpan video ini sekarang. Yang cepat belajar, dialah yang menang.")).strip()
    sig_spk = str(data.get("signature_speaker") or "siti_story")
    if sig_msg and not any(sc.get("is_signature") for sc in scenes):
        scenes.append({"headline": "PESAN KHAS", "vo_text": sig_msg, "speaker": sig_spk, "emotion": "signature", "sfx": "signature_chime", "image_prompt": scenes[-1].get("image_prompt", "moody gold light"), "is_signature": True})

    seed = int(hashlib.md5(json.dumps(scenes, sort_keys=True).encode()).hexdigest()[:6], 16) % 100000
    print(f"[VIRAL STUDIO v3.0] {len(scenes)} scene | style={style} | bgm={bgm_mood} | free_tts=100%")
    afiles, cfiles, meta, sfx_ev, used = [], [], [], [], set()
    voices_used, emos_used, vis_used = Counter(), Counter(), Counter()
    cursor, n = 0.0, len(scenes)
    ticker = "  •  ".join(str(s.get("headline", "")).strip() for s in scenes if s.get("headline") and not s.get("is_signature"))

    for i, sc in enumerate(scenes):
        is_sig = bool(sc.get("is_signature"))
        vo = ve.clean_text(sc.get("vo_text") or sc.get("text") or "")
        hd = str(sc.get("headline") or sc.get("banner") or "").strip()
        spk = str(sc.get("speaker") or (sig_spk if is_sig else def_voice))
        emo = str(sc.get("emotion") or ("signature" if is_sig else ("authority" if style == "news" else ("shock" if i == 0 else "neutral"))))
        pr = str(sc.get("image_prompt") or f"cinematic scene representing {hd or vo[:50]}")

        res = ve.synthesize_scene(i, vo, spk, emo, WORK, pad_sec=(0.45 if is_sig else PAD_SEC))
        sfx_kind = str(sc.get("sfx") or res["sfx"])
        if i == 0 and style == "news": sfx_kind = "news_sting"
        sfx_ev.append((max(0.0, cursor), sfx_kind, 0.55 if is_sig else 0.36))

        cd = res["total_dur"] + (XFADE_SEC if i < n - 1 else 0.0)
        mp, iv, vp = fetch_visual(f"{i:02d}a", pr, style, seed + i, allow_broll=(i % 2 == 1 and not is_sig), used=used)
        mp_bot, iv_bot = None, False
        if style == "split" and not is_sig:
            bpr = str(sc.get("broll_prompt") or f"dynamic urban motion {hd or vo[:30]}")
            mp_bot, iv_bot, vp2 = fetch_visual(f"{i:02d}b", bpr, "kinetic", seed + i + 50, allow_broll=True, used=used)
            vis_used[vp2] += 1
        cp = render_clip(i, mp, iv, cd, style, emo, is_sig, mp_bot, iv_bot)
        afiles.append(res["wav"]); cfiles.append(cp)
        voices_used[res["persona"]] += 1; emos_used[res["emotion"]] += 1; vis_used[vp] += 1
        meta.append({"start": cursor, "speech_dur": res["speech_dur"], "total_dur": res["total_dur"], "vo_text": vo, "headline": hd, "words": res["words"], "is_sig": is_sig})
        print(f"  Scene {i+1}/{n}: {res['speech_dur']:.2f}s | spk={res['persona']} | emo={res['emotion']} | sfx={sfx_kind} | vis={vp}")
        cursor += res["total_dur"]

    al = WORK / "audio_list.txt"; al.write_text("\n".join(f"file '{p.resolve()}'" for p in afiles) + "\n", encoding="utf-8")
    vof, bgm, afinal = WORK / "vo_full.wav", ve.build_bgm(cursor, bgm_mood, ROOT, WORK / "bgm.wav"), WORK / "audio_final.m4a"
    ve.run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(al), "-c:a", "pcm_s16le", str(vof)])
    ve.mix_master_audio(vof, bgm, sfx_ev, WORK, afinal)

    vm = WORK / "video_merged.mp4"
    if n == 1: shutil.copy2(cfiles[0], vm)
    else:
        ins = [x for cf in cfiles for x in ("-i", str(cf))]
        trs = ("fade", "wipeleft", "smoothleft", "dissolve", "slideright")
        flt, pl, off = [], "[0:v]", 0.0
        for i in range(1, n):
            off += meta[i - 1]["total_dur"]; ol = f"[v{i}]"
            flt.append(f"{pl}[{i}:v]xfade=transition={trs[(i-1)%len(trs)]}:duration={XFADE_SEC:.2f}:offset={off:.3f}{ol}"); pl = ol
        ve.run_cmd(["ffmpeg", "-y"] + ins + ["-filter_complex", ";".join(flt), "-map", pl, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(vm)])

    ass = WORK / "captions.ass"; build_ass(meta, style, cursor, ticker, brand, ass)
    ae = str(ass.resolve()).replace("\\", "/").replace(":", "\\:")
    bar_col = "0xEF4444" if style == "news" else "0xFFD700"
    fc = f"[0:v]ass='{ae}'[va];[va][2:v]overlay=x='-W+(W*t/{max(0.5,cursor):.3f})':y=0:shortest=1[vout]"
    ve.run_cmd(["ffmpeg", "-y", "-i", str(vm), "-i", str(afinal), "-f", "lavfi", "-i", f"color=c={bar_col}:s={W}x10:d={cursor+1:.2f}", "-filter_complex", fc, "-map", "[vout]", "-map", "1:a:0", "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-b:v", "10M", "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(OUT_MP4)])
    s = f"ViralStudio v3.0 [{style}] | {ve.ffprobe_dur(OUT_MP4):.1f}s | {OUT_MP4.stat().st_size/1024/1024:.1f}MB | Voices: {','.join(f'{k}:{v}' for k,v in voices_used.items())} | Vis: {','.join(f'{k}:{v}' for k,v in vis_used.items())}"
    SUMMARY_TXT.write_text(s, encoding="utf-8")
    print(f"[VIRAL STUDIO OK] {OUT_MP4} | {s}")

if __name__ == "__main__":
    main()
