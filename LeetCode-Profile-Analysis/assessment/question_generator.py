
import random

from assessment.question_bank import QUESTION_BANK
from assessment.question_bank import get_all_questions


DIFFICULTIES = ["Easy", "Medium", "Hard"]
TOTAL_QUESTIONS = 5


def get_starting_difficulty(profile):
    total = int(profile.get("total_solved", 0) or 0)
    medium = int(profile.get("medium_solved", 0) or 0)
    hard = int(profile.get("hard_solved", 0) or 0)
    rating = float(profile.get("contest_rating", 0) or 0)

    if hard >= 30 and medium >= 80 and (
        rating >= 1600 or total >= 250
    ):
        return "Hard"

    if medium >= 20 or total >= 50:
        return "Medium"

    return "Easy"


def update_difficulty(current, passed):
    index = DIFFICULTIES.index(current)

    if passed:
        index = min(index + 1, 2)
    else:
        index = max(index - 1, 0)

    return DIFFICULTIES[index]


def select_question(difficulty, used_ids):
    available = [
        q for q in QUESTION_BANK
        if q["question_id"] not in used_ids
    ]

    if not available:
        return None

    matching = [
        q for q in available
        if q["difficulty"] == difficulty
    ]

    if matching:
        return random.choice(matching)

    target_index = DIFFICULTIES.index(difficulty)

    available.sort(
        key=lambda q: abs(
            DIFFICULTIES.index(q["difficulty"]) - target_index
        )
    )

    closest_distance = abs(
        DIFFICULTIES.index(available[0]["difficulty"])
        - target_index
    )

    closest = [
        q for q in available
        if abs(
            DIFFICULTIES.index(q["difficulty"]) - target_index
        ) == closest_distance
    ]

    return random.choice(closest)


def generate_assessment(profile, previous_question_ids=None):
    previous_question_ids = set(previous_question_ids or [])

    starting = get_starting_difficulty(profile)

    used_ids = previous_question_ids.copy()

    # Allow old questions only when fewer than 5 unused questions remain.
    if len(QUESTION_BANK) - len(used_ids.intersection(
        q["question_id"] for q in QUESTION_BANK
    )) < TOTAL_QUESTIONS:
        used_ids.clear()

    questions = []
    current = starting

    for _ in range(TOTAL_QUESTIONS):
        question = select_question(current, used_ids)

        if question is None:
            break

        used_ids.add(question["question_id"])
        questions.append(question)

    return {
        "starting_difficulty": starting,
        "current_difficulty": current,
        "total_questions": TOTAL_QUESTIONS,
        "questions": questions,
    }



def get_public_question(question):
    """Return public question details without exposing hidden tests."""

    from assessment.question_bank import QUESTION_BANK

    question_id = question["question_id"]

    bank_question = next(
        (
            q for q in QUESTION_BANK
            if q["question_id"] == question_id
        ),
        None
    )

    if bank_question is None:
        raise ValueError(f"Question not found: {question_id}")

    return {
        "question_id": bank_question["question_id"],
        "title": bank_question["title"],
        "difficulty": bank_question["difficulty"],
        "method_name": bank_question["method_name"],
        "description": bank_question.get("description", ""),
        "examples": bank_question.get("examples", []),
        "constraints": bank_question.get("constraints", []),
    }
