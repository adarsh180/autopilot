import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { SceneProp } from "./types";

const FONT_STACK = "'Inter', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif";
const MONO_STACK = "'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace";

const shellStyle: React.CSSProperties = {
  background: "linear-gradient(160deg, rgba(11, 17, 32, 0.94) 0%, rgba(6, 10, 22, 0.97) 100%)",
  border: "2px solid rgba(255, 255, 255, 0.14)",
  borderRadius: 34,
  boxShadow: "0 32px 95px rgba(0, 0, 0, 0.72), inset 0 1px 0 rgba(255,255,255,0.16)",
  overflow: "hidden",
  width: "100%",
};

/**
 * PHYSICS 1: Animated Nuclear Reactor Core + Fission Chain Reaction + Control Rods + Spinning Turbine
 */
export const NuclearReactorScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 150 } });
  const t = frame / fps;

  // Fission cycle loops smoothly every 54 frames (~1.8s)
  const cycle = (frame % 54) / 54;
  const hitMoment = 0.28;
  const hasSplit = cycle >= hitMoment;
  const splitProg = hasSplit ? Math.min(1, (cycle - hitMoment) / 0.55) : 0;

  // Incoming neutron moves from left into U-235 core
  const nInX = interpolate(cycle, [0, hitMoment], [115, 265], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Control rods gently modulate depth to regulate chain reaction
  const rodDepth = 38 + Math.sin(t * 2.2) * 26;

  // Spinning turbine angle & flowing coolant dash offset
  const turbineAngle = frame * 11;
  const flowDash = -frame * 4.5;

  // Live realistic reactor telemetry
  const coreTemp = (312 + Math.sin(t * 3.1) * 4.2).toFixed(1);
  const outputMw = Math.round(1185 + Math.cos(t * 2.4) * 18);

  return (
    <div
      style={{
        width: "100%",
        padding: "0 46px",
        fontFamily: FONT_STACK,
        transform: `scale(${0.9 + enter * 0.1})`,
        opacity: enter,
      }}
    >
      <div
        style={{
          textAlign: "center",
          marginBottom: 18,
          color: accent,
          fontSize: 28,
          fontWeight: 900,
          letterSpacing: 3.5,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "NUCLEAR FISSION PHYSICS"}
      </div>

      <div style={shellStyle}>
        {/* Top telemetry bar */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "18px 28px",
            background: "rgba(255,255,255,0.04)",
            borderBottom: "1.5px solid rgba(255,255,255,0.1)",
            fontFamily: MONO_STACK,
            fontSize: 21,
            fontWeight: 800,
          }}
        >
          <span style={{ color: secondary }}>CORE: {coreTemp}°C</span>
          <span style={{ color: "#34D399" }}>● CRITICALITY: 1.00</span>
          <span style={{ color: accent }}>{outputMw} MW</span>
        </div>

        {/* Interactive Reactor + Turbine Cross-Section SVG */}
        <div style={{ padding: "18px 14px 22px" }}>
          <svg viewBox="0 0 920 530" width="100%" height="520">
            <defs>
              <radialGradient id="coreGlow" cx="50%" cy="55%" r="52%">
                <stop offset="0%" stopColor={accent} stopOpacity="0.48" />
                <stop offset="65%" stopColor="#f97316" stopOpacity="0.14" />
                <stop offset="100%" stopColor="#060913" stopOpacity="0" />
              </radialGradient>
              <linearGradient id="hotPipe" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#F97316" />
                <stop offset="100%" stopColor={accent} />
              </linearGradient>
              <filter id="phyGlow" x="-40%" y="-40%" width="180%" height="180%">
                <feGaussianBlur stdDeviation="6" result="b" />
                <feMerge>
                  <feMergeNode in="b" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>

            {/* Primary Hot Coolant Pipe -> Steam Generator -> Turbine */}
            <path
              d="M 380 175 L 555 175 Q 585 175 585 205 L 585 260 L 670 260"
              fill="none"
              stroke="rgba(249, 115, 22, 0.28)"
              strokeWidth={22}
              strokeLinecap="round"
            />
            <path
              d="M 380 175 L 555 175 Q 585 175 585 205 L 585 260 L 670 260"
              fill="none"
              stroke="url(#hotPipe)"
              strokeWidth={8}
              strokeDasharray="24 18"
              strokeDashoffset={flowDash}
              strokeLinecap="round"
            />

            {/* Cold Return Coolant Pipe (Cyan) */}
            <path
              d="M 670 335 L 585 335 L 585 405 Q 585 430 555 430 L 380 430"
              fill="none"
              stroke="rgba(0, 229, 255, 0.22)"
              strokeWidth={22}
              strokeLinecap="round"
            />
            <path
              d="M 670 335 L 585 335 L 585 405 Q 585 430 555 430 L 380 430"
              fill="none"
              stroke={secondary}
              strokeWidth={8}
              strokeDasharray="24 18"
              strokeDashoffset={flowDash}
              strokeLinecap="round"
            />

            {/* Containment Reactor Pressure Vessel */}
            <rect
              x={85}
              y={90}
              width={320}
              height={390}
              rx={75}
              fill="#0c1528"
              stroke="#475569"
              strokeWidth={10}
            />
            <rect
              x={105}
              y={112}
              width={280}
              height={346}
              rx={58}
              fill="url(#coreGlow)"
              stroke="rgba(255,255,255,0.14)"
              strokeWidth={2}
            />

            {/* Animated Boron Control Rods lowering from top */}
            {[175, 245, 315].map((rx, idx) => (
              <g key={idx}>
                <rect x={rx - 7} y={32} width={14} height={95 + rodDepth} rx={6} fill="#94A3B8" stroke="#E2E8F0" strokeWidth={2} />
                <rect x={rx - 14} y={24} width={28} height={16} rx={4} fill="#334155" />
              </g>
            ))}
            <text x={245} y={18} textAnchor="middle" fill="#94A3B8" fontSize={18} fontFamily={MONO_STACK} fontWeight={800}>
              CONTROL RODS (BORON)
            </text>

            {/* Fuel Rod Lattice Backdrop */}
            {[155, 200, 290, 335].map((fx, i) => (
              <rect
                key={i}
                x={fx}
                y={220}
                width={10}
                height={195}
                rx={5}
                fill="rgba(255, 184, 0, 0.26)"
                stroke="rgba(255, 184, 0, 0.55)"
                strokeWidth={1.5}
              />
            ))}

            {/* Animated Fission Reaction inside Core */}
            {!hasSplit ? (
              <>
                {/* Incoming fast neutron */}
                <circle cx={nInX} cy={310} r={10} fill={secondary} filter="url(#phyGlow)" />
                <line x1={nInX - 30} y1={310} x2={nInX - 10} y2={310} stroke={secondary} strokeWidth={4} strokeLinecap="round" opacity={0.7} />
                {/* Intact U-235 Nucleus */}
                <circle cx={265} cy={310} r={34} fill="#F59E0B" stroke="#FEF08A" strokeWidth={4} filter="url(#phyGlow)" />
                <text x={265} y={318} textAnchor="middle" fill="#060913" fontSize={22} fontFamily={MONO_STACK} fontWeight={900}>
                  U-235
                </text>
              </>
            ) : (
              <>
                {/* Energy Shockwave Ring */}
                <circle
                  cx={265}
                  cy={310}
                  r={28 + splitProg * 105}
                  fill="none"
                  stroke={accent}
                  strokeWidth={Math.max(1, 8 * (1 - splitProg))}
                  opacity={1 - splitProg}
                />
                {/* Two Daughter Nuclei (Ba-141 + Kr-92) recoiling */}
                <circle cx={265 - splitProg * 58} cy={310 - splitProg * 48} r={24} fill="#FB923C" stroke="#FED7AA" strokeWidth={3} />
                <text x={265 - splitProg * 58} y={317 - splitProg * 48} textAnchor="middle" fill="#060913" fontSize={16} fontFamily={MONO_STACK} fontWeight={900}>
                  Ba
                </text>
                <circle cx={265 + splitProg * 54} cy={310 + splitProg * 52} r={22} fill="#FBBF24" stroke="#FEF08A" strokeWidth={3} />
                <text x={265 + splitProg * 54} y={316 + splitProg * 52} textAnchor="middle" fill="#060913" fontSize={16} fontFamily={MONO_STACK} fontWeight={900}>
                  Kr
                </text>
                {/* 3 Emitted Chain-Reaction Neutrons */}
                {[
                  [-38, 0.9],
                  [8, 1.05],
                  [48, 0.95],
                ].map(([deg, spd], ni) => {
                  const rad = (deg * Math.PI) / 180;
                  const dist = 24 + splitProg * 115 * spd;
                  return (
                    <circle
                      key={ni}
                      cx={265 + Math.cos(rad) * dist}
                      cy={310 + Math.sin(rad) * dist}
                      r={8}
                      fill={secondary}
                      filter="url(#phyGlow)"
                      opacity={1 - splitProg * 0.45}
                    />
                  );
                })}
              </>
            )}

            {/* Pipe Labels */}
            <text x={485} y={154} textAnchor="middle" fill={accent} fontSize={18} fontFamily={MONO_STACK} fontWeight={800}>
              STEAM 315°C →
            </text>
            <text x={485} y={465} textAnchor="middle" fill={secondary} fontSize={18} fontFamily={MONO_STACK} fontWeight={800}>
              ← COOLANT RETURN
            </text>

            {/* Spinning Steam Turbine & Generator */}
            <g transform="translate(760, 298)">
              <circle cx={0} cy={0} r={108} fill="#0e192d" stroke={accent} strokeWidth={4} />
              <g transform={`rotate(${turbineAngle})`}>
                {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
                  <path
                    key={a}
                    d="M 0 -18 L 16 -84 L -10 -84 Z"
                    fill={a % 90 === 0 ? accent : secondary}
                    opacity={0.9}
                    transform={`rotate(${a})`}
                  />
                ))}
              </g>
              <circle cx={0} cy={0} r={26} fill="#060913" stroke="#FFFFFF" strokeWidth={4} />
              <text x={0} y={8} textAnchor="middle" fill={accent} fontSize={24} fontWeight={900}>
                ⚡
              </text>
            </g>
            <text x={760} y={442} textAnchor="middle" fill="#FFFFFF" fontSize={21} fontFamily={MONO_STACK} fontWeight={900}>
              STEAM TURBINE
            </text>
            <text x={760} y={468} textAnchor="middle" fill="#34D399" fontSize={18} fontFamily={MONO_STACK} fontWeight={800}>
              GRID POWER OUT
            </text>

            {/* Bottom Reactor Caption */}
            <text x={245} y={512} textAnchor="middle" fill="#FFFFFF" fontSize={22} fontFamily={MONO_STACK} fontWeight={900}>
              PRESSURIZED REACTOR CORE
            </text>
          </svg>
        </div>
      </div>
    </div>
  );
};

