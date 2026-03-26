import React from "react";
import { useCurrentFrame, useVideoConfig, spring, interpolate } from "remotion";

/**
 * Maple leaf badge - top right corner with actual 🍁 emoji
 * Pulsing red circle with white leaf
 */
export const MapleBadge: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Subtle pulse animation
  const pulse = interpolate(
    Math.sin((frame / fps) * 2),
    [-1, 1],
    [0.95, 1.05]
  );

  // Entry animation
  const entryScale = spring({
    frame,
    fps,
    config: { damping: 10, stiffness: 150 },
    delay: 5,
  });

  return (
    <div
      style={{
        position: "absolute",
        top: 40,
        right: 30,
        transform: `scale(${entryScale * pulse})`,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 4,
      }}
    >
      {/* Red circle with maple leaf */}
      <div
        style={{
          width: 64,
          height: 64,
          borderRadius: "50%",
          background: "linear-gradient(135deg, #FF0000, #CC0000)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          boxShadow: "0 4px 12px rgba(255,0,0,0.4)",
        }}
      >
        <span style={{ fontSize: 34 }}>🍁</span>
      </div>
      {/* Canada text */}
      <span
        style={{
          fontFamily: "Impact, sans-serif",
          fontSize: 12,
          color: "white",
          textShadow: "0 1px 4px rgba(0,0,0,0.8)",
          letterSpacing: 2,
          textTransform: "uppercase",
        }}
      >
        CANADA
      </span>
    </div>
  );
};
