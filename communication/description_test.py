
import csv
import random
import re
from pathlib import Path

import numpy as np
from communication.communication_audio import process_speaking_audio

BASE_DIR = Path(__file__).resolve().parent
IMAGE_CSV = BASE_DIR / "data" / "image_dataset.csv"
QUESTION_CSV = BASE_DIR / "data" / "question_bank.csv"
IMAGE_DIR = BASE_DIR / "images"

STOPWORDS = {
    "the", "and", "that", "this", "with", "from", "there",
    "their", "they", "are", "was", "were", "have", "has",
    "for", "you", "your", "about", "into", "some", "people"
}


def tokenize(text):
    return re.findall(r"[a-zA-Z']+", text.lower())


def load_images():
    if not IMAGE_CSV.exists():
        raise FileNotFoundError(f"Image dataset not found: {IMAGE_CSV}")

    with open(IMAGE_CSV, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"image_id", "file", "scene", "reference_description"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("image_dataset.csv has missing columns.")

        images = []

        for row in reader:
            image_path = BASE_DIR / row["file"]

            if image_path.exists():
                images.append({
                    "image_id": row["image_id"],
                    "file": image_path,
                    "scene": row["scene"],
                    "reference_description": row["reference_description"]
                })

    if not images:
        raise FileNotFoundError(
            "No valid images found inside communication/images."
        )

    return images


def load_description_prompts():
    if not QUESTION_CSV.exists():
        raise FileNotFoundError(f"Question bank not found: {QUESTION_CSV}")

    with open(QUESTION_CSV, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        prompts = [
            row["prompt"].strip()
            for row in reader
            if row.get("category", "").strip().lower() == "image_description"
            and row.get("prompt", "").strip()
        ]

    if not prompts:
        raise ValueError("No image description prompts found.")

    return prompts


def get_random_description_task():
    image = random.choice(load_images())

    prompt = f"Describe the image showing a {image['scene']}."

    return {
        "image_id": image["image_id"],
        "image_path": image["file"],
        "scene": image["scene"],
        "reference_description": image["reference_description"],
        "prompt": prompt
    }


def grammar_error_rate(text):
    words = tokenize(text)
    count = max(len(words), 1)

    repeated = len(re.findall(r"\b(\w+) \1\b", text.lower()))
    lowercase_i = len(re.findall(r"\bi\b", text))

    return (repeated + lowercase_i) / count * 100


def semantic_similarity(text_a, text_b):
    if not text_a.strip() or not text_b.strip():
        return np.nan

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer

        matrix = TfidfVectorizer().fit_transform([text_a, text_b])
        return float((matrix[0] @ matrix[1].T).toarray()[0, 0])

    except ValueError:
        return 0.0


def extract_description_features(description, reference_text):
    words = tokenize(description)
    word_count = len(words)
    sentence_list = [
        sentence for sentence in re.split(r"[.!?]+", description)
        if sentence.strip()
    ]

    content_words = {
        word for word in words
        if len(word) > 5 and word not in STOPWORDS
    }

    return {
        "desc_word_count": word_count,
        "ds_ttr": len(set(words)) / max(word_count, 1),
        "ds_grammar_err_100w": grammar_error_rate(description),
        "ds_avg_sent_len": word_count / max(len(sentence_list), 1),
        "ds_avg_word_len": (
            float(np.mean([len(word) for word in words])) if words else 0.0
        ),
        "semantic_sim_ref": semantic_similarity(
            description, reference_text
        ),
        "semantic_sim_blip": np.nan,
        "detail_count": len(content_words)
    }


def evaluate_description(audio_path, task):
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    audio_result = process_speaking_audio(audio_path)

    transcript = audio_result["transcript"]
    duration = audio_result["duration"]

    features = extract_description_features(
        transcript,
        task["reference_description"]
    )

    return {
        "image_id": task["image_id"],
        "scene": task["scene"],
        "transcript": transcript,
        "duration": duration,
        "features": features
    }


if __name__ == "__main__":
    task = get_random_description_task()

    print("\nDESCRIPTION TEST TASK")
    print("Image ID:", task["image_id"])
    print("Scene:", task["scene"])
    print("Image:", task["image_path"])
    print("Prompt:", task["prompt"])
    print("\nDescription test task loaded successfully!")
