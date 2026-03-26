"""
Final Production — Render top 5 viral clips based on heuristic + visual analysis.
"""

import json
import os
import subprocess
import sys

OUTPUT_DIR = "shorts_pipeline/final"

# Top 5 clips from combined analysis (heuristic + mimo-v2-omni visual)
CLIPS = [
    {
        "name": "01_poilievre_laugh",
        "start": "59:25",
        "start_s": 3565,
        "end_s": 3575,
        "duration": 10,
        "hook": "Poilievre CACKLES on JRE",
        "quote": "How can a rational person vote for that?",
        "visual_score": 9,
    },
    {
        "name": "02_evolution_not_revolution",
        "start": "59:30",
        "start_s": 3570,
        "end_s": 3590,
        "duration": 20,
        "hook": "Canadians Do Things Differently",
        "quote": "Evolution Not Revolution",
        "visual_score": 8,
    },
    {
        "name": "03_rogan_emotional",
        "start": "13:05",
        "start_s": 785,
        "end_s": 795,
        "duration": 10,
        "hook": "Who Didn't Give Him A Hug?",
        "quote": None,
        "visual_score": 8,
    },
    {
        "name": "04_taekwondo_knockout",
        "start": "1:44:15",
        "start_s": 6255,
        "end_s": 6275,
        "duration": 20,
        "hook": "The Knockout That Changed Everything",
        "quote": None,
        "visual_score": 6,
    },
    {
        "name": "05_idol_story",
        "start": "34:10",
        "start_s": 2050,
        "end_s": 2065,
        "duration": 15,
        "hook": "Rogan's Childhood Idol",
        "quote": "He was my hero",
        "visual_score": 5,
    },
]


def ts_to_ffmpeg(ts):
    """Convert seconds to HH:MM:SS.mmm"""
    h = int(ts // 3600)
    m = int((ts % 3600) // 60)
    s = ts % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def cut_and_crop(clip):
    """Cut clip and crop to 9:16 vertical."""
    name = clip["name"]
    vertical_path = os.path.join(OUTPUT_DIR, f"{name}_vertical.mp4")

    if os.path.exists(vertical_path):
        print(f"  [SKIP] {name} vertical already exists")
        return vertical_path

    start = ts_to_ffmpeg(clip["start_s"])
    print(f"  [CUT] {name}: {start} + {clip['duration']}s -> 9:16")

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            str(clip["start_s"]),
            "-i",
            "shorts_pipeline/full_video.mp4",
            "-t",
            str(clip["duration"]),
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
            vertical_path,
        ],
        capture_output=True,
        check=True,
    )

    size_mb = os.path.getsize(vertical_path) / (1024 * 1024)
    print(f"    -> {size_mb:.1f}MB")
    return vertical_path


def export_for_remotion(clip):
    """Export clip data as JSON for Remotion overlay rendering."""
    name = clip["name"]

    # Load full transcript and extract words for this time range
    with open("shorts_pipeline/clips/full_video_transcript.json") as f:
        transcript = json.load(f)

    # Get words within clip range
    words = []
    segments = []
    for seg in transcript["segments"]:
        seg_words = []
        for w in seg.get("words", []):
            if (
                w["start"] >= clip["start_s"]
                and w["end"] <= clip["start_s"] + clip["duration"]
            ):
                seg_words.append(
                    {
                        "word": w["word"],
                        "start": round(w["start"] - clip["start_s"], 3),
                        "end": round(w["end"] - clip["start_s"], 3),
                    }
                )
        if seg_words:
            segments.append(
                {
                    "start": round(seg["start"] - clip["start_s"], 3),
                    "end": round(seg["end"] - clip["start_s"], 3),
                    "text": seg["text"],
                    "words": seg_words,
                }
            )
            words.extend(seg_words)

    # Get clip duration from actual file
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            f"shorts_pipeline/clips/{name}_vertical.mp4"
            if os.path.exists(f"shorts_pipeline/clips/{name}_vertical.mp4")
            else f"{OUTPUT_DIR}/{name}_vertical.mp4",
        ],
        capture_output=True,
        text=True,
    )
    try:
        duration = float(json.loads(probe.stdout)["format"]["duration"])
    except:
        duration = clip["duration"]

    data = {
        "id": name.replace("_", "-"),
        "duration": round(duration, 2),
        "videoFile": f"clips/{name}_vertical.mp4",
        "segments": segments,
        "hook": clip["hook"],
        "quote": clip.get("quote"),
    }

    # Also copy the vertical clip to Remotion public folder
    remotion_clips = "shorts_remotion/public/clips"
    os.makedirs(remotion_clips, exist_ok=True)
    src = f"{OUTPUT_DIR}/{name}_vertical.mp4"
    dst = f"{remotion_clips}/{name}_vertical.mp4"
    if not os.path.exists(dst):
        import shutil

        shutil.copy2(src, dst)

    # Save JSON
    remotion_data = "shorts_remotion/public/data"
    os.makedirs(remotion_data, exist_ok=True)
    json_path = os.path.join(remotion_data, f"{name.replace('_', '-')}.json")
    with open(json_path, "w") as f:
        json.dump(data, f, indent=2)

    print(f"    -> Remotion data: {json_path}")
    return data


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"{'=' * 60}")
    print("PRODUCING TOP 5 VIRAL CLIPS")
    print(f"{'=' * 60}\n")

    # Step 1: Cut and crop
    print("[STEP 1] Cut + Crop to 9:16")
    for clip in CLIPS:
        cut_and_crop(clip)

    # Step 2: Export for Remotion
    print(f"\n[STEP 2] Export Remotion data")
    for clip in CLIPS:
        export_for_remotion(clip)

    print(f"\n{'=' * 60}")
    print("READY FOR REMOTION RENDER")
    print(f"{'=' * 60}")
    print("\nRun Remotion to add animated subtitles + overlays:")
    print("  cd shorts_remotion && node render.js")


if __name__ == "__main__":
    main()
