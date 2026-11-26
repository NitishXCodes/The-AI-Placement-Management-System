
import sqlite3
import hashlib
import secrets
import json

from pathlib import Path
from datetime import datetime


# ---------------- DATABASE CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "students.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- PASSWORD SECURITY ----------------

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return password_hash, salt


# ---------------- DATABASE INITIALIZATION ----------------

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Skill mock test results
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mock_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            correct_answers INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    # Mock interview results
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interview_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            score REAL,
            total_questions INTEGER,
            percentage REAL,
            details TEXT,
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    conn.close()


# ---------------- USER REGISTRATION ----------------

def register_user(name, email, password):

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return False, "All fields are required."

    if len(password) < 6:
        return False, "Password must contain at least 6 characters."

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT id FROM students WHERE email = ?",
            (email,)
        )

        if cursor.fetchone():
            return False, "An account with this email already exists."

        password_hash, salt = hash_password(password)

        cursor.execute("""
            INSERT INTO students
            (name, email, password_hash, salt)
            VALUES (?, ?, ?, ?)
        """, (
            name,
            email,
            password_hash,
            salt
        ))

        conn.commit()

        return True, "Account created successfully!"

    except sqlite3.Error as error:
        return False, f"Registration failed: {error}"

    finally:
        conn.close()


# ---------------- USER LOGIN ----------------

def login_user(email, password):

    email = email.strip().lower()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM students
            WHERE email = ?
        """, (email,))

        user = cursor.fetchone()

        if user is None:
            return None

        stored_hash = user["password_hash"]
        salt = user["salt"]

        entered_hash, _ = hash_password(password, salt)

        if not secrets.compare_digest(stored_hash, entered_hash):
            return None

        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }

    finally:
        conn.close()


# ---------------- SAVE MOCK TEST RESULT ----------------

def save_mock_result(student_id, subject, correct, total):

    if total <= 0:
        return False

    percentage = round((correct / total) * 100, 2)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO mock_results
            (
                student_id,
                subject,
                correct_answers,
                total_questions,
                percentage
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            student_id,
            subject,
            correct,
            total,
            percentage
        ))

        conn.commit()
        return True

    except sqlite3.Error:
        return False

    finally:
        conn.close()


# ---------------- GET MOCK TEST HISTORY ----------------

def get_mock_results(student_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM mock_results
            WHERE student_id = ?
            ORDER BY taken_at DESC, id DESC
        """, (student_id,))

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ---------------- SAVE MOCK INTERVIEW RESULT ----------------

def save_interview_result(student_id, subject, results):

    if not results:
        return False

    conn = get_connection()
    cursor = conn.cursor()

    try:
        total_questions = len(results)

        average_score = round(
            sum(float(item.get("score", 0)) for item in results)
            / total_questions,
            2
        )

        # Save complete question-wise evaluation as JSON
        details = json.dumps(results, ensure_ascii=False)

        cursor.execute("""
            INSERT INTO interview_results
            (
                student_id,
                subject,
                score,
                total_questions,
                percentage,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            student_id,
            subject,
            average_score,
            total_questions,
            average_score,
            details
        ))

        conn.commit()
        return True

    except (sqlite3.Error, TypeError, ValueError):
        conn.rollback()
        return False

    finally:
        conn.close()


# ---------------- GET MOCK INTERVIEW HISTORY ----------------

def get_interview_results(student_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM interview_results
            WHERE student_id = ?
            ORDER BY taken_at DESC, id DESC
        """, (student_id,))

        rows = cursor.fetchall()

        interview_history = []

        for row in rows:

            item = dict(row)

            try:
                item["details"] = json.loads(
                    item["details"] or "[]"
                )

            except (json.JSONDecodeError, TypeError):
                item["details"] = []

            interview_history.append(item)

        return interview_history

    finally:
        conn.close()


# ---------------- INITIALIZE DATABASE ----------------

init_db()
