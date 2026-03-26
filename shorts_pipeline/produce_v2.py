"""Produce final 5 semantic-boundary clips."""

import json, subprocess, os, shutil

OUTPUT_DIR = "shorts_pipeline/final"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load v2 top 5
with open("shorts_pipeline/scored_candidates_v2.json") as f:
    data = json.load(f)

clips = []
for c in data["clips"][:5]:
    clips.append(
        {
            "name": f"s{c['rank']:02d}_semantic",
            "start_s": c["start"],
            "end_s": c["end"],
            "duration": c["duration"],
            "text": c["text"][:200],
            "sentences": c.get("sentence_count", "?"),
        }
    )

# Define hooks/quotes for each clip
CLIPS = [
    {**clips[0], "hook": "Who Didn't Give Him A Hug?", "quote": None},
    {**clips[1], "hook": "Who's The Most Interesting Fighter?", "quote": None},
    {**clips[2], "hook": "Would You Still Do MMA?", "quote": None},
    {
        **clips[3],
        "hook": "Trust A Man To Govern Himself",
        "quote": "How can you trust him to govern for others?",
    },
    {**clips[4], "hook": "Why Beef Prices Are Going Up", "quote": None},
]

VIDEO = "shorts_pipeline/full_video.mp4"

for clip in CLIPS:
    name = clip["name"]
    start = clip["start_s"]
    dur = clip["duration"]
    end = clip["end_s"]

    # Cut + crop to 9:16
    vertical = f"{OUTPUT_DIR}/{name}_vertical.mp4"
    if not os.path.exists(vertical):
        print(f"[CUT] {name}: {start:.1f}s + {dur:.1f}s (ends at sentence boundary)")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                str(start),
                "-i",
                VIDEO,
                "-t",
                str(dur),
                "-vf",
                "crop=ih*9/16:ih,scale=1080:1920",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "21",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                vertical,
            ],
            capture_output=True,
            check=True,
        )
        size = os.path.getsize(vertical) / (1024 * 1024)
        print(f"  -> {size:.1f}MB")

    # Export Remotion data
    with open("shorts_pipeline/clips/full_video_transcript.json") as f:
        transcript = json.load(f)

    segments = []
    for seg in transcript["segments"]:
        seg_words = []
        for w in seg.get("words", []):
            if w["start"] >= start and w["end"] <= end:
                seg_words.append(
                    {
                        "word": w["word"],
                        "start": round(w["start"] - start, 3),
                        "end": round(w["end"] - start, 3),
                    }
                )
        if seg_words:
            segments.append(
                {
                    "start": round(seg["start"] - start, 3),
                    "end": round(seg["end"] - start, 3),
                    "text": seg["text"],
                    "words": seg_words,
                }
            )

    # Copy to Remotion
    remotion_clips = "shorts_remotion/public/clips"
    remotion_data = "shorts_remotion/public/data"
    os.makedirs(remotion_clips, exist_ok=True)
    os.makedirs(remotion_data, exist_ok=True)

    clip_id = name.replace("_", "-")
    shutil.copy2(vertical, f"{remotion_clips}/{clip_id}.mp4")

    remotion_json = {
        "id": clip_id,
        "duration": round(dur, 2),
        "videoFile": f"clips/{clip_id}.mp4",
        "segments": segments,
        "hook": clip["hook"],
        "quote": clip.get("quote"),
    }
    with open(f"{remotion_data}/{clip_id}.json", "w") as f:
        json.dump(remotion_json, f, indent=2)

    print(f"  -> Remotion data ready\n")

# Update Root.tsx
root_content = 'import { Composition } from "remotion";\nimport { ShortVideo } from "./ShortVideo";\n\n'
for clip in CLIPS:
    clip_id = clip["name"].replace("_", "-")
    root_content += f'import {clip["name"].replace("-", "_")} from "../public/data/{clip_id}.json";\n'

root_content += (
    "\nconst clips = ["
    + ", ".join(c["name"].replace("-", "_") for c in CLIPS)
    + "];\n\n"
)
root_content += """export const RemotionRoot: React.FC = () => {
  return (
    <>
      {clips.map((clip) => (
        <Composition
          key={clip.id}
          id={clip.id}
          component={ShortVideo}
          durationInFrames={Math.ceil(clip.duration * 30)}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={clip}
        />
      ))}
    </>
  );
};
"""

with open("shorts_remotion/src/Root.tsx", "w") as f:
    f.write(root_content)

print("Done! Root.tsx updated. Ready for Remotion render.")
