import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import {
  ArrayVisualizerScene,
  QueueVisualizerScene,
  StackVisualizerScene,
} from "./AlgoVisualizerScene";
import { GlobeMapScene } from "./GlobeMapScene";
import {
  NeuralNetScene,
  NuclearReactorScene,
  PhysicsWaveScene,
} from "./PhysicsSimScene";
import { SceneProp } from "./types";

const FONT_STACK =
  "'Inter', 'Segoe UI', 'Montserrat', 'Helvetica Neue', Arial, sans-serif";

const cardBase: React.CSSProperties = {
  background: "linear-gradient(155deg, rgba(16, 22, 38, 0.88) 0%, rgba(10, 14, 26, 0.94) 100%)",
  border: "2px solid rgba(255, 255, 255, 0.14)",
  boxShadow: "0 30px 90px rgba(0, 0, 0, 0.65), inset 0 1px 0 rgba(255, 255, 255, 0.18)",
  backdropFilter: "blur(24px)",
  borderRadius: 36,
};

/** Layout 1: Explosive kinetic hook typography + spotlight sweep */
const HookSlamScene: React.FC<{ scene: SceneProp; accent: string; secondary: string }> = ({
  scene,
  accent,
  secondary,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pillSpring = spring({ frame, fps, config: { damping: 12, stiffness: 200 } });
  const titleSpring = spring({ frame: frame - 4, fps, config: { damping: 11, stiffness: 170 } });
  const sheenX = interpolate(frame, [6, 38], [-120, 220], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const pulse = 0.7 + 0.3 * Math.sin(frame * 0.28);

  const words = scene.badgeValue.split(/\s+/).filter(Boolean);

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        width: "100%",
        padding: "0 64px",
        fontFamily: FONT_STACK,
      }}
    >
      {/* Pulsing live status pill */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 14,
          padding: "14px 32px",
          borderRadius: 999,
          background: "rgba(255, 184, 0, 0.14)",
          border: `2px solid ${accent}`,
          marginBottom: 38,
          transform: `scale(${pillSpring}) translateY(${(1 - pillSpring) * -40}px)`,
        }}
      >
        <div
          style={{
            width: 14,
            height: 14,
            borderRadius: "50%",
            backgroundColor: accent,
            boxShadow: `0 0 18px ${accent}`,
            opacity: pulse,
          }}
        />
        <span
          style={{
            color: accent,
            fontSize: 30,
            fontWeight: 800,
            letterSpacing: 4,
            textTransform: "uppercase",
          }}
        >
          {scene.badgeLabel || "THE SHIFT"}
        </span>
      </div>

      {/* Giant kinetic slam card */}
      <div
        style={{
          ...cardBase,
          position: "relative",
          overflow: "hidden",
          padding: "56px 52px",
          width: "100%",
          textAlign: "center",
          borderColor: `${accent}66`,
          transform: `perspective(1000px) scale(${0.75 + titleSpring * 0.25}) rotateX(${
            (1 - titleSpring) * 18
          }deg)`,
        }}
      >
        {/* Specular sweep */}
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: `${sheenX}%`,
            width: "35%",
            background:
              "linear-gradient(105deg, transparent 0%, rgba(255,255,255,0.18) 50%, transparent 100%)",
            pointerEvents: "none",
          }}
        />

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "12px 20px",
          }}
        >
          {words.map((w, i) => {
            const ws = spring({
              frame: frame - (6 + i * 4),
              fps,
              config: { damping: 12, stiffness: 210 },
            });
            return (
              <span
                key={i}
                style={{
                  fontSize: 88,
                  fontWeight: 900,
                  lineHeight: 1.08,
                  color: i === words.length - 1 ? accent : "#FFFFFF",
                  textTransform: "uppercase",
                  letterSpacing: -1,
                  transform: `translateY(${(1 - ws) * 60}px) scale(${0.8 + ws * 0.2})`,
                  opacity: ws,
                  textShadow:
                    i === words.length - 1
                      ? `0 0 40px ${accent}66`
                      : "0 8px 30px rgba(0,0,0,0.6)",
                }}
              >
                {w}
              </span>
            );
          })}
        </div>

        {/* Animated glowing underline */}
        <div
          style={{
            margin: "34px auto 0",
            height: 8,
            width: `${interpolate(frame, [10, 32], [0, 72], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            })}%`,
            borderRadius: 99,
            background: `linear-gradient(90deg, ${accent}, ${secondary})`,
            boxShadow: `0 0 24px ${accent}88`,
          }}
        />
      </div>
    </div>
  );
};

