
import json
import sys
import urllib.request
import urllib.parse
import urllib.error
import subprocess
import socket
import time
import random
import re
import streamlit as st
import pandas as pd
import joblib
import auth
import sqlite3
import interview
from pathlib import Path

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="AI Placement Assistant",
    page_icon="🎓",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model" / "placement_model.pkl"
DB_PATH = BASE_DIR / "students.db"

# Communication Analyzer
COMMUNICATION_APP = BASE_DIR / "communication" / "communication_app.py"
COMMUNICATION_PYTHON = (
    BASE_DIR / "communication" / ".venv" / "Scripts" / "python.exe"
)
COMMUNICATION_PORT = 8502

# LeetCode Analyzer
# Folder is INSIDE the Placement Predictor project.
LEETCODE_DIR = BASE_DIR / "LeetCode-Profile-Analysis"
LEETCODE_MAIN = LEETCODE_DIR / "main.py"
LEETCODE_PORT = 8000
LEETCODE_API_URL = f"http://127.0.0.1:{LEETCODE_PORT}"
LEETCODE_PYTHON = LEETCODE_DIR / ".venv" / "Scripts" / "python.exe"


# =========================================================
# SERVER HELPERS
# =========================================================

def server_running(port):
    try:
        with socket.create_connection(
            ("127.0.0.1", port),
            timeout=0.5
        ):
            return True
    except OSError:
        return False


