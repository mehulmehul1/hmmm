"""
Viral Clips Analyzer v2 — Semantic Boundary Detection
======================================================
Instead of fixed sliding windows, finds complete thoughts
and clips around natural sentence boundaries.

Key difference from v1:
- v1: Slide 10/15/20/30s window → cuts mid-sentence
- v2: Find sentence boundaries → build clips from complete thoughts
"""

import json
import os
import re
import sys
from typing import List, Optional


# ============================================================
# SENTENCE BOUNDARY DETECTION
# ============================================================


def extract_sentence_boundaries(segments: List[dict]) -> List[dict]:
    """
    Find all sentence boundaries using word-level timestamps.
    A sentence ends when we see: . ! ? or a long pause (>1.5s)
    Returns list of {start, end, text, words, sentence_idx}
    """
    sentences = []
    current_words = []
    current_text = ""

    for seg in segments:
        words = seg.get("words", [])
        if not words:
            # Segment without words — treat as a sentence
            if seg["text"].strip():
                sentences.append(
                    {
                        "start": seg["start"],
                        "end": seg["end"],
                        "text": seg["text"].strip(),
                        "words": [],
                    }
                )
            continue

        for i, w in enumerate(words):
            word = w["word"].strip()
            current_words.append(w)
            current_text += word + " "

            # Check if this word ends a sentence
            ends_sentence = False
            if word.endswith((".", "!", "?")):
                ends_sentence = True
            # Or if there's a long pause to the next word (>1.5s)
            elif i < len(words) - 1:
                gap = words[i + 1]["start"] - w["end"]
                if gap > 1.5:
                    ends_sentence = True

            if ends_sentence and current_words:
                sentences.append(
                    {
                        "start": current_words[0]["start"],
                        "end": current_words[-1]["end"],
                        "text": current_text.strip(),
                        "words": list(current_words),
                    }
                )
                current_words = []
                current_text = ""

    # Remaining words
    if current_words:
        sentences.append(
            {
                "start": current_words[0]["start"],
                "end": current_words[-1]["end"],
                "text": current_text.strip(),
                "words": list(current_words),
            }
        )

    return sentences


# ============================================================
# THOUGHT GROUP EXTRACTION
# ============================================================


def extract_thought_groups(
    sentences: List[dict],
    min_sentences: int = 2,
    max_sentences: int = 8,
    max_gap: float = 3.0,
) -> List[dict]:
    """
    Group sentences into "thoughts" — coherent ideas that can
    stand alone as clips.

    A thought group:
    - Contains min_sentences to max_sentences consecutive sentences
    - Has gaps between sentences < max_gap seconds
    - Can be trimmed to different lengths
    """
    if not sentences:
        return []

    groups = []

    # Find natural group boundaries (long pauses between sentences)
    group_boundaries = [0]
    for i in range(1, len(sentences)):
        gap = sentences[i]["start"] - sentences[i - 1]["end"]
        if gap > max_gap:
            group_boundaries.append(i)
    group_boundaries.append(len(sentences))

    # Create thought groups
    for b in range(len(group_boundaries) - 1):
        start_idx = group_boundaries[b]
        end_idx = group_boundaries[b + 1]
        group_sentences = sentences[start_idx:end_idx]

        if len(group_sentences) < min_sentences:
            continue

        # Full group
        full_text = " ".join(s["text"] for s in group_sentences)
        all_words = []
        for s in group_sentences:
            all_words.extend(s["words"])

        groups.append(
            {
                "start": group_sentences[0]["start"],
                "end": group_sentences[-1]["end"],
                "text": full_text,
                "words": all_words,
                "sentences": group_sentences,
                "sentence_count": len(group_sentences),
                "duration": group_sentences[-1]["end"] - group_sentences[0]["start"],
            }
        )

    return groups


# ============================================================
# SEMANTIC CANDIDATE EXTRACTION
# ============================================================


