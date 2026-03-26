"""
Export transcript data as Remotion-compatible JSON files.
Also copies video clips to Remotion's public folder.
"""

import json
import os
import shutil

CLIPS_DIR = "shorts_pipeline/clips"
REMOTION_DATA = "shorts_remotion/public/data"
REMOTION_CLIPS = "shorts_remotion/public/clips"

os.makedirs(REMOTION_DATA, exist_ok=True)
os.makedirs(REMOTION_CLIPS, exist_ok=True)

CLIPS = [
    {
        "name": "01_mind_your_business",
        "quote": "Mind Your Own Damn Business",
        "hook": None,
    },
    {"name": "02_canada_not_for_sale", "quote": "Canada Is NOT For Sale", "hook": None},
    {
        "name": "03_canada_identity",
        "quote": "Canada Has Its Own Identity",
        "hook": None,
    },
    {
        "name": "04_personal_background",
        "quote": None,
        "hook": "His Story Will Surprise You",
    },
    {"name": "05_oil_discussion", "quote": None, "hook": "Canada's Oil Power"},
    {"name": "06_economic_power", "quote": None, "hook": "Economic Reality Check"},
    {"name": "07_vision_future", "quote": None, "hook": "The Big Picture"},
    {"name": "08_maple_syrup", "quote": None, "hook": "Maple Syrup Wars"},
    {"name": "09_funny_food_moment", "quote": "This Is Peak Canada", "hook": None},
    {"name": "10_leave_people_alone", "quote": "Leave People Alone", "hook": None},
]


def get_video_duration(path):
    """Get video duration using ffprobe."""
    import subprocess

    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def export_clip(clip_info):
    """Export one clip's data as Remotion JSON."""
    name = clip_info["name"]

    # Load transcript
    transcript_path = os.path.join(CLIPS_DIR, f"{name}_transcript.json")
    with open(transcript_path) as f:
        transcript = json.load(f)

    # Crop video to 9:16 vertical for Remotion
    src_video = os.path.join(CLIPS_DIR, f"{name}.mp4")
    dst_video = f"clips/{name}.mp4"
    dst_full = os.path.join(REMOTION_CLIPS, f"{name}.mp4")
    if not os.path.exists(dst_full):
        print(f"  [CROP] {name} -> 9:16...")
        import subprocess

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                src_video,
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
                dst_full,
            ],
            capture_output=True,
            check=True,
        )

    # Get duration
    duration = get_video_duration(src_video)

    # Build Remotion data
    remotion_data = {
        "id": name,
        "duration": round(duration, 2),
        "videoFile": dst_video,
        "segments": [],
        "hook": clip_info.get("hook"),
        "quote": clip_info.get("quote"),
    }

    # Convert segments
    for seg in transcript.get("segments", []):
        words = []
        for w in seg.get("words", []):
            words.append(
                {
                    "word": w["word"].strip(),
                    "start": round(w["start"], 3),
                    "end": round(w["end"], 3),
                }
            )
        remotion_data["segments"].append(
            {
                "start": round(seg["start"], 3),
                "end": round(seg["end"], 3),
                "text": seg["text"].strip(),
                "words": words,
            }
        )

    # Write JSON
    out_path = os.path.join(REMOTION_DATA, f"{name}.json")
    with open(out_path, "w") as f:
        json.dump(remotion_data, f, indent=2)

    n_words = sum(len(s["words"]) for s in remotion_data["segments"])
    print(
        f"  [OK] {name}: {len(remotion_data['segments'])} segments, {n_words} words, {duration:.1f}s"
    )
    return remotion_data


def main():
    print("Exporting clip data for Remotion...\n")
    for clip in CLIPS:
        export_clip(clip)
    print(f"\nDone! Data in {REMOTION_DATA}, clips in {REMOTION_CLIPS}")


if __name__ == "__main__":
    main()
