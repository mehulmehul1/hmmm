"""
Viral Clips Analyzer
====================
Takes a transcript (from faster-whisper) and produces scored candidate clips.

Stages:
1. Topic segmentation (detect topic boundaries)
2. Candidate extraction (sliding window 10-60s)
3. Heuristic scoring (hook, energy, self-containment, quotability)
4. Output: scored_candidates.json (for AI agent to review)
"""

import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from typing import List, Optional


# ============================================================
# DATA TYPES
# ============================================================


@dataclass
class Word:
    word: str
    start: float
    end: float


@dataclass
class Segment:
    start: float
    end: float
    text: str
    words: List[Word]


@dataclass
class CandidateClip:
    id: int
    start: float
    end: float
    duration: float
    text: str
    words: List[dict]
    # Scores (0-100)
    hook_score: float
    energy_score: float
    self_containment_score: float
    quotability_score: float
    sentiment_score: float
    question_density_score: float
    composite_score: float
    # Metadata
    first_sentence: str
    word_count: int
    wpm: float  # words per minute


# ============================================================
# STAGE 1: TOPIC SEGMENTATION
# ============================================================


def segment_topics(segments: List[dict], min_gap: float = 8.0) -> List[dict]:
    """
    Detect topic boundaries using pause duration + lexical shift.
    Long pauses (>min_gap seconds) between segments indicate topic changes.
    """
    if not segments:
        return []

    topics = []
    current_topic_start = segments[0]["start"]
    current_topic_segments = [segments[0]]

    for i in range(1, len(segments)):
        prev_end = segments[i - 1]["end"]
        curr_start = segments[i]["start"]
        gap = curr_start - prev_end

        if gap >= min_gap:
            # Topic boundary detected
            topics.append(
                {
                    "start": current_topic_start,
                    "end": prev_end,
                    "segments": current_topic_segments,
                    "text": " ".join(s["text"] for s in current_topic_segments),
                }
            )
            current_topic_start = curr_start
            current_topic_segments = [segments[i]]
        else:
            current_topic_segments.append(segments[i])

    # Last topic
    topics.append(
        {
            "start": current_topic_start,
            "end": segments[-1]["end"],
            "segments": current_topic_segments,
            "text": " ".join(s["text"] for s in current_topic_segments),
        }
    )

    return topics


# ============================================================
# STAGE 2: CANDIDATE EXTRACTION
# ============================================================


def extract_candidates(
    segments: List[dict],
    durations: List[float] = None,
    overlap: float = 5.0,
    min_duration: float = 10.0,
    max_duration: float = 60.0,
) -> List[dict]:
    """
    Extract all possible clips using sliding window approach.
    For each target duration, slide a window across the transcript.
    """
    if durations is None:
        durations = [10, 15, 20, 25, 30, 40, 45, 60]

    if not segments:
        return []

    total_duration = segments[-1]["end"]
    candidates = []

    for target_dur in durations:
        if target_dur < min_duration or target_dur > max_duration:
            continue

        # Slide window
        start = 0.0
        while start + target_dur <= total_duration:
            end = start + target_dur

            # Find all words within this window
            window_words = []
            window_text_parts = []

            for seg in segments:
                # Segment overlaps with window
                if seg["end"] > start and seg["start"] < end:
                    window_text_parts.append(seg["text"].strip())
                    for w in seg.get("words", []):
                        if w["end"] > start and w["start"] < end:
                            window_words.append(w)

            if len(window_words) >= 5:  # Minimum word count
                text = " ".join(window_text_parts)
                candidates.append(
                    {
                        "start": round(start, 2),
                        "end": round(end, 2),
                        "duration": target_dur,
                        "text": text,
                        "words": window_words,
                    }
                )

            start += target_dur - overlap

    return candidates


# ============================================================
# STAGE 3: HEURISTIC SCORING
# ============================================================

# Hook patterns (first 2 seconds of text)
HOOK_PATTERNS = [
    (r"\b(what|why|how|when|who)\b.*\?", 25),  # Questions
    (r"\b(nobody|no one|everyone)\b", 15),  # Universal claims
    (r"\b(never|always|literally|actually)\b", 10),  # Intensifiers
    (r"\b(believe|think|know|realize)\b", 8),  # Belief verbs
    (r"\b(shocking|incredible|unbelievable)\b", 20),  # Emotional words
    (r"\b(the truth is|here's the thing|listen)\b", 15),  # Hook phrases
    (r"\b(watch|look|check this)\b", 12),  # Visual hooks
    (r"!", 5),  # Exclamation
]

SENTIMENT_POSITIVE = {
    "great",
    "amazing",
    "love",
    "best",
    "incredible",
    "fantastic",
    "awesome",
    "beautiful",
    "wonderful",
    "excellent",
    "perfect",
    "brilliant",
    "happy",
    "excited",
    "fun",
    "laugh",
    "funny",
    "hilarious",
    "win",
    "success",
    "powerful",
    "strong",
    "free",
}

