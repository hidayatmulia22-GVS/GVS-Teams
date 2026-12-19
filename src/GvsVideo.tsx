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

const LIME = "#C8FF00";
const DARK_BG = "#0B0E0D";
const LIGHT_BG = "#F6F6F2";

const CursorSVG: React.FC<{ x: number; y: number; clicking?: boolean }> = ({
  x,
  y,
  clicking,
}) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      zIndex: 50,
      pointerEvents: "none",
      transform: `scale(${clicking ? 0.85 : 1})`,
      filter: "drop-shadow(0 8px 14px rgba(0,0,0,0.45))",
    }}
  >
    <svg width="52" height="52" viewBox="0 0 24 24" fill="none">
      <path
        d="M4 2L20 10.5L12.5 13L9.5 21L4 2Z"
        fill="#FFFFFF"
        stroke="#0B0E0D"
        strokeWidth="2"
        strokeLinejoin="round"
      />
    </svg>
  </div>
);

const WindowFrame: React.FC<{
  title: string;
  tag?: string;
  children: React.ReactNode;
}> = ({ title, tag, children }) => (
  <div
    style={{
      background: "#121614",
      borderRadius: 28,
      border: "2px solid rgba(255,255,255,0.1)",
      boxShadow: "0 30px 70px rgba(0,0,0,0.45)",
      overflow: "hidden",
      width: "100%",
    }}
  >
    <div
      style={{
        background: "#191E1B",
        padding: "18px 26px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        borderBottom: "1px solid rgba(255,255,255,0.08)",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 11 }}>
        <div style={{ width: 15, height: 15, borderRadius: 8, background: "#FF5F56" }} />
        <div style={{ width: 15, height: 15, borderRadius: 8, background: "#FFBD2E" }} />
        <div style={{ width: 15, height: 15, borderRadius: 8, background: "#27C93F" }} />
      </div>
      <div
        style={{
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 22,
          color: "#94A3B8",
          letterSpacing: 0.5,
        }}
      >
        {title}
      </div>
      <div
        style={{
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 18,
          fontWeight: 700,
          color: "#94A3B8",
          background: "rgba(255,255,255,0.06)",
          padding: "5px 12px",
          borderRadius: 8,
        }}
      >
        {tag || "AUTO"}
      </div>
    </div>
    <div style={{ padding: 34 }}>{children}</div>
  </div>
);

const HeadlineBlock: React.FC<{
  line1: string;
  line2?: string;
  highlight?: string;
  isLight: boolean;
}> = ({ line1, line2, highlight, isLight }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const wipe = spring({ frame: frame - 6, fps, config: { damping: 16, stiffness: 120 } });

  const renderLine = (text: string) => {
    if (!highlight || !text.includes(highlight)) return text;
    const parts = text.split(highlight);
    return (
      <>
        {parts[0]}
        <span style={{ position: "relative", display: "inline-block", padding: "0 10px" }}>
          <span
            style={{
              position: "absolute",
              left: 0,
              top: 6,
              bottom: 4,
              width: `${interpolate(wipe, [0, 1], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}%`,
              background: LIME,
              borderRadius: 10,
              zIndex: 0,
            }}
          />
          <span
            style={{
              position: "relative",
              zIndex: 1,
              color: "#0B0E0D",
            }}
          >
            {highlight}
          </span>
        </span>
        {parts[1]}
      </>
    );
  };

  return (
    <div
      style={{
        fontSize: 64,
        fontWeight: 800,
        lineHeight: 1.18,
        letterSpacing: "-0.03em",
        color: isLight ? "#0F172A" : "#FFFFFF",
        marginTop: 18,
        marginBottom: 42,
      }}
    >
      <div>{renderLine(line1)}</div>
      {line2 && <div>{renderLine(line2)}</div>}
    </div>
  );
};

const SceneView: React.FC<{
  scene: any;
  sceneIdx: number;
  totalScenes: number;
  durationFrames: number;
}> = ({ scene, sceneIdx, totalScenes, durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isLight = scene.theme === "light";

  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 130 } });
  const cardY = interpolate(enter, [0, 1], [65, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const bgStyle: React.CSSProperties = isLight
    ? {
        backgroundColor: LIGHT_BG,
        backgroundImage:
          "radial-gradient(rgba(15,23,42,0.08) 2px, transparent 2px)",
        backgroundSize: "34px 34px",
      }
    : {
        backgroundColor: DARK_BG,
        backgroundImage:
          "radial-gradient(circle at 80% 12%, rgba(200,255,0,0.12) 0%, transparent 48%), radial-gradient(circle at 15% 88%, rgba(200,255,0,0.08) 0%, transparent 45%)",
      };

  const sceneProgress = interpolate(frame, [0, Math.max(1, durationFrames)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Render spesifik per tipe scene
  const renderWidget = () => {
    if (scene.type === "clock_status") {
      const doneFrame = Math.floor(durationFrames * 0.48);
      const isDone = frame >= doneFrame;
      const secNow = Math.floor(
        interpolate(frame, [12, doneFrame], [0, scene.target_seconds || 112], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      );
      const mm = String(Math.floor(secNow / 60)).padStart(2, "0");
      const ss = String(secNow % 60).padStart(2, "0");
      const donePop = spring({ frame: frame - doneFrame, fps, config: { damping: 12, stiffness: 160 } });

      return (
        <WindowFrame title={scene.win_title || "github-actions — render"} tag={scene.win_tag || "CLOUD"}>
          <div
            style={{
              background: "#0B0E0D",
              borderRadius: 20,
              padding: "30px 28px",
              border: `2px solid ${isDone ? LIME : "rgba(255,255,255,0.08)"}`,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              marginBottom: 24,
            }}
          >
            <div>
              <div
                style={{
                  fontFamily: "'JetBrains Mono', monospace",
                  fontSize: 20,
                  color: "#94A3B8",
                  marginBottom: 8,
                }}
              >
                {scene.timer_label || "DURASI RENDER CLOUD"}
              </div>
              <div
                style={{
                  fontFamily: "'JetBrains Mono', monospace",
                  fontSize: 66,
                  fontWeight: 800,
                  color: "#FFFFFF",
                  letterSpacing: 2,
                }}
              >
                {mm}:{ss} <span style={{ fontSize: 30, color: LIME }}>MIN</span>
              </div>
            </div>
            <div
              style={{
                background: isDone ? LIME : "rgba(255,189,46,0.14)",
                color: isDone ? "#0B0E0D" : "#FFBD2E",
                border: isDone ? "none" : "2px solid rgba(255,189,46,0.5)",
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: 800,
                fontSize: 22,
                padding: "12px 20px",
                borderRadius: 12,
                transform: `scale(${isDone ? interpolate(donePop, [0, 1], [0.85, 1]) : 1})`,
              }}
            >
              {isDone ? "COMPLETED ✓" : "RENDERING..."}
            </div>
          </div>

          <div style={{ display: "flex", gap: 18 }}>
            <div
              style={{
                flex: 1,
                background: "rgba(255,255,255,0.04)",
                borderRadius: 16,
                padding: 22,
                border: "1px solid rgba(255,255,255,0.08)",
              }}
            >
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 18, color: "#94A3B8", marginBottom: 8 }}>
                {scene.left_label || "✕ CARA LAMA"}
              </div>
              <div style={{ fontSize: 24, fontWeight: 700, color: "#CBD5E1", lineHeight: 1.35 }}>
                {scene.left_text}
              </div>
            </div>
            <div
              style={{
                flex: 1,
                background: "rgba(200,255,0,0.08)",
                borderRadius: 16,
                padding: 22,
                border: `1.5px solid ${LIME}`,
              }}
            >
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 18, color: LIME, marginBottom: 8 }}>
                {scene.right_label || "✓ PIPELINE BARU"}
              </div>
              <div style={{ fontSize: 24, fontWeight: 700, color: "#FFFFFF", lineHeight: 1.35 }}>
                {scene.right_text}
              </div>
            </div>
          </div>
        </WindowFrame>
      );
    }

    if (scene.type === "choice_click") {
      const cmd = scene.command || "$ git push origin main";
      const typedLen = Math.floor(interpolate(frame, [6, 36], [0, cmd.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
      const clickFrame = Math.floor(durationFrames * 0.52);
      const isSelected = frame >= clickFrame;
      const curX = interpolate(frame, [26, clickFrame - 6], [760, 440], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      const curY = interpolate(frame, [26, clickFrame - 6], [490, 315], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      const isClicking = frame >= clickFrame - 4 && frame <= clickFrame + 4;
      const selPop = spring({ frame: frame - clickFrame, fps, config: { damping: 12, stiffness: 180 } });

      return (
        <div style={{ position: "relative" }}>
          <WindowFrame title={scene.win_title || "termux — gvsteams"} tag={scene.win_tag || "PILIHAN"}>
            {/* Bar perintah */}
            <div
              style={{
                background: "#0B0E0D",
                borderRadius: 14,
                padding: "18px 22px",
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: 25,
                color: LIME,
                marginBottom: 26,
                border: "1px solid rgba(255,255,255,0.08)",
              }}
            >
              {cmd.slice(0, typedLen)}
              <span style={{ opacity: Math.floor(frame / 8) % 2 === 0 ? 1 : 0 }}>_</span>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: 19,
                color: "#94A3B8",
                marginBottom: 12,
              }}
            >
              <span>{scene.q_step || "STEP 01 / 03"}</span>
              <span>PILIHAN ENGINE</span>
            </div>

            <div style={{ fontSize: 32, fontWeight: 800, color: "#FFFFFF", marginBottom: 26 }}>
              {scene.question}
            </div>

            {(scene.options || []).map((opt: any, idx: number) => {
              const active = idx === (scene.selected_index ?? 1) && isSelected;
              return (
                <div
                  key={idx}
                  style={{
                    background: active ? LIME : "rgba(255,255,255,0.04)",
                    color: active ? "#0B0E0D" : "#E2E8F0",
                    border: active ? `2px solid ${LIME}` : "1.5px solid rgba(255,255,255,0.1)",
                    borderRadius: 18,
                    padding: "22px 26px",
                    marginBottom: 16,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    transform: active ? `scale(${interpolate(selPop, [0, 1], [0.97, 1.02])})` : "scale(1)",
                    boxShadow: active ? "0 12px 30px rgba(200,255,0,0.28)" : "none",
                  }}
                >
                  <div style={{ fontSize: 27, fontWeight: 800 }}>
                    {active ? "✓ " : ""}
                    {opt.text}
                  </div>
                  <div
                    style={{
                      fontFamily: "'JetBrains Mono', monospace",
                      fontSize: 19,
                      fontWeight: 700,
                      padding: "6px 14px",
                      borderRadius: 10,
                      background: active ? "rgba(11,14,13,0.15)" : "rgba(255,255,255,0.08)",
                    }}
                  >
                    {opt.tag}
                  </div>
                </div>
              );
            })}

            {isSelected && scene.footer_note && (
              <div
                style={{
                  marginTop: 18,
                  background: "rgba(200,255,0,0.09)",
                  border: "1px solid rgba(200,255,0,0.35)",
                  borderRadius: 14,
                  padding: "16px 20px",
                  fontFamily: "'JetBrains Mono', monospace",
                  fontSize: 21,
                  color: LIME,
                }}
              >
                ✓ {scene.footer_note}
              </div>
            )}
          </WindowFrame>

          {frame >= 24 && <CursorSVG x={curX} y={curY} clicking={isClicking} />}
        </div>
      );
    }

    if (scene.type === "checklist_toggle") {
      const toggleFrame = Math.floor(durationFrames * 0.56);
      const toggleOn = frame >= toggleFrame;
      const toggleAnim = spring({ frame: frame - toggleFrame, fps, config: { damping: 14, stiffness: 180 } });
      const curX = interpolate(frame, [toggleFrame - 24, toggleFrame - 4], [520, 775], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      const curY = interpolate(frame, [toggleFrame - 24, toggleFrame - 4], [640, 505], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      const isClicking = frame >= toggleFrame - 3 && frame <= toggleFrame + 4;

      return (
        <div style={{ position: "relative" }}>
          <WindowFrame title={scene.win_title || "workflow — render.yml"} tag={scene.win_tag || "PIPELINE"}>
            {/* Kotak checklist */}
            <div
              style={{
                background: "#0B0E0D",
                borderRadius: 20,
                padding: 26,
                border: "1.5px solid rgba(59,130,246,0.45)",
                marginBottom: 24,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
                <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 26, fontWeight: 800, color: "#60A5FA" }}>
                  {scene.plan_cmd || "/pipeline"}
                </span>
                <span
                  style={{
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: 17,
                    color: "#93C5FD",
                    background: "rgba(59,130,246,0.18)",
                    padding: "6px 14px",
                    borderRadius: 8,
                  }}
                >
                  AUTO EXECUTION
                </span>
              </div>

              {(scene.checks || []).map((item: string, idx: number) => {
                const startF = 14 + idx * 16;
                const itemPop = spring({ frame: frame - startF, fps, config: { damping: 15, stiffness: 150 } });
                return (
                  <div
                    key={idx}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 16,
                      marginBottom: 16,
                      opacity: itemPop,
                      transform: `translateX(${interpolate(itemPop, [0, 1], [-20, 0])}px)`,
                    }}
                  >
                    <div
                      style={{
                        width: 34,
                        height: 34,
                        borderRadius: 10,
                        background: LIME,
                        color: "#0B0E0D",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontWeight: 900,
                        fontSize: 22,
                        flexShrink: 0,
                      }}
                    >
                      ✓
                    </div>
                    <div style={{ fontSize: 25, fontWeight: 700, color: "#F1F5F9" }}>{item}</div>
                  </div>
                );
              })}
            </div>

            {/* Kotak Toggle Switch */}
            <div
              style={{
                background: toggleOn ? "rgba(200,255,0,0.08)" : "rgba(255,255,255,0.03)",
                borderRadius: 20,
                padding: 26,
                border: `2px solid ${toggleOn ? LIME : "rgba(255,255,255,0.1)"}`,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
                <div>
                  <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 28, fontWeight: 800, color: toggleOn ? LIME : "#FFFFFF" }}>
                    {scene.toggle_title || "/auto-publish"}
                  </div>
                  <div style={{ fontSize: 22, color: "#94A3B8", marginTop: 4 }}>
                    {scene.toggle_sub || "Langsung kirim ke Google Drive & Discord"}
                  </div>
                </div>
                {/* Switch UI */}
                <div
                  style={{
                    width: 96,
                    height: 52,
                    borderRadius: 26,
                    background: toggleOn ? LIME : "#334155",
                    padding: 6,
                    display: "flex",
                    alignItems: "center",
                  }}
                >
                  <div
                    style={{
                      width: 40,
                      height: 40,
                      borderRadius: 20,
                      background: toggleOn ? "#0B0E0D" : "#CBD5E1",
                      transform: `translateX(${toggleOn ? interpolate(toggleAnim, [0, 1], [0, 44]) : 0}px)`,
                    }}
                  />
                </div>
              </div>

              <div style={{ display: "flex", gap: 12 }}>
                {(scene.badges || []).map((b: string, idx: number) => (
                  <div
                    key={idx}
                    style={{
                      flex: 1,
                      textAlign: "center",
                      fontFamily: "'JetBrains Mono', monospace",
                      fontSize: 19,
                      fontWeight: 700,
                      padding: "12px 8px",
                      borderRadius: 12,
                      background: toggleOn ? "rgba(200,255,0,0.12)" : "rgba(255,255,255,0.04)",
                      color: toggleOn ? LIME : "#64748B",
                      border: `1px solid ${toggleOn ? "rgba(200,255,0,0.4)" : "rgba(255,255,255,0.08)"}`,
                    }}
                  >
                    {toggleOn ? "✓ " : ""}
                    {b}
                  </div>
                ))}
              </div>
            </div>
          </WindowFrame>

          {frame >= toggleFrame - 24 && <CursorSVG x={curX} y={curY} clicking={isClicking} />}
        </div>
      );
    }

    // Default: stepper_progress (Clean Light/Dark Autonomous Stepper)
    const pct = Math.floor(
      interpolate(frame, [10, Math.floor(durationFrames * 0.85)], [0, 100], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    );
    const activeStep = pct < 35 ? 0 : pct < 72 ? 1 : 2;
    const steps = scene.steps || [
      { num: "01", title: "Push JSON" },
      { num: "02", title: "Cloud Render" },
      { num: "03", title: "Link Discord" },
    ];

    return (
      <div
        style={{
          background: "#FFFFFF",
          borderRadius: 30,
          padding: 36,
          border: "2px solid rgba(15,23,42,0.1)",
          boxShadow: "0 24px 60px rgba(15,23,42,0.08)",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 28 }}>
          <div
            style={{
              background: "#0F172A",
              color: LIME,
              fontFamily: "'JetBrains Mono', monospace",
              fontWeight: 800,
              fontSize: 26,
              padding: "10px 22px",
              borderRadius: 12,
            }}
          >
            {scene.cmd_pill || "/otomatis"}
          </div>
          <div
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontWeight: 800,
              fontSize: 24,
              color: "#475569",
            }}
          >
            {pct}% OTOMATIS
          </div>
        </div>

        <div style={{ display: "flex", gap: 16, marginBottom: 28 }}>
          {steps.map((st: any, idx: number) => {
            const isAct = idx <= activeStep;
            const isCurr = idx === activeStep;
            return (
              <div
                key={idx}
                style={{
                  flex: 1,
                  background: isCurr ? "#0F172A" : isAct ? "#F1F5F9" : "#F8FAFC",
                  color: isCurr ? "#FFFFFF" : "#0F172A",
                  borderRadius: 20,
                  padding: "28px 16px",
                  textAlign: "center",
                  border: isCurr ? `3px solid ${LIME}` : "2px solid rgba(15,23,42,0.08)",
                }}
              >
                <div
                  style={{
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: 22,
                    fontWeight: 800,
                    color: isCurr ? LIME : "#64748B",
                    marginBottom: 8,
                  }}
                >
                  {st.num}
                </div>
                <div style={{ fontSize: 26, fontWeight: 800 }}>{st.title}</div>
              </div>
            );
          })}
        </div>

        {/* Progress bar bawah */}
        <div style={{ height: 14, background: "#E2E8F0", borderRadius: 8, overflow: "hidden", marginBottom: 24 }}>
          <div
            style={{
              width: `${pct}%`,
              height: "100%",
              background: "#0F172A",
              borderRadius: 8,
            }}
          />
        </div>

        <div
          style={{
            background: "#F8FAFC",
            border: "1.5px solid rgba(15,23,42,0.08)",
            borderRadius: 16,
            padding: "20px 24px",
            fontSize: 25,
            fontWeight: 700,
            color: "#334155",
            textAlign: "center",
          }}
        >
          {scene.bottom_note || "4–7 video kualitas studio setiap hari tanpa bikin HP panas."}
        </div>
      </div>
    );
  };

  return (
    <AbsoluteFill
      style={{
        ...bgStyle,
        fontFamily: "'Plus Jakarta Sans', sans-serif",
        padding: "70px 64px",
      }}
    >
      {/* Top Segmented Progress Bar */}
      <div style={{ display: "flex", gap: 10, marginBottom: 42 }}>
        {Array.from({ length: totalScenes }).map((_, i) => (
          <div
            key={i}
            style={{
              flex: 1,
              height: 8,
              borderRadius: 4,
              background: isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.14)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                width: i < sceneIdx ? "100%" : i === sceneIdx ? `${sceneProgress * 100}%` : "0%",
                background: isLight ? "#0F172A" : LIME,
              }}
            />
          </div>
        ))}
      </div>

      {/* Kicker Monospace */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 23,
          fontWeight: 700,
          letterSpacing: 1.5,
          color: isLight ? "#475569" : "#94A3B8",
        }}
      >
        <div
          style={{
            width: 12,
            height: 12,
            borderRadius: 6,
            background: isLight ? "#16A34A" : LIME,
          }}
        />
        <span>{scene.kicker}</span>
      </div>

      {/* Editorial Headline + Lime Highlighter */}
      <HeadlineBlock
        line1={scene.headline_1}
        line2={scene.headline_2}
        highlight={scene.highlight}
        isLight={isLight}
      />

      {/* Interactive UI Mockup */}
      <div
        style={{
          transform: `translateY(${cardY}px)`,
          opacity: enter,
        }}
      >
        {renderWidget()}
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
  const chunkSize = 4;
  const chunkIdx = activeWordIdx >= 0 ? Math.floor(activeWordIdx / chunkSize) : -1;
  const visibleWords =
    chunkIdx >= 0
      ? renderData.words.slice(chunkIdx * chunkSize, chunkIdx * chunkSize + chunkSize)
      : [];

  return (
    <AbsoluteFill style={{ backgroundColor: DARK_BG }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700;800&family=Plus+Jakarta+Sans:wght@500;700;800&display=swap');
      `}</style>

      <Audio src={staticFile("audio.mp3")} />

      {(renderData.scenes || []).map((sc: any, i: number) => {
        const durF = Math.max(1, Math.round(sc.duration * fps));
        return (
          <Sequence key={i} from={Math.round(sc.start * fps)} durationInFrames={durF}>
            <SceneView
              scene={sc}
              sceneIdx={i}
              totalScenes={renderData.scenes.length}
              durationFrames={durF}
            />
          </Sequence>
        );
      })}

      {/* Avatar Opsional Kanan Bawah (aktif hanya jika use_avatar: true) */}
      {renderData.use_avatar && (
        <div
          style={{
            position: "absolute",
            right: 52,
            bottom: 120 + Math.sin(t * 5) * 6,
            width: 190,
            height: 190,
            borderRadius: 95,
            overflow: "hidden",
            border: `5px solid ${LIME}`,
            boxShadow: "0 16px 36px rgba(0,0,0,0.45)",
          }}
        >
          <Img
            src={staticFile("avatar.jpg")}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        </div>
      )}

      {/* Subtitle Pill Editorial (mirip referensi video_1) */}
      {visibleWords.length > 0 && (
        <div
          style={{
            position: "absolute",
            bottom: 260,
            left: 56,
            right: 56,
            display: "flex",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              background: "rgba(15, 18, 16, 0.92)",
              padding: "16px 30px",
              borderRadius: 18,
              border: "1.5px solid rgba(255,255,255,0.12)",
              boxShadow: "0 14px 36px rgba(0,0,0,0.4)",
              display: "flex",
              gap: 12,
              flexWrap: "wrap",
              justifyContent: "center",
              maxWidth: 920,
            }}
          >
            {visibleWords.map((w: any, idx: number) => {
              const isNow = t >= w.start && t <= w.end;
              return (
                <span
                  key={idx}
                  style={{
                    fontFamily: "'Plus Jakarta Sans', sans-serif",
                    fontSize: 42,
                    fontWeight: 800,
                    color: isNow ? LIME : "#FFFFFF",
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