/** Layout 2: Animated Live Bar Chart + Rolling Number Counter */
const ChartStatScene: React.FC<{ scene: SceneProp; accent: string; secondary: string }> = ({
  scene,
  accent,
  secondary,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const cardIn = spring({ frame, fps, config: { damping: 13, stiffness: 150 } });
  const targetNum = scene.statNumber ?? 30;
  const countProgress = interpolate(frame, [6, 36], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const easedCount = 1 - Math.pow(1 - countProgress, 3);
  const displayNum = Math.round(targetNum * easedCount);
  const bars = scene.chartBars && scene.chartBars.length >= 4 ? scene.chartBars : [26, 42, 58, 76, 98];

  const lineDraw = interpolate(frame, [14, 44], [600, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: "100%",
        padding: "0 64px",
        fontFamily: FONT_STACK,
        transform: `perspective(1100px) translateY(${(1 - cardIn) * 140}px) rotateX(${
          (1 - cardIn) * 14
        }deg) scale(${0.9 + cardIn * 0.1})`,
        opacity: cardIn,
      }}
    >
      <div style={{ ...cardBase, padding: "44px 44px 48px", borderColor: `${secondary}55` }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 16,
          }}
        >
          <span
            style={{
              color: secondary,
              fontSize: 28,
              fontWeight: 800,
              letterSpacing: 3.5,
              textTransform: "uppercase",
            }}
          >
            {scene.badgeLabel || "GROWTH METRIC"}
          </span>
          <span
            style={{
              padding: "8px 18px",
              borderRadius: 99,
              background: "rgba(16, 185, 129, 0.2)",
              color: "#34D399",
              fontSize: 24,
              fontWeight: 800,
            }}
          >
            LIVE TREND ▲
          </span>
        </div>

        {/* Rolling Big Counter */}
        <div
          style={{
            fontSize: 122,
            fontWeight: 900,
            color: "#FFFFFF",
            lineHeight: 1.0,
            letterSpacing: -3,
            marginBottom: 10,
            textShadow: `0 0 42px ${accent}55`,
          }}
        >
          <span style={{ color: accent }}>{scene.statPrefix ?? "+"}</span>
          {displayNum}
          <span style={{ color: accent }}>{scene.statSuffix ?? "%"}</span>
        </div>
        <div style={{ color: "rgba(255,255,255,0.78)", fontSize: 34, fontWeight: 700, marginBottom: 38 }}>
          {scene.badgeValue}
        </div>

        {/* Animated Bar Chart + Trend Curve */}
        <div
          style={{
            position: "relative",
            height: 290,
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "space-between",
            gap: 24,
            padding: "20px 12px 0",
            borderBottom: "2px solid rgba(255,255,255,0.16)",
          }}
        >
          {bars.map((pct, i) => {
            const barSpring = spring({
              frame: frame - (8 + i * 4),
              fps,
              config: { damping: 12, stiffness: 140 },
            });
            const h = Math.max(24, (pct / 100) * 240 * barSpring);
            const isTop = i === bars.length - 1;
            return (
              <div
                key={i}
                style={{
                  flex: 1,
                  height: h,
                  borderRadius: "18px 18px 4px 4px",
                  background: isTop
                    ? `linear-gradient(180deg, ${accent} 0%, #f97316 100%)`
                    : `linear-gradient(180deg, ${secondary}cc 0%, rgba(59,130,246,0.35) 100%)`,
                  boxShadow: isTop ? `0 0 36px ${accent}88` : "none",
                }}
              />
            );
          })}

          {/* Glowing SVG upward trend arrow */}
          <svg
            viewBox="0 0 600 240"
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              overflow: "visible",
              pointerEvents: "none",
            }}
          >
            <path
              d="M 30 195 Q 190 165 310 115 T 570 18"
              fill="none"
              stroke={accent}
              strokeWidth={8}
              strokeLinecap="round"
              strokeDasharray={600}
              strokeDashoffset={lineDraw}
              style={{ filter: `drop-shadow(0 0 12px ${accent})` }}
            />
          </svg>
        </div>
      </div>
    </div>
  );
};