def extract_semantic_candidates(
    segments: List[dict],
    min_duration: float = 10.0,
    max_duration: float = 60.0,
) -> List[dict]:
    """
    Extract clips that respect sentence boundaries.

    Strategy:
    1. Break transcript into sentences
    2. Group sentences into thoughts
    3. For each thought group, create candidate clips by:
       a. Full thought group
       b. Trimming from start (drop first 1-2 sentences)
       c. Trimming from end (drop last 1-2 sentences)
       d. Middle sub-groups
    4. All candidates have natural sentence boundaries
    """
    print("[SENTENCES] Extracting sentence boundaries...", flush=True)
    sentences = extract_sentence_boundaries(segments)
    print(f"  {len(sentences)} sentences found")

    print("[THOUGHTS] Grouping into thoughts...", flush=True)
    thoughts = extract_thought_groups(sentences)
    print(f"  {len(thoughts)} thought groups")

    candidates = []
    candidate_id = 0

    for thought in thoughts:
        sents = thought["sentences"]
        n = len(sents)

        if n == 0:
            continue

        # Generate all valid sub-clips from this thought group
        sub_clips = []

        # Full thought group
        if min_duration <= thought["duration"] <= max_duration:
            sub_clips.append(thought)

        # Sub-groups: sentences[i:j] for various i,j
        for start_i in range(min(n, 4)):  # Try starting at sentence 0,1,2,3
            for end_i in range(start_i + 2, min(n, start_i + 8) + 1):
                if end_i > n:
                    continue

                sub_sents = sents[start_i:end_i]
                sub_text = " ".join(s["text"] for s in sub_sents)
                sub_words = []
                for s in sub_sents:
                    sub_words.extend(s["words"])

                sub_start = sub_sents[0]["start"]
                sub_end = sub_sents[-1]["end"]
                sub_dur = sub_end - sub_start

                if min_duration <= sub_dur <= max_duration:
                    sub_clips.append(
                        {
                            "start": sub_start,
                            "end": sub_end,
                            "duration": round(sub_dur, 2),
                            "text": sub_text,
                            "words": sub_words,
                            "sentence_count": len(sub_sents),
                        }
                    )

        # Also try: hook sentence + next N sentences (start strong)
        for i, s in enumerate(sents):
            if is_hook_sentence(s["text"]):
                for j in range(i + 2, min(n, i + 6) + 1):
                    hook_sents = sents[i:j]
                    hook_text = " ".join(s["text"] for s in hook_sents)
                    hook_words = []
                    for s in hook_sents:
                        hook_words.extend(s["words"])
                    hook_dur = hook_sents[-1]["end"] - hook_sents[0]["start"]

                    if min_duration <= hook_dur <= max_duration:
                        sub_clips.append(
                            {
                                "start": hook_sents[0]["start"],
                                "end": hook_sents[-1]["end"],
                                "duration": round(hook_dur, 2),
                                "text": hook_text,
                                "words": hook_words,
                                "sentence_count": len(hook_sents),
                                "starts_with_hook": True,
                            }
                        )

        for clip in sub_clips:
            clip["id"] = candidate_id
            candidate_id += 1
            candidates.append(clip)

    print(f"[CANDIDATES] {len(candidates)} semantic clips extracted")
    return candidates


def is_hook_sentence(text: str) -> bool:
    """Check if a sentence is a good hook (question, bold claim, etc.)"""
    text_lower = text.lower().strip()

    # Questions
    if text.strip().endswith("?"):
        return True

    # Hook phrases
    hook_patterns = [
        r"^(what|why|how|who|when|where)\b",
        r"^(nobody|no one|everyone|the truth is|here's the thing)",
        r"^(stop|listen|look|check this|watch)",
        r"\b(believe it or not|you won't believe|imagine if)\b",
        r"\b(never|always|literally|actually|the biggest|the worst|the best)\b",
    ]
    for pattern in hook_patterns:
        if re.search(pattern, text_lower):
            return True

    return False


# ============================================================
# SCORING (same as v1, with slight modifications)
# ============================================================

