import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import renderData from "../public/render_data.json";

const ACCENT = "#D4FF00"; // Electric Lime Modern
const BG_DARK = "#09090B"; // Obsidian
const BG_LIGHT = "#F8FAFC"; // Clean Off-White

const SceneView: React.FC<{ scene: any; sceneIdx: number; totalScenes: number; durationFrames: number }> = ({
  scene,
  sceneIdx,
  totalScenes,
  durationFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isLight = sceneIdx % 2 === 1;

  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 180 } });
  const slideY = interpolate(pop, [0, 1], [60, 0]);
  const camZoom = interpolate(frame, [0, durationFrames], [1.0, 1.04], { extrapolateRight: "clamp" });
  const sceneProg = interpolate(frame, [0, Math.max(1, durationFrames)], [0, 1], { extrapolateRight: "clamp" });

  const textMain = isLight ? "#09090B" : "#FAFAFA";
  const textMuted = isLight ? "#52525B" : "#A1A1AA";
  const cardBg = isLight ? "#FFFFFF" : "rgba(24, 24, 27, 0.85)";
  const cardBorder = isLight ? "rgba(9, 9, 11, 0.08)" : "rgba(255, 255, 255, 0.1)";

  const renderCard = () => {
    if (scene.type === "price_tag") {
      return (
        <div
          style={{
            width: "100%",
            background: cardBg,
            border: `2px solid ${cardBorder}`,
            borderRadius: 36,
            padding: "56px 48px",
            boxShadow: isLight ? "0 30px 60px rgba(0,0,0,0.08)" : "0 30px 80px rgba(0,0,0,0.6)",
            textAlign: "center",
          }}
        >
          <div style={{ fontSize: 34, fontWeight: 700, color: "#EF4444", textDecoration: "line-through", marginBottom: 16 }}>
            {scene.old_price || "Rp1,5jt / bulan"}
          </div>
          <div style={{ fontSize: 150, fontWeight: 900, color: isLight ? "#09090B" : ACCENT, lineHeight: 1, letterSpacing: -4 }}>
            {scene.price || "Rp0"}
          </div>
          <div
            style={{
              display: "inline-block",
              marginTop: 28,
              background: isLight ? "#09090B" : "rgba(212,255,0,0.12)",
              color: isLight ? ACCENT : ACCENT,
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: 24,
              fontWeight: 700,
              padding: "12px 28px",
              borderRadius: 100,
            }}
          >
            {scene.sub || "TANPA LANGGANAN"}
          </div>
        </div>
      );
    }

    if (scene.type === "connect_nodes") {
      const dashOff = -frame * 4;
      return (
        <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 24 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}>
            <div style={{ flex: 1, background: cardBg, border: `2px solid ${cardBorder}`, borderRadius: 28, padding: "40px 24px", textAlign: "center" }}>
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 22, color: isLight ? "#16A34A" : ACCENT, marginBottom: 12 }}>CLIENT</div>
              <div style={{ fontSize: 42, fontWeight: 900, color: textMain }}>{scene.left_name}</div>
              <div style={{ fontSize: 24, color: textMuted, marginTop: 8 }}>{scene.left_sub}</div>
            </div>
            <svg width="90" height="40" viewBox="0 0 90 40">
              <line x1="0" y1="20" x2="90" y2="20" stroke={isLight ? "#09090B" : ACCENT} strokeWidth="6" strokeDasharray="12 10" strokeDashoffset={dashOff} strokeLinecap="round" />
            </svg>
            <div style={{ flex: 1, background: cardBg, border: `2px solid ${isLight ? "#09090B" : ACCENT}`, borderRadius: 28, padding: "40px 24px", textAlign: "center" }}>
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 22, color: isLight ? "#16A34A" : ACCENT, marginBottom: 12 }}>CLOUD</div>
              <div style={{ fontSize: 42, fontWeight: 900, color: textMain }}>{scene.right_name}</div>
              <div style={{ fontSize: 24, color: textMuted, marginTop: 8 }}>{scene.right_sub}</div>
            </div>
          </div>
        </div>
      );
    }

    if (scene.type === "download_bar") {
      const pct = Math.floor(interpolate(frame, [6, Math.floor(durationFrames * 0.85)], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
      return (
        <div style={{ width: "100%", background: "#121215", border: "2px solid rgba(255,255,255,0.1)", borderRadius: 32, padding: 40 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 30, fontWeight: 800, color: "#FFFFFF" }}>{scene.repo_name}</div>
            <div style={{ background: ACCENT, color: "#09090B", fontWeight: 900, fontSize: 20, padding: "6px 16px", borderRadius: 8 }}>60 FPS</div>
          </div>
          <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 24, color: "#A1A1AA", marginBottom: 16, display: "flex", justifyContent: "space-between" }}>
            <span>{pct >= 100 ? "✓ SELESAI & UPLOAD DRIVE" : "Rendering cloud..."}</span>
            <span style={{ color: ACCENT }}>{pct}%</span>
          </div>
          <div style={{ height: 18, background: "rgba(255,255,255,0.1)", borderRadius: 10, overflow: "hidden" }}>
            <div style={{ width: `${pct}%`, height: "100%", background: ACCENT, borderRadius: 10 }} />
          </div>
        </div>
      );
    }

    if (scene.type === "limit_cards") {
      return (
        <div style={{ display: "flex", gap: 24, width: "100%" }}>
          <div style={{ flex: 1, background: cardBg, border: `2px solid ${cardBorder}`, borderRadius: 32, padding: "48px 24px", textAlign: "center" }}>
            <div style={{ fontSize: 24, fontWeight: 800, color: textMuted, letterSpacing: 1 }}>{scene.left_title}</div>
            <div style={{ fontSize: 88, fontWeight: 900, color: isLight ? "#09090B" : ACCENT, marginTop: 12 }}>{scene.left_val}</div>
          </div>
          <div style={{ flex: 1, background: cardBg, border: `2px solid ${cardBorder}`, borderRadius: 32, padding: "48px 24px", textAlign: "center" }}>
            <div style={{ fontSize: 24, fontWeight: 800, color: textMuted, letterSpacing: 1 }}>{scene.right_title}</div>
            <div style={{ fontSize: 88, fontWeight: 900, color: textMain, marginTop: 12 }}>{scene.right_val}</div>
          </div>
        </div>
      );
    }

    // Default / Sticky Note / Comment Box -> Modern Clean Bento Card
    return (
      <div style={{ width: "100%", background: cardBg, border: `2px solid ${cardBorder}`, borderRadius: 36, padding: "48px 44px", boxShadow: "0 24px 60px rgba(0,0,0,0.2)" }}>
        <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 22, fontWeight: 800, color: isLight ? "#16A34A" : ACCENT, marginBottom: 18 }}>
          ● {scene.badge || scene.banner}
        </div>
        <div style={{ fontSize: 52, fontWeight: 900, color: textMain, lineHeight: 1.15 }}>
          {scene.card_title || scene.cta_pill || scene.banner}
        </div>
        {scene.card_sub && (
          <div style={{ fontSize: 32, color: textMuted, marginTop: 18, lineHeight: 1.4 }}>{scene.card_sub}</div>
        )}
      </div>
    );
  };

  return (
    <AbsoluteFill
      style={{
        backgroundColor: isLight ? BG_LIGHT : BG_DARK,
        backgroundImage: isLight
          ? "radial-gradient(rgba(9,9,11,0.06) 2px, transparent 2px)"
          : "radial-gradient(circle at 80% 15%, rgba(212,255,0,0.12) 0%, transparent 45%), radial-gradient(rgba(255,255,255,0.05) 2px, transparent 2px)",
        backgroundSize: isLight ? "36px 36px" : "100% 100%, 36px 36px",
        fontFamily: "'Plus Jakarta Sans', sans-serif",
        padding: "70px 64px",
      }}
    >
      {/* Top Progress Bar */}
      <div style={{ display: "flex", gap: 10, marginBottom: 56 }}>
        {Array.from({ length: totalScenes }).map((_, i) => (
          <div key={i} style={{ flex: 1, height: 6, borderRadius: 3, background: isLight ? "rgba(9,9,11,0.12)" : "rgba(255,255,255,0.15)", overflow: "hidden" }}>
            <div style={{ height: "100%", width: i < sceneIdx ? "100%" : i === sceneIdx ? `${sceneProg * 100}%` : "0%", background: isLight ? "#09090B" : ACCENT }} />
          </div>
        ))}
      </div>

      {/* Kicker + Big Modern Title */}
      <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 24, fontWeight: 700, color: isLight ? "#52525B" : ACCENT, letterSpacing: 2, marginBottom: 18 }}>
        0{sceneIdx + 1} / {scene.banner}
      </div>

      <div
        style={{
          flex: 1,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          marginBottom: 220,
          transform: `translateY(${slideY}px) scale(${camZoom})`,
          opacity: pop,
        }}
      >
        {renderCard()}
      </div>
    </AbsoluteFill>
  );
};

