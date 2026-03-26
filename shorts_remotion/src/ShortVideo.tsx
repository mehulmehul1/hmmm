import {
  AbsoluteFill,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { AnimatedSubtitles } from "./components/AnimatedSubtitles";
import { MapleBadge } from "./components/MapleBadge";
import { HookText } from "./components/HookText";
import { QuoteOverlay } from "./components/QuoteOverlay";

export interface Word {
  word: string;
  start: number;
  end: number;
}

export interface Segment {
  start: number;
  end: number;
  text: string;
  words: Word[];
}

export interface ClipData {
  id: string;
  duration: number;
  videoFile: string;
  segments: Segment[];
  hook?: string;
  quote?: string;
}

/**
 * Overlay-only composition - transparent background, just subtitles + badges.
 * Renders as PNG sequence, then composited onto video with FFmpeg.
 */
export const ShortVideo: React.FC<ClipData> = ({
  duration,
  segments,
  hook,
  quote,
}) => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();

  return (
    <AbsoluteFill style={{ backgroundColor: "transparent" }}>
      {/* Maple leaf badge */}
      <MapleBadge />

      {/* Hook text - first 3 seconds */}
      {hook && (
        <Sequence from={0} durationInFrames={3 * fps}>
          <HookText text={hook} />
        </Sequence>
      )}

      {/* Quote overlay - first 5 seconds */}
      {quote && (
        <Sequence from={0} durationInFrames={5 * fps}>
          <QuoteOverlay text={quote} />
        </Sequence>
      )}

      {/* Word-by-word animated subtitles */}
      <AnimatedSubtitles segments={segments} fps={fps} frame={frame} />
    </AbsoluteFill>
  );
};
