import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { SceneProp } from "./types";

const FONT_STACK = "'Inter', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif";
const MONO_STACK = "'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace";

const windowShell: React.CSSProperties = {
  background: "linear-gradient(160deg, rgba(13, 18, 32, 0.94) 0%, rgba(8, 12, 24, 0.97) 100%)",
  border: "2px solid rgba(255, 255, 255, 0.14)",
  borderRadius: 34,
  boxShadow: "0 32px 95px rgba(0, 0, 0, 0.72), inset 0 1px 0 rgba(255,255,255,0.16)",
  overflow: "hidden",
  width: "100%",
};

const CodeHeader: React.FC<{ filename: string; complexity: string; accent: string }> = ({
  filename,
  complexity,
  accent,
}) => (
  <div
    style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: "20px 30px",
      background: "rgba(255, 255, 255, 0.04)",
      borderBottom: "1.5px solid rgba(255, 255, 255, 0.1)",
    }}
  >
    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
      <span style={{ width: 15, height: 15, borderRadius: "50%", background: "#EF4444" }} />
      <span style={{ width: 15, height: 15, borderRadius: "50%", background: "#F59E0B" }} />
      <span style={{ width: 15, height: 15, borderRadius: "50%", background: "#10B981" }} />
      <span
        style={{
          marginLeft: 14,
          fontFamily: MONO_STACK,
          fontSize: 24,
          color: "rgba(255,255,255,0.75)",
          fontWeight: 700,
        }}
      >
        {filename}
      </span>
    </div>
    <span
      style={{
        padding: "6px 18px",
        borderRadius: 99,
        background: `${accent}22`,
        border: `1.5px solid ${accent}88`,
        color: accent,
        fontFamily: MONO_STACK,
        fontSize: 22,
        fontWeight: 800,
      }}
    >
      {complexity}
    </span>
  </div>
);

/**
 * DSA 1: Live Animated LIFO Stack (PUSH 3 items -> POP top item -> Live TOP pointer!)
 */