def start_communication_server():

    process = st.session_state.get("communication_process")

    if process is not None and process.poll() is None:
        return True, "Communication Analyzer is already running."

    if server_running(COMMUNICATION_PORT):
        return True, "Communication Analyzer is already available."

    if not COMMUNICATION_PYTHON.exists():
        return False, f"Python environment not found: {COMMUNICATION_PYTHON}"

    if not COMMUNICATION_APP.exists():
        return False, f"Communication app not found: {COMMUNICATION_APP}"

    try:
        process = subprocess.Popen(
            [
                str(COMMUNICATION_PYTHON),
                "-m",
                "streamlit",
                "run",
                str(COMMUNICATION_APP),
                "--server.port",
                str(COMMUNICATION_PORT),
                "--server.address",
                "127.0.0.1",
                "--server.headless",
                "true"
            ],
            cwd=str(BASE_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(
                subprocess,
                "CREATE_NEW_PROCESS_GROUP",
                0
            )
        )

        st.session_state.communication_process = process

        for _ in range(40):
            if process.poll() is not None:
                return False, "Communication Analyzer stopped during startup."

            if server_running(COMMUNICATION_PORT):
                return True, "Communication Analyzer started successfully."

            time.sleep(0.5)

        return False, "Communication Analyzer did not start within 20 seconds."

    except Exception as error:
        return False, str(error)


def start_leetcode_server():

    process = st.session_state.get("leetcode_process")

    if process is not None and process.poll() is None:
        return True, "LeetCode Analyzer is already running."

    if not LEETCODE_DIR.exists():
        return False, f"LeetCode project folder not found: {LEETCODE_DIR}"

    if not LEETCODE_MAIN.exists():
        return False, f"LeetCode main.py not found: {LEETCODE_MAIN}"

    if not LEETCODE_PYTHON.exists():
        return False, (
            "LeetCode virtual environment Python not found: "
            f"{LEETCODE_PYTHON}"
        )

    # If port 8000 is already occupied, verify that it is our API.
    if server_running(LEETCODE_PORT):
        try:
            health_url = f"{LEETCODE_API_URL}/health"
            with urllib.request.urlopen(health_url, timeout=3) as response:
                health_data = json.loads(response.read().decode("utf-8"))

            if response.status == 200 and isinstance(health_data, dict):
                return True, "LeetCode Analyzer API is already available."

        except Exception:
            return False, (
                f"Port {LEETCODE_PORT} is already in use, but the "
                "LeetCode Analyzer health endpoint did not respond. "
                "Stop the other process using this port and try again."
            )

    try:
        process = subprocess.Popen(
            [
                str(LEETCODE_PYTHON),
                str(LEETCODE_MAIN),
                "--mode", "serve",
                "--host", "127.0.0.1",
                "--port", str(LEETCODE_PORT),
            ],
            cwd=str(LEETCODE_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

        st.session_state.leetcode_process = process

        health_url = f"{LEETCODE_API_URL}/health"

        for _ in range(60):
            if process.poll() is not None:
                return False, (
                    "LeetCode Analyzer stopped during startup. "
                    "Check its .venv dependencies, model files and "
                    "the startup command in its main.py."
                )

            try:
                with urllib.request.urlopen(health_url, timeout=2) as response:
                    health_data = json.loads(
                        response.read().decode("utf-8")
                    )

                if response.status == 200 and isinstance(health_data, dict):
                    return True, "LeetCode Analyzer started successfully."

            except Exception:
                pass

            time.sleep(0.5)

        return False, (
            "LeetCode Analyzer did not become healthy within 30 seconds. "
            "Check whether its model files and dependencies are installed."
        )

    except Exception as error:
        return False, f"Could not launch LeetCode Analyzer: {error}"


def analyze_leetcode_username(username):

    query = urllib.parse.urlencode({
        "username": username.strip()
    })

    url = f"{LEETCODE_API_URL}/predict?{query}"

    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json"}
    )

    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        if not isinstance(result, dict):
            raise ValueError("Invalid response from LeetCode API.")

        if result.get("error"):
            raise ValueError(result["error"])

        return result

    except urllib.error.HTTPError as error:
        try:
            message = error.read().decode("utf-8")
        except Exception:
            message = str(error)

        raise RuntimeError(
            f"LeetCode API returned HTTP {error.code}: {message}"
        )

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to LeetCode API: {error.reason}"
        )


def load_communication_report(token):
    """Load only the report saved for this login's communication session."""
    try:
        if not token:
            return None
        report = auth.get_communication_result_by_token(token)
        if not isinstance(report, dict):
            return None
        score = report.get("overall_score")
        if score is None:
            return None
        score = float(score)
        return score if 0 <= score <= 100 else None
    except (AttributeError, TypeError, ValueError, KeyError):
        return None
    except Exception:
        return None


def get_latest_leetcode_score():
    """Get the real score from the latest LeetCode Analyzer report."""
    result = st.session_state.get("leetcode_analysis")

    if not isinstance(result, dict):
        return None

    score = result.get("predicted_readiness_score")
    if score is None:
        return None

    try:
        score = float(score)
    except (TypeError, ValueError):
        return None

    return score if 0 <= score <= 100 else None


# =========================================================
# DATABASE: PROFILE AND LEETCODE HISTORY
# =========================================================

def init_profile_tables():

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS internship_details (
                student_id INTEGER PRIMARY KEY,
                company TEXT,
                role TEXT,
                duration_months INTEGER DEFAULT 0,
                description TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS student_projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                project_name TEXT NOT NULL,
                role TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS leetcode_profile_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                readiness_score REAL,
                readiness_level TEXT,
                result_json TEXT NOT NULL,
                analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        conn.commit()

    finally:
        conn.close()


def load_profile_details(student_id):

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        internship_data = conn.execute(
            "SELECT * FROM internship_details WHERE student_id = ?",
            (student_id,)
        ).fetchone()

        projects = conn.execute("""
            SELECT id, project_name, role, description
            FROM student_projects
            WHERE student_id = ?
            ORDER BY id
        """, (student_id,)).fetchall()

        return (
            dict(internship_data) if internship_data else None,
            [dict(row) for row in projects]
        )

    finally:
        conn.close()


def save_profile_details(student_id, internship_data, projects_data):

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN")

        conn.execute(
            "DELETE FROM internship_details WHERE student_id = ?",
            (student_id,)
        )

        conn.execute(
            "DELETE FROM student_projects WHERE student_id = ?",
            (student_id,)
        )

        if internship_data:
            conn.execute("""
                INSERT INTO internship_details
                (
                    student_id, company, role,
                    duration_months, description, updated_at
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                student_id,
                internship_data.get("company", "").strip(),
                internship_data.get("role", "").strip(),
                int(internship_data.get("duration_months", 0)),
                internship_data.get("description", "").strip()
            ))

        for project in projects_data:

            project_name = project.get("name", "").strip()

            if not project_name:
                continue

            conn.execute("""
                INSERT INTO student_projects
                (student_id, project_name, role, description)
                VALUES (?, ?, ?, ?)
            """, (
                student_id,
                project_name,
                project.get("role", "").strip(),
                project.get("description", "").strip()
            ))

        conn.commit()
        return True

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()


def save_leetcode_result(student_id, username, result):

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute("""
            INSERT INTO leetcode_profile_results
            (
                student_id,
                username,
                readiness_score,
                readiness_level,
                result_json
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            student_id,
            username,
            result.get("predicted_readiness_score"),
            result.get("predicted_readiness_level"),
            json.dumps(result, ensure_ascii=False)
        ))

        conn.commit()
        return True

    finally:
        conn.close()


def get_leetcode_history(student_id):

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        rows = conn.execute("""
            SELECT
                id,
                username,
                readiness_score,
                readiness_level,
                analyzed_at,
                result_json
            FROM leetcode_profile_results
            WHERE student_id = ?
            ORDER BY id DESC
        """, (student_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


init_profile_tables()


# =========================================================
# SESSION STATE
# =========================================================

defaults = {
    "student": None,
    "career_history": [],
    "mock_result": None,
    "mock_subject": None,
    "mock_saved": False,

    "interview_active": False,
    "interview_subject": None,
    "interview_index": 0,
    "interview_results": [],
    "interview_report": False,
    "interview_saved": False,
    "interview_questions": [],

    "profile_loaded_for": None,

    "github_url": "",

    "internship_enabled": False,
    "internship_company": "",
    "internship_role": "",
    "internship_months": 0,
    "internship_description": "",

    "student_projects": [],
    "next_project_id": 1,

    "communication_token": None,
    "communication_student_id": None,
    "communication_process": None,

    "leetcode_process": None,
    "leetcode_analysis": None,
    "leetcode_username": "",

    "chat_messages": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# LOGIN / REGISTRATION
# =========================================================

if st.session_state.student is None:

    st.title("🎓 AI Placement Assistant")
    st.subheader("Your journey from student to placed candidate")

    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:

        with st.form("login_form"):

            login_email = st.text_input("Email")

            login_password = st.text_input(
                "Password",
                type="password"
            )

            login_submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_submitted:

            if not login_email.strip() or not login_password:
                st.error("Please enter your email and password.")

            else:
                user = auth.login_user(
                    login_email,
                    login_password
                )

                if user:
                    st.session_state.student = user
                    st.session_state.career_history = []
                    # A fresh one-time communication session is created on every login.
                    try:
                        st.session_state.communication_token = auth.create_communication_session(user["id"])
                        st.session_state.communication_student_id = user["id"]
                    except Exception as error:
                        st.session_state.communication_token = None
                        st.error(f"Could not create Communication Analyzer session: {error}")
                    st.rerun()

                else:
                    st.error("Invalid email or password.")

    with register_tab:

        with st.form("register_form"):

            register_name = st.text_input("Full Name")
            register_email = st.text_input("Email Address")

            register_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register_submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if register_submitted:

            if register_password != confirm_password:
                st.error("Passwords do not match.")

            else:
                success, message = auth.register_user(
                    register_name,
                    register_email,
                    register_password
                )

                if success:
                    st.success(message)
                    st.info("You can now log in.")

                else:
                    st.error(message)

    st.stop()


student = st.session_state.student


# =========================================================
# NAVIGATION
# =========================================================

st.sidebar.title("🎓 Placement Assistant")

st.sidebar.write(
    f"Welcome, **{student['name']}**!"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Placement Predictor",
        "Skill Mock Test",
        "Mock Interview",
        "Career Chatbot",
        "My Progress"
    ]
)

if st.sidebar.button("Logout", use_container_width=True):

    for key, value in defaults.items():
        st.session_state[key] = value

    st.rerun()


# =========================================================
# HOME
# =========================================================

if page == "Home":

    st.title(f"Welcome back, {student['name']}! 👋")

    st.write(
        "Prepare smarter and improve your placement readiness."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Available Modules", "6")
    c2.metric("Learning Mode", "Active")
    c3.metric("Account", "Logged In")

    st.markdown("---")
    st.subheader("Explore Your Dashboard")

    left, right = st.columns(2)

    with left:

        st.markdown("### 🎯 Placement Predictor")
        st.write(
            "Estimate your placement outcome using academic "
            "performance and technical skills."
        )

        st.markdown("### 📝 Skill Mock Test")
        st.write(
            "Practice Java, Python, SQL, DSA and Aptitude."
        )

        st.markdown("### 🎤 Mock Interview")
        st.write(
            "Practice technical and HR interview questions "
            "and receive instant feedback."
        )

    with right:

        st.markdown("### 💬 Career Chatbot")
        st.write(
            "Get career guidance on resumes, interviews, "
            "programming and placements."
        )

        st.markdown("### 🧑‍💻 LeetCode Profile Analyzer")
        st.write(
            "Analyze your live LeetCode profile and identify "
            "your coding strengths and weaknesses."
        )

        st.markdown("### 📈 My Progress")
        st.write(
            "Track your mock test, interview, communication "
            "and LeetCode analysis history."
        )

    st.info(
        "Tip: Practice regularly, build projects and prepare "
        "for technical and HR interviews."
    )


# =========================================================
# PLACEMENT PREDICTOR
# =========================================================

elif page == "Placement Predictor":

    st.title("🎯 Placement Predictor")

    st.write(
        "Enter your academic and technical details."
    )

    # -----------------------------------------------------
    # COMMUNICATION ANALYZER
    # -----------------------------------------------------

    if (
        st.session_state.communication_student_id
        != student["id"]
    ):
        st.session_state.communication_token = None
        st.session_state.communication_student_id = student["id"]

    st.markdown("---")
    st.subheader("🎤 AI Communication Assessment")

    st.write(
        "Complete Speaking, Reading and Image Description tests. "
        "Your report will be saved to your student account."
    )

    if st.button(
        "🚀 Start Communication Analyser",
        use_container_width=True,
        disabled=not bool(st.session_state.communication_token)
    ):
        success, message = start_communication_server()
        if success:
            st.success(message)
        else:
            st.error(message)

    if st.session_state.communication_token:

        communication_url = (
            f"http://localhost:{COMMUNICATION_PORT}/"
            f"?token={st.session_state.communication_token}"
        )

        st.link_button(
            "🎤 Open AI Communication Analyser",
            communication_url,
            use_container_width=True
        )

        st.caption(
            "After completing your tests, click Save & Exit Test "
            "inside the Communication Analyser."
        )

    # -----------------------------------------------------
    # LOAD SAVED PROFILE
    # -----------------------------------------------------

    if st.session_state.profile_loaded_for != student["id"]:

        saved_internship, saved_projects = load_profile_details(
            student["id"]
        )

        if saved_internship:

            st.session_state.internship_enabled = True
            st.session_state.internship_company = (
                saved_internship.get("company") or ""
            )
            st.session_state.internship_role = (
                saved_internship.get("role") or ""
            )
            st.session_state.internship_months = int(
                saved_internship.get("duration_months") or 0
            )
            st.session_state.internship_description = (
                saved_internship.get("description") or ""
            )

        else:

            st.session_state.internship_enabled = False
            st.session_state.internship_company = ""
            st.session_state.internship_role = ""
            st.session_state.internship_months = 0
            st.session_state.internship_description = ""

        st.session_state.student_projects = [
            {
                "id": index + 1,
                "name": item.get("project_name", ""),
                "role": item.get("role", ""),
                "description": item.get("description", "")
            }
            for index, item in enumerate(saved_projects)
        ]

        st.session_state.next_project_id = (
            len(st.session_state.student_projects) + 1
        )

        st.session_state.profile_loaded_for = student["id"]

    # -----------------------------------------------------
    # GITHUB PROFILE
    # -----------------------------------------------------

    st.subheader("🐙 GitHub Profile")

    st.caption(
        "GitHub analyser is planned for a future update. "
        "For now, your URL will only be displayed."
    )

    github_url = st.text_input(
        "Enter your GitHub profile URL",
        placeholder="https://github.com/username",
        key="github_url"
    )

    if github_url.strip():

        st.info(
            f"GitHub profile URL (display only): {github_url.strip()}"
        )

        st.caption(
            "No repositories are fetched and this URL "
            "does not affect your placement prediction."
        )

    # -----------------------------------------------------
    # LEETCODE PROFILE ANALYZER
    # -----------------------------------------------------

    st.markdown("---")
    st.subheader("🧑‍💻 AI LeetCode Profile Analyzer")

    st.write(
        "Enter your LeetCode username to fetch your live profile "
        "and calculate your coding readiness using the trained ML models."
    )

    leetcode_username = st.text_input(
        "LeetCode Username or Profile URL",
        placeholder="e.g. lee215 or https://leetcode.com/u/username/",
        key="leetcode_username"
    )

    if st.button(
        "🚀 Analyze LeetCode Profile",
        use_container_width=True
    ):

        if not leetcode_username.strip():

            st.warning("Please enter your LeetCode username.")

        else:

            success, message = start_leetcode_server()

            if not success:

                st.error(message)

            else:

                try:

                    with st.spinner(
                        "Fetching live LeetCode profile and running ML analysis..."
                    ):

                        result = analyze_leetcode_username(
                            leetcode_username.strip()
                        )

                    save_leetcode_result(
                        student["id"],
                        result.get(
                            "username",
                            leetcode_username.strip()
                        ),
                        result
                    )

                    st.session_state.leetcode_analysis = result

                    st.success(
                        "LeetCode profile analyzed and saved successfully!"
                    )

                except Exception as error:

                    st.error(
                        f"LeetCode analysis failed: {error}"
                    )

    # Display latest result
    leetcode_result = st.session_state.get("leetcode_analysis")

    if leetcode_result:

        st.markdown("---")
        st.subheader("📊 LeetCode Analysis Report")

        stats = leetcode_result.get("profile_stats", {})

        c1, c2 = st.columns(2)

        c1.metric(
            "ML Readiness Score",
            f"{leetcode_result.get('predicted_readiness_score', 0)}/100"
        )

        c2.metric(
            "Readiness Level",
            leetcode_result.get(
                "predicted_readiness_level",
                "Not Available"
            )
        )

        st.markdown("### 📈 Profile Statistics")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Solved", stats.get("total_solved", 0))
        c2.metric("Easy", stats.get("easy_solved", 0))
        c3.metric("Medium", stats.get("medium_solved", 0))
        c4.metric("Hard", stats.get("hard_solved", 0))

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Contest Rating", stats.get("contest_rating", 0))
        c2.metric(
            "Acceptance Rate",
            f"{stats.get('acceptance_rate', 0)}%"
        )
        c3.metric(
            "Active Days (1Y)",
            stats.get("active_days_last_year", 0)
        )
        c4.metric(
            "Topics Covered",
            stats.get("topics_covered", 0)
        )

        st.markdown("---")
        st.subheader("⚠️ Your Weak Topics")

        weak_topics = leetcode_result.get("weak_topics", [])

        if weak_topics:
            for topic in weak_topics:
                if isinstance(topic, dict):
                    topic_label = (
                        topic.get("topic")
                        or topic.get("name")
                        or topic.get("tag")
                        or str(topic)
                    )
                else:
                    topic_label = str(topic)
                st.warning(topic_label)
        else:
            st.info("No weak topics identified.")

        st.markdown("---")
        st.subheader("💡 AI Recommendations")

        recommendations = leetcode_result.get("recommendations", [])

        if recommendations:
            for recommendation in recommendations:
                st.write(f"• {recommendation}")
        else:
            st.info("No recommendations available.")

        st.markdown("---")
        st.subheader("🎯 Recommended LeetCode Problems")

        recommended_problems = leetcode_result.get(
            "recommended_problems",
            []
        )

        if recommended_problems:

            for index, problem in enumerate(
                recommended_problems,
                start=1
            ):

                with st.expander(
                    f"{index}. {problem.get('title', 'Problem')} "
                    f"({problem.get('difficulty', 'Unknown')})"
                ):

                    st.write(
                        "Topics:",
                        ", ".join(problem.get("topic_tags", []))
                    )

                    st.write(
                        "Acceptance Rate:",
                        f"{problem.get('acceptance_rate', 0):.2f}%"
                    )

                    problem_url = problem.get("url")

                    if problem_url:
                        st.markdown(
                            f"[Solve on LeetCode]({problem_url})"
                        )

        else:
            st.info("No recommended problems available.")

        with st.expander("View complete ML analysis response"):
            st.json(leetcode_result)

    # -----------------------------------------------------
    # INTERNSHIP DETAILS
    # -----------------------------------------------------

    st.markdown("---")
    st.subheader("💼 Internship Details")

    st.checkbox(
        "I have completed / am doing an internship",
        key="internship_enabled"
    )

    if st.session_state.internship_enabled:

        internship_col1, internship_col2 = st.columns(2)

        with internship_col1:

            st.text_input(
                "Company / Organization",
                key="internship_company"
            )

            st.text_input(
                "Your Internship Role",
                key="internship_role"
            )

        with internship_col2:

            st.number_input(
                "Internship Duration (months)",
                min_value=0,
                max_value=60,
                step=1,
                key="internship_months"
            )

        st.text_area(
            "Describe your internship work",
            key="internship_description",
            height=130,
            placeholder=(
                "Explain where you worked, your responsibilities, "
                "technologies used, tasks completed and what you learned..."
            )
        )

    else:

        st.caption(
            "Select the checkbox above to add your internship details."
        )

    # -----------------------------------------------------
    # PROJECT DETAILS
    # -----------------------------------------------------

    st.markdown("---")
    st.subheader("🚀 Projects")

    st.caption(
        "Add each project separately and describe your own contribution."
    )

    if st.button("➕ Add Project", key="add_student_project"):

        st.session_state.student_projects.append({
            "id": st.session_state.next_project_id,
            "name": "",
            "role": "",
            "description": ""
        })

        st.session_state.next_project_id += 1
        st.rerun()

    projects_to_remove = []

    for project_number, project in enumerate(
        st.session_state.student_projects,
        start=1
    ):

        project_id = project["id"]

        with st.expander(
            f"Project {project_number}: "
            f"{project.get('name') or 'Add project details'}",
            expanded=True
        ):

            project["name"] = st.text_input(
                "Project Name",
                value=project.get("name", ""),
                key=f"project_name_{project_id}"
            )

            project["role"] = st.text_input(
                "Your Role in this Project",
                value=project.get("role", ""),
                key=f"project_role_{project_id}",
                placeholder="e.g. Backend Developer / ML Developer"
            )

            project["description"] = st.text_area(
                "Describe your contribution",
                value=project.get("description", ""),
                key=f"project_description_{project_id}",
                height=120,
                placeholder=(
                    "Explain what the project does, what you personally "
                    "developed, technologies used and your contribution..."
                )
            )

            if st.button(
                "Remove this project",
                key=f"remove_project_{project_id}"
            ):
                projects_to_remove.append(project_id)

    if projects_to_remove:

        st.session_state.student_projects = [
            project
            for project in st.session_state.student_projects
            if project["id"] not in projects_to_remove
        ]

        st.rerun()

    if st.button(
        "💾 Save Internship & Project Details",
        use_container_width=True
    ):

        internship_data = None

        if st.session_state.internship_enabled:

            internship_data = {
                "company": st.session_state.internship_company,
                "role": st.session_state.internship_role,
                "duration_months": st.session_state.internship_months,
                "description": st.session_state.internship_description
            }

        try:

            save_profile_details(
                student["id"],
                internship_data,
                st.session_state.student_projects
            )

            st.success(
                "Your internship and project details "
                "have been saved to your account."
            )

        except Exception as error:

            st.error(
                f"Unable to save profile details: {error}"
            )

    # -----------------------------------------------------
    # ACADEMIC AND TECHNICAL PREDICTOR
    # -----------------------------------------------------

    st.markdown("---")
    st.subheader("🎓 Academic & Technical Details")

    if not MODEL_PATH.exists():

        st.error(f"Model file not found: {MODEL_PATH}")
        st.info("Run train.py to train and save your placement model.")
        st.stop()

    try:
        model = joblib.load(MODEL_PATH)

    except Exception as error:

        st.error(f"Unable to load model: {error}")
        st.stop()

    st.info(
        "Enter your details below. All 10 inputs are used by the "
        "trained placement prediction model."
    )

    # Scores are fetched from analyzer reports; students cannot type them.
    communication_score_live = load_communication_report(st.session_state.communication_token)
    coding_score_live = get_latest_leetcode_score()

    score_col1, score_col2 = st.columns(2)
    with score_col1:
        if communication_score_live is None:
            st.warning(
                "Communication report not found. Complete the Communication "
                "Analyzer first; its score will appear here automatically."
            )
        else:
            st.metric(
                "Communication Analyzer Score",
                f"{communication_score_live:.1f}/100"
            )

    with score_col2:
        if coding_score_live is None:
            st.warning(
                "LeetCode report not found. Analyze your LeetCode profile "
                "first; its score will appear here automatically."
            )
        else:
            st.metric(
                "LeetCode / Coding Analyzer Score",
                f"{coding_score_live:.1f}/100"
            )

    with st.form("predictor_form"):

        c1, c2 = st.columns(2)

        with c1:

            cgpa = st.number_input(
                "CGPA (out of 10)",
                min_value=0.0,
                max_value=10.0,
                value=7.0,
                step=0.1
            )

            internships = st.number_input(
                "Number of Internships",
                min_value=0,
                max_value=20,
                value=1
            )

            projects = st.number_input(
                "Number of Projects",
                min_value=0,
                max_value=50,
                value=2
            )

            workshops = st.number_input(
                "Workshops / Certifications",
                min_value=0,
                max_value=50,
                value=1
            )

            aptitude = st.number_input(
                "Aptitude Test Score (0-100)",
                min_value=0,
                max_value=100,
                value=70
            )

        with c2:

            soft_skills = st.number_input(
                "Soft Skills Rating (0-5)",
                min_value=0.0,
                max_value=5.0,
                value=3.5,
                step=0.1
            )

            extracurricular = st.selectbox(
                "Extracurricular Activities",
                ["No", "Yes"]
            )

            placement_training = st.selectbox(
                "Placement Training",
                ["No", "Yes"]
            )

            ssc = st.number_input(
                "SSC / 10th Marks (%)",
                min_value=0.0,
                max_value=100.0,
                value=75.0,
                step=0.5
            )

            hsc = st.number_input(
                "HSC / 12th Marks (%)",
                min_value=0.0,
                max_value=100.0,
                value=75.0,
                step=0.5
            )

            logical_reasoning_live = st.slider(
                "Logical Reasoning Score (0-100)",
                min_value=0, max_value=100, value=60, step=1
            )
            mock_interview_live = st.slider(
                "Mock Interview Score (0-100)",
                min_value=0, max_value=100, value=60, step=1
            )
            attendance_live = st.slider(
                "Attendance Percentage",
                min_value=0, max_value=100, value=80, step=1
            )
            backlogs_live = st.number_input(
                "Number of Active / Previous Backlogs",
                min_value=0, max_value=20, value=0, step=1
            )
            extracurricular_score_live = st.slider(
                "Extracurricular Score (0-100)",
                min_value=0, max_value=100, value=60, step=1
            )

        predict_submitted = st.form_submit_button(
            "🚀 Predict Placement",
            use_container_width=True
        )

    if predict_submitted:

        if communication_score_live is None or coding_score_live is None:
            st.error(
                "Prediction is not available yet. Complete both the "
                "Communication Analyzer and LeetCode Analyzer first. "
                "Their latest report scores will be fetched automatically."
            )
            st.stop()

        input_data = pd.DataFrame([{
            "cgpa": cgpa,
            "internships_count": internships,
            "projects_count": projects,
            "certifications_count": workshops,
            "coding_skill_score": coding_score_live,
            "aptitude_score": aptitude,
            "communication_skill_score": communication_score_live,
            "logical_reasoning_score": logical_reasoning_live,
            "mock_interview_score": mock_interview_live,
            "attendance_percentage": attendance_live,
            "backlogs": backlogs_live,
            "extracurricular_score": extracurricular_score_live
        }])

        try:
            probabilities = model.predict_proba(input_data)[0]
            placed_probability = float(probabilities[1] * 100)
            predicted_label = int(model.predict(input_data)[0])

            st.markdown("---")
            st.subheader("📊 Your Placement Prediction")
            st.metric("ML Estimated Placement Probability", f"{placed_probability:.2f}%")
            st.progress(max(0.0, min(1.0, placed_probability / 100.0)))

            if predicted_label == 1:
                st.success("🎉 Model Prediction: Placed")
            else:
                st.warning("Model Prediction: Not Placed")

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Communication Score", f"{communication_score_live:.1f}/100")
            with col2:
                st.metric("Coding Score", f"{coding_score_live:.1f}/100")

            st.caption(
                "This prediction comes from one supervised ML model trained "
                "using academic, coding, communication and other student-skill "
                "features. It is an estimate, not a guarantee of employment."
            )

        except Exception as error:
            st.error(f"Prediction failed: {error}")


# =========================================================
# SKILL MOCK TEST
# =========================================================

elif page == "Skill Mock Test":

    st.title("📝 Skill Mock Test")
    st.write("Test your technical and aptitude skills.")

    questions = {

        "Java": [
            {
                "question": "Which keyword is used to inherit a class in Java?",
                "options": ["implements", "extends", "inherits", "super"],
                "answer": "extends",
                "explanation": "The extends keyword is used for class inheritance."
            },
            {
                "question": "Which method is the entry point of a Java application?",
                "options": ["start()", "run()", "main()", "init()"],
                "answer": "main()",
                "explanation": "Java applications commonly begin execution in main()."
            },
            {
                "question": "Which type stores true or false?",
                "options": ["int", "char", "boolean", "String"],
                "answer": "boolean",
                "explanation": "The boolean type stores true or false."
            }
        ],

        "Python": [
            {
                "question": "Which symbol starts a comment in Python?",
                "options": ["//", "#", "/*", "--"],
                "answer": "#",
                "explanation": "A single-line Python comment begins with #."
            },
            {
                "question": "Which type stores key-value pairs?",
                "options": ["list", "tuple", "dict", "set"],
                "answer": "dict",
                "explanation": "A dictionary stores key-value pairs."
            },
            {
                "question": "Which keyword defines a function?",
                "options": ["function", "define", "def", "fun"],
                "answer": "def",
                "explanation": "Python functions are defined using def."
            }
        ],

        "SQL": [
            {
                "question": "Which command retrieves data from a table?",
                "options": ["GET", "SELECT", "OPEN", "FETCH ALL"],
                "answer": "SELECT",
                "explanation": "SELECT retrieves rows and columns from tables."
            },
            {
                "question": "Which clause filters rows?",
                "options": ["ORDER BY", "GROUP BY", "WHERE", "JOIN"],
                "answer": "WHERE",
                "explanation": "WHERE filters rows according to a condition."
            },
            {
                "question": "Which function counts rows?",
                "options": ["SUM()", "COUNT()", "TOTAL()", "NUMBER()"],
                "answer": "COUNT()",
                "explanation": "COUNT() returns a count of rows or non-null values."
            }
        ],

        "DSA": [
            {
                "question": "What is the time complexity of binary search?",
                "options": ["O(n)", "O(log n)", "O(n²)", "O(1) always"],
                "answer": "O(log n)",
                "explanation": "Binary search halves the search range each step."
            },
            {
                "question": "Which data structure follows FIFO?",
                "options": ["Stack", "Queue", "Tree", "Graph"],
                "answer": "Queue",
                "explanation": "FIFO means First In, First Out."
            },
            {
                "question": "Which data structure follows LIFO?",
                "options": ["Queue", "Stack", "Array only", "Graph"],
                "answer": "Stack",
                "explanation": "LIFO means Last In, First Out."
            }
        ],

        "Aptitude": [
            {
                "question": "What is 20% of 150?",
                "options": ["15", "20", "30", "35"],
                "answer": "30",
                "explanation": "20% of 150 is 0.20 × 150 = 30."
            },
            {
                "question": "If a car travels 60 km in 2 hours, what is its average speed?",
                "options": ["20 km/h", "30 km/h", "40 km/h", "60 km/h"],
                "answer": "30 km/h",
                "explanation": "Average speed = distance divided by time."
            },
            {
                "question": "What is the next number: 2, 4, 8, 16, ...?",
                "options": ["18", "24", "30", "32"],
                "answer": "32",
                "explanation": "Each number is multiplied by 2."
            }
        ]
    }

    subject = st.selectbox(
        "Choose Subject",
        list(questions.keys())
    )

    if st.session_state.mock_subject != subject:

        st.session_state.mock_subject = subject
        st.session_state.mock_result = None
        st.session_state.mock_saved = False

    selected_questions = questions[subject]

    with st.form(f"mock_form_{subject}"):

        answers = []

        for i, question in enumerate(selected_questions):

            st.markdown(
                f"**Q{i + 1}. {question['question']}**"
            )

            answer = st.radio(
                f"Select answer for question {i + 1}",
                question["options"],
                index=None,
                key=f"answer_{subject}_{i}",
                label_visibility="collapsed"
            )

            answers.append(answer)

        submitted = st.form_submit_button(
            "Submit Test",
            use_container_width=True
        )

    if submitted:

        if any(answer is None for answer in answers):

            st.warning("Please answer all questions before submitting.")

        else:

            correct = sum(
                1
                for i, question in enumerate(selected_questions)
                if answers[i] == question["answer"]
            )

            total = len(selected_questions)

            percentage = round(
                correct / total * 100,
                2
            )

            st.session_state.mock_result = {
                "subject": subject,
                "correct": correct,
                "total": total,
                "percentage": percentage,
                "answers": answers
            }

            if not st.session_state.mock_saved:

                try:

                    st.session_state.mock_saved = bool(
                        auth.save_mock_result(
                            student["id"],
                            subject,
                            correct,
                            total
                        )
                    )

                except Exception as error:

                    st.error(
                        f"Unable to save result: {error}"
                    )

    result = st.session_state.mock_result

    if result and result["subject"] == subject:

        st.markdown("---")
        st.subheader("Your Test Result")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Correct Answers",
            f"{result['correct']}/{result['total']}"
        )

        c2.metric(
            "Score",
            f"{result['percentage']}%"
        )

        performance = (
            "Excellent"
            if result["percentage"] >= 80
            else "Good"
            if result["percentage"] >= 50
            else "Needs Practice"
        )

        c3.metric("Performance", performance)

        if st.session_state.mock_saved:
            st.success("Your result has been saved.")

        st.subheader("Answer Review")

        for i, question in enumerate(selected_questions):

            if result["answers"][i] == question["answer"]:

                st.success(
                    f"Q{i + 1}: Correct — {question['answer']}"
                )

            else:

                st.error(
                    f"Q{i + 1}: Correct answer: {question['answer']}"
                )

            st.caption(question["explanation"])

        if st.button("Try Another Attempt"):

            st.session_state.mock_result = None
            st.session_state.mock_saved = False
            st.rerun()


# =========================================================
# MOCK INTERVIEW
# =========================================================

elif page == "Mock Interview":

    st.title("🎤 AI Mock Interview")

    st.write(
        "Practice technical and HR interview questions "
        "and evaluate your preparation."
    )

    interview_questions = {

        "HR Interview": [
            {
                "question": "Tell me about yourself.",
                "keywords": ["education", "skills", "projects", "goal"]
            },
            {
                "question": "What are your strengths?",
                "keywords": ["strength", "communication", "learning", "teamwork"]
            },
            {
                "question": "Why should we hire you?",
                "keywords": ["skills", "value", "contribution", "company"]
            },
            {
                "question": "Where do you see yourself in five years?",
                "keywords": ["career", "growth", "experience", "goals"]
            },
            {
                "question": "How do you handle challenges?",
                "keywords": ["problem", "solution", "learning", "approach"]
            }
        ],

        "Technical Interview": [
            {
                "question": "Explain Object Oriented Programming.",
                "keywords": ["class", "object", "inheritance", "polymorphism"]
            },
            {
                "question": "What is the difference between a list and a tuple in Python?",
                "keywords": ["mutable", "immutable", "list", "tuple"]
            },
            {
                "question": "What is the difference between SQL and NoSQL?",
                "keywords": ["relational", "database", "schema", "document"]
            },
            {
                "question": "Explain time complexity.",
                "keywords": ["algorithm", "input", "complexity", "runtime"]
            },
            {
                "question": "What is inheritance in Java?",
                "keywords": ["class", "parent", "child", "extends"]
            }
        ]
    }

    category = st.selectbox(
        "Select Interview Category",
        list(interview_questions.keys())
    )

    if st.button("Start New Interview"):

        selected = random.sample(
            interview_questions[category],
            k=len(interview_questions[category])
        )

        st.session_state.interview_questions = selected
        st.session_state.interview_subject = category
        st.session_state.interview_results = []
        st.session_state.interview_index = 0
        st.session_state.interview_active = True
        st.session_state.interview_report = False
        st.session_state.interview_saved = False

        st.rerun()

    if st.session_state.interview_active:

        questions = st.session_state.get(
            "interview_questions",
            []
        )

        index = st.session_state.interview_index

        if index < len(questions):

            question = questions[index]

            st.progress(
                (index + 1) / len(questions)
            )

            st.caption(
                f"Question {index + 1} of {len(questions)}"
            )

            st.subheader(question["question"])

            answer = st.text_area(
                "Write your answer",
                height=180,
                key=f"interview_answer_{index}"
            )

            if st.button(
                "Submit Answer",
                key=f"submit_interview_{index}"
            ):

                if not answer.strip():

                    st.warning("Please enter an answer.")

                else:

                    words = re.findall(
                        r"\b\w+\b",
                        answer.lower()
                    )

                    keywords = question["keywords"]

                    matched = [
                        keyword
                        for keyword in keywords
                        if keyword.lower() in answer.lower()
                    ]

                    keyword_score = (
                        len(matched) / len(keywords) * 100
                    )

                    length_score = min(
                        len(words) / 50 * 100,
                        100
                    )

                    score = round(
                        keyword_score * 0.7
                        + length_score * 0.3,
                        2
                    )

                    feedback = {
                        "question": question["question"],
                        "answer": answer,
                        "score": score,
                        "matched_keywords": matched,
                        "missing_keywords": [
                            k for k in keywords if k not in matched
                        ],
                        "word_count": len(words)
                    }

                    st.session_state.interview_results.append(
                        feedback
                    )

                    st.session_state.interview_index += 1
                    st.rerun()

        else:

            st.session_state.interview_active = False
            st.session_state.interview_report = True
            st.rerun()

    if st.session_state.interview_report:

        results = st.session_state.interview_results

        if results:

            average_score = round(
                sum(item["score"] for item in results)
                / len(results),
                2
            )

            st.success("Interview completed!")

            st.metric(
                "Overall Interview Score",
                f"{average_score}/100"
            )

            st.subheader("Interview Feedback")

            for index, item in enumerate(results):

                with st.expander(
                    f"Question {index + 1}: {item['question']}"
                ):

                    st.write("**Your Answer:**")
                    st.write(item["answer"])

                    st.metric(
                        "Answer Score",
                        f"{item['score']}/100"
                    )

                    st.write(
                        "Matched keywords:",
                        ", ".join(item["matched_keywords"])
                        or "None"
                    )

                    st.write(
                        "Keywords to improve:",
                        ", ".join(item["missing_keywords"])
                        or "No missing keywords"
                    )

            if not st.session_state.interview_saved:

                if st.button("Save Interview Result"):

                    try:

                        saved = auth.save_interview_result(
                            student["id"],
                            {
                                "category": st.session_state.interview_subject,
                                "score": average_score,
                                "results": results
                            }
                        )

                        if saved is not False:

                            st.session_state.interview_saved = True

                            st.success(
                                "Interview result saved successfully."
                            )

                    except Exception as error:

                        st.error(
                            f"Unable to save interview result: {error}"
                        )

            else:

                st.success("Interview result already saved.")

            if st.button("Start Another Interview"):

                st.session_state.interview_active = False
                st.session_state.interview_report = False
                st.session_state.interview_results = []
                st.session_state.interview_index = 0
                st.session_state.interview_saved = False

                st.rerun()


# =========================================================
# CAREER CHATBOT
# =========================================================

elif page == "Career Chatbot":

    st.title("💬 AI Career Assistant")

    st.write(
        "Ask questions about placements, resumes, "
        "programming, interviews and career preparation."
    )

    for message in st.session_state.chat_messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_question = st.chat_input(
        "Ask your career-related question..."
    )

    if user_question:

        st.session_state.chat_messages.append({
            "role": "user",
            "content": user_question
        })

        question = user_question.lower()

        if any(word in question for word in [
            "resume", "cv", "curriculum"
        ]):

            response = """
### Resume Improvement Tips

1. Keep your resume concise, preferably one page for freshers.
2. Add your education and academic achievements.
3. Include technical skills relevant to your target role.
4. Describe projects with your personal contribution.
5. Mention internships and measurable achievements.
6. Include GitHub and LinkedIn links if relevant.

**Tip:** Use action-oriented descriptions instead of simply listing technologies.
"""

        elif any(word in question for word in [
            "interview", "hr", "technical round"
        ]):

            response = """
### Interview Preparation

1. Prepare your self-introduction.
2. Revise OOPs, DBMS, SQL and DSA.
3. Understand every project on your resume.
4. Practice explaining your decisions and challenges.
5. Prepare examples of teamwork and problem-solving.

**Tip:** Practice speaking your answers aloud.
"""

        elif any(word in question for word in [
            "python", "java", "programming", "coding", "dsa"
        ]):

            response = """
### Programming Preparation

Focus on:

- Variables, loops and functions
- Object-oriented programming
- Arrays and strings
- Searching and sorting
- Recursion and basic dynamic programming
- Problem-solving practice

Build small projects and explain your code without looking at notes.
"""

        elif any(word in question for word in [
            "placement", "placed", "job", "company"
        ]):

            response = """
### Placement Preparation

A strong placement preparation strategy includes:

1. Maintain good academic performance.
2. Build practical projects.
3. Practice coding problems regularly.
4. Improve communication skills.
5. Prepare aptitude and reasoning.
6. Research companies and their eligibility criteria.
7. Practice mock interviews.

Remember that placement predictions are estimates, not guarantees.
"""

        elif any(word in question for word in [
            "project", "portfolio", "github"
        ]):

            response = """
### Project Building Advice

Choose projects that solve real problems.

For each project, explain:

- Problem statement
- Technologies used
- Your personal contribution
- Dataset or input used
- Model or application architecture
- Evaluation and results
- Future improvements

Keep your GitHub repository organised with a README.
"""

        elif any(word in question for word in [
            "communication", "english", "speaking"
        ]):

            response = """
### Communication Improvement

1. Speak English for 10–15 minutes daily.
2. Read a short paragraph aloud.
3. Describe everyday situations.
4. Record yourself and review your fluency.
5. Practice explaining technical projects simply.

You can also use the AI Communication Analyser in this application.
"""

        elif any(word in question for word in [
            "leetcode", "coding profile", "leetcode profile"
        ]):

            response = """
### LeetCode Profile Preparation

Use the AI LeetCode Profile Analyzer in the Placement Predictor section.

It can help you review:

- Easy, Medium and Hard problems solved
- Contest rating and activity
- ML-based coding readiness
- Weak DSA topics
- Recommended practice problems
"""

        else:

            response = """
I can help you with:

- Resume preparation
- Placement preparation
- Java and Python
- DSA and SQL
- Technical and HR interviews
- Project development
- Communication skills
- LeetCode preparation

Please ask a more specific career-related question so I can guide you better.
"""

        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": response
        })

        st.rerun()

    if st.button("Clear Chat History"):

        st.session_state.chat_messages = []
        st.rerun()


# =========================================================
# MY PROGRESS
# =========================================================

elif page == "My Progress":

    st.title("📈 My Progress Dashboard")

    st.write(
        "Review your mock test, interview, communication "
        "and LeetCode analysis performance."
    )

    # -----------------------------------------------------
    # MOCK TEST HISTORY
    # -----------------------------------------------------

    st.subheader("📝 Mock Test History")

    try:

        mock_results = auth.get_mock_results(student["id"])

        if mock_results:

            mock_df = pd.DataFrame(mock_results)

            st.dataframe(
                mock_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No mock test results found yet.")

    except Exception as error:

        st.error(
            f"Could not load mock test history: {error}"
        )

    st.markdown("---")

    # -----------------------------------------------------
    # INTERVIEW HISTORY
    # -----------------------------------------------------

    st.subheader("🎤 Interview History")

    try:

        interview_results = auth.get_interview_results(
            student["id"]
        )

        if interview_results:

            interview_df = pd.DataFrame(interview_results)

            st.dataframe(
                interview_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No interview results found yet.")

    except Exception as error:

        st.error(
            f"Could not load interview history: {error}"
        )

    st.markdown("---")

    # -----------------------------------------------------
    # COMMUNICATION HISTORY
    # -----------------------------------------------------

    st.subheader("🎤 Communication Assessment History")

    try:

        communication_results = auth.get_communication_results(
            student["id"]
        )

        if communication_results:

            communication_df = pd.DataFrame(
                communication_results
            )

            st.dataframe(
                communication_df,
                use_container_width=True,
                hide_index=True
            )

            latest = auth.get_latest_communication_result(
                student["id"]
            )

            if latest:

                st.subheader("Latest Communication Report")

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Speaking",
                    latest["speaking_score"]
                )

                col2.metric(
                    "Reading",
                    latest["reading_score"]
                )

                col3.metric(
                    "Description",
                    latest["description_score"]
                )

                col4.metric(
                    "Overall",
                    latest["overall_score"]
                )

        else:

            st.info(
                "No communication assessment has been saved yet."
            )

    except Exception as error:

        st.error(
            f"Could not load communication history: {error}"
        )

    st.markdown("---")

    # -----------------------------------------------------
    # LEETCODE ANALYSIS HISTORY
    # -----------------------------------------------------

    st.subheader("🧑‍💻 LeetCode Analysis History")

    try:

        leetcode_history = get_leetcode_history(student["id"])

        if leetcode_history:

            history_data = []

            for item in leetcode_history:

                history_data.append({
                    "Username": item["username"],
                    "Readiness Score": item["readiness_score"],
                    "Readiness Level": item["readiness_level"],
                    "Analyzed At": item["analyzed_at"]
                })

            leetcode_df = pd.DataFrame(history_data)

            st.dataframe(
                leetcode_df,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Previous LeetCode Reports")

            for index, item in enumerate(
                leetcode_history,
                start=1
            ):

                with st.expander(
                    f"{index}. {item['username']} - "
                    f"{item['readiness_level']}"
                ):

                    try:

                        report = json.loads(item["result_json"])

                        st.metric(
                            "Readiness Score",
                            f"{item['readiness_score']}/100"
                        )

                        stats = report.get("profile_stats", {})

                        c1, c2, c3, c4 = st.columns(4)

                        c1.metric(
                            "Total Solved",
                            stats.get("total_solved", 0)
                        )

                        c2.metric(
                            "Easy",
                            stats.get("easy_solved", 0)
                        )

                        c3.metric(
                            "Medium",
                            stats.get("medium_solved", 0)
                        )

                        c4.metric(
                            "Hard",
                            stats.get("hard_solved", 0)
                        )

                        st.write("**Weak Topics:**")

                        weak_topics = report.get("weak_topics", [])

                        if weak_topics:
                            for topic in weak_topics:
                                if isinstance(topic, dict):
                                    topic_label = (
                                        topic.get("topic")
                                        or topic.get("name")
                                        or topic.get("tag")
                                        or str(topic)
                                    )
                                else:
                                    topic_label = str(topic)
                                st.write(f"• {topic_label}")
                        else:
                            st.write("No weak topics identified.")

                        st.write("**Recommendations:**")

                        recommendations = report.get(
                            "recommendations",
                            []
                        )

                        if recommendations:
                            for recommendation in recommendations:
                                st.write(f"• {recommendation}")
                        else:
                            st.write("No recommendations available.")

                        problems = report.get(
                            "recommended_problems",
                            []
                        )

                        if problems:

                            st.write("**Recommended Problems:**")

                            for problem in problems:

                                problem_url = problem.get("url")

                                if problem_url:
                                    st.markdown(
                                        f"- [{problem.get('title', 'Problem')}]"
                                        f"({problem_url}) "
                                        f"({problem.get('difficulty', 'Unknown')})"
                                    )

                    except (json.JSONDecodeError, TypeError):

                        st.warning(
                            "Could not read this saved analysis report."
                        )

        else:

            st.info(
                "No LeetCode analysis history found yet. "
                "Analyze your profile from the Placement Predictor section."
            )

    except Exception as error:

        st.error(
            f"Could not load LeetCode history: {error}"
        )

    st.markdown("---")

    st.info(
        "Keep practicing and completing assessments "
        "to track your placement preparation."
    )
