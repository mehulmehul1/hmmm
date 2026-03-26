"""
Gemini Video Analyzer — Visual viral potential scoring
Uses Gemini 2.0 Flash to watch video clips and evaluate:
- Visual energy (reactions, body language, facial expressions)
- Visual hooks (shocking moments, funny reactions)
- Speaker chemistry
- Overall viral potential

This bridges the gap between text-only heuristic scoring
and true visual understanding.
"""

import json
import os
import sys
import time
from google import genai
from google.genai import types

GEMINI_API_KEY = "AIzaSyAgdN7GNHK2txHBafqDa3PrCKDQXAo9OJg"

CLIPS_DIR = "shorts_pipeline/clips"
OUTPUT_DIR = "shorts_pipeline/analysis"


def analyze_clip_visual(video_path: str, transcript_text: str = "") -> dict:
    """
    Send a video clip to Gemini for visual viral potential analysis.
    Returns structured scoring.
    """
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""Analyze this short video clip for viral potential on TikTok/YouTube Shorts/Instagram Reels.

TRANSCRIPT (what's being said):
{transcript_text[:2000]}

Score each dimension from 1-10:

1. **HOOK_STRENGTH**: Does the first 1-2 seconds grab attention? (visual surprise, bold statement, pattern interrupt)
2. **EMOTIONAL_INTENSITY**: How emotionally charged is this? (excitement, humor, shock, awe, controversy)
3. **REACTION_QUALITY**: Speaker reactions, facial expressions, body language energy
4. **SELF_CONTAINMENT**: Can a viewer understand this without any prior context?
5. **SHAREABILITY**: Would someone send this to a friend? What's the "you gotta see this" factor?
6. **COMMENT_POTENTIAL**: Will this spark debate, opinions, or discussion in comments?
7. **VISUAL_INTEREST**: Is there visual variety? Scene changes? On-screen text? Interesting framing?
8. **OVERALL_VIRAL_SCORE**: Your holistic judgment of viral potential (1-10)

Also provide:
- HOOK_LINE: The single sentence that best describes this clip (for captions/titles)
- BEST_MOMENT_TIMESTAMP: The exact second where the peak moment happens
- SUGGESTED_DURATION: Optimal clip length in seconds (could be shorter than the input)
- REASONING: 2-3 sentences on why this will or won't go viral

Return ONLY valid JSON with these exact keys:
HOOK_STRENGTH, EMOTIONAL_INTENSITY, REACTION_QUALITY, SELF_CONTAINMENT,
SHAREABILITY, COMMENT_POTENTIAL, VISUAL_INTEREST, OVERALL_VIRAL_SCORE,
HOOK_LINE, BEST_MOMENT_TIMESTAMP, SUGGESTED_DURATION, REASONING"""

    # Upload video
    video_file = client.files.upload(file=video_path)

    # Wait for processing
    while video_file.state.name == "PROCESSING":
        time.sleep(2)
        video_file = client.files.get(name=video_file.name)

    # Analyze
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[video_file, prompt],
        config=types.GenerateContentConfig(
            temperature=0.3,
            max_output_tokens=1024,
        ),
    )

    # Parse response
    text = response.text.strip()
    # Extract JSON from response (handle markdown code blocks)
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        result = {"raw_response": response.text, "parse_error": True}

    # Cleanup uploaded file
    try:
        client.files.delete(name=video_file.name)
    except:
        pass

    return result


def analyze_top_candidates(
    scored_candidates_path: str,
    video_path: str,
    transcript_path: str,
    top_n: int = 10,
    output_path: str = None,
):
    """
    Take top N scored candidates and run Gemini visual analysis on each.
    Combines heuristic scores + visual scores for final ranking.
    """
    print(f"[LOAD] {scored_candidates_path}")
    with open(scored_candidates_path) as f:
        data = json.load(f)

    with open(transcript_path) as f:
        transcript = json.load(f)

    candidates = data["clips"][:top_n]
    print(f"[ANALYZE] {len(candidates)} candidates with Gemini\n")

    results = []

    for i, cand in enumerate(candidates):
        print(
            f"  [{i + 1}/{len(candidates)}] {cand['start']:.0f}s - {cand['end']:.0f}s ({cand['duration']}s)...",
            end=" ",
            flush=True,
        )

        # Cut clip for Gemini
        import subprocess

        clip_path = os.path.join(OUTPUT_DIR, f"temp_clip_{i}.mp4")
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                str(cand["start"]),
                "-i",
                video_path,
                "-t",
                str(cand["duration"]),
                "-c:v",
                "libx264",
                "-crf",
                "28",
                "-preset",
                "ultrafast",
                "-vf",
                "scale=640:-1",
                "-c:a",
                "aac",
                "-b:a",
                "64k",
                clip_path,
            ],
            capture_output=True,
        )

        # Get transcript text for this clip
        clip_text = cand.get("text", "")

        max_retries = 3
        for attempt in range(max_retries):
            try:
                visual_score = analyze_clip_visual(clip_path, clip_text)
                print(f"Score: {visual_score.get('OVERALL_VIRAL_SCORE', '?')}/10")
                break
            except Exception as e:
                err_str = str(e)
                if "429" in err_str and attempt < max_retries - 1:
                    wait = (attempt + 1) * 15
                    print(f"RATE LIMITED, waiting {wait}s...", end=" ", flush=True)
                    time.sleep(wait)
                else:
                    visual_score = {"error": err_str}
                    print(f"ERROR: {err_str[:80]}")
                    break

        # Combine scores
        cand["gemini_analysis"] = visual_score
        cand["combined_score"] = (
            cand.get("composite_score", 0) * 0.4
            + float(visual_score.get("OVERALL_VIRAL_SCORE", 0)) * 10 * 0.6
            if "error" not in visual_score and not visual_score.get("parse_error")
            else cand.get("composite_score", 0)
        )

        results.append(cand)

        # Cleanup temp clip
        try:
            os.remove(clip_path)
        except:
            pass

        time.sleep(8)  # Rate limit buffer

    # Sort by combined score
    results.sort(key=lambda c: c.get("combined_score", 0), reverse=True)

    # Save
    if output_path:
        with open(output_path, "w") as f:
            json.dump(
                {
                    "source_video": video_path,
                    "candidates_analyzed": len(results),
                    "results": results,
                },
                f,
                indent=2,
            )
        print(f"\n[SAVED] {output_path}")

    return results


if __name__ == "__main__":
    candidates_path = (
        sys.argv[1] if len(sys.argv) > 1 else "shorts_pipeline/scored_candidates.json"
    )
    video_path = sys.argv[2] if len(sys.argv) > 2 else "shorts_pipeline/full_video.mp4"
    transcript_path = (
        sys.argv[3]
        if len(sys.argv) > 3
        else "shorts_pipeline/clips/full_video_transcript.json"
    )
    top_n = int(sys.argv[4]) if len(sys.argv) > 4 else 10

    results = analyze_top_candidates(
        candidates_path,
        video_path,
        transcript_path,
        top_n=top_n,
        output_path="shorts_pipeline/analysis/gemini_ranked.json",
    )

    print(f"\n{'=' * 60}")
    print("FINAL RANKING (heuristic + visual)")
    print(f"{'=' * 60}")
    for i, r in enumerate(results[:10]):
        visual = r.get("gemini_analysis", {})
        print(
            f"  #{i + 1}  [{r['start']:7.0f}s - {r['end']:7.0f}s]  Combined: {r.get('combined_score', 0):.1f}"
        )
        if "HOOK_LINE" in visual:
            print(f'       Hook: "{visual["HOOK_LINE"]}"')
            print(
                f"       Viral: {visual.get('OVERALL_VIRAL_SCORE', '?')}/10  |  {visual.get('REASONING', '')[:100]}"
            )
