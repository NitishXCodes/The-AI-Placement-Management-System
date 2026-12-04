
import csv
import random
from pathlib import Path

from communication.communication_audio import process_reading_audio


BASE_DIR = Path(__file__).resolve().parent
QUESTION_FILE = BASE_DIR / "data" / "question_bank.csv"


def load_reading_questions():
    """Load all reading paragraphs from question_bank.csv."""

    if not QUESTION_FILE.exists():
        raise FileNotFoundError(
            f"Reading question file not found: {QUESTION_FILE}"
        )

    with open(QUESTION_FILE, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {"category", "prompt", "question_id"}

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                "CSV must contain category, prompt and question_id columns."
            )

        questions = [
            {
                "question_id": row["question_id"].strip(),
                "prompt": row["prompt"].strip()
            }
            for row in reader
            if row.get("category", "").strip().lower() == "reading"
            and row.get("prompt", "").strip()
        ]

    if not questions:
        raise ValueError("No reading questions found in the CSV.")

    return questions


def get_random_reading_question():
    """Select one random reading paragraph."""

    questions = load_reading_questions()
    return random.choice(questions)


def evaluate_reading(audio_path, expected_text):
    """Transcribe audio and calculate reading features."""

    if not expected_text or not expected_text.strip():
        raise ValueError("Reference paragraph cannot be empty.")

    result = process_reading_audio(
        audio_path=audio_path,
        expected_text=expected_text
    )

    return {
        "transcript": result["transcript"],
        "duration": result["duration"],
        "features": result["features"]
    }


if __name__ == "__main__":
    question = get_random_reading_question()

    print("\nREADING QUESTION")
    print("Question ID:", question["question_id"])
    print("Paragraph:", question["prompt"])

    print("\nReading questions loaded successfully!")
