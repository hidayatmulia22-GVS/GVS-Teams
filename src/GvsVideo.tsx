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
  green: "radial-gradient(circle at 50% 18%, #134E4A 0%, #0B2E2B 58%, #071918 100%)",
  orange: "radial-gradient(circle at 50% 18%, #9A3412 0%, #5C1D0B 58%, #260B04 100%)",
  blue: "radial-gradient(circle at 50% 18%, #1E3A8A 0%, #172554 58%, #090F24 100%)",
  teal: "radial-gradient(circle at 50% 18%, #115E59 0%, #0D3B38 58%, #061C1B 100%)",
  red: "radial-gradient(circle at 50% 18%, #881337 0%, #4C0519 58%, #22030B 100%)",
  purple: "radial-gradient(circle at 50% 18%, #4C1D95 0%, #2E1065 58%, #13072B 100%)",
};

const LIME = "#D4FF00";

const PhoneIcon = () => (
  <svg width="76" height="76" viewBox="0 0 24 24" fill="none">
    <rect x="5" y="2" width="14" height="20" rx="3" fill="#09090B" stroke="#38BDF8" strokeWidth="1.8" />
    <path d="M9 18H15" stroke="#38BDF8" strokeWidth="2" strokeLinecap="round" />
    <path d="M8.5 7.5L11 10L8.5 12.5" stroke={LIME} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M12.5 12.5H15.5" stroke={LIME} strokeWidth="2" strokeLinecap="round" />
  </svg>
);

const CloudIcon = () => (
  <svg width="82" height="82" viewBox="0 0 24 24" fill="none">
    <path
      d="M6.5 19H17.5C19.985 19 22 16.985 22 14.5C22 12.156 20.207 10.231 17.917 10.02C17.213 6.588 14.178 4 10.5 4C6.358 4 3 7.358 3 11.5C3 11.842 3.023 12.178 3.067 12.508C1.838 13.307 1 14.69 1 16.25C1 17.769 2.231 19 3.75 19H6.5Z"
      fill="#09090B"
      stroke={LIME}
      strokeWidth="1.8"
    />
    <path d="M12 9V15M12 15L9.5 12.5M12 15L14.5 12.5" stroke={LIME} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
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
      filter: "drop-shadow(0 8px 14px rgba(0,0,0,0.5))",
    }}
  >
    <svg width="56" height="56" viewBox="0 0 24 24" fill="none">
      <path d="M4 2L20 10.5L12.5 13L9.5 21L4 2Z" fill="#FFFFFF" stroke="#09090B" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  </div>
);

const MascotFallback: React.FC<{ t: number }> = ({ t }) => {
  const blink = Math.floor(t * 2) % 7 === 0 && (t * 2) % 1 < 0.14;
  return (
    <svg width="100%" height="100%" viewBox="0 0 120 120">
      <rect width="120" height="120" rx="60" fill="#09090B" />
      <circle cx="60" cy="64" r="40" fill="#18181B" stroke={LIME} strokeWidth="4" />
      <rect x="34" y="46" width="52" height="30" rx="14" fill="#09090B" />
      <ellipse cx="48" cy="61" rx="6" ry={blink ? 1.5 : 7} fill={LIME} />
      <ellipse cx="72" cy="61" rx="6" ry={blink ? 1.5 : 7} fill={LIME} />
      <path d="M50 86 Q60 94 70 86" stroke={LIME} strokeWidth="4" strokeLinecap="round" fill="none" />
      <line x1="60" y1="24" x2="60" y2="12" stroke={LIME} strokeWidth="4" strokeLinecap="round" />
      <circle cx="60" cy="10" r="5" fill="#FDE047" />
    </svg>
  );
};