/**
 * PHYSICS 2: Animated Multi-Layer AI Neural Network (Live Weighted Signal Pulses + Decision Output)
 */
export const NeuralNetScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 155 } });
  const layers = [
    { x: 130, ys: [120, 225, 330, 435], title: "SENSORS" },
    { x: 350, ys: [90, 185, 280, 375, 465], title: "HIDDEN 1" },
    { x: 570, ys: [130, 235, 340, 445], title: "HIDDEN 2" },
    { x: 785, ys: [215, 345], title: "AI ACTION" },
  ];

  // Pulse wave sweeps across 3 hops continuously every 45 frames
  const sweep = (frame % 48) / 48; // 0..1 across full network
  const activeHop = Math.min(2, Math.floor(sweep * 3));
  const hopLocal = (sweep * 3) % 1;

  const outputLabels =
    scene.workflowSteps && scene.workflowSteps.length >= 2
      ? scene.workflowSteps.slice(0, 2)
      : ["ADJUST RODS", "STABILIZE"];

  return (
    <div
      style={{
        width: "100%",
        padding: "0 46px",
        fontFamily: FONT_STACK,
        transform: `scale(${0.9 + enter * 0.1})`,
        opacity: enter,
      }}
    >
      <div
        style={{
          textAlign: "center",
          marginBottom: 18,
          color: secondary,
          fontSize: 28,
          fontWeight: 900,
          letterSpacing: 3.5,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "AI REAL-TIME NEURAL CONTROL"}
      </div>

      <div style={shellStyle}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "18px 28px",
            background: "rgba(255,255,255,0.04)",
            borderBottom: "1.5px solid rgba(255,255,255,0.1)",
            fontFamily: MONO_STACK,
            fontSize: 21,
            fontWeight: 800,
          }}
        >
          <span style={{ color: secondary }}>INFERENCE: 1.4ms</span>
          <span style={{ color: "#34D399" }}>ANOMALY RISK: 0.02%</span>
          <span style={{ color: accent }}>{scene.badgeValue || "AI ACTIVE"}</span>
        </div>

        <div style={{ padding: "14px 12px 24px" }}>
          <svg viewBox="0 0 920 530" width="100%" height="510">
            <defs>
              <filter id="nnGlow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="5" result="b" />
                <feMerge>
                  <feMergeNode in="b" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>

            {/* Synaptic Edges + Animated Signal Pulses */}
            {layers.slice(0, -1).map((fromLayer, li) => {
              const toLayer = layers[li + 1];
              const isHopActive = li === activeHop;
              return fromLayer.ys.map((y1, i) =>
                toLayer.ys.map((y2, j) => {
                  const highlightEdge = (i + j + li) % 2 === 0;
                  const px = fromLayer.x + (toLayer.x - fromLayer.x) * hopLocal;
                  const py = y1 + (y2 - y1) * hopLocal;
                  return (
                    <g key={`${li}-${i}-${j}`}>
                      <line
                        x1={fromLayer.x}
                        y1={y1}
                        x2={toLayer.x}
                        y2={y2}
                        stroke={isHopActive && highlightEdge ? secondary : "rgba(148, 163, 184, 0.22)"}
                        strokeWidth={isHopActive && highlightEdge ? 2.6 : 1.3}
                      />
                      {isHopActive && highlightEdge && (
                        <circle
                          cx={px}
                          cy={py}
                          r={6.5}
                          fill={li === 2 ? accent : secondary}
                          filter="url(#nnGlow)"
                        />
                      )}
                    </g>
                  );
                })
              );
            })}

            {/* Neurons */}
            {layers.map((layer, li) => (
              <g key={li}>
                {layer.ys.map((y, ni) => {
                  const isLit = li === activeHop || (li === activeHop + 1 && hopLocal > 0.65);
                  const isOut = li === layers.length - 1;
                  return (
                    <g key={ni}>
                      <circle
                        cx={layer.x}
                        cy={y}
                        r={isOut ? 28 : 22}
                        fill={
                          isOut
                            ? isLit
                              ? accent
                              : "#1e293b"
                            : isLit
                            ? secondary
                            : "#0f172a"
                        }
                        stroke={isOut ? accent : secondary}
                        strokeWidth={3}
                        filter={isLit ? "url(#nnGlow)" : undefined}
                      />
                      {isOut && (
                        <text
                          x={layer.x}
                          y={y + 52}
                          textAnchor="middle"
                          fill="#FFFFFF"
                          fontSize={18}
                          fontFamily={MONO_STACK}
                          fontWeight={900}
                        >
                          {outputLabels[ni] || "CTRL"}
                        </text>
                      )}
                    </g>
                  );
                })}
                <text
                  x={layer.x}
                  y={516}
                  textAnchor="middle"
                  fill={li === layers.length - 1 ? accent : "rgba(255,255,255,0.75)"}
                  fontSize={20}
                  fontFamily={MONO_STACK}
                  fontWeight={900}
                >
                  {layer.title}
                </text>
              </g>
            ))}
          </svg>
        </div>
      </div>
    </div>
  );
};