HOOK_PATTERNS = [
    (r"\b(what|why|how|when|who)\b.*\?", 25),
    (r"\b(nobody|no one|everyone)\b", 15),
    (r"\b(never|always|literally|actually)\b", 10),
    (r"\b(believe|think|know|realize)\b", 8),
    (r"\b(shocking|incredible|unbelievable)\b", 20),
    (r"\b(the truth is|here's the thing|listen)\b", 15),
    (r"\b(watch|look|check this)\b", 12),
    (r"!", 5),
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

SELF_REFERENTIAL = [
    r"\bas (I|we) (said|mentioned|discussed)\b",
    r"\bgoing back to\b",
    r"\bearlier\b",
    r"\bbefore (we|I)\b",
    r"\blike (I|we) (said|told)\b",
]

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


def score_clip(candidate: dict) -> dict:
    """Score a candidate clip on multiple dimensions."""
    text = candidate["text"]
    words = candidate.get("words", [])

    # Hook score
    hook = 20
    words_list = text.split()
    first_chunk = " ".join(words_list[:8]).lower()
    for pattern, weight in HOOK_PATTERNS:
        if re.search(pattern, first_chunk, re.IGNORECASE):
            hook += weight

    # Starts with hook sentence bonus
    if candidate.get("starts_with_hook"):
        hook = min(hook + 15, 100)

    # Energy score (WPM)
    if words:
        dur = words[-1]["end"] - words[0]["start"]
        wpm = len(words) / (dur / 60) if dur > 0 else 0
    else:
        wpm = 0
    if wpm < 100:
        energy = 20
    elif wpm < 130:
        energy = 40
    elif wpm < 160:
        energy = 70
    elif wpm < 190:
        energy = 90
    else:
        energy = 80

    # Self-containment score
    containment = 100
    for pattern in SELF_REFERENTIAL:
        containment -= len(re.findall(pattern, text, re.IGNORECASE)) * 20

    # Quotability
    quotability = 30
    sentences = [s.strip() for s in re.split(r"[.!?]", text) if s.strip()]
    short_sents = [s for s in sentences if 4 <= len(s.split()) <= 15]
    if sentences:
        quotability += (len(short_sents) / len(sentences)) * 30
    for pattern in QUOTABILITY_PHRASES:
        if re.search(pattern, text, re.IGNORECASE):
            quotability += 10

    # Sentiment
    word_set = set(text.lower().split())
    pos = len(word_set & SENTIMENT_POSITIVE)
    neg = len(word_set & SENTIMENT_NEGATIVE)
    total = pos + neg
    sentiment = min(total * 12, 80) if total > 0 else 40
    if pos > 0 and neg > 0:
        sentiment += 15

    # Question density
    questions = len(re.findall(r"\?", text))
    q_density = min((questions / max(len(sentences), 1)) * 100, 100)

    # Composite
    composite = (
        hook * 0.25
        + energy * 0.15
        + containment * 0.20
        + quotability * 0.15
        + min(sentiment, 100) * 0.15
        + q_density * 0.10
    )

    # Duration bonus
    dur = candidate["duration"]
    if 15 <= dur <= 30:
        composite *= 1.1
    elif dur <= 15:
        composite *= 1.05
    elif dur >= 45:
        composite *= 0.9

    # Completeness bonus — natural sentence boundaries are worth more
    composite *= 1.05  # All semantic candidates get this

    first_sentence = text.split(".")[0].strip()[:100] if text else ""

    candidate.update(
        {
            "hook_score": round(hook, 1),
            "energy_score": round(energy, 1),
            "self_containment_score": round(max(containment, 0), 1),
            "quotability_score": round(min(quotability, 100), 1),
            "sentiment_score": round(min(sentiment, 100), 1),
            "question_density_score": round(q_density, 1),
            "composite_score": round(composite, 1),
            "first_sentence": first_sentence,
            "word_count": len(words),
            "wpm": round(wpm, 1),
        }
    )

    return candidate


# ============================================================
# DEDUPLICATION
# ============================================================


def deduplicate(candidates: List[dict], overlap_threshold: float = 0.7) -> List[dict]:
    """Remove heavily overlapping candidates, keeping the higher-scored one."""
    sorted_cands = sorted(candidates, key=lambda c: c["composite_score"], reverse=True)
    kept = []
    for cand in sorted_cands:
        is_dup = False
        for existing in kept:
            overlap_start = max(cand["start"], existing["start"])
            overlap_end = min(cand["end"], existing["end"])
            overlap_dur = max(0, overlap_end - overlap_start)
            shorter = min(cand["duration"], existing["duration"])
            if shorter > 0 and overlap_dur / shorter > overlap_threshold:
                is_dup = True
                break
        if not is_dup:
            kept.append(cand)
    return kept


# ============================================================
# MAIN PIPELINE
# ============================================================


def analyze_transcript(
    transcript_path: str,
    output_path: Optional[str] = None,
    top_n: int = 50,
    min_duration: float = 10.0,
    max_duration: float = 60.0,
) -> List[dict]:
    """Full semantic analysis pipeline."""
    print(f"[LOAD] {transcript_path}")
    with open(transcript_path) as f:
        transcript = json.load(f)

    segments = transcript.get("segments", [])
    print(f"  {len(segments)} segments loaded")

    # Extract semantic candidates
    candidates = extract_semantic_candidates(
        segments,
        min_duration=min_duration,
        max_duration=max_duration,
    )

    # Score
    scored = [score_clip(c) for c in candidates]
    print(f"[SCORED] {len(scored)} clips scored")

    # Deduplicate and rank
    deduped = deduplicate(scored)
    ranked = sorted(deduped, key=lambda c: c["composite_score"], reverse=True)
    top = ranked[:top_n]

    print(
        f"[TOP {top_n}] Scores: {top[-1]['composite_score']:.1f} - {top[0]['composite_score']:.1f}"
    )

    # Add rank
    for i, clip in enumerate(top):
        clip["rank"] = i + 1

    # Save
    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        output = {
            "source": transcript_path,
            "total_segments": len(segments),
            "total_candidates": len(candidates),
            "after_dedup": len(deduped),
            "returned": len(top),
            "clips": top,
        }
        with open(output_path, "w") as f:
            json.dump(output, f, indent=2, default=str)
        print(f"[SAVED] {output_path}")

    return top


# ============================================================
# CLI
# ============================================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze_v2.py <transcript.json> [output.json] [top_n]")
        sys.exit(1)

    transcript_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "scored_candidates.json"
    top_n = int(sys.argv[3]) if len(sys.argv) > 3 else 50

    results = analyze_transcript(transcript_path, output_path, top_n)

    print(f"\n{'=' * 60}")
    print("TOP 10 CANDIDATES (semantic boundaries)")
    print(f"{'=' * 60}")
    for clip in results[:10]:
        start_min = int(clip["start"] // 60)
        start_sec = int(clip["start"] % 60)
        print(
            f"  #{clip['rank']:2d}  [{start_min}:{start_sec:02d}]  "
            f"Score: {clip['composite_score']:5.1f}  "
            f"Dur: {clip['duration']:4.1f}s  "
            f"Sents: {clip.get('sentence_count', '?')}  "
            f"Hook: {clip['hook_score']:4.0f}"
        )
        preview = clip["text"][:90].replace("\n", " ")
        print(f'       "{preview}..."')
