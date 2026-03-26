import React from "react";
import { useCurrentFrame, interpolate, spring, useVideoConfig } from "remotion";

interface Word {
  word: string;
  start: number;
  end: number;
}

interface Segment {
  start: number;
  end: number;
  text: string;
  words: Word[];
}

interface Props {
  segments: Segment[];
  fps: number;
  frame: number;
}

const PADDING_X = 48; // px padding on each side of the 1080px frame

export const AnimatedSubtitles: React.FC<Props> = ({ segments, fps, frame }) => {
  const currentTime = frame / fps;

  const currentSeg = segments.find(
    (s) => currentTime >= s.start && currentTime <= s.end && s.end - s.start > 0.3
  );

  if (!currentSeg) return null;

  const words = currentSeg.words;
  if (!words || words.length === 0) return null;

  const activeIdx = words.findIndex(
    (w) => currentTime >= w.start && currentTime <= w.end
  );

  // Container fade in/out
  const segStart = currentSeg.start;
  const segEnd = currentSeg.end;
  const mid1 = Math.min(segStart + 0.15, segEnd - 0.01);
  const mid2 = Math.max(mid1 + 0.01, segEnd - 0.1);
  const containerOpacity = interpolate(
    currentTime,
    [segStart, mid1, mid2, segEnd],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  // Group words into display lines (max 3 words per line for readability)
  const lines: { words: typeof words; activeInLine: number }[] = [];
  const WORDS_PER_LINE = 3;
  for (let i = 0; i < words.length; i += WORDS_PER_LINE) {
    const lineWords = words.slice(i, i + WORDS_PER_LINE);
    const activeInLine = activeIdx >= i && activeIdx < i + WORDS_PER_LINE
      ? activeIdx - i
      : -1;
    lines.push({ words: lineWords, activeInLine });
  }

  return (
    <div
      style={{
        position: "absolute",
        bottom: "15%",
        left: PADDING_X,
        right: PADDING_X,
        display: "flex",
        justifyContent: "center",
        opacity: containerOpacity,
      }}
    >
      <div
        style={{
          background: "rgba(0, 0, 0, 0.6)",
          borderRadius: 18,
          padding: "16px 28px",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 6,
          maxWidth: "100%",
        }}
      >
        {lines.map((line, lineIdx) => (
          <div
            key={lineIdx}
            style={{
              display: "flex",
              gap: 10,
              justifyContent: "center",
              flexWrap: "nowrap",
            }}
          >
            {line.words.map((w, wIdx) => (
              <AnimatedWord
                key={wIdx}
                word={w.word}
                isActive={wIdx === line.activeInLine}
                currentTime={currentTime}
                wordStart={w.start}
                wordEnd={w.end}
              />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

const AnimatedWord: React.FC<{
  word: string;
  isActive: boolean;
  currentTime: number;
  wordStart: number;
  wordEnd: number;
}> = ({ word, isActive, currentTime, wordStart, wordEnd }) => {
  const { fps } = useVideoConfig();

  const scale = isActive
    ? spring({
        frame: Math.round((currentTime - wordStart) * fps),
        fps,
        config: { damping: 12, stiffness: 200, mass: 0.5 },
      })
    : 1;

  const colorProgress = isActive
    ? interpolate(
        (currentTime - wordStart) * fps,
        [0, Math.max(4, (wordEnd - wordStart) * fps * 0.3)],
        [0, 1],
        { extrapolateRight: "clamp" }
      )
    : 0;

  const r = 255;
  const g = 255;
  const b = Math.round(255 - colorProgress * 255);

  return (
    <span
      style={{
        fontFamily: "Impact, 'Arial Black', sans-serif",
        fontSize: isActive ? 44 : 38,
        color: isActive ? `rgb(${r}, ${g}, ${b})` : "white",
        textShadow: isActive
          ? "0 0 20px rgba(255,255,0,0.6), 0 4px 8px rgba(0,0,0,0.8)"
          : "0 2px 6px rgba(0,0,0,0.8)",
        transform: `scale(${scale})`,
        display: "inline-block",
        letterSpacing: 1,
        textTransform: "uppercase",
        lineHeight: 1.3,
      }}
    >
      {word}
    </span>
  );
};