/**
 * PHYSICS 3: General Animated Physics Wave / Energy Quanta + Formula Visualizer (e.g., E = mc², Optics, Chips)
 */
export const PhysicsWaveScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 160 } });
  const phase = frame * 0.22;

  const buildWavePath = (amp: number, freq: number, shift: number, yBase: number) => {
    const pts: string[] = [];
    for (let x = 40; x <= 880; x += 12) {
      const nx = (x - 40) / 840;
      const env = Math.sin(nx * Math.PI);
      const y = yBase + Math.sin(nx * freq * Math.PI * 2 - phase + shift) * amp * env;
      pts.push(`${x === 40 ? "M" : "L"} ${x} ${y.toFixed(1)}`);
    }
    return pts.join(" ");
  };

  const waveA = buildWavePath(95, 3.0, 0, 235);
  const waveB = buildWavePath(62, 5.0, 1.4, 235);
  const formula = scene.formulaText || "E = mc²";

  return (
    <div
      style={{
        width: "100%",
        padding: "0 48px",
        fontFamily: FONT_STACK,
        transform: `scale(${0.9 + enter * 0.1})`,
        opacity: enter,
      }}
    >
      <div
        style={{
          textAlign: "center",
          marginBottom: 18,
          color: accent,
          fontSize: 28,
          fontWeight: 900,
          letterSpacing: 3.5,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "BASE-LEVEL PHYSICS"}
      </div>

      <div style={shellStyle}>
        {/* Crisp Formula Banner */}
        <div
          style={{
            padding: "30px 36px 10px",
            textAlign: "center",
          }}
        >
          <div
            style={{
              fontFamily: MONO_STACK,
              fontSize: 82,
              fontWeight: 900,
              color: "#FFFFFF",
              letterSpacing: 2,
              textShadow: `0 0 36px ${accent}66`,
            }}
          >
            {formula}
          </div>
          <div style={{ color: secondary, fontSize: 30, fontWeight: 800, marginTop: 6 }}>
            {scene.badgeValue || "Mass-Energy Conversion"}
          </div>
        </div>

        {/* Animated Dual-Harmonic Energy Wave + Traveling Quanta */}
        <svg viewBox="0 0 920 380" width="100%" height="360">
          <defs>
            <filter id="waveGlow" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="6" result="b" />
              <feMerge>
                <feMergeNode in="b" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Axis line */}
          <line x1={40} y1={235} x2={880} y2={235} stroke="rgba(255,255,255,0.16)" strokeWidth={2} strokeDasharray="8 8" />

          {/* Secondary cyan harmonic */}
          <path d={waveB} fill="none" stroke={secondary} strokeWidth={4} opacity={0.75} />

          {/* Primary gold energy wave */}
          <path d={waveA} fill="none" stroke={accent} strokeWidth={7} strokeLinecap="round" filter="url(#waveGlow)" />

          {/* Traveling photon / energy particles */}
          {[0, 0.33, 0.66].map((offset, idx) => {
            const u = ((frame * 0.018 + offset) % 1);
            const px = 40 + u * 840;
            const py = 235 + Math.sin(u * 3.0 * Math.PI * 2 - phase) * 95 * Math.sin(u * Math.PI);
            return (
              <circle
                key={idx}
                cx={px}
                cy={py}
                r={12}
                fill="#FFFFFF"
                stroke={accent}
                strokeWidth={4}
                filter="url(#waveGlow)"
              />
            );
          })}
        </svg>
      </div>
    </div>
  );
};
