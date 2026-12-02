import React from "react";
import {
  AbsoluteFill,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const MOOD_THEMES: Record<
  string,
  { bg1: string; bg2: string; orb1: string; orb2: string; grid: string }
> = {
  dark_tech: {
    bg1: "#060913",
    bg2: "#0d1a33",
    orb1: "rgba(0, 229, 255, 0.34)",
    orb2: "rgba(99, 102, 241, 0.32)",
    grid: "rgba(0, 229, 255, 0.16)",
  },
  finance: {
    bg1: "#04100d",
    bg2: "#0b2a22",
    orb1: "rgba(16, 185, 129, 0.34)",
    orb2: "rgba(255, 184, 0, 0.28)",
    grid: "rgba(16, 185, 129, 0.16)",
  },
  electric: {
    bg1: "#0e061c",
    bg2: "#240e47",
    orb1: "rgba(168, 85, 247, 0.38)",
    orb2: "rgba(0, 229, 255, 0.28)",
    grid: "rgba(168, 85, 247, 0.18)",
  },
  warm_insight: {
    bg1: "#140906",
    bg2: "#33160c",
    orb1: "rgba(255, 184, 0, 0.35)",
    orb2: "rgba(249, 115, 22, 0.30)",
    grid: "rgba(255, 184, 0, 0.16)",
  },
};

export const DynamicBackdrop: React.FC<{
  mood: string;
  sceneIndex: number;
  durationInFrames: number;
  brollFile?: string | null;
}> = ({ mood, sceneIndex, durationInFrames, brollFile }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const theme = MOOD_THEMES[mood] || MOOD_THEMES.dark_tech;

  const zoom = interpolate(frame, [0, durationInFrames], [1.02, 1.12], {
    extrapolateRight: "clamp",
  });

  // Smooth orbital drift for ambient light orbs
  const orb1X = 18 + Math.sin(t * 1.1 + sceneIndex) * 14;
  const orb1Y = 22 + Math.cos(t * 0.9 + sceneIndex) * 10;
  const orb2X = 82 + Math.cos(t * 1.25 + sceneIndex * 2) * 14;
  const orb2Y = 68 + Math.sin(t * 0.85 + sceneIndex) * 10;

  // Infinite forward-moving 3D cyber floor grid
  const gridOffset = (frame * 5) % 90;

  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(165deg, ${theme.bg1} 0%, ${theme.bg2} 55%, ${theme.bg1} 100%)`,
        overflow: "hidden",
      }}
    >
      {/* Real HD vertical B-roll when available */}
      {brollFile ? (
        <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
          <OffthreadVideo
            src={staticFile(brollFile)}
            muted
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              filter: "brightness(0.55) contrast(1.15) saturate(1.18)",
            }}
          />
        </AbsoluteFill>
      ) : (
        <>
          {/* Glowing moving ambient orbs */}
          <div
            style={{
              position: "absolute",
              left: `${orb1X}%`,
              top: `${orb1Y}%`,
              width: 780,
              height: 780,
              marginLeft: -390,
              marginTop: -390,
              borderRadius: "50%",
              background: `radial-gradient(circle, ${theme.orb1} 0%, transparent 68%)`,
              filter: "blur(40px)",
            }}
          />
          <div
            style={{
              position: "absolute",
              left: `${orb2X}%`,
              top: `${orb2Y}%`,
              width: 820,
              height: 820,
              marginLeft: -410,
              marginTop: -410,
              borderRadius: "50%",
              background: `radial-gradient(circle, ${theme.orb2} 0%, transparent 68%)`,
              filter: "blur(50px)",
            }}
          />

          {/* 3D Perspective Moving Grid Floor */}
          <div
            style={{
              position: "absolute",
              left: "-40%",
              right: "-40%",
              bottom: "-12%",
              height: "52%",
              transform: "perspective(760px) rotateX(68deg)",
              transformOrigin: "50% 100%",
              backgroundImage: `
                linear-gradient(to right, ${theme.grid} 2px, transparent 2px),
                linear-gradient(to bottom, ${theme.grid} 2px, transparent 2px)
              `,
              backgroundSize: "90px 90px",
              backgroundPosition: `0px ${gridOffset}px`,
              maskImage: "linear-gradient(to top, rgba(0,0,0,0.85) 20%, transparent 100%)",
              WebkitMaskImage: "linear-gradient(to top, rgba(0,0,0,0.85) 20%, transparent 100%)",
            }}
          />

          {/* Subtle drifting bokeh particles */}
          {Array.from({ length: 14 }).map((_, i) => {
            const seed = (sceneIndex + 1) * 31 + i * 17;
            const px = (seed * 73) % 100;
            const py = ((seed * 41) % 100) - ((frame * (0.45 + (i % 4) * 0.18)) % 115);
            const wrappedY = ((py % 115) + 115) % 115 - 5;
            const size = 5 + (i % 5) * 3;
            return (
              <div
                key={i}
                style={{
                  position: "absolute",
                  left: `${px}%`,
                  top: `${wrappedY}%`,
                  width: size,
                  height: size,
                  borderRadius: "50%",
                  backgroundColor: i % 2 === 0 ? "#ffffff" : theme.orb1,
                  opacity: 0.22 + (i % 3) * 0.14,
                  boxShadow: `0 0 ${size * 3}px ${theme.orb1}`,
                }}
              />
            );
          })}
        </>
      )}

      {/* Cinematic top & bottom readability vignette */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(4,6,14,0.72) 0%, rgba(4,6,14,0.12) 24%, rgba(4,6,14,0.18) 62%, rgba(4,6,14,0.88) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
