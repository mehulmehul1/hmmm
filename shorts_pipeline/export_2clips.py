"""Export 2 test clips for Remotion - cropped to 9:16."""

import json
import os
import subprocess

CLIPS_DIR = "shorts_pipeline/clips"
REMOTION_DATA = "shorts_remotion/public/data"
REMOTION_CLIPS = "shorts_remotion/public/clips"

os.makedirs(REMOTION_DATA, exist_ok=True)
os.makedirs(REMOTION_CLIPS, exist_ok=True)

CLIPS = [
    {"name": "07_vision_future", "quote": None, "hook": "The Big Picture"},
    {"name": "10_leave_people_alone", "quote": "Leave People Alone", "hook": None},
]


def export_clip(clip_info):
    name = clip_info["name"]
    print(f"[EXPORT] {name}")

    # Crop to 9:16
    src = os.path.join(CLIPS_DIR, f"{name}.mp4")
    dst = os.path.join(REMOTION_CLIPS, f"{name}.mp4")
    print(f"  Cropping to 9:16...")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            src,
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
            dst,
        ],
        capture_output=True,
        check=True,
    )

    # Get duration
    probe = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", src],
        capture_output=True,
        text=True,
    )
    duration = float(json.loads(probe.stdout)["format"]["duration"])

    # Load transcript
    with open(os.path.join(CLIPS_DIR, f"{name}_transcript.json")) as f:
        transcript = json.load(f)

    # Build data
    data = {
        "id": name,
        "duration": round(duration, 2),
        "videoFile": f"clips/{name}.mp4",
        "segments": [],
        "hook": clip_info.get("hook"),
        "quote": clip_info.get("quote"),
    }
    for seg in transcript["segments"]:
        words = [
            {
                "word": w["word"].strip(),
                "start": round(w["start"], 3),
                "end": round(w["end"], 3),
            }
            for w in seg.get("words", [])
        ]
        data["segments"].append(
            {
                "start": round(seg["start"], 3),
                "end": round(seg["end"], 3),
                "text": seg["text"].strip(),
                "words": words,
            }
        )

    with open(os.path.join(REMOTION_DATA, f"{name}.json"), "w") as f:
        json.dump(data, f, indent=2)

    size = os.path.getsize(dst) / (1024 * 1024)
    print(f"  OK - {duration:.1f}s, {size:.1f}MB, {len(data['segments'])} segments")


for clip in CLIPS:
    export_clip(clip)

print("\nDone!")
