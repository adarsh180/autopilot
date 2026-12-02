import React, { useMemo } from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { WordTiming } from "./types";

interface Chunk {
  words: WordTiming[];
  startSec: number;
  endSec: number;
}

function buildChunks(words: WordTiming[], maxPerChunk = 3): Chunk[] {
  const chunks: Chunk[] = [];
  let cur: WordTiming[] = [];
  for (const w of words) {
    cur.push(w);
    const charLen = cur.reduce((acc, x) => acc + x.text.length, 0) + cur.length;
    const endsClause = /[.,!?:;]$/.test(w.text);
    if (cur.length >= maxPerChunk || charLen >= 18 || (endsClause && cur.length >= 2)) {
      chunks.push({ words: cur, startSec: cur[0].startSec, endSec: cur[cur.length - 1].endSec });
      cur = [];
    }
  }
  if (cur.length > 0) {
    chunks.push({ words: cur, startSec: cur[0].startSec, endSec: cur[cur.length - 1].endSec });
  }
  // Strictly clamp adjacent chunks so zero overlap ever happens
  for (let i = 0; i < chunks.length - 1; i++) {
    chunks[i].endSec = Math.min(chunks[i].endSec + 0.04, chunks[i + 1].startSec);
  }
  return chunks;
}

export const KineticCaptions: React.FC<{
  words: WordTiming[];
  accentColor: string;
}> = ({ words, accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowSec = frame / fps;

  const chunks = useMemo(() => buildChunks(words, 3), [words]);
  const activeChunk = chunks.find((c, idx) => {
    const nextStart = idx + 1 < chunks.length ? chunks[idx + 1].startSec : c.endSec + 0.5;
    return nowSec >= c.startSec && nowSec < nextStart;
  });

  if (!activeChunk) {
    return null;
  }

  const chunkStartFrame = Math.floor(activeChunk.startSec * fps);
  const popIn = spring({
    frame: Math.max(0, frame - chunkStartFrame),
    fps,
    config: { damping: 14, stiffness: 260 },
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 56,
        right: 56,
        bottom: 330,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "center",
          gap: "12px 18px",
          transform: `scale(${0.86 + popIn * 0.14}) translateY(${(1 - popIn) * 24}px)`,
        }}
      >
        {activeChunk.words.map((w, idx) => {
          const nextWordStart =
            idx + 1 < activeChunk.words.length
              ? activeChunk.words[idx + 1].startSec
              : activeChunk.endSec + 0.25;
          const isActive = nowSec >= w.startSec && nowSec < nextWordStart;
          const wordStartFrame = Math.floor(w.startSec * fps);
          const wordPop = isActive
            ? spring({
                frame: Math.max(0, frame - wordStartFrame),
                fps,
                config: { damping: 11, stiffness: 320 },
              })
            : 0;

          return (
            <span
              key={`${w.text}-${idx}`}
              style={{
                fontFamily: "'Inter', 'Segoe UI', 'Arial Black', sans-serif",
                fontSize: 66,
                fontWeight: 900,
                lineHeight: 1.08,
                textTransform: "uppercase",
                letterSpacing: -0.5,
                padding: isActive ? "6px 20px" : "6px 6px",
                borderRadius: 18,
                backgroundColor: isActive ? accentColor : "transparent",
                color: isActive ? "#060913" : "#FFFFFF",
                transform: isActive ? `scale(${1.0 + wordPop * 0.1})` : "scale(1)",
                boxShadow: isActive ? `0 10px 30px ${accentColor}77` : "none",
                textShadow: isActive
                  ? "none"
                  : "0 4px 0 #000, 0 -4px 0 #000, 4px 0 0 #000, -4px 0 0 #000, 0 10px 24px rgba(0,0,0,0.85)",
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};