export const GvsVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const activeWordIdx = (renderData.words || []).findIndex((w: any) => t >= w.start && t <= w.end);
  const chunkSize = 3;
  const chunkIdx = activeWordIdx >= 0 ? Math.floor(activeWordIdx / chunkSize) : -1;
  const visibleWords = chunkIdx >= 0 ? renderData.words.slice(chunkIdx * chunkSize, chunkIdx * chunkSize + chunkSize) : [];

  return (
    <AbsoluteFill style={{ backgroundColor: BG_DARK }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@700;800&family=Plus+Jakarta+Sans:wght@600;800;900&display=swap');
      `}</style>
      <Audio src={staticFile("audio.mp3")} />

      {(renderData.scenes || []).map((sc: any, i: number) => {
        const durF = Math.max(1, Math.round(sc.duration * fps));
        return (
          <Sequence key={i} from={Math.round(sc.start * fps)} durationInFrames={durF}>
            <SceneView scene={sc} sceneIdx={i} totalScenes={renderData.scenes.length} durationFrames={durF} />
          </Sequence>
        );
      })}

      {/* Modern Clean Caption (Tanpa Kotak Merah/Kuning Jadul) */}
      {visibleWords.length > 0 && (
        <div style={{ position: "absolute", bottom: 260, left: 56, right: 56, display: "flex", justifyContent: "center" }}>
          <div
            style={{
              background: "rgba(9, 9, 11, 0.88)",
              backdropFilter: "blur(12px)",
              padding: "18px 34px",
              borderRadius: 22,
              border: "1.5px solid rgba(255,255,255,0.14)",
              boxShadow: "0 20px 50px rgba(0,0,0,0.45)",
              display: "flex",
              gap: 16,
              flexWrap: "wrap",
              justifyContent: "center",
            }}
          >
            {visibleWords.map((w: any, idx: number) => {
              const isNow = t >= w.start && t <= w.end;
              return (
                <span
                  key={idx}
                  style={{
                    fontFamily: "'Plus Jakarta Sans', sans-serif",
                    fontSize: 48,
                    fontWeight: 900,
                    color: isNow ? ACCENT : "#FFFFFF",
                    transform: isNow ? "scale(1.06)" : "scale(1)",
                  }}
                >
                  {w.text}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