SENTIMENT_NEGATIVE = {
    "terrible",
    "worst",
    "hate",
    "awful",
    "horrible",
    "bad",
    "wrong",
    "fail",
    "failure",
    "angry",
    "sad",
    "scared",
    "afraid",
    "dangerous",
    "destroy",
    "kill",
    "die",
    "crisis",
    "disaster",
    "problem",
    "broken",
    "corrupt",
    "evil",
}

QUOTABILITY_PHRASES = [
    r"\bI believe\b",
    r"\bthe truth is\b",
    r"\bhere's what\b",
    r"\bthe problem is\b",
    r"\bthe point is\b",
    r"\bwhat I'm saying is\b",
    r"\bthat's why\b",
    r"\bin my opinion\b",
    r"\bthe bottom line\b",
]

SELF_REFERENTIAL = [
    r"\bas (I|we) (said|mentioned|discussed)\b",
    r"\bgoing back to\b",
    r"\bearlier\b",
    r"\bbefore (we|I)\b",
    r"\blike (I|we) (said|told)\b",
]


def score_hook(text: str) -> float:
    """Score the hook quality of the first ~2 seconds of text (~5-8 words)."""
    words = text.split()
    first_chunk = " ".join(words[:8]).lower()

    score = 20  # Base score

    for pattern, weight in HOOK_PATTERNS:
        if re.search(pattern, first_chunk, re.IGNORECASE):
            score += weight

    # Shorter first sentences = stronger hook
    first_sentence = text.split(".")[0].split("!")[0].split("?")[0]
    if len(first_sentence.split()) <= 10:
        score += 10

    return min(score, 100)


def score_energy(words: List[dict]) -> float:
    """Score speaking energy based on words per minute."""
    if not words:
        return 0

    duration = words[-1]["end"] - words[0]["start"]
    if duration <= 0:
        return 0

    wpm = len(words) / (duration / 60)

    # Normal speech: 120-150 WPM
    # Energetic: 150-180 WPM
    # Very fast: 180+ WPM
    if wpm < 100:
        return 20  # Too slow
    elif wpm < 130:
        return 40
    elif wpm < 160:
        return 70  # Good pace
    elif wpm < 190:
        return 90  # High energy
    else:
        return 80  # Very fast (might be hard to follow)


def score_self_containment(text: str) -> float:
    """Score how self-contained the clip is (no external context needed)."""
    score = 100

    for pattern in SELF_REFERENTIAL:
        matches = re.findall(pattern, text, re.IGNORECASE)
        score -= len(matches) * 20

    # Pronouns without clear antecedents
    sentences = text.split(".")
    if len(sentences) > 1:
        first_words = sentences[1].strip().split()[:3] if sentences[1].strip() else []
        first_chunk = " ".join(first_words).lower()
        if first_chunk.startswith(("it ", "this ", "that ", "they ")):
            score -= 15

    return max(score, 0)


def score_quotability(text: str) -> float:
    """Score how quotable/standalone the statements are."""
    score = 30  # Base

    # Short declarative sentences
    sentences = [s.strip() for s in re.split(r"[.!?]", text) if s.strip()]
    short_sentences = [s for s in sentences if 4 <= len(s.split()) <= 15]
    if sentences:
        ratio = len(short_sentences) / len(sentences)
        score += ratio * 30

    # Quotability phrases
    for pattern in QUOTABILITY_PHRASES:
        if re.search(pattern, text, re.IGNORECASE):
            score += 10

    # Strong opinion words
    opinion_words = re.findall(
        r"\b(should|must|need|never|always|best|worst|important)\b", text, re.IGNORECASE
    )
    score += min(len(opinion_words) * 5, 20)

    return min(score, 100)


def score_sentiment(text: str) -> float:
    """Score emotional polarity (higher = more emotionally charged)."""
    words = set(text.lower().split())

    pos = len(words & SENTIMENT_POSITIVE)
    neg = len(words & SENTIMENT_NEGATIVE)
    total = pos + neg

    if total == 0:
        return 40  # Neutral

    # Emotional intensity (regardless of polarity)
    intensity = min(total * 12, 80)

    # Bonus for mixed sentiment (creates tension)
    if pos > 0 and neg > 0:
        intensity += 15

    return min(intensity, 100)


def score_question_density(text: str) -> float:
    """Score presence of questions (drive engagement/comments)."""
    questions = len(re.findall(r"\?", text))
    sentences = max(len(re.split(r"[.!?]", text)), 1)

    ratio = questions / sentences
    return min(ratio * 100, 100)


