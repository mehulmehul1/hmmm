# Viral Clips Playbook — Research Synthesis (March 2026)

## Algorithm Ranking Signals (Weighted by Importance)

### TikTok (2026)
| Signal | Weight | Source |
|--------|--------|--------|
| Completion Rate | 25-30% | Multiple studies confirm 80%+ = viral push |
| Average Watch Time | 20-25% | Total seconds watched / video length |
| Rewatch Rate | 15-20% | Loops = 200%+ completion = strongest signal |
| Shares | 15% | Active endorsement; stronger than likes |
| Saves | 10% | "Quality content" signal, doubled in 2026 |
| Comments | 10% | First-hour comments carry more weight |
| Likes | 5% | Weakest signal now (nearly worthless) |

**3-Phase Distribution:**
1. Test: 200-500 viewers → watch time % is king
2. Expand: 1K-50K → completion rate + engagement velocity
3. Viral: 100K+ → shares + saves + profile visits

### YouTube Shorts (2026)
- **Session watch time** matters most (leads to more content consumption)
- 74% of views come from feed-based discovery (not search)
- First **1.5 seconds** decides everything
- Videos 50-60s average 1.7M+ views (longer = more re-engagement opportunity)
- Retention above 75% = 3x distribution

### Instagram Reels
- **Saves and shares** above all other signals
- First 1.5 seconds as visual hook
- 2-3 relevant hashtags + CTA in caption

---

## Optimal Clip Lengths by Platform & Type

| Platform | Engagement (short) | Educational | Narrative | Sweet Spot |
|----------|-------------------|-------------|-----------|------------|
| TikTok | 15-30s | 30-45s | 35-50s | 24-34s |
| YouTube Shorts | 15-30s | 30-50s | 35-55s | 21-45s |
| Instagram Reels | 7-15s | 15-25s | 20-30s | 9-15s |

**Completion Rate by Length (TikTok 2026 data):**
| Length | Completion Rate | Avg Views |
|--------|----------------|-----------|
| 0-10s | 81.2% | 284K |
| 11-15s | 76.4% | 312K |
| 16-30s | 52.6% | 267K |
| 31-60s | 41.8% | 198K |
| 61-90s | 31.4% | 143K |

**Key insight:** 7-15s clips have highest completion rate, but 16-30s clips get most SHARES.
The optimal is **21-34s** — long enough for a complete idea, short enough for 50%+ completion.

---

## The Viral Clip Structure (Universal Formula)

### Micro-Episode Structure (Not Just a Highlight)
A highlight = "something interesting happened"
A micro-episode = "this clip has a beginning, middle, and payoff"

```
[0.0-1.5s]  HOOK — Bold claim, surprising question, pattern interrupt
[1.5-4.0s]  CONTEXT — Who's speaking, why it matters
[4.0-25s]   PAYOFF — The insight, story beat, actionable step
[25-27s]    BUTTON — Closing line that feels complete (or cliffhanger)
```

### 6 Hook Formulas That Drive Virality
1. **Curiosity Gap** — "Only 1% of people know this about [topic]..."
2. **Contrarian** — "Stop [common advice]. It's actually hurting you."
3. **Shock/Pattern Interrupt** — Unexpected visual, loud sound, sudden cut
4. **Identity Call** — "If you're [specific person], stop scrolling."
5. **Result Tease** — "I tested [X] for 30 days. Here's what happened."
6. **Controversial Take** — "This is going to make people angry, but..."

### The "One Clip, One Promise" Rule
If a clip can't be summarized in ONE sentence, it's too broad.
- ❌ "We talked about the economy"
- ✅ "Canada's oil reserves are bigger than most people realize"

---

## Caption/Subtitle Science

### Word-by-Word (Karaoke) Captions = Best Performing Style
- **40-55% increase** in average watch time
- **85% of mobile viewers** watch muted
- **65% better retention** through dual encoding (read + hear)
- Yellow highlight on active word is the standard
- 3-5 words per line max
- Font size 36-48px, Impact or bold sans-serif
- Black semi-transparent background pill
- Caption should lead audio by 100-200ms

### Caption Timing Accuracy Matters
| Sync Accuracy | 6s Retention | 15s Retention |
|---------------|-------------|---------------|
| ±0.3s (good) | 84.6% | 64% |
| ±0.6s (ok) | 71.3% | 52% |
| ±1.2s (bad) | 59% | 41% |

---

## What Makes a Podcast Clip Go Viral (Specific to Our Use Case)

### Pattern Break Scan
Look for moments where:
- Guest contradicts a common belief
- Host changes tone (laughs, pauses, gets serious)
- There's a clear before/after shift in the conversation
- Someone says "wait" or "hold on" — attention spike

