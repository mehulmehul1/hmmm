"""
Transcription module using faster-whisper (fast on CPU) or insanely-fast-whisper (fast on GPU).
Falls back based on hardware.
"""

import json
import os
import torch


def transcribe_with_faster_whisper(audio_path, model_size="small"):
    """Transcribe using faster-whisper (CTranslate2 optimized, great for CPU)."""
    from faster_whisper import WhisperModel

    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"

    print(
        f"  [faster-whisper] model={model_size}, device={device}, compute={compute_type}"
    )
    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    segments_gen, info = model.transcribe(
        audio_path,
        word_timestamps=True,
        language="en",
        vad_filter=True,  # Skip silence
        vad_parameters=dict(min_silence_duration_ms=500),
    )

    # Convert generator to list and build output
    segments = []
    for seg in segments_gen:
        words = []
        if seg.words:
            for w in seg.words:
                words.append(
                    {
                        "word": w.word,
                        "start": round(w.start, 3),
                        "end": round(w.end, 3),
                        "probability": round(w.probability, 3),
                    }
                )
        segments.append(
            {
                "start": round(seg.start, 3),
                "end": round(seg.end, 3),
                "text": seg.text,
                "words": words,
            }
        )

    return {
        "language": info.language,
        "language_probability": round(info.language_probability, 3),
        "segments": segments,
    }


def transcribe_with_insanely_fast_whisper(
    audio_path, model_name="openai/whisper-large-v3"
):
    """Transcribe using insanely-fast-whisper (optimized for CUDA GPUs)."""
    from transformers import pipeline
    from transformers.utils import is_flash_attn_2_available

    device = "cuda:0"
    print(f"  [insanely-fast-whisper] model={model_name}, device={device}")

    pipe = pipeline(
        "automatic-speech-recognition",
        model=model_name,
        torch_dtype=torch.float16,
        device=device,
        model_kwargs=(
            {"attn_implementation": "flash_attention_2"}
            if is_flash_attn_2_available()
            else {"attn_implementation": "sdpa"}
        ),
    )

    outputs = pipe(
        audio_path,
        chunk_length_s=30,
        batch_size=24,
        return_timestamps="word",
    )

    # Convert to our standard format
    segments = []
    for chunk in outputs.get("chunks", []):
        start, end = chunk["timestamp"]
        segments.append(
            {
                "start": start,
                "end": end,
                "text": chunk["text"],
                "words": [],  # word-level in chunks
            }
        )

    return {
        "language": "en",
        "language_probability": 1.0,
        "segments": segments,
    }


def transcribe(audio_path, name, output_dir="shorts_pipeline/clips"):
    """
    Auto-select best transcription method based on available hardware.
    - CUDA GPU -> insanely-fast-whisper
    - CPU -> faster-whisper
    """
    transcript_path = os.path.join(output_dir, f"{name}_transcript.json")

    # Skip if already transcribed
    if os.path.exists(transcript_path):
        print(f"  [TRANSCRIBE] {name} - cached, skipping")
        with open(transcript_path) as f:
            return json.load(f)

    print(f"  [TRANSCRIBE] {name}")

    if torch.cuda.is_available():
        result = transcribe_with_insanely_fast_whisper(audio_path)
    else:
        result = transcribe_with_faster_whisper(audio_path, model_size="small")

    # Save
    with open(transcript_path, "w") as f:
        json.dump(result, f, indent=2)

    n_words = sum(len(s.get("words", [])) for s in result["segments"])
    print(f"  -> {len(result['segments'])} segments, {n_words} words")

    return result


if __name__ == "__main__":
    # Quick test
    import sys

    if len(sys.argv) > 1:
        result = transcribe(sys.argv[1], "test")
        print(json.dumps(result, indent=2)[:500])
