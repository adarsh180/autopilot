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
import { DynamicBackdrop } from "./DynamicBackdrop";
import { KineticCaptions } from "./KineticCaptions";
import { SceneVisual } from "./SceneVisuals";
import { SceneProp, VideoProps } from "./types";

const SceneContainer: React.FC<{
  scene: SceneProp;
  accentColor: string;
  secondaryColor: string;
  sfxWhooshFile: string;
  sfxPopFile: string;
  sfxHitFile: string;
}> = ({ scene, accentColor, secondaryColor, sfxWhooshFile, sfxPopFile, sfxHitFile }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Snappy 8-frame whip-pan / punch-zoom entry transition (zero jitter!)
  const enter = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 220 },
  });
  const whipDir = scene.index % 2 === 0 ? 1 : -1;
  const slideX = scene.index === 1 ? 0 : (1 - enter) * 160 * whipDir;
  const scaleIn = scene.index === 1 ? 1.14 - enter * 0.14 : 1.07 - enter * 0.07;
  const entryBlur = interpolate(frame, [0, 6], [6, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Quick 4-frame fade out right at end so whip cuts feel seamless
  const exitOpacity = interpolate(
    frame,
    [Math.max(0, scene.durationInFrames - 4), scene.durationInFrames],
    [1, 0.25],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <AbsoluteFill style={{ opacity: exitOpacity }}>
      {/* Scene narration audio */}
      <Audio src={staticFile(scene.audioFile)} volume={1.0} />

      {/* Crisp SFX cues synced to visual motion */}
      {scene.index === 1 ? (
        <Audio src={staticFile(sfxHitFile)} volume={0.55} />
      ) : (
        <Audio src={staticFile(sfxWhooshFile)} volume={0.42} />
      )}
      <Sequence from={7} durationInFrames={18}>
        <Audio src={staticFile(sfxPopFile)} volume={0.34} />
      </Sequence>

      {/* Motion-blurred whip-in wrapper */}
      <AbsoluteFill
        style={{
          transform: `translateX(${slideX}px) scale(${scaleIn})`,
          filter: entryBlur > 0.2 ? `blur(${entryBlur.toFixed(1)}px)` : undefined,
        }}
      >
        <DynamicBackdrop
          mood={scene.mood}
          sceneIndex={scene.index}
          durationInFrames={scene.durationInFrames}
          brollFile={scene.brollFile}
        />

        {/* Center-upper motion graphic hero stage */}
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: 380,
            paddingTop: 140,
          }}
        >
          <SceneVisual
            scene={scene}
            accentColor={accentColor}
            secondaryColor={secondaryColor}
          />
        </AbsoluteFill>
      </AbsoluteFill>

      {/* Crisp spring-animated word-by-word captions */}
      <KineticCaptions words={scene.words} accentColor={accentColor} />
    </AbsoluteFill>
  );
};

export const MainShort: React.FC<VideoProps> = (props) => {
  const frame = useCurrentFrame();
  const progressPct = Math.min(100, (frame / Math.max(1, props.totalDurationInFrames)) * 100);

  return (
    <AbsoluteFill style={{ backgroundColor: "#060913" }}>
      {/* Rhythmic modern background beat */}
      {props.bgmFile && <Audio src={staticFile(props.bgmFile)} volume={props.bgmVolume} />}

      {/* Beat-synced animated scenes */}
      {props.scenes.map((scene) => (
        <Sequence
          key={scene.index}
          from={scene.startFrame}
          durationInFrames={scene.durationInFrames}
        >
          <SceneContainer
            scene={scene}
            accentColor={props.accentColor}
            secondaryColor={props.secondaryColor}
            sfxWhooshFile={props.sfxWhooshFile}
            sfxPopFile={props.sfxPopFile}
            sfxHitFile={props.sfxHitFile}
          />
        </Sequence>
      ))}

      {/* Sleek top progress bar */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 10,
          backgroundColor: "rgba(255,255,255,0.12)",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${progressPct}%`,
            background: `linear-gradient(90deg, ${props.secondaryColor}, ${props.accentColor})`,
            boxShadow: `0 0 18px ${props.accentColor}`,
          }}
        />
      </div>

      {/* Subtle brand handle watermark */}
      <div
        style={{
          position: "absolute",
          top: 48,
          left: 52,
          fontFamily: "'Inter', 'Segoe UI', Arial, sans-serif",
          fontSize: 28,
          fontWeight: 800,
          letterSpacing: 0.6,
          color: "rgba(255,255,255,0.72)",
          textShadow: "0 2px 12px rgba(0,0,0,0.8)",
        }}
      >
        {props.brandHandle}
      </div>
    </AbsoluteFill>
  );
};