def score_clip(candidate: dict) -> dict:
    """Score a single candidate clip."""
    text = candidate["text"]
    words = candidate["words"]

    hook = score_hook(text)
    energy = score_energy(words)
    containment = score_self_containment(text)
    quotability = score_quotability(text)
    sentiment = score_sentiment(text)
    questions = score_question_density(text)

    # Weighted composite
    composite = (
        hook * 0.25  # Hook is king
        + energy * 0.15  # Energy matters
        + containment * 0.20  # Must be self-contained
        + quotability * 0.15  # Quotable = shareable
        + sentiment * 0.15  # Emotion drives shares
        + questions * 0.10  # Questions drive comments
    )

    # Duration bonus: 15-30s is optimal range
    dur = candidate["duration"]
    if 15 <= dur <= 30:
        composite *= 1.1
    elif dur <= 15:
        composite *= 1.05
    elif dur >= 45:
        composite *= 0.9

    first_sentence = text.split(".")[0].strip()[:100] if text else ""
    wpm = len(words) / (dur / 60) if dur > 0 else 0

    candidate.update(
        {
            "hook_score": round(hook, 1),
            "energy_score": round(energy, 1),
            "self_containment_score": round(containment, 1),
            "quotability_score": round(quotability, 1),
            "sentiment_score": round(sentiment, 1),
            "question_density_score": round(questions, 1),
            "composite_score": round(composite, 1),
            "first_sentence": first_sentence,
            "word_count": len(words),
            "wpm": round(wpm, 1),
        }
    )

    return candidate


# ============================================================
# STAGE 4: DEDUPLICATION & RANKING
# ============================================================


def deduplicate(candidates: List[dict], overlap_threshold: float = 0.7) -> List[dict]:
    """Remove heavily overlapping candidates, keeping the higher-scored one."""
    if not candidates:
        return []

    sorted_cands = sorted(candidates, key=lambda c: c["composite_score"], reverse=True)
    kept = []

    for cand in sorted_cands:
        is_duplicate = False
        for existing in kept:
            # Calculate time overlap
            overlap_start = max(cand["start"], existing["start"])
            overlap_end = min(cand["end"], existing["end"])
            overlap_duration = max(0, overlap_end - overlap_start)

            shorter_duration = min(cand["duration"], existing["duration"])
            if (
                shorter_duration > 0
                and overlap_duration / shorter_duration > overlap_threshold
            ):
                is_duplicate = True
                break

        if not is_duplicate:
            kept.append(cand)

    return kept


# ============================================================
# MAIN PIPELINE
# ============================================================


def analyze_transcript(
    transcript_path: str,
    output_path: Optional[str] = None,
    top_n: int = 50,
    min_duration: float = 10,
    max_duration: float = 60,
) -> List[dict]:
    """
    Full analysis pipeline:
    1. Load transcript
    2. Segment into topics
    3. Extract candidate clips
    4. Score all candidates
    5. Deduplicate and rank
    6. Return top N
    """
    print(f"[LOAD] {transcript_path}")
    with open(transcript_path) as f:
        transcript = json.load(f)

    segments = transcript.get("segments", [])
    print(f"  {len(segments)} segments loaded")

    # Stage 1: Topic segmentation
    topics = segment_topics(segments)
    print(f"[TOPICS] {len(topics)} topic boundaries detected")

    # Stage 2: Extract candidates
    candidates = extract_candidates(
        segments,
        durations=[10, 15, 20, 25, 30, 40, 45, 60],
        overlap=5.0,
        min_duration=min_duration,
        max_duration=max_duration,
    )
    print(f"[CANDIDATES] {len(candidates)} raw clips extracted")

    # Stage 3: Score
    scored = [score_clip(c) for c in candidates]
    print(f"[SCORED] {len(scored)} clips scored")

    # Stage 4: Deduplicate and rank
    deduped = deduplicate(scored)
    ranked = sorted(deduped, key=lambda c: c["composite_score"], reverse=True)
    top = ranked[:top_n]

    print(
        f"[TOP {top_n}] Scores range: {top[-1]['composite_score']:.1f} - {top[0]['composite_score']:.1f}"
    )

    # Add rank and ID
    for i, clip in enumerate(top):
        clip["rank"] = i + 1
        clip["id"] = i + 1

    # Save
    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        # Convert to serializable format
        output = {
            "source": transcript_path,
            "total_segments": len(segments),
            "total_topics": len(topics),
            "total_candidates": len(candidates),
            "after_dedup": len(deduped),
            "returned": len(top),
            "topics": [
                {"start": t["start"], "end": t["end"], "preview": t["text"][:100]}
                for t in topics
            ],
            "clips": top,
        }
        with open(output_path, "w") as f:
            json.dump(output, f, indent=2)
        print(f"[SAVED] {output_path}")

    return top


# ============================================================
# CLI
# ============================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <transcript.json> [output.json] [top_n]")
        sys.exit(1)

    transcript_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "scored_candidates.json"
    top_n = int(sys.argv[3]) if len(sys.argv) > 3 else 50

    results = analyze_transcript(transcript_path, output_path, top_n)

    print(f"\n{'=' * 60}")
    print("TOP 10 CANDIDATES")
    print(f"{'=' * 60}")
    for clip in results[:10]:
        print(
            f"  #{clip['rank']:2d}  [{clip['start']:7.1f}s - {clip['end']:7.1f}s]  "
            f"Score: {clip['composite_score']:5.1f}  "
            f"Dur: {clip['duration']:2.0f}s  "
            f"Hook: {clip['hook_score']:4.0f}  "
            f"Energy: {clip['energy_score']:4.0f}"
        )
        print(f'       "{clip["first_sentence"]}"')
