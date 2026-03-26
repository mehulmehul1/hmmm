import React from "react";
import { useCurrentFrame, useVideoConfig, spring, interpolate, Easing } from "remotion";

/**
 * Hook text - slides in from top, red background, bold
 * Shows for first 3 seconds to grab attention
 */
export const HookText: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Slide down from top
  const slideY = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 200 },
  });

  const translateY = interpolate(slideY, [0, 1], [-100, 0]);

  // Fade out at the end (last 10 frames)
  const opacity = interpolate(frame, [3 * fps - 15, 3 * fps - 2], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top: 120,
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        transform: `translateY(${translateY}px)`,
        opacity,
      }}
    >
      <div
        style={{
          background: "linear-gradient(135deg, #E53935, #C62828)",
          borderRadius: 12,
          padding: "12px 28px",
          boxShadow: "0 6px 20px rgba(229,57,53,0.5)",
          maxWidth: "80%",
          textAlign: "center",
        }}
      >
        <span
          style={{
            fontFamily: "Impact, 'Arial Black', sans-serif",
            fontSize: 36,
            color: "white",
            textShadow: "0 2px 4px rgba(0,0,0,0.3)",
            letterSpacing: 1.5,
            textTransform: "uppercase",
          }}
        >
          {text}
        </span>
      </div>
    </div>
  );
};
