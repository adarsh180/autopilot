import React, { useMemo } from "react";
import { geoDistance, geoGraticule10, geoInterpolate, geoOrthographic, geoPath } from "d3-geo";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { feature } from "topojson-client";
import type { Topology, GeometryCollection } from "topojson-specification";
import worldAtlasRaw from "world-atlas/countries-110m.json";
import { GlobePin, SceneProp } from "./types";

const FONT_STACK = "'Inter', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif";

const worldTopology = worldAtlasRaw as unknown as Topology<{
  countries: GeometryCollection;
}>;
const countriesGeo = feature(worldTopology, worldTopology.objects.countries);
const graticuleGeo = geoGraticule10();

const DEFAULT_FROM: GlobePin = { name: "SILICON VALLEY", lon: -122.0, lat: 37.4 };
const DEFAULT_TO: GlobePin = { name: "BENGALURU", lon: 77.6, lat: 12.97 };

export const GlobeMapScene: React.FC<{
  scene: SceneProp;
  accent: string;
  secondary: string;
}> = ({ scene, accent, secondary }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const fromPin = scene.globeFrom || DEFAULT_FROM;
  const toPin = scene.globeTo || DEFAULT_TO;

  const entrySpring = spring({ frame, fps, config: { damping: 14, stiffness: 130 } });

  // Smoothly rotate camera from origin across the globe to destination
  const travel = interpolate(frame, [10, Math.max(45, scene.durationInFrames - 18)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const eased = travel < 0.5 ? 2 * travel * travel : 1 - Math.pow(-2 * travel + 2, 2) / 2;

  // Interpolate shortest great-circle path across the 3D Earth
  const arcInterp = useMemo(
    () => geoInterpolate([fromPin.lon, fromPin.lat], [toPin.lon, toPin.lat]),
    [fromPin.lon, fromPin.lat, toPin.lon, toPin.lat]
  );

  // Camera smoothly tracks the moving geodesic head (shifted slightly for dramatic 3D angle)
  const [camLon, camLat] = arcInterp(eased);
  const rotLon = -camLon;
  const rotLat = -camLat * 0.72;

  const size = 840;
  const cx = size / 2;
  const cy = size / 2;
  const radius = 340 + eased * 24;

  const projection = geoOrthographic()
    .scale(radius)
    .translate([cx, cy])
    .rotate([rotLon, rotLat, 0])
    .clipAngle(90);

  const pathGen = geoPath(projection);
  const graticuleD = pathGen(graticuleGeo) || "";
  const landD = pathGen(countriesGeo) || "";

  // Build glowing geodesic flight/data arc points up to current progress
  const arcProgress = interpolate(frame, [14, Math.max(42, scene.durationInFrames - 22)], [0.02, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const arcCoords: [number, number][] = [];
  const segments = 48;
  for (let i = 0; i <= segments; i++) {
    const u = (i / segments) * arcProgress;
    arcCoords.push(arcInterp(u));
  }
  const arcLineGeo = { type: "LineString" as const, coordinates: arcCoords };
  const arcD = pathGen(arcLineGeo) || "";
  const headCoord = arcCoords[arcCoords.length - 1];
  const headPt = projection(headCoord);

  // Visibility helper: only render pins on the front hemisphere (< pi/2 rad from camera center)
  const centerGeo: [number, number] = [-rotLon, -rotLat];
  const isVisible = (pin: GlobePin) => geoDistance([pin.lon, pin.lat], centerGeo) < Math.PI / 2 - 0.08;

  const fromPt = isVisible(fromPin) ? projection([fromPin.lon, fromPin.lat]) : null;
  const toPt = isVisible(toPin) ? projection([toPin.lon, toPin.lat]) : null;
  const pulseR = 12 + ((frame * 1.3) % 28);
  const pulseOp = 1 - ((frame * 1.3) % 28) / 28;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        width: "100%",
        padding: "0 40px",
        fontFamily: FONT_STACK,
        transform: `scale(${0.86 + entrySpring * 0.14})`,
        opacity: entrySpring,
      }}
    >
      {/* Top technical header pill */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 14,
          padding: "12px 28px",
          borderRadius: 999,
          background: "rgba(6, 14, 28, 0.85)",
          border: `2px solid ${secondary}88`,
          marginBottom: 14,
          boxShadow: `0 0 28px ${secondary}33`,
        }}
      >
        <span style={{ color: secondary, fontSize: 26, fontWeight: 900, letterSpacing: 3.5 }}>
          {scene.badgeLabel || "GLOBAL 3D VIEW"}
        </span>
        <span style={{ color: "rgba(255,255,255,0.4)" }}>|</span>
        <span style={{ color: accent, fontSize: 26, fontWeight: 800 }}>
          {fromPin.name} → {toPin.name}
        </span>
      </div>

      {/* 3D Orthographic Earth Planet SVG */}
      <div style={{ position: "relative", width: size, height: size }}>
        <svg viewBox={`0 0 ${size} ${size}`} width={size} height={size} style={{ overflow: "visible" }}>
          <defs>
            <radialGradient id="oceanSphere" cx="35%" cy="30%" r="72%">
              <stop offset="0%" stopColor="#123866" />
              <stop offset="48%" stopColor="#091b38" />
              <stop offset="100%" stopColor="#030814" />
            </radialGradient>
            <radialGradient id="atmoHalo" cx="50%" cy="50%" r="54%">
              <stop offset="76%" stopColor={secondary} stopOpacity="0" />
              <stop offset="90%" stopColor={secondary} stopOpacity="0.32" />
              <stop offset="100%" stopColor={secondary} stopOpacity="0" />
            </radialGradient>
            <filter id="glowStrong" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="7" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Outer atmospheric glow */}
          <circle cx={cx} cy={cy} r={radius + 48} fill="url(#atmoHalo)" />

          {/* 3D Ocean Sphere */}
          <circle
            cx={cx}
            cy={cy}
            r={radius}
            fill="url(#oceanSphere)"
            stroke={`${secondary}88`}
            strokeWidth={3}
          />

          {/* Latitude / Longitude Graticule */}
          <path d={graticuleD} fill="none" stroke="rgba(0, 229, 255, 0.16)" strokeWidth={1.2} />

          {/* Continents & Countries */}
          <path
            d={landD}
            fill="#173f5f"
            stroke="#38bdf8"
            strokeWidth={1.1}
            strokeLinejoin="round"
            opacity={0.94}
          />

          {/* Animated Geodesic Data/Flight Arc */}
          {arcD && (
            <>
              <path
                d={arcD}
                fill="none"
                stroke={accent}
                strokeWidth={10}
                strokeLinecap="round"
                opacity={0.35}
                filter="url(#glowStrong)"
              />
              <path
                d={arcD}
                fill="none"
                stroke={accent}
                strokeWidth={5}
                strokeLinecap="round"
              />
            </>
          )}

          {/* Moving Arc Head Spark */}
          {headPt && (
            <circle
              cx={headPt[0]}
              cy={headPt[1]}
              r={10}
              fill="#FFFFFF"
              stroke={accent}
              strokeWidth={4}
              filter="url(#glowStrong)"
            />
          )}

          {/* Origin City Pin */}
          {fromPt && (
            <g>
              <circle cx={fromPt[0]} cy={fromPt[1]} r={pulseR} fill="none" stroke={secondary} strokeWidth={2.5} opacity={pulseOp} />
              <circle cx={fromPt[0]} cy={fromPt[1]} r={9} fill={secondary} stroke="#fff" strokeWidth={2.5} />
              <rect x={fromPt[0] - 115} y={fromPt[1] - 58} width={230} height={38} rx={10} fill="rgba(6,10,22,0.88)" stroke={secondary} strokeWidth={1.8} />
              <text x={fromPt[0]} y={fromPt[1] - 33} textAnchor="middle" fill="#fff" fontSize={20} fontWeight={800} letterSpacing={1.5}>
                {fromPin.name}
              </text>
            </g>
          )}

          {/* Destination City Pin */}
          {toPt && (
            <g>
              <circle cx={toPt[0]} cy={toPt[1]} r={pulseR} fill="none" stroke={accent} strokeWidth={2.5} opacity={pulseOp} />
              <circle cx={toPt[0]} cy={toPt[1]} r={9} fill={accent} stroke="#fff" strokeWidth={2.5} />
              <rect x={toPt[0] - 105} y={toPt[1] - 58} width={210} height={38} rx={10} fill="rgba(6,10,22,0.9)" stroke={accent} strokeWidth={2} />
              <text x={toPt[0]} y={toPt[1] - 33} textAnchor="middle" fill={accent} fontSize={20} fontWeight={900} letterSpacing={1.5}>
                {toPin.name}
              </text>
            </g>
          )}
        </svg>
      </div>

      {/* Live coordinate telemetry bar */}
      <div
        style={{
          marginTop: -12,
          padding: "12px 30px",
          borderRadius: 16,
          background: "rgba(10, 16, 30, 0.85)",
          border: "1.5px solid rgba(255,255,255,0.16)",
          color: "rgba(255,255,255,0.85)",
          fontFamily: "'Consolas', 'Courier New', monospace",
          fontSize: 24,
          fontWeight: 700,
          letterSpacing: 1,
        }}
      >
        LAT {camLat.toFixed(1)}° &nbsp;•&nbsp; LON {camLon.toFixed(1)}° &nbsp;•&nbsp; {scene.badgeValue}
      </div>
    </div>
  );
};
