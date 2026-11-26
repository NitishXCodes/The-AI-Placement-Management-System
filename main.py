
import streamlit as st
import pandas as pd
import joblib
import auth
import interview
from pathlib import Path

st.set_page_config(page_title="AI Placement Assistant", page_icon="🎓", layout="wide")
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model" / "placement_model.pkl"

# ---------------- SESSION STATE ----------------
defaults = {
    "student": None, "career_history": [], "mock_result": None,
    "mock_subject": None, "mock_saved": False,
    "interview_active": False, "interview_subject": None,
    "interview_index": 0, "interview_results": [],
    "interview_report": False, "interview_saved": False
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------------- LOGIN / REGISTRATION ----------------
if st.session_state.student is None:
    st.title("🎓 AI Placement Assistant")
    st.subheader("Your journey from student to placed candidate")
    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        with st.form("login_form"):
            login_email = st.text_input("Email")
            login_password = st.text_input("Password", type="password")
            login_submitted = st.form_submit_button("Login", use_container_width=True)
        if login_submitted:
            if not login_email.strip() or not login_password:
                st.error("Please enter your email and password.")
            else:
                user = auth.login_user(login_email, login_password)
                if user:
                    st.session_state.student = user
                    st.session_state.career_history = []
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

    with register_tab:
        with st.form("register_form"):
            register_name = st.text_input("Full Name")
            register_email = st.text_input("Email Address")
            register_password = st.text_input("Create Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            register_submitted = st.form_submit_button("Create Account", use_container_width=True)
        if register_submitted:
            if register_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                success, message = auth.register_user(register_name, register_email, register_password)
                if success:
                    st.success(message)
                    st.info("You can now log in.")
                else:
                    st.error(message)
    st.stop()

student = st.session_state.student

# ---------------- NAVIGATION ----------------
st.sidebar.title("🎓 Placement Assistant")
st.sidebar.write(f"Welcome, **{student['name']}**!")
page = st.sidebar.radio("Navigation", [
    "Home", "Placement Predictor", "Skill Mock Test",
    "Mock Interview", "Career Chatbot", "My Progress"
])

if st.sidebar.button("Logout", use_container_width=True):
    for key, value in defaults.items():
        st.session_state[key] = value
    st.rerun()

# ---------------- HOME ----------------
if page == "Home":
    st.title(f"Welcome back, {student['name']}! 👋")
    st.write("Prepare smarter and improve your placement readiness.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Available Modules", "5")
    c2.metric("Learning Mode", "Active")
    c3.metric("Account", "Logged In")
    st.markdown("---")
    st.subheader("Explore Your Dashboard")
    left, right = st.columns(2)
    with left:
        st.markdown("### 🎯 Placement Predictor")
        st.write("Estimate your placement outcome using academic performance and technical skills.")
        st.markdown("### 📝 Skill Mock Test")
        st.write("Practice Java, Python, SQL, DSA and Aptitude.")
        st.markdown("### 🎤 Mock Interview")
        st.write("Practice technical and HR interview questions and receive instant feedback.")
    with right:
        st.markdown("### 💬 Career Chatbot")
        st.write("Get career guidance on resumes, interviews, programming and placements.")
        st.markdown("### 📈 My Progress")
        st.write("Track mock test and interview scores and review your performance.")
    st.info("Tip: Practice regularly, build projects and prepare for technical and HR interviews.")

# ---------------- PLACEMENT PREDICTOR ----------------
elif page == "Placement Predictor":
    st.title("🎯 Placement Predictor")
    st.write("Enter your academic and technical details.")
    if not MODEL_PATH.exists():
        st.error(f"Model file not found: {MODEL_PATH}")
        st.info("Run train.py to train and save your placement model.")
        st.stop()
    try:
        model = joblib.load(MODEL_PATH)
    except Exception as error:
        st.error(f"Unable to load model: {error}")
        st.stop()

    with st.form("predictor_form"):
        c1, c2 = st.columns(2)
        with c1:
            cgpa = st.number_input("CGPA (out of 10)", 0.0, 10.0, 7.0)
            tenth = st.number_input("10th Percentage", 0.0, 100.0, 75.0)
            twelfth = st.number_input("12th Percentage", 0.0, 100.0, 75.0)
            internships = st.number_input("Number of Internships", 0, 20, 1)
        with c2:
            projects = st.number_input("Number of Projects", 0, 50, 2)
            coding_score = st.number_input("Coding Score (0-100)", 0, 100, 70)
            communication_score = st.number_input("Communication Score (0-10)", 0, 10, 7)
            backlogs = st.number_input("Number of Active Backlogs", 0, 20, 0)
        predict_submitted = st.form_submit_button("Predict Placement", use_container_width=True)

    if predict_submitted:
        input_data = pd.DataFrame([{
            "cgpa": cgpa, "tenth_percentage": tenth, "twelfth_percentage": twelfth,
            "internships": internships, "projects": projects,
            "coding_score": coding_score, "communication_score": communication_score,
            "backlogs": backlogs
        }])
        try:
            prediction = model.predict(input_data)[0]
            label = str(prediction).strip().lower()
            if label in ["1", "1.0", "placed", "yes", "true"]:
                st.success("🎉 Prediction: Placed")
            elif label in ["0", "0.0", "not placed", "not_placed", "no", "false"]:
                st.warning("Prediction: Not Placed")
            else:
                st.info(f"Predicted outcome: {prediction}")
            if hasattr(model, "predict_proba"):
                confidence = max(model.predict_proba(input_data)[0]) * 100
                st.metric("Model Confidence", f"{confidence:.2f}%")
            st.warning("This is only an estimate, not a placement guarantee. The current sample dataset has only 12 rows, so predictions may be unreliable.")
        except Exception as error:
            st.error(f"Prediction failed: {error}")

# ---------------- SKILL MOCK TEST ----------------
elif page == "Skill Mock Test":
    st.title("📝 Skill Mock Test")
    st.write("Test your technical and aptitude skills.")
    questions = {
        "Java": [
            {"question": "Which keyword is used to inherit a class in Java?", "options": ["implements", "extends", "inherits", "super"], "answer": "extends", "explanation": "The extends keyword is used for class inheritance."},
            {"question": "Which method is the entry point of a Java application?", "options": ["start()", "run()", "main()", "init()"], "answer": "main()", "explanation": "Java applications commonly begin execution in main()."},
            {"question": "Which type stores true or false?", "options": ["int", "char", "boolean", "String"], "answer": "boolean", "explanation": "The boolean type stores true or false."}
        ],
        "Python": [
            {"question": "Which symbol starts a comment in Python?", "options": ["//", "#", "/*", "--"], "answer": "#", "explanation": "A single-line Python comment begins with #."},
            {"question": "Which type stores key-value pairs?", "options": ["list", "tuple", "dict", "set"], "answer": "dict", "explanation": "A dictionary stores key-value pairs."},
            {"question": "Which keyword defines a function?", "options": ["function", "define", "def", "fun"], "answer": "def", "explanation": "Python functions are defined using def."}
        ],
        "SQL": [
            {"question": "Which command retrieves data from a table?", "options": ["GET", "SELECT", "OPEN", "FETCH ALL"], "answer": "SELECT", "explanation": "SELECT retrieves rows and columns from tables."},
            {"question": "Which clause filters rows?", "options": ["ORDER BY", "GROUP BY", "WHERE", "JOIN"], "answer": "WHERE", "explanation": "WHERE filters rows according to a condition."},
            {"question": "Which function counts rows?", "options": ["SUM()", "COUNT()", "TOTAL()", "NUMBER()"], "answer": "COUNT()", "explanation": "COUNT() returns a count of rows or non-null values."}
        ],
        "DSA": [
            {"question": "What is the time complexity of binary search?", "options": ["O(n)", "O(log n)", "O(n²)", "O(1) always"], "answer": "O(log n)", "explanation": "Binary search halves the search range each step."},
            {"question": "Which data structure follows FIFO?", "options": ["Stack", "Queue", "Tree", "Graph"], "answer": "Queue", "explanation": "FIFO means First In, First Out."},
            {"question": "Which data structure follows LIFO?", "options": ["Queue", "Stack", "Array only", "Graph"], "answer": "Stack", "explanation": "LIFO means Last In, First Out."}
        ],
        "Aptitude": [
            {"question": "What is 20% of 150?", "options": ["15", "20", "30", "35"], "answer": "30", "explanation": "20% of 150 is 0.20 × 150 = 30."},
            {"question": "If a car travels 60 km in 2 hours, what is its average speed?", "options": ["20 km/h", "30 km/h", "40 km/h", "60 km/h"], "answer": "30 km/h", "explanation": "Average speed = distance divided by time."},
            {"question": "What is the next number: 2, 4, 8, 16, ...?", "options": ["18", "24", "30", "32"], "answer": "32", "explanation": "Each number is multiplied by 2."}
        ]
    }

    subject = st.selectbox("Choose Subject", list(questions.keys()))
    if st.session_state.mock_subject != subject:
        st.session_state.mock_subject = subject
        st.session_state.mock_result = None
        st.session_state.mock_saved = False
    selected_questions = questions[subject]

    with st.form(f"mock_form_{subject}"):
        answers = []
        for i, question in enumerate(selected_questions):
            st.markdown(f"**Q{i + 1}. {question['question']}**")
            answer = st.radio(
                f"Select answer for question {i + 1}",
                question["options"], index=None,
                key=f"answer_{subject}_{i}",
                label_visibility="collapsed"
            )
            answers.append(answer)
        submitted = st.form_submit_button("Submit Test", use_container_width=True)

    if submitted:
        correct = sum(1 for i, q in enumerate(selected_questions) if answers[i] == q["answer"])
        total = len(selected_questions)
        percentage = round(correct / total * 100, 2)
        st.session_state.mock_result = {
            "subject": subject, "correct": correct, "total": total,
            "percentage": percentage, "answers": answers
        }
        if not st.session_state.mock_saved:
            try:
                st.session_state.mock_saved = bool(
                    auth.save_mock_result(student["id"], subject, correct, total)
                )
            except Exception as error:
                st.error(f"Unable to save result: {error}")

    result = st.session_state.mock_result
    if result and result["subject"] == subject:
        st.markdown("---")
        st.subheader("Your Test Result")
        c1, c2, c3 = st.columns(3)
        c1.metric("Correct Answers", f"{result['correct']}/{result['total']}")
        c2.metric("Score", f"{result['percentage']}%")
        performance = "Excellent" if result["percentage"] >= 80 else "Good" if result["percentage"] >= 50 else "Needs Practice"
        c3.metric("Performance", performance)
        if st.session_state.mock_saved:
            st.success("Your result has been saved.")
        st.subheader("Answer Review")
        for i, q in enumerate(selected_questions):
            if result["answers"][i] == q["answer"]:
                st.success(f"Q{i + 1}: Correct — {q['answer']}")
            else:
                st.error(f"Q{i + 1}: Correct answer: {q['answer']}")
            st.caption(q["explanation"])
        if st.button("Try Another Attempt"):
            st.session_state.mock_result = None
            st.session_state.mock_saved = False
            st.rerun()

# ---------------- MOCK INTERVIEW ----------------
elif page == "Mock Interview":
    st.title("🎤 Mock Interview")
    st.write("Practice technical and HR interviews and receive instant feedback.")
    st.info("This free version uses rule-based keyword evaluation, not a generative AI model.")

    if not st.session_state.interview_active and not st.session_state.interview_report:
        subject = st.selectbox("Choose Interview Category", list(interview.INTERVIEW_QUESTIONS.keys()))
        question_count = len(interview.INTERVIEW_QUESTIONS[subject])
        st.write(f"Number of questions: {question_count}")
        if st.button("Start Interview", use_container_width=True):
            st.session_state.interview_active = True
            st.session_state.interview_subject = subject
            st.session_state.interview_index = 0
            st.session_state.interview_results = []
            st.session_state.interview_report = False
            st.session_state.interview_saved = False
            st.rerun()

    elif st.session_state.interview_active:
        subject = st.session_state.interview_subject
        interview_questions = interview.INTERVIEW_QUESTIONS[subject]
        index = st.session_state.interview_index
        total_questions = len(interview_questions)
        if index >= total_questions:
            st.error("Interview question index is invalid. Please start a new interview.")
            st.stop()

        question = interview_questions[index]
        st.subheader(f"{subject} Interview")
        st.progress((index + 1) / total_questions)
        st.caption(f"Question {index + 1} of {total_questions}")
        st.markdown(f"### {question['question']}")
        answer = st.text_area("Write your answer", height=180, key=f"interview_answer_{subject}_{index}")

        if len(st.session_state.interview_results) == index:
            if st.button("Submit Answer", use_container_width=True):
                if not answer.strip():
                    st.warning("Please write an answer first.")
                else:
                    evaluation = interview.evaluate_answer(answer, question)
                    st.session_state.interview_results.append({
                        "question": question["question"], "answer": answer,
                        "score": evaluation["score"], "feedback": evaluation["feedback"],
                        "model_answer": question["model_answer"],
                        "matched": evaluation["matched"], "missing": evaluation["missing"]
                    })
                    st.rerun()

        if len(st.session_state.interview_results) > index:
            result = st.session_state.interview_results[index]
            st.markdown("---")
            st.subheader("Your Evaluation")
            st.metric("Answer Score", f"{result['score']}%")
            if result["score"] >= 75:
                st.success(result["feedback"])
            elif result["score"] >= 50:
                st.info(result["feedback"])
            else:
                st.warning(result["feedback"])

            st.write("**Concepts identified:**")
            st.write(", ".join(result["matched"]) if result["matched"] else "No expected keywords identified.")
            st.write("**Concepts to improve:**")
            st.write(", ".join(result["missing"]) if result["missing"] else "You covered all expected keywords.")
            with st.expander("View Model Answer"):
                st.write(result["model_answer"])

            if index < total_questions - 1:
                if st.button("Next Question ➡️"):
                    st.session_state.interview_index += 1
                    st.rerun()
            else:
                st.success("🎉 You completed the interview!")
                if st.button("Save Result & View Final Report", use_container_width=True):
                    if not st.session_state.interview_saved:
                        try:
                            saved = auth.save_interview_result(
                                student["id"], subject,
                                st.session_state.interview_results
                            )
                            if saved:
                                st.session_state.interview_saved = True
                            else:
                                st.error("Could not save the interview. Check the updated auth.py and try again.")
                        except Exception as error:
                            st.error(f"Unable to save interview result: {error}")
                    if st.session_state.interview_saved:
                        st.session_state.interview_active = False
                        st.session_state.interview_report = True
                        st.rerun()

    elif st.session_state.interview_report:
        results = st.session_state.interview_results
        if results:
            st.markdown("---")
            st.subheader("📊 Interview Report")
            average = round(sum(float(r["score"]) for r in results) / len(results), 2)
            c1, c2 = st.columns(2)
            c1.metric("Questions Attempted", len(results))
            c2.metric("Average Score", f"{average}%")
            st.dataframe(pd.DataFrame([{
                "Question": r["question"], "Score (%)": r["score"], "Feedback": r["feedback"]
            } for r in results]), use_container_width=True, hide_index=True)

            if st.session_state.interview_saved:
                st.success("Your interview result has been saved permanently.")
            if average >= 75:
                st.success("Excellent performance!")
            elif average >= 50:
                st.info("Good effort! Keep practicing.")
            else:
                st.warning("More practice is recommended.")

            if st.button("Start New Interview", use_container_width=True):
                st.session_state.interview_active = False
                st.session_state.interview_subject = None
                st.session_state.interview_index = 0
                st.session_state.interview_results = []
                st.session_state.interview_report = False
                st.session_state.interview_saved = False
                st.rerun()

# ---------------- CAREER CHATBOT ----------------
elif page == "Career Chatbot":
    st.title("💬 Career Chatbot")
    st.write("Ask questions about placements, skills, resumes and interviews.")
    st.info("This version uses predefined responses, not a live AI model.")

    if st.button("Clear Chat"):
        st.session_state.career_history = []
        st.rerun()

    for message in st.session_state.career_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    user_question = st.chat_input("Ask about placements, Java, Python, SQL, resumes...")
    if user_question:
        st.session_state.career_history.append({"role": "user", "content": user_question})
        text_question = user_question.lower()

        if any(word in text_question for word in ["placement", "placed", "job"]):
            response = "Improve your CGPA, coding skills, communication, projects and internship experience. Practice aptitude and technical interviews regularly."
        elif "java" in text_question:
            response = "For Java, study variables, loops, arrays, Strings, OOP, collections, exception handling and basic DSA."
        elif "python" in text_question:
            response = "Start with variables, data types, conditions, loops, functions, lists, dictionaries, file handling and OOP."
        elif "sql" in text_question or "database" in text_question:
            response = "Learn SELECT, WHERE, ORDER BY, GROUP BY, JOIN, subqueries, aggregate functions and normalization."
        elif "resume" in text_question or "cv" in text_question:
            response = "Keep your resume concise. Include education, skills, projects, internships and achievements. Use action verbs, quantify project impact, tailor it to each role, and proofread carefully."
        elif "interview" in text_question:
            response = "Prepare your introduction, project explanations, OOP, DSA, DBMS, SQL and common HR questions. Practice explaining your thought process clearly."
        elif "roadmap" in text_question or "learn" in text_question:
            response = "Choose one programming language, learn DSA, build projects, practice aptitude and SQL, and prepare your resume. Set weekly goals and track your progress."
        elif "project" in text_question:
            response = "Choose a project that solves a real problem. Explain the problem, dataset, technology stack, implementation and evaluation. Add screenshots, measurable results and a clear README."
        else:
            response = "I can help with placement preparation, Java, Python, SQL, resumes, interviews and project guidance. Try asking a question about one of these topics."

        st.session_state.career_history.append({"role": "assistant", "content": response})
        st.rerun()

# ---------------- MY PROGRESS ----------------
elif page == "My Progress":
    st.title("📈 My Progress")
    st.write("Review your saved mock test and mock interview performance.")

    try:
        mock_results = auth.get_mock_results(student["id"])
        interview_history = auth.get_interview_results(student["id"])
    except Exception as error:
        st.error(f"Unable to load progress: {error}")
        st.stop()

    st.header("📝 Skill Mock Test Progress")
    if mock_results:
        mock_df = pd.DataFrame(mock_results)
        c1, c2, c3 = st.columns(3)
        c1.metric("Tests Completed", len(mock_df))
        c2.metric("Average Score", f"{mock_df['percentage'].mean():.2f}%")
        c3.metric("Best Score", f"{mock_df['percentage'].max():.2f}%")

        st.subheader("Average Score by Subject")
        subject_scores = mock_df.groupby("subject", as_index=False)["percentage"].mean().sort_values("percentage", ascending=False)
        st.bar_chart(subject_scores.set_index("subject")["percentage"])

        st.subheader("Mock Test History")
        mock_table = mock_df.rename(columns={
            "subject": "Subject", "correct_answers": "Correct Answers",
            "total_questions": "Total Questions", "percentage": "Score (%)",
            "taken_at": "Date and Time"
        })
        st.dataframe(mock_table, use_container_width=True, hide_index=True)
        st.download_button(
            "Download Mock Test History (CSV)",
            mock_table.to_csv(index=False).encode("utf-8"),
            "my_mock_test_history.csv", "text/csv",
            use_container_width=True
        )
    else:
        st.info("No mock test history yet. Complete a Skill Mock Test to start tracking your scores.")

    st.markdown("---")
    st.header("🎤 Mock Interview Progress")

    if interview_history:
        interview_df = pd.DataFrame(interview_history)
        c1, c2, c3 = st.columns(3)
        c1.metric("Interviews Completed", len(interview_df))
        c2.metric("Average Interview Score", f"{interview_df['percentage'].mean():.2f}%")
        c3.metric("Best Interview Score", f"{interview_df['percentage'].max():.2f}%")

        st.subheader("Average Score by Interview Category")
        category_scores = interview_df.groupby("subject", as_index=False)["percentage"].mean().sort_values("percentage", ascending=False)
        st.bar_chart(category_scores.set_index("subject")["percentage"])

        st.subheader("Interview History")
        interview_table = interview_df[[
            "subject", "total_questions", "percentage", "taken_at"
        ]].rename(columns={
            "subject": "Category", "total_questions": "Questions Attempted",
            "percentage": "Average Score (%)", "taken_at": "Date and Time"
        })
        st.dataframe(interview_table, use_container_width=True, hide_index=True)
        st.download_button(
            "Download Interview History (CSV)",
            interview_table.to_csv(index=False).encode("utf-8"),
            "my_interview_history.csv", "text/csv",
            use_container_width=True
        )

        st.subheader("Review Previous Interview Attempts")
        for attempt_number, attempt in enumerate(interview_history, start=1):
            date_label = attempt.get("taken_at", "Date unavailable")
            title = f"Attempt {attempt_number}: {attempt['subject']} — {attempt['percentage']:.2f}% — {date_label}"
            with st.expander(title):
                st.write(f"**Average score:** {attempt['percentage']:.2f}% | **Questions:** {attempt['total_questions']}")
                details = attempt.get("details", [])
                if details:
                    for q_num, detail in enumerate(details, start=1):
                        st.markdown(f"**Q{q_num}. {detail.get('question', 'Question unavailable')}**")
                        st.write("**Your answer:**")
                        st.write(detail.get("answer", "No answer recorded."))
                        st.write(f"**Score:** {detail.get('score', 0)}% — {detail.get('feedback', 'No feedback available.')}")
                        matched = detail.get("matched", [])
                        missing = detail.get("missing", [])
                        st.write("**Concepts identified:** " + (", ".join(matched) if matched else "None"))
                        st.write("**Concepts to improve:** " + (", ".join(missing) if missing else "None"))
                        with st.expander(f"View suggested answer for Q{q_num}"):
                            st.write(detail.get("model_answer", "No model answer available."))
                        if q_num < len(details):
                            st.markdown("---")
                else:
                    st.info("Detailed answers are not available for this attempt.")
    else:
        st.info("No mock interview history yet. Complete a Mock Interview and select Save Result & View Final Report.")
