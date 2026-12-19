import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import renderData from "../public/render_data.json";

const WALLS: Record<string, { bg: string; accent: string }> = {
  green: { bg: "radial-gradient(circle at 50% 20%, #10B981 0%, #065F46 60%, #022C22 100%)", accent: "#A7F3D0" },
  orange: { bg: "radial-gradient(circle at 50% 20%, #F97316 0%, #C2410C 60%, #431407 100%)", accent: "#FED7AA" },
  blue: { bg: "radial-gradient(circle at 50% 20%, #3B82F6 0%, #1D4ED8 60%, #0F172A 100%)", accent: "#BFDBFE" },
  teal: { bg: "radial-gradient(circle at 50% 20%, #14B8A6 0%, #0F766E 60%, #042F2E 100%)", accent: "#99F6E4" },
  red: { bg: "radial-gradient(circle at 50% 20%, #EF4444 0%, #B91C1C 60%, #450A0A 100%)", accent: "#FECACA" },
  purple: { bg: "radial-gradient(circle at 50% 20%, #8B5CF6 0%, #5B21B6 60%, #1E1B4B 100%)", accent: "#DDD6FE" },
};

const PhoneIcon = () => (
  <svg width="78" height="78" viewBox="0 0 24 24" fill="none">
    <rect x="5" y="2" width="14" height="20" rx="3" fill="#0F172A" stroke="#38BDF8" strokeWidth="1.8" />
    <path d="M9 18H15" stroke="#38BDF8" strokeWidth="2" strokeLinecap="round" />
    <path d="M8.5 7.5L11 10L8.5 12.5" stroke="#4ADE80" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M12.5 12.5H15.5" stroke="#4ADE80" strokeWidth="2" strokeLinecap="round" />
  </svg>
);

const CloudIcon = () => (
  <svg width="84" height="84" viewBox="0 0 24 24" fill="none">
    <path
      d="M6.5 19H17.5C19.985 19 22 16.985 22 14.5C22 12.156 20.207 10.231 17.917 10.02C17.213 6.588 14.178 4 10.5 4C6.358 4 3 7.358 3 11.5C3 11.842 3.023 12.178 3.067 12.508C1.838 13.307 1 14.69 1 16.25C1 17.769 2.231 19 3.75 19H6.5Z"
      fill="#0F172A"
      stroke="#C8FF00"
      strokeWidth="1.8"
    />
    <path d="M12 9V15M12 15L9.5 12.5M12 15L14.5 12.5" stroke="#C8FF00" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const CursorSVG: React.FC<{ x: number; y: number; clicking?: boolean }> = ({ x, y, clicking }) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      zIndex: 60,
      transform: `scale(${clicking ? 0.82 : 1})`,
      filter: "drop-shadow(0 8px 14px rgba(0,0,0,0.45))",
    }}
  >
    <svg width="56" height="56" viewBox="0 0 24 24" fill="none">
      <path d="M4 2L20 10.5L12.5 13L9.5 21L4 2Z" fill="#FFFFFF" stroke="#0F172A" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  </div>
);

const MascotFallback: React.FC<{ t: number }> = ({ t }) => {
  const blink = Math.floor(t * 2) % 7 === 0 && (t * 2) % 1 < 0.14;
  return (
    <svg width="100%" height="100%" viewBox="0 0 120 120">
      <rect width="120" height="120" rx="60" fill="#0F172A" />
      <circle cx="60" cy="64" r="40" fill="#1E293B" stroke="#C8FF00" strokeWidth="4" />
      <rect x="34" y="46" width="52" height="30" rx="14" fill="#090D16" />
      <ellipse cx="48" cy="61" rx="6" ry={blink ? 1.5 : 7} fill="#C8FF00" />
      <ellipse cx="72" cy="61" rx="6" ry={blink ? 1.5 : 7} fill="#C8FF00" />
      <path d="M50 86 Q60 94 70 86" stroke="#C8FF00" strokeWidth="4" strokeLinecap="round" fill="none" />
      <line x1="60" y1="24" x2="60" y2="12" stroke="#C8FF00" strokeWidth="4" strokeLinecap="round" />
      <circle cx="60" cy="10" r="5" fill="#FDE047" />
    </svg>
  );
};