export const StackVisualizerScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const items =
    scene.dsaItems && scene.dsaItems.length >= 3
      ? scene.dsaItems.slice(0, 4)
      : ["10", "24", "42", "99"];

  // Timeline: push items one-by-one every 22 frames, then POP the top item!
  const stepGap = Math.max(18, Math.floor((scene.durationInFrames - 20) / (items.length + 1)));
  const popStart = stepGap * items.length + 6;
  const isPopping = frame >= popStart;

  const poppedSpring = spring({
    frame: Math.max(0, frame - popStart),
    fps,
    config: { damping: 14, stiffness: 160 },
  });

  // Determine current console operation text
  let opText = `push(${items[0]})`;
  let opColor = secondary;
  let activeCount = 1;
  for (let i = 0; i < items.length; i++) {
    if (frame >= i * stepGap) {
      opText = `stack.push(${items[i]})  // O(1)`;
      opColor = secondary;
      activeCount = i + 1;
    }
  }
  if (isPopping) {
    opText = `stack.pop() -> ${items[items.length - 1]}  // LIFO!`;
    opColor = accent;
    activeCount = Math.max(1, items.length - 1);
  }

  const slotHeight = 98;
  const slotGap = 14;
  const containerBottomY = 465;
  const topSlotIdx = activeCount - 1;
  const targetTopY = containerBottomY - (topSlotIdx + 1) * (slotHeight + slotGap) + slotHeight / 2;

  return (
    <div style={{ width: "100%", padding: "0 60px", fontFamily: FONT_STACK }}>
      <div
        style={{
          textAlign: "center",
          marginBottom: 22,
          color: accent,
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 3.5,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "STACK — LAST IN, FIRST OUT (LIFO)"}
      </div>

      <div style={windowShell}>
        <CodeHeader filename="stack_lifo.py" complexity="PUSH/POP: O(1)" accent={accent} />

        {/* Live Operation Console */}
        <div
          style={{
            margin: "24px 32px 0",
            padding: "16px 26px",
            borderRadius: 16,
            background: "rgba(0,0,0,0.48)",
            border: `1.5px solid ${opColor}77`,
            fontFamily: MONO_STACK,
            fontSize: 28,
            fontWeight: 800,
            color: opColor,
          }}
        >
          &gt; {opText}
        </div>

        {/* Animated Stack Well */}
        <div style={{ position: "relative", height: 520, width: "100%" }}>
          {/* U-shaped Stack Bucket */}
          <div
            style={{
              position: "absolute",
              left: 270,
              top: 52,
              width: 390,
              height: 430,
              borderLeft: "5px solid rgba(255,255,255,0.35)",
              borderRight: "5px solid rgba(255,255,255,0.35)",
              borderBottom: "5px solid rgba(255,255,255,0.5)",
              borderRadius: "0 0 28px 28px",
              background: "rgba(255,255,255,0.02)",
            }}
          />

          {/* Animated Stack Blocks */}
          {items.map((val, idx) => {
            const appearFrame = idx * stepGap;
            if (frame < appearFrame) return null;

            const dropSpring = spring({
              frame: frame - appearFrame,
              fps,
              config: { damping: 12, stiffness: 170 },
            });

            const restingY = containerBottomY - (idx + 1) * (slotHeight + slotGap);
            const isTopElement = idx === items.length - 1;
            const popOffsetY = isTopElement && isPopping ? -poppedSpring * 260 : 0;
            const popOffsetX = isTopElement && isPopping ? poppedSpring * 150 : 0;
            const popOpacity = isTopElement && isPopping ? 1 - poppedSpring * 0.85 : 1;

            const currentY = interpolate(dropSpring, [0, 1], [-80, restingY]) + popOffsetY;
            const isNewest =
              (!isPopping && idx === activeCount - 1) || (isPopping && idx === items.length - 2);

            return (
              <div
                key={idx}
                style={{
                  position: "absolute",
                  left: 294 + popOffsetX,
                  top: currentY,
                  width: 342,
                  height: slotHeight,
                  borderRadius: 20,
                  background: isTopElement && isPopping
                    ? `linear-gradient(135deg, ${accent}, #f97316)`
                    : isNewest
                    ? `linear-gradient(135deg, ${secondary}, #6366f1)`
                    : "linear-gradient(135deg, #1e293b, #0f172a)",
                  border: `2.5px solid ${isNewest || (isTopElement && isPopping) ? "#FFFFFF" : "rgba(255,255,255,0.22)"}`,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  padding: "0 30px",
                  opacity: popOpacity,
                  boxShadow: isNewest ? `0 12px 34px ${secondary}55` : "0 8px 20px rgba(0,0,0,0.5)",
                }}
              >
                <span style={{ fontFamily: MONO_STACK, fontSize: 22, color: "rgba(255,255,255,0.7)", fontWeight: 700 }}>
                  [{idx}]
                </span>
                <span
                  style={{
                    fontFamily: MONO_STACK,
                    fontSize: 44,
                    fontWeight: 900,
                    color: isTopElement && isPopping ? "#060913" : "#FFFFFF",
                  }}
                >
                  {val}
                </span>
                <span style={{ fontSize: 20, color: "rgba(255,255,255,0.6)", fontWeight: 700 }}>
                  DATA
                </span>
              </div>
            );
          })}

          {/* Animated TOP -> Pointer */}
          <div
            style={{
              position: "absolute",
              left: 42,
              top: targetTopY - 26,
              display: "flex",
              alignItems: "center",
              gap: 12,
              transition: "top 0.15s",
            }}
          >
            <div
              style={{
                padding: "10px 22px",
                borderRadius: 14,
                background: accent,
                color: "#060913",
                fontFamily: MONO_STACK,
                fontSize: 26,
                fontWeight: 900,
                boxShadow: `0 0 26px ${accent}88`,
              }}
            >
              TOP →
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

/**
 * DSA 2: Live Animated FIFO Queue (ENQUEUE at REAR -> DEQUEUE at FRONT with moving arrows!)
 */
export const QueueVisualizerScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const items =
    scene.dsaItems && scene.dsaItems.length >= 4
      ? scene.dsaItems.slice(0, 4)
      : ["R1", "R2", "R3", "R4"];

  const deqFrame = Math.floor(scene.durationInFrames * 0.52);
  const isDequeuing = frame >= deqFrame;
  const deqSpring = spring({
    frame: Math.max(0, frame - deqFrame),
    fps,
    config: { damping: 13, stiffness: 150 },
  });

  const opText = isDequeuing
    ? `queue.dequeue() -> "${items[0]}"  // FIRST IN, FIRST OUT`
    : `queue.enqueue("${items[items.length - 1]}")  // ADDED AT REAR`;

  return (
    <div style={{ width: "100%", padding: "0 52px", fontFamily: FONT_STACK }}>
      <div
        style={{
          textAlign: "center",
          marginBottom: 22,
          color: secondary,
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 3.5,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "QUEUE — FIRST IN, FIRST OUT (FIFO)"}
      </div>

      <div style={windowShell}>
        <CodeHeader filename="queue_fifo.py" complexity="ENQUEUE/DEQUEUE: O(1)" accent={secondary} />

        <div
          style={{
            margin: "24px 28px 0",
            padding: "16px 24px",
            borderRadius: 16,
            background: "rgba(0,0,0,0.48)",
            border: `1.5px solid ${isDequeuing ? accent : secondary}88`,
            fontFamily: MONO_STACK,
            fontSize: 24,
            fontWeight: 800,
            color: isDequeuing ? accent : secondary,
          }}
        >
          &gt; {opText}
        </div>

        {/* Horizontal Pipe Stage */}
        <div style={{ position: "relative", height: 420, padding: "40px 28px" }}>
          {/* Flow arrows label */}
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              marginBottom: 18,
              fontFamily: MONO_STACK,
              fontSize: 22,
              fontWeight: 800,
            }}
          >
            <span style={{ color: accent }}>← DEQUEUE (EXIT)</span>
            <span style={{ color: secondary }}>← ENQUEUE (ENTER)</span>
          </div>

          {/* Open Horizontal Channel */}
          <div
            style={{
              position: "relative",
              height: 175,
              borderTop: "4px solid rgba(255,255,255,0.32)",
              borderBottom: "4px solid rgba(255,255,255,0.32)",
              background: "rgba(255,255,255,0.03)",
              overflow: "hidden",
              display: "flex",
              alignItems: "center",
            }}
          >
            {items.map((val, i) => {
              const enterSpring = spring({
                frame: Math.max(0, frame - i * 11),
                fps,
                config: { damping: 13, stiffness: 160 },
              });
              const baseX = 40 + i * 212;
              const enterOffset = (1 - enterSpring) * 420;
              const shiftLeft = isDequeuing ? -deqSpring * 212 : 0;
              const exitExtra = i === 0 && isDequeuing ? -deqSpring * 180 : 0;
              const opacity = i === 0 && isDequeuing ? 1 - deqSpring : enterSpring;

              const isFront = (!isDequeuing && i === 0) || (isDequeuing && i === 1);
              const isRear = i === items.length - 1;

              return (
                <div
                  key={i}
                  style={{
                    position: "absolute",
                    left: baseX + enterOffset + shiftLeft + exitExtra,
                    width: 184,
                    height: 126,
                    borderRadius: 22,
                    background: isFront
                      ? `linear-gradient(135deg, ${accent}, #f97316)`
                      : isRear
                      ? `linear-gradient(135deg, ${secondary}, #6366f1)`
                      : "linear-gradient(135deg, #1e293b, #0f172a)",
                    border: "2.5px solid rgba(255,255,255,0.85)",
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    justifyContent: "center",
                    opacity,
                    boxShadow: isFront
                      ? `0 0 32px ${accent}77`
                      : isRear
                      ? `0 0 28px ${secondary}66`
                      : "none",
                  }}
                >
                  <span
                    style={{
                      fontFamily: MONO_STACK,
                      fontSize: 42,
                      fontWeight: 900,
                      color: isFront ? "#060913" : "#FFFFFF",
                    }}
                  >
                    {val}
                  </span>
                  <span
                    style={{
                      fontFamily: MONO_STACK,
                      fontSize: 18,
                      fontWeight: 800,
                      color: isFront ? "#060913aa" : "rgba(255,255,255,0.7)",
                    }}
                  >
                    {isFront ? "FRONT" : isRear ? "REAR" : "WAIT"}
                  </span>
                </div>
              );
            })}
          </div>

          {/* Bottom FRONT / REAR Indicator Pills */}
          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 26 }}>
            <div
              style={{
                padding: "10px 24px",
                borderRadius: 12,
                background: `${accent}24`,
                border: `2px solid ${accent}`,
                color: accent,
                fontFamily: MONO_STACK,
                fontSize: 24,
                fontWeight: 900,
              }}
            >
              ↑ FRONT = {isDequeuing ? items[1] : items[0]}
            </div>
            <div
              style={{
                padding: "10px 24px",
                borderRadius: 12,
                background: `${secondary}24`,
                border: `2px solid ${secondary}`,
                color: secondary,
                fontFamily: MONO_STACK,
                fontSize: 24,
                fontWeight: 900,
              }}
            >
              ↑ REAR = {items[items.length - 1]}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

