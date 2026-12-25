#!/usr/bin/env python3
"""GVSTeams Remotion Audio v3.0 — 100% Free Multi-Voice, Emotion SFX & Mood BGM."""
import json, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_engine as ve

ROOT = Path(__file__).resolve().parent.parent

def main() -> None:
    cfg = json.loads((ROOT / "skrip.json").read_text(encoding="utf-8"))
    pub, work = ROOT / "public", ROOT / "work_remotion"
    pub.mkdir(exist_ok=True)
    if work.exists(): shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    def_voice = str(cfg.get("voice_persona") or cfg.get("voice") or "andrew_mentor")
    bgm_mood = str(cfg.get("bgm_mood") or "cinematic")
    all_words, scenes_out, afiles, sfx_ev, offset = [], [], [], [], 0.0

    for i, sc in enumerate(cfg.get("scenes", [])):
        txt = ve.clean_text(sc.get("vo_text") or sc.get("text") or "")
        spk = str(sc.get("speaker") or def_voice)
        emo = str(sc.get("emotion") or ("shock" if i == 0 else "neutral"))
        res = ve.synthesize_scene(i, txt, spk, emo, work, pad_sec=0.14)
        sfx_ev.append((offset, str(sc.get("sfx") or res["sfx"]), 0.34))
        words = res["words"]
        if not words:
            toks = txt.split(); tc = sum(max(len(t), 2) for t in toks) or 1; cur = 0.0
            for tok in toks:
                wd = res["speech_dur"] * (max(len(tok), 2) / tc)
                words.append({"text": tok, "start": cur, "end": cur + wd}); cur += wd
        for w in words:
            all_words.append({"text": w["text"], "start": round(offset + w["start"], 3), "end": round(offset + w["end"], 3)})
        sc_copy = dict(sc); sc_copy["start"] = round(offset, 3); sc_copy["duration"] = round(res["total_dur"], 3)
        scenes_out.append(sc_copy); afiles.append(res["wav"]); offset += res["total_dur"]

    al = work / "list.txt"; al.write_text("\n".join(f"file '{p.resolve()}'" for p in afiles) + "\n", encoding="utf-8")
    vof, bgm = work / "vo_full.wav", ve.build_bgm(offset, bgm_mood, ROOT, work / "bgm.wav")
    ve.run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(al), "-c:a", "pcm_s16le", str(vof)])
    ve.mix_master_audio(vof, bgm, sfx_ev, work, pub / "audio.mp3")

    data = {"use_avatar": bool(cfg.get("use_avatar", False)), "has_avatar_img": (pub / "avatar.jpg").exists(), "totalDuration": round(offset, 3), "scenes": scenes_out, "words": all_words}
    (pub / "render_data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[REMOTION AUDIO v3.0 FREE OK] {offset:.2f}s | {len(scenes_out)} scene")

if __name__ == "__main__":
    main()