### The 3-Second Thesis Test
Every clip must pass: "Can you describe this clip in one sentence?"
- Pass: "Pierre Poilievre says Canada's economy could be the strongest in the world"
- Fail: "They talked about various economic policies for about a minute"

### Emotional Triggers (Ranked by Share Rate)
1. **Awe/Wonder** — "I had no idea that..."
2. **Humor** — Unexpected punchline or reaction
3. **Validation** — "Finally someone says what we're all thinking"
4. **Controversy** — Slightly divisive but not toxic
5. **Inspiration** — Motivational, aspirational
6. **Curiosity** — Incomplete reveal → need to watch full episode

### Self-Containment Check
The clip must make sense WITHOUT any prior context:
- No pronouns referencing earlier conversation ("that", "it", "this" without antecedent)
- No "as we discussed" references
- Speaker names or visual identification present
- Complete thought from start to finish

---

## AI Clip Detection Architecture

### 3-Layer Detection Stack
1. **Acoustic Analysis** — amplitude spikes, speech rate variance, spectral energy shifts
2. **Linguistic Modeling (NLP)** — emotional words, named entities, rhetorical devices, questions
3. **Behavioral Heuristics** — platform-specific patterns (clips starting within 0-3s of vocal onset)

### What AI Gets Wrong
- Flags loud/fast/emotionally charged segments 68% more than truly resonant ones
- Only 35% overlap with human-identified "high-impact" moments
- Misses: contextual irony, tonal subversion, cultural references
- Over-indexes on volume spikes and under-indexes on quiet powerful statements

### Best Practice: AI as First Draft, Human as Final Cut
- Run AI extraction → get 20-50 candidates
- Human reviews top 10-20, selects 5-10 final clips
- Hybrid approach: AI finds, human curates

---

## Scalable Pipeline Architecture

```
INPUT: YouTube URL or video file
  │
  ▼
┌─────────────────────────────────────┐
│ 1. DOWNLOAD + TRANSCRIBE            │
│    yt-dlp → faster-whisper (word    │
│    timestamps) → JSON transcript    │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 2. SEGMENT INTO TOPICS              │
│    NLP topic boundary detection     │
│    → semantic chunks (30s-5min)     │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 3. EXTRACT CANDIDATE CLIPS          │
│    Sliding window: 10, 15, 20, 30,  │
│    45, 60s with 5s overlap          │
│    → 200-500 candidates             │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 4. HEURISTIC SCORING (fast, free)   │
│    - Hook quality (first 2s)        │
│    - Speaking energy (WPM)          │
│    - Self-containment               │
│    - Question density               │
│    - Sentiment polarity             │
│    - Quotability (short sentences)  │
│    → Top 50 candidates              │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 5. AI AGENT SCORING (creative)      │
│    Agent reads transcript + context │
│    Scores: viral potential, humor,  │
│    controversy, completeness        │
│    Picks top 5-10 clips             │
│    Decides optimal length per clip  │
│    Writes captions + hashtags       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 6. PRODUCTION                       │
│    FFmpeg cut + crop 9:16           │
│    Remotion animated subtitles      │
│    Maple leaf / brand overlays      │
│    → Final shorts + metadata JSON   │
└─────────────────────────────────────┘
```

---

## Platform Distribution Cheat Sheet

| Platform | Optimal Length | Key Metric | Hook Style | Caption Style |
|----------|--------------|------------|------------|---------------|
| TikTok | 24-34s | Completion rate | Bold claim, pattern interrupt | Word-by-word yellow |
| YouTube Shorts | 21-45s | Session watch time | Curiosity gap | Word-by-word yellow |
| Instagram Reels | 9-15s | Saves + shares | Visual hook, fast edit | Bold single-line |

### Cross-Platform Strategy
1. Create master clip at 30s (TikTok/YouTube length)
2. Create 12s cut-down (Instagram Reels)
3. Customize captions per platform
4. Stagger posting times
5. Adapt caption style (TikTok: energetic, YT: clean, IG: minimal)

---

## Sources
- 15+ web searches across 2026 algorithm data
- TikTok completion rate statistics (TTS Vibes, Jan 2026)
- YouTube Shorts retention data (Viral Sauce, Mar 2026)
- Podcast clipping strategies (ReelsBuilder, Klypse, Reap, Clipping Culture)
- Caption science (BlitzCut, OpusClip, CanvaSub, RenderCut)
- Hook formulas (VidRel, ReelsBuilder)
- AI clip detection analysis (Alibaba/Lucas White, StreamYard)
