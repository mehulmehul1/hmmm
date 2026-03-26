import React from "react";
import { useCurrentFrame, useVideoConfig, spring, interpolate } from "remotion";

/**
 * Quote overlay - appears above subtitles for first 5 seconds
 * Gold text on dark background
 */
export const QuoteOverlay: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Scale-in entrance
  const scale = spring({
    frame,
    fps,
    config: { damping: 12, stiffness: 180 },
  });

  // Fade out in last 15 frames
  const opacity = interpolate(frame, [5 * fps - 20, 5 * fps - 2], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top: "48%",
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        transform: `scale(${scale})`,
        opacity,
      }}
    >
      <div
        style={{
          background: "rgba(0, 0, 0, 0.55)",
          borderRadius: 14,
          padding: "12px 24px",
          maxWidth: "80%",
          textAlign: "center",
        }}
      >
        <span
          style={{
            fontFamily: "Impact, 'Arial Black', sans-serif",
            fontSize: 32,
            color: "#FFD700",
            textShadow: "0 2px 8px rgba(0,0,0,0.8)",
            letterSpacing: 1,
            textTransform: "uppercase",
          }}
        >
          &ldquo;{text}&rdquo;
        </span>
      </div>
    </div>
  );
};