/** Layout 3: Fast Split-Screen Comparison (Old vs New / US vs India) */
const SplitCompareScene: React.FC<{ scene: SceneProp; accent: string; secondary: string }> = ({
  scene,
  accent,
  secondary,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const leftIn = spring({ frame, fps, config: { damping: 13, stiffness: 180 } });
  const rightIn = spring({ frame: frame - 7, fps, config: { damping: 12, stiffness: 180 } });
  const vsIn = spring({ frame: frame - 12, fps, config: { damping: 10, stiffness: 220 } });

  return (
    <div style={{ width: "100%", padding: "0 56px", fontFamily: FONT_STACK }}>
      <div
        style={{
          textAlign: "center",
          marginBottom: 28,
          color: accent,
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 4,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "COMPARISON"}
      </div>

      <div style={{ display: "flex", gap: 24, position: "relative", alignItems: "stretch" }}>
        {/* Left card */}
        <div
          style={{
            ...cardBase,
            flex: 1,
            padding: "46px 32px",
            textAlign: "center",
            borderColor: "rgba(248, 113, 113, 0.45)",
            transform: `translateX(${(1 - leftIn) * -420}px) rotate(${(1 - leftIn) * -8}deg)`,
          }}
        >
          <div style={{ fontSize: 54, color: "#F87171", marginBottom: 14 }}>✕</div>
          <div
            style={{
              color: "#FCA5A5",
              fontSize: 26,
              fontWeight: 800,
              letterSpacing: 2.5,
              textTransform: "uppercase",
              marginBottom: 18,
            }}
          >
            {scene.leftLabel || "OLD WAY"}
          </div>
          <div style={{ color: "rgba(255,255,255,0.82)", fontSize: 40, fontWeight: 800, lineHeight: 1.2 }}>
            {scene.leftValue || "Manual Busywork"}
          </div>
        </div>

        {/* Right card */}
        <div
          style={{
            ...cardBase,
            flex: 1,
            padding: "46px 32px",
            textAlign: "center",
            background: "linear-gradient(155deg, rgba(16, 40, 38, 0.92) 0%, rgba(10, 22, 34, 0.96) 100%)",
            borderColor: `${accent}`,
            boxShadow: `0 25px 70px ${accent}33`,
            transform: `translateX(${(1 - rightIn) * 420}px) rotate(${(1 - rightIn) * 8}deg)`,
          }}
        >
          <div style={{ fontSize: 54, color: accent, marginBottom: 14 }}>⚡</div>
          <div
            style={{
              color: secondary,
              fontSize: 26,
              fontWeight: 800,
              letterSpacing: 2.5,
              textTransform: "uppercase",
              marginBottom: 18,
            }}
          >
            {scene.rightLabel || "2026 WINNER"}
          </div>
          <div style={{ color: "#FFFFFF", fontSize: 42, fontWeight: 900, lineHeight: 1.2 }}>
            {scene.rightValue || scene.badgeValue}
          </div>
        </div>

        {/* Center VS pop badge */}
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "50%",
            width: 86,
            height: 86,
            marginLeft: -43,
            marginTop: -43,
            borderRadius: "50%",
            background: `linear-gradient(135deg, ${accent}, #f97316)`,
            color: "#090D16",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 32,
            fontWeight: 900,
            boxShadow: `0 0 36px ${accent}`,
            transform: `scale(${vsIn})`,
          }}
        >
          VS
        </div>
      </div>
    </div>
  );
};

