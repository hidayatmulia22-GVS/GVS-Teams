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

const WALLS: Record<string, string> = {
  orange: "radial-gradient(circle at 50% 25%, #E05A2B 0%, #B83B14 100%)",
  teal: "radial-gradient(circle at 50% 25%, #168A72 0%, #0D5C4C 100%)",
  green: "radial-gradient(circle at 50% 25%, #229A4E 0%, #146932 100%)",
  purple: "radial-gradient(circle at 50% 25%, #6B32C9 0%, #451B8F 100%)",
  blue: "radial-gradient(circle at 50% 25%, #2868B8 0%, #19437D 100%)",
  red: "radial-gradient(circle at 50% 25%, #D92B3A 0%, #961621 100%)",
  navy: "radial-gradient(circle at 50% 20%, #1E293B 0%, #090D16 100%)",
};

const TapedBanner: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 12, stiffness: 220 } });
  const scale = interpolate(pop, [0, 1], [0.82, 1]);

  return (
    <div
      style={{
        position: "relative",
        display: "inline-block",
        marginTop: 150,
        transform: `scale(${scale}) rotate(-1.4deg)`,
        opacity: pop,
      }}
    >
      {/* Lakban Kiri */}
      <div
        style={{
          position: "absolute",
          top: -16,
          left: -22,
          width: 78,
          height: 28,
          background: "rgba(245, 232, 200, 0.78)",
          transform: "rotate(-22deg)",
          boxShadow: "0 2px 6px rgba(0,0,0,0.18)",
          zIndex: 3,
        }}
      />
      {/* Lakban Kanan */}
      <div
        style={{
          position: "absolute",
          top: -16,
          right: -22,
          width: 78,
          height: 28,
          background: "rgba(245, 232, 200, 0.78)",
          transform: "rotate(22deg)",
          boxShadow: "0 2px 6px rgba(0,0,0,0.18)",
          zIndex: 3,
        }}
      />
      <div
        style={{
          background: "#FFFFFF",
          color: "#111827",
          fontSize: 48,
          fontWeight: 900,
          letterSpacing: 1,
          padding: "20px 44px",
          borderRadius: 10,
          boxShadow: "0 14px 30px rgba(0,0,0,0.28)",
          textTransform: "uppercase",
        }}
      >
        {text}
      </div>
    </div>
  );
};

