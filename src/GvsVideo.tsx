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

const SceneView: React.FC<{ scene: any; theme: string }> = ({ scene, theme }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 140 } });
  const slideY = interpolate(pop, [0, 1], [90, 0]);
  const isLight = theme === "light";

  const bgStyle: React.CSSProperties = isLight
    ? { background: "radial-gradient(circle at 50% 15%, #ffffff 0%, #e2e8f0 100%)", color: "#0f172a" }
    : { background: "radial-gradient(circle at 50% 10%, #4c0519 0%, #09090b 65%)", color: "#ffffff" };

  return (
    <AbsoluteFill style={{ ...bgStyle, fontFamily: "sans-serif", padding: 64 }}>
      {/* Badge Step Kiri Atas */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 20,
          marginTop: 50,
          transform: `translateY(${slideY * 0.4}px)`,
          opacity: pop,
        }}
      >
        <div
          style={{
            background: isLight ? "#0f172a" : "#e11d48",
            color: "#fff",
            fontWeight: 900,
            fontSize: 38,
            padding: "14px 28px",
            borderRadius: 20,
            boxShadow: "0 10px 30px rgba(225,29,72,0.35)",
          }}
        >
          {scene.badge || "GVSTEAMS"}
        </div>
        <div style={{ fontSize: 34, fontWeight: 700, opacity: 0.85, letterSpacing: 1 }}>
          {scene.label || ""}
        </div>
      </div>

      {/* Konten Utama Tengah */}
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          marginBottom: 240,
          transform: `translateY(${slideY}px) scale(${interpolate(pop, [0, 1], [0.94, 1])})`,
          opacity: pop,
        }}
      >
        {scene.type === "terminal_typing" && (
          <div
            style={{
              background: "#0f172a",
              borderRadius: 28,
              border: "3px solid rgba(255,255,255,0.12)",
              boxShadow: "0 30px 80px rgba(0,0,0,0.55)",
              overflow: "hidden",
            }}
          >
            <div style={{ background: "#1e293b", padding: "20px 28px", display: "flex", alignItems: "center", gap: 14 }}>
              <div style={{ width: 20, height: 20, borderRadius: 10, background: "#ef4444" }} />
              <div style={{ width: 20, height: 20, borderRadius: 10, background: "#f59e0b" }} />
              <div style={{ width: 20, height: 20, borderRadius: 10, background: "#10b981" }} />
              <span style={{ marginLeft: 16, color: "#94a3b8", fontSize: 26, fontFamily: "monospace" }}>
                {scene.win_title || "gvsteams — terminal"}
              </span>
            </div>
            <div style={{ padding: 38, fontFamily: "monospace", fontSize: 34, lineHeight: 1.6 }}>
              {(scene.lines || []).map((ln: string, i: number) => {
                const startF = i * 16;
                const chars = Math.max(0, Math.floor((frame - startF) * 2.2));
                const visible = ln.slice(0, chars);
                const isCmd = ln.startsWith("$") || ln.startsWith("OK");
                return (
                  <div key={i} style={{ color: isCmd ? "#34d399" : "#f8fafc", minHeight: 52 }}>
                    {visible}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {scene.type === "compare_cards" && (
          <div style={{ display: "flex", gap: 28 }}>
            <div
              style={{
                flex: 1,
                background: "rgba(30,41,59,0.7)",
                borderRadius: 32,
                padding: 40,
                border: "2px solid rgba(255,255,255,0.1)",
                textAlign: "center",
              }}
            >
              <div style={{ fontSize: 34, color: "#94a3b8", fontWeight: 700 }}>{scene.left_title}</div>
              <div style={{ fontSize: 54, fontWeight: 900, margin: "32px 0", textDecoration: "line-through", color: "#f87171" }}>
                {scene.left_price}
              </div>
              <div style={{ fontSize: 28, color: "#94a3b8" }}>{scene.left_sub || "Lambat & Mahal"}</div>
            </div>
            <div
              style={{
                flex: 1,
                background: "linear-gradient(160deg, #e11d48 0%, #881337 100%)",
                borderRadius: 32,
                padding: 40,
                border: "4px solid #fb7185",
                textAlign: "center",
                boxShadow: "0 25px 60px rgba(225,29,72,0.45)",
              }}
            >
              <div style={{ fontSize: 34, color: "#ffe4e6", fontWeight: 700 }}>{scene.right_title}</div>
              <div style={{ fontSize: 56, fontWeight: 900, margin: "32px 0", color: "#4ade80" }}>
                {scene.right_price}
              </div>
              <div style={{ fontSize: 28, color: "#ffffff", fontWeight: 700 }}>{scene.right_sub || "Otomatis & Gratis"}</div>
            </div>
          </div>
        )}

        {scene.type === "highlight_card" && (
          <div style={{ textAlign: "left" }}>
            <div style={{ fontSize: 78, fontWeight: 900, lineHeight: 1.15, marginBottom: 32 }}>
              <span
                style={{
                  background: isLight ? "#4ade80" : "#e11d48",
                  color: isLight ? "#0f172a" : "#ffffff",
                  padding: "6px 20px",
                  borderRadius: 16,
                  boxDecorationBreak: "clone",
                }}
              >
                {scene.headline}
              </span>
            </div>
            <div style={{ fontSize: 44, lineHeight: 1.45, opacity: 0.9, fontWeight: 500 }}>
              {scene.subtext}
            </div>
          </div>
        )}
      </div>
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
  const chunkIdx = activeWordIdx >= 0 ? Math.floor(activeWordIdx / 3) : -1;
  const visibleWords = chunkIdx >= 0 ? renderData.words.slice(chunkIdx * 3, chunkIdx * 3 + 3) : [];

  return (
    <AbsoluteFill style={{ backgroundColor: "#09090b" }}>
      <Audio src={staticFile("audio.mp3")} />

      {(renderData.scenes || []).map((sc: any, i: number) => (
        <Sequence
          key={i}
          from={Math.round(sc.start * fps)}
          durationInFrames={Math.max(1, Math.round(sc.duration * fps))}
        >
          <SceneView scene={sc} theme={sc.theme || (i % 2 === 1 ? "light" : "dark")} />
        </Sequence>
      ))}

      {/* Avatar Opsional (use_avatar: true) */}
      {renderData.use_avatar && (
        <div
          style={{
            position: "absolute",
            left: 56,
            bottom: 120 + Math.sin(t * 6) * 8,
            width: 240,
            height: 240,
            borderRadius: 120,
            overflow: "hidden",
            border: "6px solid #ffffff",
            boxShadow: "0 15px 40px rgba(225,29,72,0.5)",
          }}
        >
          <Img src={staticFile("avatar.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        </div>
      )}

      {/* Subtitle Karaoke Pill */}
      {visibleWords.length > 0 && (
        <div
          style={{
            position: "absolute",
            bottom: 390,
            left: 60,
            right: 60,
            display: "flex",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              background: "rgba(9, 9, 11, 0.85)",
              padding: "18px 34px",
              borderRadius: 26,
              border: "2px solid rgba(255,255,255,0.15)",
              display: "flex",
              gap: 18,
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
                    fontSize: 64,
                    fontWeight: 900,
                    fontFamily: "sans-serif",
                    color: isNow ? "#4ade80" : "#ffffff",
                    transform: isNow ? "scale(1.08)" : "scale(1)",
                  }}
                >
                  {w.text.toUpperCase()}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
