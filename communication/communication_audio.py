
import re
import numpy as np
import whisper

from collections import Counter

# ---------------------------------
# Whisper model (loaded only once)
# ---------------------------------

_whisper_model = None


def load_whisper_model(model_size="base"):
    global _whisper_model

    if _whisper_model is None:
        _whisper_model = whisper.load_model(model_size)

    return _whisper_model


# ---------------------------------
# Text processing
# ---------------------------------

FILLERS = {
    "um", "uh", "erm", "like", "basically",
    "actually", "literally", "you know", "i mean", "so"
}


def tokenize(text):
    return re.findall(r"[a-zA-Z']+", str(text).lower())


def grammar_errors(text):
    """
    Notebook-compatible lightweight fallback.
    This is not a full grammar checker.
    """
    tokens = tokenize(text)
    n = max(len(tokens), 1)

    repeated = len(re.findall(
        r"\b(\w+)\s+\1\b", str(text).lower()
    ))

    standalone_i = len(re.findall(r"\bi\b", str(text)))

    return (repeated + standalone_i) / n * 100


def language_features(text):
    tokens = tokenize(text)
    n = max(len(tokens), 1)

    sentences = [
        s for s in re.split(r"[.!?]+", str(text))
        if s.strip()
    ]

    return {
        "ttr": len(set(tokens)) / n,
        "avg_sent_len": n / max(len(sentences), 1),
        "avg_word_len": (
            float(np.mean([len(t) for t in tokens]))
            if tokens else 0
        ),
        "grammar_err_100w": grammar_errors(text)
    }


# ---------------------------------
# Audio transcription
# ---------------------------------

def transcribe_audio(audio_path, model_size="base"):
    model = load_whisper_model(model_size)

    result = model.transcribe(
        str(audio_path),
        word_timestamps=True,
        language="en"
    )

    words = [
        word
        for segment in result.get("segments", [])
        for word in segment.get("words", [])
    ]

    return result["text"].strip(), words


# ---------------------------------
# Audio duration
# ---------------------------------

def get_audio_duration(audio_path):
    import subprocess

    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    return float(result.stdout.strip())


# ---------------------------------
# Speaking feature extraction
# ---------------------------------

def extract_speaking_features(
    transcript,
    duration_sec,
    words=None,
    audio_path=None
):
    tokens = tokenize(transcript)
    n = max(len(tokens), 1)

    text_lower = " ".join(tokens)

    filler_count = sum(
        text_lower.count(f)
        if " " in f
        else tokens.count(f)
        for f in FILLERS
    )

    wpm = n / max(duration_sec, 1) * 60

    pause_ratio = np.nan
    long_pauses = np.nan

    if words and len(words) > 1:
        gaps = np.array([
            float(words[i + 1]["start"]) - float(words[i]["end"])
            for i in range(len(words) - 1)
        ])

        gaps = np.maximum(gaps, 0)

        pause_ratio = float(
            gaps[gaps > 0.25].sum() / max(duration_sec, 1)
        )

        long_pauses = int((gaps > 0.8).sum())

    pitch_std = np.nan

    if audio_path:
        try:
            import librosa

            audio, sr = librosa.load(
                str(audio_path),
                sr=16000
            )

            pitch, _, _ = librosa.pyin(
                audio,
                fmin=70,
                fmax=400,
                sr=sr
            )

            pitch_std = float(np.nanstd(pitch))

        except Exception:
            pass

    lang = language_features(transcript)

    return {
        "wpm": float(wpm),
        "filler_rate": float(filler_count / n * 100),
        "pause_ratio": pause_ratio,
        "long_pauses": long_pauses,
        "pitch_std": pitch_std,

        # No genuine pronunciation model yet.
        "pron_score": np.nan,

        "sp_ttr": lang["ttr"],
        "sp_grammar_err_100w": lang["grammar_err_100w"],
        "sp_avg_sent_len": lang["avg_sent_len"]
    }


# ---------------------------------
# Reading feature extraction
# ---------------------------------

def extract_reading_features(
    expected_text,
    transcript,
    duration_sec,
    words=None
):
    import difflib

    reference = tokenize(expected_text)
    spoken = tokenize(transcript)

    matcher = difflib.SequenceMatcher(
        a=reference,
        b=spoken
    )

    matched = sum(
        block.size
        for block in matcher.get_matching_blocks()
    )

    word_accuracy = matched / max(len(reference), 1)

    wer = 1 - word_accuracy

    reading_wpm = (
        len(spoken) / max(duration_sec, 1) * 60
    )

    rd_pause_ratio = np.nan

    if words and len(words) > 1:
        gaps = np.array([
            float(words[i + 1]["start"]) - float(words[i]["end"])
            for i in range(len(words) - 1)
        ])

        gaps = np.maximum(gaps, 0)

        rd_pause_ratio = float(
            gaps[gaps > 0.25].sum() / max(duration_sec, 1)
        )

    return {
        "word_accuracy": float(word_accuracy * 100),
        "wer": float(wer * 100),
        "missing_words": int(max(len(reference) - matched, 0)),
        "reading_wpm": float(reading_wpm),

        # No genuine pronunciation model yet.
        "rd_pause_ratio": rd_pause_ratio,
        "rd_pron_score": np.nan
    }


# ---------------------------------
# Complete audio processing
# ---------------------------------

def process_speaking_audio(audio_path):
    transcript, words = transcribe_audio(audio_path)

    duration = get_audio_duration(audio_path)

    features = extract_speaking_features(
        transcript=transcript,
        duration_sec=duration,
        words=words,
        audio_path=audio_path
    )

    return {
        "transcript": transcript,
        "duration": duration,
        "features": features
    }


def process_reading_audio(audio_path, expected_text):
    transcript, words = transcribe_audio(audio_path)

    duration = get_audio_duration(audio_path)

    features = extract_reading_features(
        expected_text=expected_text,
        transcript=transcript,
        duration_sec=duration,
        words=words
    )

    return {
        "transcript": transcript,
        "duration": duration,
        "features": features
    }