const SceneView: React.FC<{ scene: any; durationFrames: number }> = ({
  scene,
  durationFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame: frame - 4, fps, config: { damping: 12, stiffness: 210 } });
  const ySlide = interpolate(pop, [0, 1], [80, 0]);
  const wallBg = WALLS[scene.wall || "orange"] || WALLS.orange;

  const renderBody = () => {
    // 1. PRICE TAG ($0 / Rp0) BERAYUN
    if (scene.type === "price_tag") {
      const swing = Math.sin(frame / 14) * 3.5;
      return (
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: "100%" }}>
          {scene.old_price && (
            <div
              style={{
                fontSize: 42,
                fontWeight: 800,
                color: "rgba(255,255,255,0.75)",
                textDecoration: "line-through",
                textDecorationColor: "#EF4444",
                textDecorationThickness: 6,
                marginBottom: 24,
              }}
            >
              {scene.old_price}
            </div>
          )}
          <div
            style={{
              position: "relative",
              background: "#FAF8F2",
              border: "7px solid #111827",
              borderRadius: 34,
              padding: "56px 90px 56px 115px",
              boxShadow: "0 26px 50px rgba(0,0,0,0.32)",
              transform: `rotate(${-3 + swing}deg) scale(${interpolate(pop, [0, 1], [0.7, 1])})`,
            }}
          >
            {/* Lubang Price Tag */}
            <div
              style={{
                position: "absolute",
                left: 38,
                top: "50%",
                transform: "translateY(-50%)",
                width: 34,
                height: 34,
                borderRadius: 17,
                background: "#146932",
                border: "5px solid #111827",
              }}
            />
            <div style={{ fontSize: 138, fontWeight: 900, color: "#16A34A", lineHeight: 1 }}>
              {scene.price || "Rp0"}
            </div>
            {scene.sub && (
              <div style={{ fontSize: 32, fontWeight: 800, color: "#334155", marginTop: 10, textAlign: "center" }}>
                {scene.sub}
              </div>
            )}
          </div>
        </div>
      );
    }

    // 2. STICKY NOTE + KARTU UTAMA
    if (scene.type === "sticky_note") {
      const notePop = spring({ frame: frame - 16, fps, config: { damping: 11, stiffness: 200 } });
      return (
        <div style={{ position: "relative", width: "100%", display: "flex", justifyContent: "center" }}>
          {/* Kartu Putih Utama */}
          <div
            style={{
              width: "88%",
              background: "#FFFFFF",
              borderRadius: 28,
              padding: "46px 42px",
              boxShadow: "0 24px 50px rgba(0,0,0,0.28)",
              transform: `translateY(${ySlide}px)`,
            }}
          >
            <div
              style={{
                display: "inline-block",
                background: "#111827",
                color: "#FDE047",
                fontSize: 24,
                fontWeight: 800,
                padding: "8px 18px",
                borderRadius: 10,
                marginBottom: 20,
              }}
            >
              {scene.badge || "PRO PIPELINE"}
            </div>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#111827", lineHeight: 1.15 }}>
              {scene.card_title}
            </div>
            <div style={{ fontSize: 34, fontWeight: 600, color: "#475569", marginTop: 16, lineHeight: 1.35 }}>
              {scene.card_sub}
            </div>
          </div>

          {/* Sticky Note Kuning Miring di Kiri Atas */}
          <div
            style={{
              position: "absolute",
              top: -52,
              left: 24,
              width: 310,
              background: "#FEF08A",
              color: "#111827",
              padding: "24px 26px",
              borderRadius: 6,
              boxShadow: "0 16px 32px rgba(0,0,0,0.28)",
              transform: `rotate(-6deg) scale(${notePop})`,
              borderBottom: "4px solid #EAB308",
            }}
          >
            <div style={{ fontSize: 28, fontWeight: 900, lineHeight: 1.25 }}>
              {scene.note_text || "100% gratis tanpa beban HP!"}
            </div>
          </div>
        </div>
      );
    }

    // 3. CONNECT NODES (2 KARTU + KABEL BERGELOMBANG)
    if (scene.type === "connect_nodes") {
      const drawPct = interpolate(frame, [10, 44], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: "100%", gap: 0 }}>
          <div
            style={{
              width: 340,
              background: "#FFFFFF",
              borderRadius: 28,
              padding: "40px 24px",
              textAlign: "center",
              boxShadow: "0 22px 45px rgba(0,0,0,0.25)",
              transform: `scale(${pop})`,
            }}
          >
            <div style={{ fontSize: 64, marginBottom: 12 }}>{scene.left_icon || "📱"}</div>
            <div style={{ fontSize: 38, fontWeight: 900, color: "#111827" }}>{scene.left_name}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#64748B", marginTop: 6 }}>{scene.left_sub}</div>
          </div>

          {/* Kabel SVG Bergelombang */}
          <svg width="170" height="100" viewBox="0 0 170 100" style={{ overflow: "visible" }}>
            <path
              d="M 0 50 Q 42 5, 85 50 T 170 50"
              fill="none"
              stroke="#FDE047"
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray="240"
              strokeDashoffset={240 * (1 - drawPct)}
            />
          </svg>

          <div
            style={{
              width: 340,
              background: "#FFFFFF",
              borderRadius: 28,
              padding: "40px 24px",
              textAlign: "center",
              boxShadow: "0 22px 45px rgba(0,0,0,0.25)",
              transform: `scale(${spring({ frame: frame - 14, fps, config: { damping: 12, stiffness: 210 } })})`,
            }}
          >
            <div style={{ fontSize: 64, marginBottom: 12 }}>{scene.right_icon || "☁️"}</div>
            <div style={{ fontSize: 38, fontWeight: 900, color: "#111827" }}>{scene.right_name}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#64748B", marginTop: 6 }}>{scene.right_sub}</div>
          </div>
        </div>
      );
    }

    // 4. DOWNLOAD / RENDER PROGRESS BAR (GAYA GITHUB)
    if (scene.type === "download_bar") {
      const pct = Math.floor(
        interpolate(frame, [14, Math.floor(durationFrames * 0.82)], [0, 100], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      );
      return (
        <div style={{ width: "90%", display: "flex", flexDirection: "column", gap: 22 }}>
          <div
            style={{
              background: "#FFFFFF",
              borderRadius: 24,
              padding: "32px 36px",
              boxShadow: "0 20px 44px rgba(0,0,0,0.28)",
              transform: `translateY(${ySlide}px)`,
            }}
          >
            <div style={{ fontSize: 40, fontWeight: 900, color: "#111827", fontFamily: "'JetBrains Mono', monospace" }}>
              {scene.repo_name || "GVS-Teams / Remotion"}
            </div>
            <div style={{ fontSize: 26, fontWeight: 600, color: "#64748B", marginTop: 6 }}>
              {scene.repo_sub || "Auto render 1080p 60fps di GitHub Actions"}
            </div>
          </div>

          <div style={{ display: "flex", gap: 14, flexWrap: "wrap" }}>
            {(scene.pills || ["⚡ 60 FPS", "☁️ Cloud Gratis", "📂 Auto Drive"]).map((p: string, i: number) => (
              <div
                key={i}
                style={{
                  background: i === 0 ? "#FDE047" : "#0F172A",
                  color: i === 0 ? "#111827" : "#FFFFFF",
                  fontSize: 25,
                  fontWeight: 800,
                  padding: "12px 24px",
                  borderRadius: 14,
                  boxShadow: "0 10px 24px rgba(0,0,0,0.22)",
                }}
              >
                {p}
              </div>
            ))}
          </div>

          {/* Bar Progress */}
          <div style={{ background: "rgba(15,23,42,0.55)", borderRadius: 18, padding: "22px 26px" }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: 26,
                fontWeight: 800,
                color: "#FFFFFF",
                marginBottom: 14,
              }}
            >
              <span>{scene.bar_label || "rendering 60fps..."}</span>
              <span style={{ color: "#4ADE80" }}>{pct}%</span>
            </div>
            <div style={{ height: 18, background: "rgba(255,255,255,0.16)", borderRadius: 10, overflow: "hidden" }}>
              <div style={{ width: `${pct}%`, height: "100%", background: "#4ADE80", borderRadius: 10 }} />
            </div>
          </div>
        </div>
      );
    }

    // 5. LIMIT CARDS (2 KARTU PUTIH BESAR)
    if (scene.type === "limit_cards") {
      const p2 = spring({ frame: frame - 14, fps, config: { damping: 12, stiffness: 210 } });
      return (
        <div style={{ display: "flex", gap: 28, width: "92%" }}>
          <div
            style={{
              flex: 1,
              background: "#FFFFFF",
              borderRadius: 28,
              padding: "44px 28px",
              textAlign: "center",
              boxShadow: "0 22px 45px rgba(0,0,0,0.28)",
              transform: `translateY(${ySlide}px) rotate(-2deg)`,
            }}
          >
            <div style={{ fontSize: 44, fontWeight: 900, color: "#111827" }}>{scene.left_title || "BEBAN HP"}</div>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#16A34A", marginTop: 14 }}>
              {scene.left_val || "0%"}
            </div>
          </div>
          <div
            style={{
              flex: 1,
              background: "#FFFFFF",
              borderRadius: 28,
              padding: "44px 28px",
              textAlign: "center",
              boxShadow: "0 22px 45px rgba(0,0,0,0.28)",
              transform: `translateY(${interpolate(p2, [0, 1], [80, 0])}px) rotate(2deg)`,
            }}
          >
            <div style={{ fontSize: 44, fontWeight: 900, color: "#111827" }}>{scene.right_title || "OUTPUT"}</div>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#DC2626", marginTop: 14 }}>
              {scene.right_val || "7/HARI"}
            </div>
          </div>
        </div>
      );
    }

    // 6. LAYAR KOMENTAR INTERAKTIF (CTA PENUTUP)
    const kw = scene.keyword || "GVS";
    const typedLen = Math.floor(
      interpolate(frame, [26, 66], [0, kw.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
    );
    return (
      <div style={{ width: "90%", display: "flex", flexDirection: "column", alignItems: "center", gap: 26 }}>
        <div
          style={{
            width: "100%",
            background: "#FFFFFF",
            borderRadius: 28,
            padding: "30px 34px",
            boxShadow: "0 26px 55px rgba(0,0,0,0.32)",
            transform: `translateY(${ySlide}px)`,
          }}
        >
          <div
            style={{
              textAlign: "center",
              fontSize: 32,
              fontWeight: 900,
              color: "#111827",
              paddingBottom: 18,
              borderBottom: "2px solid #F1F5F9",
              marginBottom: 24,
            }}
          >
            Komentar
          </div>

          {/* 2 Baris Komentar Placeholder */}
          {["#E07A5F", "#168A72"].map((col, idx) => (
            <div key={idx} style={{ display: "flex", alignItems: "center", gap: 18, marginBottom: 22 }}>
              <div style={{ width: 52, height: 52, borderRadius: 26, background: col, flexShrink: 0 }} />
              <div style={{ flex: 1 }}>
                <div style={{ height: 14, width: idx === 0 ? "62%" : "48%", background: "#CBD5E1", borderRadius: 8, marginBottom: 10 }} />
                <div style={{ height: 14, width: idx === 0 ? "85%" : "72%", background: "#E2E8F0", borderRadius: 8 }} />
              </div>
            </div>
          ))}

          {/* Kolom Ketik Komentar */}
          <div
            style={{
              marginTop: 28,
              border: "3px solid #E2E8F0",
              borderRadius: 50,
              padding: "18px 28px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              background: "#F8FAFC",
            }}
          >
            <div style={{ fontSize: 42, fontWeight: 900, color: "#111827", letterSpacing: 1 }}>
              {kw.slice(0, typedLen)}
              <span style={{ color: "#2563EB", opacity: Math.floor(frame / 14) % 2 === 0 ? 1 : 0 }}>|</span>
            </div>
            <div style={{ fontSize: 32, fontWeight: 800, color: "#2563EB" }}>Kirim</div>
          </div>
        </div>

        {/* Pill CTA Kuning */}
        <div
          style={{
            background: "#FDE047",
            color: "#111827",
            fontSize: 30,
            fontWeight: 900,
            padding: "16px 34px",
            borderRadius: 40,
            boxShadow: "0 14px 30px rgba(0,0,0,0.28)",
          }}
        >
          {scene.cta_pill || `komen "${kw}" → panduan setup gratis`}
        </div>
      </div>
    );
  };

  return (
    <AbsoluteFill style={{ fontFamily: "'Plus Jakarta Sans', sans-serif" }}>
      {/* Lapisan Atas: Dinding Warna */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: "62%",
          background: wallBg,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          padding: "0 44px",
        }}
      >
        <TapedBanner text={scene.banner || "GVSTEAMS"} />
        <div
          style={{
            flex: 1,
            width: "100%",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            paddingBottom: 30,
          }}
        >
          {renderBody()}
        </div>
      </div>

      {/* Lapisan Bawah: Meja Kayu (Tempat Subtitle & Avatar) */}
      <div
        style={{
          position: "absolute",
          top: "62%",
          left: 0,
          right: 0,
          bottom: 0,
          background:
            "linear-gradient(180deg, #9C6635 0%, #7C4D25 22%, #593315 100%)",
          borderTop: "10px solid #3D210B",
          boxShadow: "inset 0 14px 28px rgba(0,0,0,0.3)",
        }}
      />
    </AbsoluteFill>
  );
};