/** Layout 4: Animated Tech Workflow Pipeline with Flowing Data Pulses */
const WorkflowNodesScene: React.FC<{ scene: SceneProp; accent: string; secondary: string }> = ({
  scene,
  accent,
  secondary,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const steps =
    scene.workflowSteps && scene.workflowSteps.length >= 2
      ? scene.workflowSteps.slice(0, 3)
      : ["Pick 1 Bottleneck", "Automate with AI + API", "Prove Hours Saved"];

  const packetPos = (frame * 5) % 100;

  return (
    <div style={{ width: "100%", padding: "0 72px", fontFamily: FONT_STACK }}>
      <div
        style={{
          textAlign: "center",
          marginBottom: 34,
          color: secondary,
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 4,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "AUTOMATION PLAYBOOK"}
      </div>

      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 0 }}>
        {steps.map((step, i) => {
          const s = spring({
            frame: frame - i * 8,
            fps,
            config: { damping: 13, stiffness: 170 },
          });
          const isLast = i === steps.length - 1;
          return (
            <React.Fragment key={i}>
              <div
                style={{
                  ...cardBase,
                  width: "100%",
                  padding: "30px 38px",
                  display: "flex",
                  alignItems: "center",
                  gap: 26,
                  borderColor: isLast ? accent : `${secondary}66`,
                  transform: `translateY(${(1 - s) * 65}px) scale(${0.88 + s * 0.12})`,
                  opacity: s,
                }}
              >
                <div
                  style={{
                    width: 68,
                    height: 68,
                    borderRadius: 20,
                    background: isLast
                      ? `linear-gradient(135deg, ${accent}, #f97316)`
                      : `linear-gradient(135deg, ${secondary}, #6366f1)`,
                    color: "#070B14",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 34,
                    fontWeight: 900,
                    flexShrink: 0,
                  }}
                >
                  0{i + 1}
                </div>
                <div style={{ color: "#FFFFFF", fontSize: 38, fontWeight: 800, lineHeight: 1.2 }}>
                  {step}
                </div>
              </div>

              {!isLast && (
                <div
                  style={{
                    position: "relative",
                    width: 6,
                    height: 52,
                    background: `linear-gradient(180deg, ${secondary}66, ${accent}66)`,
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      position: "absolute",
                      top: `${packetPos}%`,
                      left: -3,
                      width: 12,
                      height: 22,
                      borderRadius: 99,
                      background: accent,
                      boxShadow: `0 0 18px ${accent}`,
                    }}
                  />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};

/** Layout 5: 3D-Tilted Glass Spotlight Card with Animated Progress Meter */
const GlassCardScene: React.FC<{ scene: SceneProp; accent: string; secondary: string }> = ({
  scene,
  accent,
  secondary,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const cardIn = spring({ frame, fps, config: { damping: 12, stiffness: 160 } });
  const floatY = Math.sin(frame * 0.12) * 8;
  const meter = interpolate(frame, [10, 40], [0, 88], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const sheen = interpolate(frame, [8, 42], [-100, 220], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: "100%",
        padding: "0 64px",
        fontFamily: FONT_STACK,
        transform: `perspective(1200px) translateY(${(1 - cardIn) * 120 + floatY}px) rotateY(${
          (1 - cardIn) * -18
        }deg) rotateX(${(1 - cardIn) * 10}deg)`,
        opacity: cardIn,
      }}
    >
      <div
        style={{
          ...cardBase,
          position: "relative",
          overflow: "hidden",
          padding: "54px 48px",
          borderColor: `${accent}88`,
        }}
      >
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: `${sheen}%`,
            width: "30%",
            background: "linear-gradient(110deg, transparent, rgba(255,255,255,0.16), transparent)",
          }}
        />
        <div
          style={{
            display: "inline-block",
            padding: "10px 22px",
            borderRadius: 12,
            background: `${accent}24`,
            color: accent,
            fontSize: 26,
            fontWeight: 900,
            letterSpacing: 3,
            textTransform: "uppercase",
            marginBottom: 24,
          }}
        >
          {scene.badgeLabel || "KEY INSIGHT"}
        </div>

        <div
          style={{
            color: "#FFFFFF",
            fontSize: 68,
            fontWeight: 900,
            lineHeight: 1.12,
            letterSpacing: -1.5,
            marginBottom: 34,
          }}
        >
          {scene.badgeValue}
        </div>

        {/* Animated momentum bar */}
        <div
          style={{
            height: 18,
            width: "100%",
            borderRadius: 99,
            background: "rgba(255,255,255,0.12)",
            overflow: "hidden",
          }}
        >
          <div
            style={{
              height: "100%",
              width: `${meter}%`,
              borderRadius: 99,
              background: `linear-gradient(90deg, ${secondary}, ${accent})`,
              boxShadow: `0 0 24px ${accent}`,
            }}
          />
        </div>
      </div>
    </div>
  );
};

/** Layout 6: High-Impact Closing Takeaway + Animated Hand-Drawn Highlight */
const ClosingPunchScene: React.FC<{ scene: SceneProp; accent: string; secondary: string }> = ({
  scene,
  accent,
  secondary,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const punch = spring({ frame, fps, config: { damping: 11, stiffness: 180 } });
  const strokeDash = interpolate(frame, [10, 34], [520, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const ctaPulse = 1 + 0.03 * Math.sin(frame * 0.25);

  return (
    <div
      style={{
        width: "100%",
        padding: "0 64px",
        textAlign: "center",
        fontFamily: FONT_STACK,
        transform: `scale(${0.82 + punch * 0.18})`,
        opacity: punch,
      }}
    >
      <div
        style={{
          color: accent,
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 4.5,
          textTransform: "uppercase",
          marginBottom: 22,
        }}
      >
        {scene.badgeLabel || "BOTTOM LINE"}
      </div>

      <div
        style={{
          color: "#FFFFFF",
          fontSize: 82,
          fontWeight: 900,
          lineHeight: 1.08,
          letterSpacing: -2,
          textShadow: "0 12px 40px rgba(0,0,0,0.7)",
        }}
      >
        {scene.badgeValue}
      </div>

      {/* Animated SVG brush stroke underline */}
      <svg viewBox="0 0 520 36" style={{ width: 520, height: 36, margin: "14px auto 44px", display: "block" }}>
        <path
          d="M 10 22 Q 260 4 510 20"
          fill="none"
          stroke={accent}
          strokeWidth={10}
          strokeLinecap="round"
          strokeDasharray={520}
          strokeDashoffset={strokeDash}
          style={{ filter: `drop-shadow(0 0 14px ${accent})` }}
        />
      </svg>

      {/* Follow / Comment CTA Pill */}
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 16,
          padding: "20px 40px",
          borderRadius: 999,
          background: `linear-gradient(135deg, ${accent}, ${secondary})`,
          color: "#060913",
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 1,
          transform: `scale(${ctaPulse})`,
          boxShadow: `0 12px 40px ${accent}55`,
        }}
      >
        FOLLOW FOR DAILY 6 PM DROPS →
      </div>
    </div>
  );
};

export const SceneVisual: React.FC<{
  scene: SceneProp;
  accentColor: string;
  secondaryColor: string;
}> = ({ scene, accentColor, secondaryColor }) => {
  switch (scene.layout) {
    case "hook_slam":
      return <HookSlamScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "chart_stat":
      return <ChartStatScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "split_compare":
      return <SplitCompareScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "workflow_nodes":
      return <WorkflowNodesScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "globe_3d":
      return <GlobeMapScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "dsa_stack":
      return <StackVisualizerScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "dsa_queue":
      return <QueueVisualizerScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "dsa_array":
      return <ArrayVisualizerScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "physics_reactor":
      return <NuclearReactorScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "physics_neural":
      return <NeuralNetScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "physics_wave":
      return <PhysicsWaveScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    case "closing_punch":
      return <ClosingPunchScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
    default:
      return <GlassCardScene scene={scene} accent={accentColor} secondary={secondaryColor} />;
  }
};
