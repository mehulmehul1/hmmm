"""
Joe Rogan Podcast -> Shorts Pipeline
=====================================
Cuts, transcribes, adds subtitles, resizes, and adds overlays.
"""

import subprocess
import json
import os
import re

# === CONFIGURATION ===
VIDEO_PATH = "shorts_pipeline/full_video.mp4"
CLIPS_DIR = "shorts_pipeline/clips"
OUTPUT_DIR = "shorts_pipeline/output"
FONT_PATH = "C:/Windows/Fonts/impact.ttf"  # Bold font for subtitles

# Clip definitions: (name, start, end, quote_overlay, hook_text)
CLIPS = [
    {
        "name": "01_mind_your_business",
        "start": "00:19:50",
        "end": "00:20:50",
        "quote": "Mind Your Own Damn Business",
        "hook": None,
    },
    {
        "name": "02_canada_not_for_sale",
        "start": "00:22:30",
        "end": "00:23:30",
        "quote": "Canada Is NOT For Sale",
        "hook": None,
    },
    {
        "name": "03_canada_identity",
        "start": "00:23:45",
        "end": "00:24:45",
        "quote": "Canada Has Its Own Identity",
        "hook": None,
    },
    {
        "name": "04_personal_background",
        "start": "00:29:30",
        "end": "00:30:30",
        "quote": None,
        "hook": "His Story Will Surprise You",
    },
    {
        "name": "05_oil_discussion",
        "start": "00:46:30",
        "end": "00:47:30",
        "quote": None,
        "hook": "Canada's Oil Power",
    },
    {
        "name": "06_economic_power",
        "start": "00:49:30",
        "end": "00:50:30",
        "quote": None,
        "hook": "Economic Reality Check",
    },
    {
        "name": "07_vision_future",
        "start": "00:59:15",
        "end": "01:00:00",
        "quote": None,
        "hook": "The Big Picture",
    },
    {
        "name": "08_maple_syrup",
        "start": "01:08:45",
        "end": "01:09:45",
        "quote": None,
        "hook": "Maple Syrup Wars",
    },
    {
        "name": "09_funny_food_moment",
        "start": "01:10:15",
        "end": "01:11:15",
        "quote": "This Is Peak Canada",
        "hook": None,
    },
    {
        "name": "10_leave_people_alone",
        "start": "02:17:30",
        "end": "02:18:30",
        "quote": "Leave People Alone",
        "hook": None,
    },
]


def ts_to_seconds(ts):
    """Convert HH:MM:SS to seconds."""
    parts = ts.split(":")
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])


def cut_clip(name, start, end):
    """Cut a clip from the full video using FFmpeg."""
    output = os.path.join(CLIPS_DIR, f"{name}.mp4")
    duration = ts_to_seconds(end) - ts_to_seconds(start)

    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        start,
        "-i",
        VIDEO_PATH,
        "-t",
        str(duration),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        output,
    ]
    print(f"[CUT] {name}: {start} -> {end} ({duration}s)")
    subprocess.run(cmd, capture_output=True, check=True)
    print(f"  -> Saved: {output}")
    return output