export const GvsVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const activeWordIdx = (renderData.words || []).findIndex(
    (w: any) => t >= w.start && t <= w.end
  );
  const chunkSize = 2;
  const chunkIdx = activeWordIdx >= 0 ? Math.floor(activeWordIdx / chunkSize) : -1;
  const visibleWords =
    chunkIdx >= 0
      ? renderData.words.slice(chunkIdx * chunkSize, chunkIdx * chunkSize + chunkSize)
      : [];

  return (
    <AbsoluteFill style={{ backgroundColor: "#111827" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@700;800&family=Plus+Jakarta+Sans:wght@600;800;900&display=swap');
      `}</style>

      <Audio src={staticFile("audio.mp3")} />

      {(renderData.scenes || []).map((sc: any, i: number) => {
        const durF = Math.max(1, Math.round(sc.duration * fps));
        return (
          <Sequence key={i} from={Math.round(sc.start * fps)} durationInFrames={durF}>
            <SceneView scene={sc} durationFrames={durF} />
          </Sequence>
        );
      })}

      {/* Avatar Opsional di Atas Garis Meja Kayu (use_avatar: true) */}
      {renderData.use_avatar && (
        <div
          style={{
            position: "absolute",
            right: 48,
            top: "52%",
            transform: `translateY(${Math.sin(t * 7) * 8}px)`,
            width: 210,
            height: 210,
            borderRadius: 105,
            overflow: "hidden",
            border: "7px solid #FFFFFF",
            boxShadow: "0 18px 36px rgba(0,0,0,0.4)",
            zIndex: 20,
          }}
        >
          <Img
            src={staticFile("avatar.jpg")}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        </div>
      )}

      {/* Subtitle Gaya Potongan Stiker di Atas Meja Kayu */}
      {visibleWords.length > 0 && (
        <div
          style={{
            position: "absolute",
            top: "66%",
            left: 56,
            right: 56,
            display: "flex",
            justifyContent: "center",
            gap: 18,
            flexWrap: "wrap",
            zIndex: 30,
          }}
        >
          {visibleWords.map((w: any, idx: number) => {
            const isNow = t >= w.start && t <= w.end;
            const rot = idx % 2 === 0 ? -2.2 : 2.2;
            return (
              <div
                key={idx}
                style={{
                  background: isNow ? "#FDE68A" : "#C84B31",
                  color: isNow ? "#111827" : "#FFFFFF",
                  fontFamily: "'Plus Jakarta Sans', sans-serif",
                  fontSize: 56,
                  fontWeight: 900,
                  padding: "12px 26px",
                  borderRadius: 8,
                  transform: `rotate(${rot}deg) scale(${isNow ? 1.08 : 0.96})`,
                  boxShadow: "0 10px 24px rgba(0,0,0,0.35)",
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