const TapedBanner: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 11, stiffness: 260 } });
  const scale = interpolate(pop, [0, 1], [0.75, 1]);

  return (
    <div
      style={{
        position: "relative",
        display: "inline-block",
        marginTop: 120,
        transform: `scale(${scale}) rotate(-1.5deg)`,
        opacity: pop,
        zIndex: 10,
      }}
    >
      <div
        style={{
          position: "absolute",
          top: -16,
          left: -24,
          width: 82,
          height: 28,
          background: "rgba(254, 243, 199, 0.85)",
          transform: "rotate(-24deg)",
          boxShadow: "0 3px 8px rgba(0,0,0,0.25)",
          zIndex: 3,
        }}
      />
      <div
        style={{
          position: "absolute",
          top: -16,
          right: -24,
          width: 82,
          height: 28,
          background: "rgba(254, 243, 199, 0.85)",
          transform: "rotate(24deg)",
          boxShadow: "0 3px 8px rgba(0,0,0,0.25)",
          zIndex: 3,
        }}
      />
      <div
        style={{
          background: "#FFFFFF",
          color: "#0F172A",
          fontSize: 48,
          fontWeight: 900,
          letterSpacing: 1.5,
          padding: "20px 46px",
          borderRadius: 12,
          boxShadow: "0 18px 36px rgba(0,0,0,0.38)",
          textTransform: "uppercase",
        }}
      >
        {text}
      </div>
    </div>
  );
};

