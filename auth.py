
import sqlite3
import hashlib
import secrets
import json

from pathlib import Path
from datetime import datetime, timedelta, timezone


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "students.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# PASSWORD HASHING
# ==========================================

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


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mock_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            correct_answers INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interview_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            score REAL NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            details TEXT NOT NULL,
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    # Communication test sessions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS communication_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_hash TEXT UNIQUE NOT NULL,
            student_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            completed_at TEXT,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    # Communication test reports
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS communication_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            session_id INTEGER UNIQUE NOT NULL,
            speaking_score REAL NOT NULL,
            reading_score REAL NOT NULL,
            description_score REAL NOT NULL,
            overall_score REAL NOT NULL,
            report_json TEXT NOT NULL,
            taken_at TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id),
            FOREIGN KEY(session_id) REFERENCES communication_sessions(id)
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_communication_student
        ON communication_results(student_id)
    """)

    conn.commit()
    conn.close()


# ==========================================
# USER REGISTRATION
# ==========================================

def register_user(name, email, password):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        name = name.strip()
        email = email.strip().lower()

        if not name or not email or not password:
            return False, "All fields are required."

        password_hash, salt = hash_password(password)

        cursor.execute("""
            INSERT INTO students
            (name, email, password_hash, salt)
            VALUES (?, ?, ?, ?)
        """, (name, email, password_hash, salt))

        conn.commit()

        return True, "Registration successful!"

    except sqlite3.IntegrityError:
        return False, "Email already registered."

    except Exception as e:
        return False, str(e)

    finally:
        conn.close()


# ==========================================
# USER LOGIN
# ==========================================

def login_user(email, password):
    conn = get_connection()
    cursor = conn.cursor()

    email = email.strip().lower()

    cursor.execute("""
        SELECT * FROM students
        WHERE email = ?
    """, (email,))

    user = cursor.fetchone()
    conn.close()

    if user is None:
        return None

    password_hash, _ = hash_password(
        password,
        user["salt"]
    )

    if secrets.compare_digest(
        password_hash,
        user["password_hash"]
    ):
        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }

    return None


# ==========================================
# SAVE MOCK TEST RESULT
# ==========================================

def save_mock_result(student_id, subject, correct, total):
    if total <= 0:
        return False

    percentage = (correct / total) * 100

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO mock_results (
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

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==========================================
# GET MOCK TEST HISTORY
# ==========================================

def get_mock_results(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM mock_results
        WHERE student_id = ?
        ORDER BY taken_at DESC
    """, (student_id,))

    results = [dict(row) for row in cursor.fetchall()]

    conn.close()
    return results


# ==========================================
# SAVE MOCK INTERVIEW RESULT
# ==========================================

def save_interview_result(student_id, subject, results):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        if isinstance(results, dict):
            score = float(results.get("score", 0))
            total_questions = int(results.get("total_questions", 0))
            percentage = float(
                results.get(
                    "percentage",
                    (score / total_questions * 100)
                    if total_questions else 0
                )
            )
        else:
            score = float(results.get("score", 0))
            total_questions = int(results.get("total_questions", 0))
            percentage = float(results.get("percentage", 0))

        details = json.dumps(results)

        cursor.execute("""
            INSERT INTO interview_results (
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
            score,
            total_questions,
            percentage,
            details
        ))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==========================================
# GET MOCK INTERVIEW HISTORY
# ==========================================

def get_interview_results(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM interview_results
        WHERE student_id = ?
        ORDER BY taken_at DESC
    """, (student_id,))

    results = [dict(row) for row in cursor.fetchall()]

    conn.close()
    return results


# ==========================================
# COMMUNICATION ANALYSER
# SECURE SESSION MANAGEMENT
# ==========================================

def create_communication_session(student_id, ttl_minutes=60):
    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=ttl_minutes)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO communication_sessions (
                token_hash,
                student_id,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            token_hash,
            student_id,
            now.isoformat(),
            expires.isoformat()
        ))

        conn.commit()
        return token

    finally:
        conn.close()


# ==========================================
# VALIDATE COMMUNICATION SESSION
# ==========================================

def get_communication_session(token):
    if not token:
        return None

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, student_id, expires_at, completed_at
        FROM communication_sessions
        WHERE token_hash = ?
    """, (token_hash,))

    session = cursor.fetchone()
    conn.close()

    if session is None:
        return None

    if session["completed_at"] is not None:
        return None

    expires = datetime.fromisoformat(
        session["expires_at"]
    )

    if datetime.now(timezone.utc) > expires:
        return None

    return {
        "session_id": session["id"],
        "student_id": session["student_id"]
    }


# ==========================================
# SAVE COMMUNICATION REPORT
# ==========================================

def save_communication_result(token, report):
    if not isinstance(report, dict):
        return False

    session = get_communication_session(token)

    if session is None:
        return False

    try:
        speaking = float(report["speaking_score"])
        reading = float(report["reading_score"])
        description = float(report["description_score"])
        overall = float(report["overall_score"])

        scores = [
            speaking,
            reading,
            description,
            overall
        ]

        if any(
            not 0 <= score <= 100
            for score in scores
        ):
            return False

    except (KeyError, TypeError, ValueError):
        return False

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT id
            FROM communication_sessions
            WHERE token_hash = ?
              AND student_id = ?
              AND completed_at IS NULL
              AND expires_at > ?
        """, (
            token_hash,
            session["student_id"],
            datetime.now(timezone.utc).isoformat()
        ))

        valid_session = cursor.fetchone()

        if valid_session is None:
            conn.rollback()
            return False

        cursor.execute("""
            INSERT INTO communication_results (
                student_id,
                session_id,
                speaking_score,
                reading_score,
                description_score,
                overall_score,
                report_json,
                taken_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["student_id"],
            session["session_id"],
            speaking,
            reading,
            description,
            overall,
            json.dumps(report),
            datetime.now(timezone.utc).isoformat()
        ))

        cursor.execute("""
            UPDATE communication_sessions
            SET completed_at = ?
            WHERE id = ?
        """, (
            datetime.now(timezone.utc).isoformat(),
            session["session_id"]
        ))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ==========================================
# GET COMMUNICATION TEST HISTORY
# ==========================================

def get_communication_results(student_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM communication_results
        WHERE student_id = ?
        ORDER BY taken_at DESC
    """, (student_id,))

    rows = cursor.fetchall()
    conn.close()

    results = []

    for row in rows:
        item = dict(row)
        item["report"] = json.loads(item["report_json"])
        results.append(item)

    return results


# ==========================================
# GET LATEST COMMUNICATION REPORT
# ==========================================

def get_latest_communication_result(student_id):
    results = get_communication_results(student_id)

    if results:
        return results[0]

    return None

def get_communication_result_by_token(token):
    if not token:
        return None

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT cr.*
            FROM communication_results cr
            JOIN communication_sessions cs
                ON cr.session_id = cs.id
            WHERE cs.token_hash = ?
              AND cs.completed_at IS NOT NULL
            LIMIT 1
        """, (token_hash,))

        row = cursor.fetchone()

        if row is None:
            return None

        result = dict(row)
        result["report"] = json.loads(result["report_json"])

        return result

    finally:
        conn.close()


# ==========================================
# INITIALIZE DATABASE
# ==========================================

init_db()