const TapedBanner: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 12, stiffness: 250 } });

  return (
    <div
      style={{
        position: "relative",
        display: "inline-block",
        marginTop: 118,
        transform: `scale(${interpolate(pop, [0, 1], [0.78, 1])}) rotate(-1.2deg)`,
        opacity: pop,
        zIndex: 10,
      }}
    >
      <div style={{ position: "absolute", top: -15, left: -22, width: 78, height: 26, background: "rgba(250, 245, 225, 0.82)", transform: "rotate(-22deg)", boxShadow: "0 3px 8px rgba(0,0,0,0.3)", zIndex: 3 }} />
      <div style={{ position: "absolute", top: -15, right: -22, width: 78, height: 26, background: "rgba(250, 245, 225, 0.82)", transform: "rotate(22deg)", boxShadow: "0 3px 8px rgba(0,0,0,0.3)", zIndex: 3 }} />
      <div
        style={{
          background: "#FAFAFA",
          color: "#09090B",
          fontSize: 46,
          fontWeight: 900,
          letterSpacing: 1.5,
          padding: "18px 46px",
          borderRadius: 12,
          boxShadow: "0 20px 44px rgba(0,0,0,0.45)",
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
  const pop = spring({ frame: frame - 2, fps, config: { damping: 13, stiffness: 220 } });
  const ySlide = interpolate(pop, [0, 1], [65, 0]);
  const wallBg = WALLS[scene.wall || "green"] || WALLS.green;

  const camScale = interpolate(frame, [0, durationFrames], [0.99, 1.03], { extrapolateRight: "clamp" });
  const tiltY = Math.sin(frame / 36) * 2.5;
  const gridShift = (frame * 0.6) % 42;
  const sceneProgress = interpolate(frame, [0, Math.max(1, durationFrames)], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const renderBody = () => {
    if (scene.type === "price_tag") {
      const swing = Math.sin(frame / 14) * 3;
      const shimmerX = interpolate(frame % 80, [0, 80], [-200, 700]);
      return (
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", width: "100%" }}>
          {scene.old_price && (
            <div style={{ fontSize: 42, fontWeight: 800, color: "rgba(255,255,255,0.75)", textDecoration: "line-through", textDecorationColor: "#F87171", textDecorationThickness: 6, marginBottom: 22 }}>
              {scene.old_price}
            </div>
          )}
          <div
            style={{
              position: "relative",
              background: "#FAF8F2",
              border: "7px solid #09090B",
              borderRadius: 34,
              padding: "52px 92px 52px 116px",
              boxShadow: "0 30px 64px rgba(0,0,0,0.5)",
              transform: `rotate(${-2.2 + swing}deg) scale(${interpolate(pop, [0, 1], [0.75, 1])})`,
              overflow: "hidden",
            }}
          >
            <div style={{ position: "absolute", top: -40, bottom: -40, left: shimmerX, width: 85, background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.65), transparent)", transform: "skewX(-20deg)" }} />
            <div style={{ position: "absolute", left: 36, top: "50%", transform: "translateY(-50%)", width: 34, height: 34, borderRadius: 17, background: "#0B2E2B", border: "5px solid #09090B" }} />
            <div style={{ fontSize: 144, fontWeight: 900, color: "#09090B", lineHeight: 1 }}>{scene.price || "Rp0"}</div>
            <div style={{ fontSize: 30, fontWeight: 900, color: "#15803D", marginTop: 10, textAlign: "center", letterSpacing: 1 }}>{scene.sub || "TANPA LANGGANAN"}</div>
          </div>
        </div>
      );
    }

    if (scene.type === "sticky_note") {
      const notePop = spring({ frame: frame - 14, fps, config: { damping: 12, stiffness: 210 } });
      return (
        <div style={{ position: "relative", width: "92%", display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div style={{ width: "100%", background: "#FAFAFA", borderRadius: 30, padding: "44px 42px", boxShadow: "0 28px 60px rgba(0,0,0,0.45)", transform: `translateY(${ySlide}px)` }}>
            <div style={{ display: "inline-block", background: "#09090B", color: LIME, fontFamily: "'JetBrains Mono', monospace", fontSize: 22, fontWeight: 800, padding: "8px 18px", borderRadius: 10, marginBottom: 20 }}>
              ⚡ {scene.badge || "AUTO STUDIO"}
            </div>
            <div style={{ fontSize: 52, fontWeight: 900, color: "#09090B", lineHeight: 1.15 }}>{scene.card_title}</div>
            <div style={{ fontSize: 32, fontWeight: 600, color: "#52525B", marginTop: 14, lineHeight: 1.35 }}>{scene.card_sub}</div>
          </div>
          <div style={{ alignSelf: "flex-end", marginTop: -22, marginRight: 18, background: LIME, color: "#09090B", padding: "20px 28px", borderRadius: 10, boxShadow: "0 18px 34px rgba(0,0,0,0.4)", transform: `rotate(3deg) scale(${notePop})`, zIndex: 5 }}>
            <div style={{ fontSize: 27, fontWeight: 900 }}>{scene.note_text}</div>
          </div>
        </div>
      );
    }

    if (scene.type === "connect_nodes") {
      const dashOff = -frame * 3.5;
      const p2 = spring({ frame: frame - 10, fps, config: { damping: 12, stiffness: 220 } });
      return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: "96%" }}>
          <div style={{ width: 350, background: "#FAFAFA", borderRadius: 30, padding: "36px 24px", textAlign: "center", boxShadow: "0 26px 54px rgba(0,0,0,0.45)", transform: `scale(${pop}) rotate(-1.5deg)` }}>
            <div style={{ display: "flex", justifyContent: "center", marginBottom: 12 }}><PhoneIcon /></div>
            <div style={{ fontSize: 40, fontWeight: 900, color: "#09090B" }}>{scene.left_name}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#52525B", marginTop: 6 }}>{scene.left_sub}</div>
          </div>
          <svg width="160" height="100" viewBox="0 0 160 100" style={{ overflow: "visible" }}>
            <path d="M 0 50 Q 40 8, 80 50 T 160 50" fill="none" stroke="rgba(255,255,255,0.2)" strokeWidth="14" strokeLinecap="round" />
            <path d="M 0 50 Q 40 8, 80 50 T 160 50" fill="none" stroke={LIME} strokeWidth="9" strokeLinecap="round" strokeDasharray="22 16" strokeDashoffset={dashOff} />
          </svg>
          <div style={{ width: 350, background: "#FAFAFA", borderRadius: 30, padding: "36px 24px", textAlign: "center", boxShadow: "0 26px 54px rgba(0,0,0,0.45)", transform: `scale(${p2}) rotate(1.5deg)` }}>
            <div style={{ display: "flex", justifyContent: "center", marginBottom: 12 }}><CloudIcon /></div>
            <div style={{ fontSize: 40, fontWeight: 900, color: "#09090B" }}>{scene.right_name}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#52525B", marginTop: 6 }}>{scene.right_sub}</div>
          </div>
        </div>
      );
    }

    if (scene.type === "download_bar") {
      const pct = Math.floor(interpolate(frame, [8, Math.floor(durationFrames * 0.85)], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
      return (
        <div style={{ width: "92%", background: "#09090B", borderRadius: 30, padding: "34px 36px", border: "2px solid rgba(255,255,255,0.14)", boxShadow: "0 28px 60px rgba(0,0,0,0.55)", transform: `translateY(${ySlide}px)` }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
            <div style={{ fontSize: 34, fontWeight: 900, color: "#FAFAFA", fontFamily: "'JetBrains Mono', monospace" }}>{scene.repo_name}</div>
            <div style={{ background: LIME, color: "#09090B", fontWeight: 900, fontSize: 20, padding: "6px 16px", borderRadius: 8 }}>60 FPS</div>
          </div>
          <div style={{ display: "flex", gap: 12, marginBottom: 24, flexWrap: "wrap" }}>
            {(scene.pills || []).map((p: string, i: number) => (
              <div key={i} style={{ background: "rgba(255,255,255,0.08)", color: "#E4E4E7", fontSize: 22, fontWeight: 700, padding: "10px 18px", borderRadius: 12 }}>{p}</div>
            ))}
          </div>
          <div style={{ background: "#18181B", borderRadius: 18, padding: "22px 24px", border: "1px solid rgba(212,255,0,0.25)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "'JetBrains Mono', monospace", fontSize: 25, fontWeight: 800, color: "#FAFAFA", marginBottom: 14 }}>
              <span>{pct >= 100 ? "✓ SELESAI & UPLOAD" : scene.bar_label}</span>
              <span style={{ color: LIME }}>{pct}%</span>
            </div>
            <div style={{ height: 18, background: "rgba(255,255,255,0.12)", borderRadius: 10, overflow: "hidden" }}>
              <div style={{ width: `${pct}%`, height: "100%", background: LIME, borderRadius: 10 }} />
            </div>
          </div>
        </div>
      );
    }

    if (scene.type === "limit_cards") {
      const p2 = spring({ frame: frame - 12, fps, config: { damping: 12, stiffness: 220 } });
      const count7 = Math.min(7, Math.floor(interpolate(frame, [12, 48], [1, 7], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })));
      return (
        <div style={{ display: "flex", gap: 26, width: "92%" }}>
          <div style={{ flex: 1, background: "#FAFAFA", borderRadius: 30, padding: "44px 24px", textAlign: "center", boxShadow: "0 26px 50px rgba(0,0,0,0.45)", transform: `translateY(${ySlide}px) rotate(-1.5deg)` }}>
            <div style={{ fontSize: 32, fontWeight: 900, color: "#71717A" }}>{scene.left_title}</div>
            <div style={{ fontSize: 78, fontWeight: 900, color: "#15803D", marginTop: 10, lineHeight: 1 }}>{scene.left_val}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#09090B", marginTop: 12 }}>HP Tetap Dingin</div>
          </div>
          <div style={{ flex: 1, background: "#FAFAFA", borderRadius: 30, padding: "44px 24px", textAlign: "center", boxShadow: "0 26px 50px rgba(0,0,0,0.45)", transform: `translateY(${interpolate(p2, [0, 1], [65, 0])}px) rotate(1.5deg)` }}>
            <div style={{ fontSize: 32, fontWeight: 900, color: "#71717A" }}>{scene.right_title}</div>
            <div style={{ fontSize: 78, fontWeight: 900, color: "#09090B", marginTop: 10, lineHeight: 1 }}>{count7}/HARI</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#09090B", marginTop: 12 }}>Auto ke Drive</div>
          </div>
        </div>
      );
    }

    const kw = scene.keyword || "GVS";
    const typedLen = Math.floor(interpolate(frame, [16, 48], [0, kw.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
    const clickFrame = Math.floor(durationFrames * 0.65);
    const sent = frame >= clickFrame;
    const curX = interpolate(frame, [42, clickFrame - 4], [520, 770], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const curY = interpolate(frame, [42, clickFrame - 4], [430, 295], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const isClicking = frame >= clickFrame - 3 && frame <= clickFrame + 4;

    return (
      <div style={{ position: "relative", width: "92%", display: "flex", flexDirection: "column", alignItems: "center", gap: 22 }}>
        <div style={{ width: "100%", background: "#FAFAFA", borderRadius: 30, padding: "28px 34px", boxShadow: "0 28px 60px rgba(0,0,0,0.48)", transform: `translateY(${ySlide}px)` }}>
          <div style={{ textAlign: "center", fontSize: 30, fontWeight: 900, color: "#09090B", paddingBottom: 14, borderBottom: "2px solid #E4E4E7", marginBottom: 20 }}>Komentar</div>
          {["#14B8A6", "#6366F1"].map((col, idx) => (
            <div key={idx} style={{ display: "flex", alignItems: "center", gap: 18, marginBottom: 18 }}>
              <div style={{ width: 48, height: 48, borderRadius: 24, background: col, flexShrink: 0 }} />
              <div style={{ flex: 1 }}>
                <div style={{ height: 13, width: idx === 0 ? "58%" : "44%", background: "#D4D4D8", borderRadius: 8, marginBottom: 9 }} />
                <div style={{ height: 13, width: idx === 0 ? "80%" : "66%", background: "#E4E4E7", borderRadius: 8 }} />
              </div>
            </div>
          ))}
          <div style={{ marginTop: 22, border: `3px solid ${sent ? "#16A34A" : "#E4E4E7"}`, borderRadius: 50, padding: "15px 28px", display: "flex", alignItems: "center", justifyContent: "space-between", background: sent ? "#F0FDF4" : "#F4F4F5" }}>
            <div style={{ fontSize: 40, fontWeight: 900, color: "#09090B" }}>
              {kw.slice(0, typedLen)}
              {!sent && <span style={{ color: "#2563EB", opacity: Math.floor(frame / 12) % 2 === 0 ? 1 : 0 }}>|</span>}
            </div>
            <div style={{ fontSize: 28, fontWeight: 900, color: sent ? "#FFFFFF" : "#2563EB", background: sent ? "#16A34A" : "transparent", padding: sent ? "6px 20px" : "0", borderRadius: 24 }}>
              {sent ? "Terkirim ✓" : "Kirim"}
            </div>
          </div>
        </div>
        <div style={{ background: LIME, color: "#09090B", fontSize: 29, fontWeight: 900, padding: "15px 34px", borderRadius: 40, boxShadow: "0 14px 30px rgba(0,0,0,0.35)" }}>{scene.cta_pill}</div>
        {frame >= 40 && <CursorSVG x={curX} y={curY} clicking={isClicking} />}
      </div>
    );
  };

  return (
    <AbsoluteFill style={{ fontFamily: "'Plus Jakarta Sans', sans-serif", overflow: "hidden" }}>
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: "62%", background: wallBg, display: "flex", flexDirection: "column", alignItems: "center", padding: "0 44px", overflow: "hidden" }}>
        <div style={{ position: "absolute", inset: -42, backgroundImage: "radial-gradient(rgba(255,255,255,0.09) 2px, transparent 2px)", backgroundSize: "42px 42px", transform: `translate(${gridShift}px, ${gridShift}px)`, pointerEvents: "none" }} />
        <div style={{ position: "absolute", top: 44, left: 48, right: 48, display: "flex", gap: 10, zIndex: 20 }}>
          {Array.from({ length: totalScenes }).map((_, i) => (
            <div key={i} style={{ flex: 1, height: 6, borderRadius: 3, background: "rgba(255,255,255,0.18)", overflow: "hidden" }}>
              <div style={{ height: "100%", width: i < sceneIdx ? "100%" : i === sceneIdx ? `${sceneProgress * 100}%` : "0%", background: LIME }} />
            </div>
          ))}
        </div>
        <TapedBanner text={scene.banner || "GVSTEAMS"} />
        <div style={{ flex: 1, width: "100%", display: "flex", alignItems: "center", justifyContent: "center", paddingBottom: 24, transform: `perspective(1200px) scale(${camScale}) rotateY(${tiltY}deg)` }}>
          {renderBody()}
        </div>
      </div>

      {/* Meja Warm Charcoal-Oak Modern */}
      <div
        style={{
          position: "absolute",
          top: "62%",
          left: 0,
          right: 0,
          bottom: 0,
          background: "repeating-linear-gradient(90deg, rgba(255,255,255,0.02) 0px, rgba(255,255,255,0.02) 2px, transparent 2px, transparent 22px), linear-gradient(180deg, #27272A 0%, #18181B 24%, #09090B 100%)",
          borderTop: `6px solid ${LIME}`,
          boxShadow: "inset 0 18px 34px rgba(0,0,0,0.55)",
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
  const visibleWords = chunkIdx >= 0 ? renderData.words.slice(chunkIdx * chunkSize, chunkIdx * chunkSize + chunkSize) : [];

  return (
    <AbsoluteFill style={{ backgroundColor: "#09090B" }}>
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

      {renderData.use_avatar && (
        <div style={{ position: "absolute", right: 46, top: "52.5%", transform: `translateY(${Math.sin(t * 7) * 6}px)`, width: 190, height: 190, borderRadius: 95, overflow: "hidden", border: `6px solid ${LIME}`, boxShadow: "0 18px 36px rgba(0,0,0,0.55)", zIndex: 25 }}>
          {renderData.has_avatar_img ? (
            <Img src={staticFile("avatar.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          ) : (
            <MascotFallback t={t} />
          )}
        </div>
      )}

      {/* Subtitle Stiker Modern (Putih + Electric Lime) */}
      {visibleWords.length > 0 && (
        <div style={{ position: "absolute", top: "67%", left: 52, right: 52, display: "flex", justifyContent: "center", gap: 18, flexWrap: "wrap", zIndex: 35 }}>
          {visibleWords.map((w: any, idx: number) => {
            const isNow = t >= w.start && t <= w.end;
            const rot = idx % 2 === 0 ? -1.8 : 1.8;
            return (
              <div
                key={idx}
                style={{
                  background: isNow ? LIME : "#FAFAFA",
                  color: "#09090B",
                  fontFamily: "'Plus Jakarta Sans', sans-serif",
                  fontSize: 56,
                  fontWeight: 900,
                  padding: "12px 28px",
                  borderRadius: 12,
                  transform: `rotate(${rot}deg) scale(${isNow ? 1.08 : 0.96})`,
                  boxShadow: "0 14px 30px rgba(0,0,0,0.5)",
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