const SceneView: React.FC<{ scene: any; sceneIdx: number; totalScenes: number; durationFrames: number }> = ({
  scene,
  sceneIdx,
  totalScenes,
  durationFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame: frame - 2, fps, config: { damping: 12, stiffness: 230 } });
  const ySlide = interpolate(pop, [0, 1], [70, 0]);
  const wallCfg = WALLS[scene.wall || "green"] || WALLS.green;

  // Continuous subtle 3D camera motion (never static)
  const camScale = interpolate(frame, [0, durationFrames], [0.98, 1.03], { extrapolateRight: "clamp" });
  const tiltY = Math.sin(frame / 35) * 3;
  const gridShift = (frame * 0.8) % 44;

  const sceneProgress = interpolate(frame, [0, Math.max(1, durationFrames)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const renderBody = () => {
    // 1. PRICE TAG Rp0 + SHIMMER + CONFETTI BURST
    if (scene.type === "price_tag") {
      const swing = Math.sin(frame / 13) * 3.5;
      const shimmerX = interpolate(frame % 75, [0, 75], [-200, 700]);
      const burst = spring({ frame: frame - 10, fps, config: { damping: 14, stiffness: 180 } });

      return (
        <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", width: "100%" }}>
          {/* Confetti / Sparkle Burst */}
          {[
            { x: -330, y: -120, c: "#FDE047" },
            { x: 340, y: -110, c: "#C8FF00" },
            { x: -310, y: 150, c: "#38BDF8" },
            { x: 320, y: 140, c: "#F472B6" },
            { x: 0, y: -210, c: "#FFFFFF" },
          ].map((dot, idx) => (
            <div
              key={idx}
              style={{
                position: "absolute",
                width: 22,
                height: 22,
                borderRadius: idx % 2 === 0 ? 11 : 4,
                background: dot.c,
                transform: `translate(${dot.x * burst}px, ${dot.y * burst}px) rotate(${frame * 3}deg) scale(${interpolate(burst, [0, 1], [0, 1])})`,
                opacity: interpolate(burst, [0, 0.8, 1], [0, 1, 0.85]),
              }}
            />
          ))}

          {scene.old_price && (
            <div
              style={{
                fontSize: 44,
                fontWeight: 900,
                color: "rgba(255,255,255,0.85)",
                textDecoration: "line-through",
                textDecorationColor: "#EF4444",
                textDecorationThickness: 7,
                marginBottom: 24,
                letterSpacing: 1,
              }}
            >
              {scene.old_price}
            </div>
          )}

          <div
            style={{
              position: "relative",
              background: "#FAF8F2",
              border: "8px solid #0F172A",
              borderRadius: 36,
              padding: "56px 96px 56px 120px",
              boxShadow: "0 30px 60px rgba(0,0,0,0.45)",
              transform: `rotate(${-2.5 + swing}deg) scale(${interpolate(pop, [0, 1], [0.7, 1])})`,
              overflow: "hidden",
            }}
          >
            {/* Shimmer Effect */}
            <div
              style={{
                position: "absolute",
                top: -40,
                bottom: -40,
                left: shimmerX,
                width: 90,
                background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.7), transparent)",
                transform: "skewX(-22deg)",
              }}
            />
            <div
              style={{
                position: "absolute",
                left: 38,
                top: "50%",
                transform: "translateY(-50%)",
                width: 36,
                height: 36,
                borderRadius: 18,
                background: "#065F46",
                border: "6px solid #0F172A",
              }}
            />
            <div style={{ fontSize: 148, fontWeight: 900, color: "#15803D", lineHeight: 1 }}>
              {scene.price || "Rp0"}
            </div>
            <div style={{ fontSize: 32, fontWeight: 900, color: "#334155", marginTop: 12, textAlign: "center", letterSpacing: 1 }}>
              {scene.sub || "TANPA LANGGANAN"}
            </div>
          </div>
        </div>
      );
    }

    // 2. STICKY NOTE + KARTU UTAMA (POSISI RAPI, TIDAK MENIMPA BADGE)
    if (scene.type === "sticky_note") {
      const notePop = spring({ frame: frame - 14, fps, config: { damping: 11, stiffness: 220 } });
      return (
        <div style={{ position: "relative", width: "92%", display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div
            style={{
              width: "100%",
              background: "#FFFFFF",
              borderRadius: 30,
              padding: "46px 44px",
              boxShadow: "0 28px 60px rgba(0,0,0,0.4)",
              border: "4px solid rgba(15,23,42,0.12)",
              transform: `translateY(${ySlide}px)`,
            }}
          >
            <div
              style={{
                display: "inline-block",
                background: "#0F172A",
                color: "#C8FF00",
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: 23,
                fontWeight: 800,
                padding: "9px 20px",
                borderRadius: 10,
                marginBottom: 22,
              }}
            >
              ⚡ {scene.badge || "AUTO STUDIO"}
            </div>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#0F172A", lineHeight: 1.14 }}>
              {scene.card_title}
            </div>
            <div style={{ fontSize: 33, fontWeight: 600, color: "#475569", marginTop: 16, lineHeight: 1.35 }}>
              {scene.card_sub}
            </div>
          </div>

          {/* Sticky Note di kanan bawah kartu (tidak menimpa teks apa pun) */}
          <div
            style={{
              alignSelf: "flex-end",
              marginTop: -24,
              marginRight: 16,
              background: "#FEF08A",
              color: "#0F172A",
              padding: "22px 28px",
              borderRadius: 8,
              boxShadow: "0 18px 34px rgba(0,0,0,0.35)",
              transform: `rotate(3.5deg) scale(${notePop})`,
              borderBottom: "5px solid #EAB308",
              zIndex: 5,
            }}
          >
            <div style={{ fontSize: 28, fontWeight: 900 }}>{scene.note_text}</div>
          </div>
        </div>
      );
    }

    // 3. CONNECT NODES (SVG ICONS + ANIMATED FLOWING CABLE)
    if (scene.type === "connect_nodes") {
      const dashOff = -frame * 3.5;
      const p2 = spring({ frame: frame - 10, fps, config: { damping: 12, stiffness: 230 } });
      return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: "96%" }}>
          <div
            style={{
              width: 350,
              background: "#FFFFFF",
              borderRadius: 30,
              padding: "38px 24px",
              textAlign: "center",
              boxShadow: "0 26px 50px rgba(0,0,0,0.38)",
              transform: `scale(${pop}) rotate(-2deg)`,
            }}
          >
            <div style={{ display: "flex", justifyContent: "center", marginBottom: 14 }}>
              <PhoneIcon />
            </div>
            <div style={{ fontSize: 40, fontWeight: 900, color: "#0F172A" }}>{scene.left_name}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#64748B", marginTop: 6 }}>{scene.left_sub}</div>
          </div>

          {/* Kabel Aliran Data Animasi */}
          <svg width="160" height="100" viewBox="0 0 160 100" style={{ overflow: "visible" }}>
            <path d="M 0 50 Q 40 5, 80 50 T 160 50" fill="none" stroke="rgba(255,255,255,0.25)" strokeWidth="14" strokeLinecap="round" />
            <path
              d="M 0 50 Q 40 5, 80 50 T 160 50"
              fill="none"
              stroke="#C8FF00"
              strokeWidth="10"
              strokeLinecap="round"
              strokeDasharray="24 18"
              strokeDashoffset={dashOff}
            />
          </svg>

          <div
            style={{
              width: 350,
              background: "#FFFFFF",
              borderRadius: 30,
              padding: "38px 24px",
              textAlign: "center",
              boxShadow: "0 26px 50px rgba(0,0,0,0.38)",
              transform: `scale(${p2}) rotate(2deg)`,
            }}
          >
            <div style={{ display: "flex", justifyContent: "center", marginBottom: 14 }}>
              <CloudIcon />
            </div>
            <div style={{ fontSize: 40, fontWeight: 900, color: "#0F172A" }}>{scene.right_name}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#64748B", marginTop: 6 }}>{scene.right_sub}</div>
          </div>
        </div>
      );
    }

    // 4. RENDER PROGRESS CARD (PADAT & TERMINAL LOG)
    if (scene.type === "download_bar") {
      const pct = Math.floor(
        interpolate(frame, [8, Math.floor(durationFrames * 0.85)], [0, 100], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      );
      return (
        <div
          style={{
            width: "92%",
            background: "#0F172A",
            borderRadius: 30,
            padding: "34px 36px",
            border: "3px solid rgba(255,255,255,0.14)",
            boxShadow: "0 28px 60px rgba(0,0,0,0.48)",
            transform: `translateY(${ySlide}px)`,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
            <div style={{ fontSize: 36, fontWeight: 900, color: "#FFFFFF", fontFamily: "'JetBrains Mono', monospace" }}>
              {scene.repo_name}
            </div>
            <div style={{ background: "#C8FF00", color: "#0F172A", fontWeight: 900, fontSize: 22, padding: "6px 16px", borderRadius: 10 }}>
              60 FPS
            </div>
          </div>

          <div style={{ display: "flex", gap: 12, marginBottom: 26, flexWrap: "wrap" }}>
            {(scene.pills || []).map((p: string, i: number) => (
              <div
                key={i}
                style={{
                  background: "rgba(255,255,255,0.08)",
                  color: "#E2E8F0",
                  fontSize: 22,
                  fontWeight: 800,
                  padding: "10px 18px",
                  borderRadius: 12,
                  border: "1px solid rgba(255,255,255,0.12)",
                }}
              >
                {p}
              </div>
            ))}
          </div>

          <div style={{ background: "#090D16", borderRadius: 18, padding: "22px 24px", border: "1px solid rgba(200,255,0,0.25)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "'JetBrains Mono', monospace", fontSize: 26, fontWeight: 800, color: "#FFFFFF", marginBottom: 14 }}>
              <span>{pct >= 100 ? "✓ SELESAI & UPLOAD" : scene.bar_label}</span>
              <span style={{ color: "#C8FF00" }}>{pct}%</span>
            </div>
            <div style={{ height: 20, background: "rgba(255,255,255,0.14)", borderRadius: 10, overflow: "hidden" }}>
              <div style={{ width: `${pct}%`, height: "100%", background: "linear-gradient(90deg, #22C55E, #C8FF00)", borderRadius: 10 }} />
            </div>
          </div>
        </div>
      );
    }

    // 5. LIMIT CARDS (KINETIC COUNTER)
    if (scene.type === "limit_cards") {
      const p2 = spring({ frame: frame - 12, fps, config: { damping: 12, stiffness: 230 } });
      const count7 = Math.min(7, Math.floor(interpolate(frame, [12, 48], [1, 7], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })));
      return (
        <div style={{ display: "flex", gap: 28, width: "92%" }}>
          <div
            style={{
              flex: 1,
              background: "#FFFFFF",
              borderRadius: 30,
              padding: "46px 26px",
              textAlign: "center",
              boxShadow: "0 26px 50px rgba(0,0,0,0.38)",
              transform: `translateY(${ySlide}px) rotate(-2deg)`,
            }}
          >
            <div style={{ fontSize: 36, fontWeight: 900, color: "#64748B" }}>{scene.left_title}</div>
            <div style={{ fontSize: 78, fontWeight: 900, color: "#16A34A", marginTop: 10, lineHeight: 1 }}>
              {scene.left_val}
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#0F172A", marginTop: 12 }}>HP Tetap Dingin</div>
          </div>
          <div
            style={{
              flex: 1,
              background: "#FFFFFF",
              borderRadius: 30,
              padding: "46px 26px",
              textAlign: "center",
              boxShadow: "0 26px 50px rgba(0,0,0,0.38)",
              transform: `translateY(${interpolate(p2, [0, 1], [70, 0])}px) rotate(2deg)`,
            }}
          >
            <div style={{ fontSize: 36, fontWeight: 900, color: "#64748B" }}>{scene.right_title}</div>
            <div style={{ fontSize: 78, fontWeight: 900, color: "#DC2626", marginTop: 10, lineHeight: 1 }}>
              {count7}/HARI
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#0F172A", marginTop: 12 }}>Auto ke Drive</div>
          </div>
        </div>
      );
    }

    // 6. LAYAR KOMENTAR INTERAKTIF + KURSOR KLIK "KIRIM"
    const kw = scene.keyword || "GVS";
    const typedLen = Math.floor(interpolate(frame, [16, 48], [0, kw.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
    const clickFrame = Math.floor(durationFrames * 0.65);
    const sent = frame >= clickFrame;
    const curX = interpolate(frame, [42, clickFrame - 4], [520, 770], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const curY = interpolate(frame, [42, clickFrame - 4], [430, 295], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const isClicking = frame >= clickFrame - 3 && frame <= clickFrame + 4;

    return (
      <div style={{ position: "relative", width: "92%", display: "flex", flexDirection: "column", alignItems: "center", gap: 24 }}>
        <div
          style={{
            width: "100%",
            background: "#FFFFFF",
            borderRadius: 30,
            padding: "30px 34px",
            boxShadow: "0 28px 60px rgba(0,0,0,0.42)",
            transform: `translateY(${ySlide}px)`,
          }}
        >
          <div style={{ textAlign: "center", fontSize: 32, fontWeight: 900, color: "#0F172A", paddingBottom: 16, borderBottom: "2px solid #F1F5F9", marginBottom: 22 }}>
            Komentar
          </div>
          {["#F97316", "#10B981"].map((col, idx) => (
            <div key={idx} style={{ display: "flex", alignItems: "center", gap: 18, marginBottom: 20 }}>
              <div style={{ width: 50, height: 50, borderRadius: 25, background: col, flexShrink: 0 }} />
              <div style={{ flex: 1 }}>
                <div style={{ height: 14, width: idx === 0 ? "58%" : "44%", background: "#CBD5E1", borderRadius: 8, marginBottom: 10 }} />
                <div style={{ height: 14, width: idx === 0 ? "82%" : "68%", background: "#E2E8F0", borderRadius: 8 }} />
              </div>
            </div>
          ))}

          <div
            style={{
              marginTop: 24,
              border: `3px solid ${sent ? "#16A34A" : "#E2E8F0"}`,
              borderRadius: 50,
              padding: "16px 28px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              background: sent ? "#F0FDF4" : "#F8FAFC",
            }}
          >
            <div style={{ fontSize: 42, fontWeight: 900, color: "#0F172A", letterSpacing: 1 }}>
              {kw.slice(0, typedLen)}
              {!sent && <span style={{ color: "#2563EB", opacity: Math.floor(frame / 12) % 2 === 0 ? 1 : 0 }}>|</span>}
            </div>
            <div
              style={{
                fontSize: 30,
                fontWeight: 900,
                color: sent ? "#FFFFFF" : "#2563EB",
                background: sent ? "#16A34A" : "transparent",
                padding: sent ? "6px 20px" : "0",
                borderRadius: 24,
              }}
            >
              {sent ? "Terkirim ✓" : "Kirim"}
            </div>
          </div>
        </div>

        <div
          style={{
            background: "#FDE047",
            color: "#0F172A",
            fontSize: 30,
            fontWeight: 900,
            padding: "16px 34px",
            borderRadius: 40,
            boxShadow: "0 14px 30px rgba(0,0,0,0.3)",
          }}
        >
          {scene.cta_pill}
        </div>

        {frame >= 40 && <CursorSVG x={curX} y={curY} clicking={isClicking} />}
      </div>
    );
  };

  return (
    <AbsoluteFill style={{ fontFamily: "'Plus Jakarta Sans', sans-serif", overflow: "hidden" }}>
      {/* Lapisan Atas: Dinding Warna + Animated Dot Grid + Vignette */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: "62%",
          background: wallCfg.bg,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          padding: "0 44px",
          overflow: "hidden",
        }}
      >
        {/* Animated Background Dot Grid */}
        <div
          style={{
            position: "absolute",
            inset: -44,
            backgroundImage: "radial-gradient(rgba(255,255,255,0.16) 2.5px, transparent 2.5px)",
            backgroundSize: "44px 44px",
            transform: `translate(${gridShift}px, ${gridShift}px)`,
            pointerEvents: "none",
          }}
        />

        {/* Top Segmented Progress Bar */}
        <div style={{ position: "absolute", top: 44, left: 48, right: 48, display: "flex", gap: 10, zIndex: 20 }}>
          {Array.from({ length: totalScenes }).map((_, i) => (
            <div key={i} style={{ flex: 1, height: 8, borderRadius: 4, background: "rgba(255,255,255,0.22)", overflow: "hidden" }}>
              <div
                style={{
                  height: "100%",
                  width: i < sceneIdx ? "100%" : i === sceneIdx ? `${sceneProgress * 100}%` : "0%",
                  background: "#FFFFFF",
                }}
              />
            </div>
          ))}
        </div>

        <TapedBanner text={scene.banner || "GVSTEAMS"} />

        <div
          style={{
            flex: 1,
            width: "100%",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            paddingBottom: 24,
            transform: `perspective(1200px) scale(${camScale}) rotateY(${tiltY}deg)`,
          }}
        >
          {renderBody()}
        </div>
      </div>

      {/* Lapisan Bawah: Meja Kayu Bertekstur Serat Kayu + Edge Highlight */}
      <div
        style={{
          position: "absolute",
          top: "62%",
          left: 0,
          right: 0,
          bottom: 0,
          background:
            "repeating-linear-gradient(90deg, rgba(255,255,255,0.03) 0px, rgba(255,255,255,0.03) 2px, transparent 2px, transparent 18px), linear-gradient(180deg, #A46A38 0%, #7B4820 16%, #562E11 100%)",
          borderTop: "12px solid #2C1606",
          boxShadow: "inset 0 18px 34px rgba(0,0,0,0.45)",
        }}
      />
    </AbsoluteFill>
  );
};

export const GvsVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const activeWordIdx = (renderData.words || []).findIndex((w: any) => t >= w.start && t <= w.end);
  const chunkSize = 2;
  const chunkIdx = activeWordIdx >= 0 ? Math.floor(activeWordIdx / chunkSize) : -1;
  const visibleWords =
    chunkIdx >= 0 ? renderData.words.slice(chunkIdx * chunkSize, chunkIdx * chunkSize + chunkSize) : [];

  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A" }}>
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

      {/* Avatar / Maskot AI di Atas Garis Meja Kayu */}
      {renderData.use_avatar && (
        <div
          style={{
            position: "absolute",
            right: 46,
            top: "52.5%",
            transform: `translateY(${Math.sin(t * 8) * 7}px)`,
            width: 196,
            height: 196,
            borderRadius: 98,
            overflow: "hidden",
            border: "7px solid #FFFFFF",
            boxShadow: "0 18px 36px rgba(0,0,0,0.45)",
            zIndex: 25,
          }}
        >
          {renderData.has_avatar_img ? (
            <Img src={staticFile("avatar.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          ) : (
            <MascotFallback t={t} />
          )}
        </div>
      )}

      {/* Subtitle Stiker Dinamis di Atas Meja Kayu */}
      {visibleWords.length > 0 && (
        <div
          style={{
            position: "absolute",
            top: "66.5%",
            left: 52,
            right: 52,
            display: "flex",
            justifyContent: "center",
            gap: 18,
            flexWrap: "wrap",
            zIndex: 35,
          }}
        >
          {visibleWords.map((w: any, idx: number) => {
            const isNow = t >= w.start && t <= w.end;
            const rot = idx % 2 === 0 ? -2.4 : 2.4;
            return (
              <div
                key={idx}
                style={{
                  background: isNow ? "#FDE047" : "#DC2626",
                  color: isNow ? "#0F172A" : "#FFFFFF",
                  fontFamily: "'Plus Jakarta Sans', sans-serif",
                  fontSize: 58,
                  fontWeight: 900,
                  padding: "12px 28px",
                  borderRadius: 10,
                  transform: `rotate(${rot}deg) scale(${isNow ? 1.1 : 0.94})`,
                  boxShadow: "0 12px 26px rgba(0,0,0,0.42)",
                  border: isNow ? "3px solid #0F172A" : "3px solid rgba(255,255,255,0.2)",
                }}
              >
                {w.text}
              </div>
            );
          })}
        </div>
      )}
    </AbsoluteFill>
  );
};
