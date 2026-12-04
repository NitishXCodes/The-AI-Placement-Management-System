
import time
import uuid

from assessment.question_bank import QUESTION_BANK
from assessment.question_generator import (
    get_starting_difficulty,
    select_question,
    update_difficulty,
    get_public_question,
    TOTAL_QUESTIONS,
)

ASSESSMENT_DURATION = 90 * 60


def create_assessment(student_id, profile, previous_question_ids=None):
    """Create a new adaptive assessment session."""

    if not QUESTION_BANK:
        raise ValueError("Question bank is empty.")

    previous_question_ids = set(previous_question_ids or [])

    available_ids = {
        q["question_id"] for q in QUESTION_BANK
    }

    used_ids = previous_question_ids.intersection(available_ids)

    # Reset history if fewer than 5 unused questions remain.
    if len(available_ids - used_ids) < TOTAL_QUESTIONS:
        used_ids = set()

    starting_difficulty = get_starting_difficulty(profile)

    first_question = select_question(
        starting_difficulty,
        used_ids
    )

    if first_question is None:
        raise ValueError("No question available.")

    used_ids.add(first_question["question_id"])

    now = time.time()

    return {
        "assessment_id": str(uuid.uuid4()),
        "student_id": student_id,
        "started_at": now,
        "expires_at": now + ASSESSMENT_DURATION,
        "duration_seconds": ASSESSMENT_DURATION,
        "total_questions": TOTAL_QUESTIONS,
        "current_difficulty": starting_difficulty,
        "starting_difficulty": starting_difficulty,
        "questions": [first_question],
        "used_question_ids": used_ids,
        "current_index": 0,
        "answers": [],
        "completed": False,
    }


def get_current_question(session):
    """Return the current question without hidden test cases."""

    if session["completed"]:
        return None

    if time.time() >= session["expires_at"]:
        session["completed"] = True
        return None

    index = session["current_index"]

    if index >= len(session["questions"]):
        return None

    return get_public_question(session["questions"][index])


def submit_answer(session, passed):
    """Record a server-evaluated answer and select the next question."""

    if session["completed"]:
        raise ValueError("Assessment is already completed.")

    if time.time() >= session["expires_at"]:
        session["completed"] = True
        raise TimeoutError("Assessment time has expired.")

    index = session["current_index"]

    if index >= len(session["questions"]):
        raise ValueError("No active question.")

    current_question = session["questions"][index]

    session["answers"].append({
        "question_id": current_question["question_id"],
        "title": current_question["title"],
        "difficulty": current_question["difficulty"],
        "passed": bool(passed),
    })

    session["current_difficulty"] = update_difficulty(
        session["current_difficulty"],
        bool(passed)
    )

    session["current_index"] += 1

    if session["current_index"] >= TOTAL_QUESTIONS:
        session["completed"] = True
        return None

    next_question = select_question(
        session["current_difficulty"],
        session["used_question_ids"]
    )

    if next_question is None:
        session["completed"] = True
        return None

    session["used_question_ids"].add(
        next_question["question_id"]
    )

    session["questions"].append(next_question)

    return get_public_question(next_question)


def submit_code(session, code):
    """Run submitted code against server-side test cases."""

    from src.code_runner import run_python_solution
    from assessment.question_bank import get_test_cases

    if session["completed"]:
        raise ValueError("Assessment is already completed.")

    if time.time() >= session["expires_at"]:
        session["completed"] = True
        raise TimeoutError("Assessment time has expired.")

    index = session["current_index"]

    if index >= len(session["questions"]):
        raise ValueError("No active question.")

    question = session["questions"][index]

    test_cases = get_test_cases(question["question_id"])

    result = run_python_solution(
        code=code,
        method_name=question["method_name"],
        test_cases=test_cases,
        timeout_seconds=5
    )

    if not result.get("success"):
        return {
            "evaluated": False,
            "error": result.get("error", "Code execution failed."),
            "details": result.get("details")
        }

    passed = (
        result.get("total", 0) > 0
        and result.get("passed") == result.get("total")
    )

    next_question = submit_answer(session, passed)

    return {
        "evaluated": True,
        "passed": passed,
        "test_results": result,
        "current_score": sum(
            1 for answer in session["answers"]
            if answer["passed"]
        ),
        "questions_attempted": len(session["answers"]),
        "next_question": next_question,
        "completed": session["completed"],
    }


def get_assessment_result(session):
    """Generate the final coding assessment report."""

    answers = session["answers"]

    total = len(answers)
    passed = sum(
        1 for answer in answers if answer["passed"]
    )

    difficulty_report = {}

    for difficulty in ["Easy", "Medium", "Hard"]:
        difficulty_answers = [
            answer for answer in answers
            if answer["difficulty"] == difficulty
        ]

        difficulty_report[difficulty] = {
            "attempted": len(difficulty_answers),
            "passed": sum(
                1 for answer in difficulty_answers
                if answer["passed"]
            ),
        }

    elapsed = max(
        0,
        time.time() - session["started_at"]
    )

    return {
        "assessment_id": session["assessment_id"],
        "student_id": session["student_id"],
        "starting_difficulty": session["starting_difficulty"],
        "total_questions": TOTAL_QUESTIONS,
        "attempted": total,
        "passed": passed,
        "incorrect": total - passed,
        "score_percentage": round(
            (passed / TOTAL_QUESTIONS) * 100, 2
        ),
        "difficulty_wise_performance": difficulty_report,
        "time_taken_seconds": min(
            int(elapsed),
            session["duration_seconds"]
        ),
        "completed": session["completed"],
        "answers": answers,
    }
