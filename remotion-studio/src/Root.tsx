import React from "react";
import { Composition } from "remotion";
import { MainShort } from "./MainShort";
import { VideoProps } from "./types";

const defaultProps: VideoProps = {
  brandHandle: "@PaperAndSilicon",
  brandName: "Paper & Silicon",
  title: "Sample Short",
  accentColor: "#FFB800",
  secondaryColor: "#00E5FF",
  fps: 30,
  totalDurationInFrames: 300,
  bgmFile: "",
  bgmVolume: 0.14,
  sfxWhooshFile: "",
  sfxPopFile: "",
  sfxHitFile: "",
  scenes: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="MainShort"
      component={MainShort}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={300}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(30, props.totalDurationInFrames || 300),
        fps: props.fps || 30,
        width: 1080,
        height: 1920,
      })}
    />
  );
};