/**
 * DSA 3: Live Contiguous Array Memory & Jumping Index Pointer Scan
 */
export const ArrayVisualizerScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const items =
    scene.dsaItems && scene.dsaItems.length >= 5
      ? scene.dsaItems.slice(0, 5)
      : ["14", "29", "45", "77", "92"];
  const targetIdx = Math.min(items.length - 1, Math.max(0, scene.dsaTargetIndex ?? 3));

  // Animate pointer scanning index 0 -> 1 -> ... -> targetIdx cleanly
  const stepFrames = Math.max(14, Math.floor((scene.durationInFrames - 28) / (targetIdx + 1)));
  const rawStep = Math.min(targetIdx, Math.floor(frame / stepFrames));
  const found = frame >= targetIdx * stepFrames + 8;

  const cellW = 166;
  const cellGap = 14;
  const startLeft = 34;
  const pointerTargetX = startLeft + rawStep * (cellW + cellGap) + cellW / 2;

  const stepLocalFrame = frame - rawStep * stepFrames;
  const hop = spring({ frame: Math.max(0, stepLocalFrame), fps, config: { damping: 12, stiffness: 220 } });
  const prevX = startLeft + Math.max(0, rawStep - 1) * (cellW + cellGap) + cellW / 2;
  const pointerX = rawStep === 0 ? pointerTargetX : interpolate(hop, [0, 1], [prevX, pointerTargetX]);

  return (
    <div style={{ width: "100%", padding: "0 46px", fontFamily: FONT_STACK }}>
      <div
        style={{
          textAlign: "center",
          marginBottom: 22,
          color: accent,
          fontSize: 30,
          fontWeight: 900,
          letterSpacing: 3.5,
          textTransform: "uppercase",
        }}
      >
        {scene.badgeLabel || "ARRAY — CONTIGUOUS RAM MEMORY"}
      </div>

      <div style={windowShell}>
        <CodeHeader filename="array_memory.c" complexity="INDEX: O(1) | SCAN: O(N)" accent={accent} />

        <div
          style={{
            margin: "24px 28px 0",
            padding: "16px 24px",
            borderRadius: 16,
            background: "rgba(0,0,0,0.48)",
            border: `1.5px solid ${found ? "#34D399" : secondary}88`,
            fontFamily: MONO_STACK,
            fontSize: 25,
            fontWeight: 800,
            color: found ? "#34D399" : secondary,
          }}
        >
          &gt;{" "}
          {found
            ? `arr[${targetIdx}] == ${items[targetIdx]}  ✓ FOUND AT 0x${(0x100 + targetIdx * 4).toString(16).toUpperCase()}!`
            : `checking arr[${rawStep}] == ${items[rawStep]} ...`}
        </div>

        {/* Contiguous Memory Strip */}
        <div style={{ position: "relative", height: 390, paddingTop: 58 }}>
          <div
            style={{
              display: "flex",
              gap: cellGap,
              paddingLeft: startLeft,
            }}
          >
            {items.map((val, idx) => {
              const isCurrent = idx === rawStep;
              const isMatch = found && idx === targetIdx;
              const cellSpring = spring({
                frame: Math.max(0, frame - idx * 4),
                fps,
                config: { damping: 14, stiffness: 180 },
              });

              return (
                <div
                  key={idx}
                  style={{
                    width: cellW,
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    transform: `scale(${0.85 + cellSpring * 0.15}) translateY(${
                      isCurrent ? -10 : 0
                    }px)`,
                  }}
                >
                  {/* Memory Hex Address */}
                  <span
                    style={{
                      fontFamily: MONO_STACK,
                      fontSize: 20,
                      color: "rgba(255,255,255,0.5)",
                      marginBottom: 10,
                      fontWeight: 700,
                    }}
                  >
                    0x{(0x100 + idx * 4).toString(16).toUpperCase()}
                  </span>

                  {/* Value Cell */}
                  <div
                    style={{
                      width: cellW,
                      height: 150,
                      borderRadius: 22,
                      background: isMatch
                        ? "linear-gradient(135deg, #10B981, #059669)"
                        : isCurrent
                        ? `linear-gradient(135deg, ${accent}, #f97316)`
                        : "linear-gradient(145deg, #1e293b, #0f172a)",
                      border: `3px solid ${
                        isMatch ? "#A7F3D0" : isCurrent ? "#FFFFFF" : "rgba(255,255,255,0.22)"
                      }`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontFamily: MONO_STACK,
                      fontSize: 52,
                      fontWeight: 900,
                      color: isCurrent && !isMatch ? "#060913" : "#FFFFFF",
                      boxShadow: isMatch
                        ? "0 0 38px rgba(16, 185, 129, 0.8)"
                        : isCurrent
                        ? `0 0 32px ${accent}77`
                        : "none",
                    }}
                  >
                    {val}
                  </div>

                  {/* Array Index */}
                  <span
                    style={{
                      marginTop: 12,
                      fontFamily: MONO_STACK,
                      fontSize: 24,
                      fontWeight: 900,
                      color: isCurrent ? accent : "rgba(255,255,255,0.7)",
                    }}
                  >
                    [{idx}]
                  </span>
                </div>
              );
            })}
          </div>

          {/* Live Moving Pointer Badge */}
          <div
            style={{
              position: "absolute",
              left: pointerX - 68,
              bottom: 24,
              width: 136,
              textAlign: "center",
              padding: "10px 0",
              borderRadius: 14,
              background: found ? "#10B981" : accent,
              color: "#060913",
              fontFamily: MONO_STACK,
              fontSize: 26,
              fontWeight: 900,
              boxShadow: `0 0 26px ${found ? "#10B981" : accent}`,
            }}
          >
            ↑ i = {rawStep}
          </div>
        </div>
      </div>
    </div>
  );
};
