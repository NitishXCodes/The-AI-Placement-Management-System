
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path

# -----------------------------------
# PATH CONFIGURATION
# -----------------------------------

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
META_PATH = MODEL_DIR / "meta.json"

# -----------------------------------
# MODEL FEATURES
# Must match notebook training columns
# -----------------------------------

FEATURES = {
    "speaking": [
        "wpm",
        "filler_rate",
        "pause_ratio",
        "long_pauses",
        "pitch_std",
        "pron_score",
        "sp_ttr",
        "sp_grammar_err_100w",
        "sp_avg_sent_len"
    ],

    "reading": [
        "word_accuracy",
        "wer",
        "missing_words",
        "reading_wpm",
        "rd_pause_ratio",
        "rd_pron_score"
    ],

    "description": [
        "desc_word_count",
        "ds_ttr",
        "ds_grammar_err_100w",
        "ds_avg_sent_len",
        "ds_avg_word_len",
        "semantic_sim_ref",
        "semantic_sim_blip",
        "detail_count"
    ]
}

MODEL_FILES = {
    "speaking": "speaking_model.joblib",
    "reading": "reading_model.joblib",
    "description": "description_model.joblib"
}

WEIGHTS = {
    "speaking": 0.35,
    "reading": 0.30,
    "description": 0.35
}

# -----------------------------------
# LOAD METADATA
# -----------------------------------

def load_metadata():
    if not META_PATH.exists():
        raise FileNotFoundError(
            f"Metadata file not found: {META_PATH}"
        )

    with open(META_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


# -----------------------------------
# LOAD TRAINED MODELS
# -----------------------------------

def load_models():
    models = {}

    for category, filename in MODEL_FILES.items():

        model_path = MODEL_DIR / filename

        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}"
            )

        models[category] = joblib.load(model_path)

    return models


# -----------------------------------
# PREDICT INDIVIDUAL SCORE
# -----------------------------------

def predict_score(category, feature_values, models=None):

    if category not in FEATURES:
        raise ValueError(
            f"Unknown category: {category}"
        )

    if models is None:
        models = load_models()

    expected_features = FEATURES[category]

    # Keep exact feature order used during training.
    row = {
        feature: feature_values.get(feature, np.nan)
        for feature in expected_features
    }

    input_df = pd.DataFrame(
        [row],
        columns=expected_features
    )

    prediction = models[category].predict(input_df)[0]

    return float(np.clip(prediction, 0, 100))


# -----------------------------------
# OVERALL COMMUNICATION SCORE
# -----------------------------------

def calculate_overall_score(
    speaking_score,
    reading_score,
    description_score
):

    overall = (
        speaking_score * WEIGHTS["speaking"]
        + reading_score * WEIGHTS["reading"]
        + description_score * WEIGHTS["description"]
    )

    return round(float(overall), 2)


# -----------------------------------
# PERFORMANCE LEVEL
# -----------------------------------

def get_performance_level(score):

    if score >= 85:
        return "Excellent"

    elif score >= 70:
        return "Proficient"

    elif score >= 55:
        return "Developing"

    elif score >= 40:
        return "Basic"

    return "Needs significant work"


# -----------------------------------
# COMPLETE REPORT
# -----------------------------------

def generate_report(
    speaking_features,
    reading_features,
    description_features
):

    models = load_models()

    speaking_score = predict_score(
        "speaking",
        speaking_features,
        models
    )

    reading_score = predict_score(
        "reading",
        reading_features,
        models
    )

    description_score = predict_score(
        "description",
        description_features,
        models
    )

    overall_score = calculate_overall_score(
        speaking_score,
        reading_score,
        description_score
    )

    return {
        "speaking_score": round(speaking_score, 2),
        "reading_score": round(reading_score, 2),
        "description_score": round(description_score, 2),
        "overall_score": overall_score,
        "level": get_performance_level(overall_score)
    }