def transcribe_clip(clip_path, name):
    """Transcribe a clip using WhisperX to get word-level timestamps."""
    import whisperx
    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"

    print(f"[TRANSCRIBE] {name} on {device}...")

    # 1. Load model and transcribe
    model = whisperx.load_model("large-v2", device, compute_type=compute_type)
    audio = whisperx.load_audio(clip_path)
    result = model.transcribe(audio, batch_size=4 if device == "cuda" else 1)

    # 2. Align to get word-level timestamps
    model_a, metadata = whisperx.load_align_model(
        language_code=result["language"], device=device
    )
    result = whisperx.align(
        result["segments"],
        model_a,
        metadata,
        audio,
        device,
        return_char_alignments=False,
    )

    # Save transcription
    transcript_path = os.path.join(CLIPS_DIR, f"{name}_transcript.json")
    with open(transcript_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    print(f"  -> Saved transcript: {transcript_path}")
    return result


def generate_srt_from_words(result, name, max_words_per_line=4):
    """Generate SRT file from word-level alignment data."""
    segments = result.get("segments", [])
    srt_entries = []
    entry_idx = 1

    for seg in segments:
        words = seg.get("words", [])
        if not words:
            # Fallback: use segment-level timing
            srt_entries.append(
                f"{entry_idx}\n"
                f"{format_srt_time(seg['start'])} --> {format_srt_time(seg['end'])}\n"
                f"{seg['text'].strip()}\n"
            )
            entry_idx += 1
            continue

        # Group words into chunks
        for i in range(0, len(words), max_words_per_line):
            chunk = words[i : i + max_words_per_line]
            start = chunk[0].get("start", seg["start"])
            end = chunk[-1].get("end", seg["end"])
            text = " ".join(w["word"].strip() for w in chunk)

            srt_entries.append(
                f"{entry_idx}\n"
                f"{format_srt_time(start)} --> {format_srt_time(end)}\n"
                f"{text}\n"
            )
            entry_idx += 1

    srt_path = os.path.join(CLIPS_DIR, f"{name}.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_entries))

    print(f"  -> Saved SRT: {srt_path}")
    return srt_path


def format_srt_time(seconds):
    """Convert seconds to SRT time format HH:MM:SS,mmm."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def resize_to_vertical(clip_path, name):
    """Resize 16:9 to 9:16 vertical using FFmpeg crop."""
    output = os.path.join(CLIPS_DIR, f"{name}_vertical.mp4")

    # Center-crop 9:16 from 16:9 (take middle portion)
    # Input is 1920x1080, output should be 1080x1920
    # We crop width to 607px (1080 * 1080/1920 ratio) then scale
    # Simpler: pad top/bottom with blur or just center-crop and scale
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        clip_path,
        "-vf",
        "crop=ih*9/16:ih,scale=1080:1920",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "23",
        "-c:a",
        "copy",
        output,
    ]
    print(f"[RESIZE] {name} -> 9:16 vertical")
    subprocess.run(cmd, capture_output=True, check=True)
    print(f"  -> Saved: {output}")
    return output


def create_maple_leaf_overlay():
    """Create a small maple leaf PNG using PIL."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Draw a red circle with white leaf emoji text
    draw.ellipse([5, 5, 75, 75], fill=(255, 0, 0, 220))

    try:
        font = ImageFont.truetype("seguiemj.ttf", 36)
    except:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", 36)
        except:
            font = ImageFont.load_default()

    # Draw maple leaf emoji
    draw.text((20, 18), "\U0001f341", fill="white", font=font)

    overlay_path = os.path.join(CLIPS_DIR, "maple_leaf.png")
    img.save(overlay_path)
    return overlay_path


def add_subtitles_and_overlays(clip_path, srt_path, name, quote=None, hook=None):
    """Add bold subtitles, maple leaf, and optional text overlays using FFmpeg."""
    output = os.path.join(OUTPUT_DIR, f"{name}_final.mp4")
    maple_leaf = os.path.join(CLIPS_DIR, "maple_leaf.png")

    # Build complex FFmpeg filter
    filters = []

    # 1. Add subtitles (bold, centered, yellow with black outline)
    # Escape path for FFmpeg
    srt_escaped = srt_path.replace("\\", "/").replace(":", "\\:")
    filters.append(
        f"subtitles='{srt_escaped}':force_style='"
        f"FontName=Impact,"
        f"FontSize=14,"
        f"PrimaryColour=&H0000FFFF,"  # Yellow
        f"OutlineColour=&H00000000,"  # Black outline
        f"BackColour=&H80000000,"  # Semi-transparent background
        f"BorderStyle=3,"
        f"Outline=3,"
        f"Shadow=0,"
        f"Alignment=2,"  # Bottom center
        f"MarginV=120'"
    )

    # 2. Add maple leaf in top-right corner
    leaf_escaped = maple_leaf.replace("\\", "/").replace(":", "\\:")
    filters.append(f"overlay=W-w-20:20")

    # 3. Add hook text at top if specified
    if hook:
        hook_escaped = hook.replace("'", "'\\''")
        filters.append(
            f"drawtext=text='{hook_escaped}':"
            f"fontfile='C\\:/Windows/Fonts/impact.ttf':"
            f"fontsize=36:fontcolor=white:"
            f"borderw=3:bordercolor=black:"
            f"x=(w-text_w)/2:y=100:"
            f"enable='between(t,0,3)'"
        )

    # 4. Add quote overlay at bottom if specified
    if quote:
        quote_escaped = quote.replace("'", "'\\''")
        filters.append(
            f"drawtext=text='{quote_escaped}':"
            f"fontfile='C\\:/Windows/Fonts/impact.ttf':"
            f"fontsize=28:fontcolor=yellow:"
            f"borderw=2:bordercolor=black:"
            f"x=(w-text_w)/2:y=h-200:"
            f"enable='between(t,0,5)'"
        )

    # Build filter chain
    filter_str = ",".join(filters)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        clip_path,
        "-i",
        maple_leaf,
        "-filter_complex",
        f"[0:v]{filter_str}[v]",
        "-map",
        "[v]",
        "-map",
        "0:a",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "21",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        output,
    ]

    print(f"[OVERLAY] Adding subtitles + maple leaf + text to {name}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  -> ERROR: {result.stderr[-500:]}")
        # Fallback: just add subtitles without overlays
        fallback_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            clip_path,
            "-vf",
            f"subtitles='{srt_escaped}':force_style='FontName=Impact,FontSize=14,PrimaryColour=&H0000FFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=3,Shadow=0,Alignment=2,MarginV=120'",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "21",
            "-c:a",
            "copy",
            output,
        ]
        subprocess.run(fallback_cmd, capture_output=True, check=True)

    print(f"  -> Saved: {output}")
    return output


def process_clip(clip_info):
    """Full pipeline for a single clip."""
    name = clip_info["name"]
    print(f"\n{'=' * 60}")
    print(f"Processing: {name}")
    print(f"{'=' * 60}")

    # Step 1: Cut
    raw_clip = cut_clip(name, clip_info["start"], clip_info["end"])

    # Step 2: Transcribe
    transcript = transcribe_clip(raw_clip, name)

    # Step 3: Generate SRT
    srt_path = generate_srt_from_words(transcript, name)

    # Step 4: Resize to 9:16
    vertical_clip = resize_to_vertical(raw_clip, name)

    # Step 5: Add subtitles + overlays
    final = add_subtitles_and_overlays(
        vertical_clip,
        srt_path,
        name,
        quote=clip_info.get("quote"),
        hook=clip_info.get("hook"),
    )

    return final


def main():
    os.makedirs(CLIPS_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Create maple leaf overlay
    print("Creating maple leaf overlay...")
    create_maple_leaf_overlay()

    # Process each clip
    results = []
    for clip in CLIPS:
        try:
            final_path = process_clip(clip)
            results.append((clip["name"], final_path, "OK"))
        except Exception as e:
            print(f"  -> FAILED: {e}")
            results.append((clip["name"], None, str(e)))

    # Summary
    print(f"\n{'=' * 60}")
    print("SUMMARY")
    print(f"{'=' * 60}")
    for name, path, status in results:
        icon = "[OK]" if status == "OK" else "[FAIL]"
        print(f"  {icon} {name}: {status}")


if __name__ == "__main__":
    main()
