export type SceneLayout =
  | "hook_slam"
  | "chart_stat"
  | "split_compare"
  | "workflow_nodes"
  | "glass_card"
  | "closing_punch"
  | "globe_3d"
  | "dsa_stack"
  | "dsa_queue"
  | "dsa_array"
  | "physics_reactor"
  | "physics_neural"
  | "physics_wave";

export interface WordTiming {
  text: string;
  startSec: number;
  endSec: number;
}

export interface GlobePin {
  name: string;
  lon: number;
  lat: number;
}

export interface SceneProp {
  index: number;
  startFrame: number;
  durationInFrames: number;
  layout: SceneLayout;
  narration: string;
  badgeLabel: string;
  badgeValue: string;
  mood: "dark_tech" | "finance" | "electric" | "warm_insight" | string;
  statNumber?: number;
  statPrefix?: string;
  statSuffix?: string;
  chartBars?: number[];
  leftLabel?: string;
  leftValue?: string;
  rightLabel?: string;
  rightValue?: string;
  workflowSteps?: string[];
  globeFrom?: GlobePin | null;
  globeTo?: GlobePin | null;
  dsaItems?: string[];
  dsaTargetIndex?: number;
  formulaText?: string;
  brollFile?: string | null;
  audioFile: string;
  words: WordTiming[];
}

export type VideoProps = {
  brandHandle: string;
  brandName: string;
  title: string;
  accentColor: string;
  secondaryColor: string;
  fps: number;
  totalDurationInFrames: number;
  bgmFile: string;
  bgmVolume: number;
  sfxWhooshFile: string;
  sfxPopFile: string;
  sfxHitFile: string;
  scenes: SceneProp[];
};
