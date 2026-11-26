
import streamlit as st

st.set_page_config(page_title="Skill Mock Test", page_icon="📝")

st.title("📝 Skill Assessment")
st.write("Test your skills and discover areas to improve.")

questions = {
    "Java": [
        {
            "question": "Which keyword is used to inherit a class in Java?",
            "options": ["implements", "extends", "inherits", "super"],
            "answer": "extends",
            "explanation": "The extends keyword allows a class to inherit another class."
        },
        {
            "question": "Which method is the entry point of a Java application?",
            "options": ["start()", "run()", "main()", "init()"],
            "answer": "main()",
            "explanation": "Execution commonly starts from the main method."
        },
        {
            "question": "Which type stores true or false?",
            "options": ["int", "char", "boolean", "String"],
            "answer": "boolean",
            "explanation": "The boolean type stores either true or false."
        }
    ],
    "Python": [
        {
            "question": "Which symbol starts a comment in Python?",
            "options": ["//", "#", "/*", "--"],
            "answer": "#",
            "explanation": "A single-line Python comment starts with #."
        },
        {
            "question": "Which data type stores key-value pairs?",
            "options": ["list", "tuple", "dict", "set"],
            "answer": "dict",
            "explanation": "A dictionary stores key-value pairs."
        },
        {
            "question": "What does len([1, 2, 3]) return?",
            "options": ["2", "3", "4", "Error"],
            "answer": "3",
            "explanation": "The list contains three elements."
        }
    ],
    "SQL": [
        {
            "question": "Which SQL command retrieves data?",
            "options": ["GET", "FETCH ALL", "SELECT", "OPEN"],
            "answer": "SELECT",
            "explanation": "SELECT retrieves rows from database tables."
        },
        {
            "question": "Which clause filters rows?",
            "options": ["ORDER BY", "WHERE", "GROUP BY", "JOIN"],
            "answer": "WHERE",
            "explanation": "WHERE filters rows according to a condition."
        },
        {
            "question": "Which function counts rows?",
            "options": ["SUM()", "TOTAL()", "COUNT()", "NUMBER()"],
            "answer": "COUNT()",
            "explanation": "COUNT() returns the number of rows or non-null values, depending on its argument."
        }
    ],
    "DSA": [
        {
            "question": "What is the time complexity of binary search on a sorted array?",
            "options": ["O(n)", "O(log n)", "O(n²)", "O(1)"],
            "answer": "O(log n)",
            "explanation": "Binary search halves the remaining search space at each step."
        },
        {
            "question": "Which data structure follows FIFO?",
            "options": ["Stack", "Queue", "Tree", "Graph"],
            "answer": "Queue",
            "explanation": "A queue follows First In, First Out."
        },
        {
            "question": "Which data structure follows LIFO?",
            "options": ["Queue", "Array", "Stack", "Linked list"],
            "answer": "Stack",
            "explanation": "A stack follows Last In, First Out."
        }
    ],
    "Aptitude": [
        {
            "question": "What is 20% of 150?",
            "options": ["20", "25", "30", "35"],
            "answer": "30",
            "explanation": "20/100 × 150 = 30."
        },
        {
            "question": "What is the average of 10, 20, and 30?",
            "options": ["15", "20", "25", "30"],
            "answer": "20",
            "explanation": "(10 + 20 + 30) / 3 = 20."
        },
        {
            "question": "If a train travels 60 km in one hour, how far does it travel in 2 hours at the same speed?",
            "options": ["60 km", "90 km", "100 km", "120 km"],
            "answer": "120 km",
            "explanation": "Distance = speed × time = 60 × 2."
        }
    ]
}

# Select a subject
subject = st.selectbox("Choose your subject", list(questions.keys()))
selected_questions = questions[subject]

# Keep answers while navigating the questions
if st.session_state.get("active_subject") != subject:
    st.session_state.active_subject = subject
    st.session_state.answers = {}
    st.session_state.submitted = False

if not st.session_state.submitted:
    with st.form("mock_test_form"):
        for i, q in enumerate(selected_questions):
            st.subheader(f"Question {i + 1}")
            st.write(q["question"])

            choice = st.radio(
                "Select your answer",
                q["options"],
                key=f"{subject}_{i}",
                index=None
            )

            st.session_state.answers[i] = choice

        submitted = st.form_submit_button("Submit Test")

    if submitted:
        st.session_state.submitted = True
        st.rerun()

else:
    answers = st.session_state.answers
    correct = sum(
        1 for i, q in enumerate(selected_questions)
        if answers.get(i) == q["answer"]
    )

    total = len(selected_questions)
    score = round(correct / total * 100)

    st.subheader("📊 Your Results")
    st.metric("Score", f"{correct}/{total}")
    st.metric("Percentage", f"{score}%")

    if score >= 80:
        st.success("Excellent! Keep challenging yourself.")
    elif score >= 50:
        st.info("Good effort. Review the explanations and practice more.")
    else:
        st.warning("Keep learning. Review the basics and try again.")

    st.subheader("Answer Review")

    for i, q in enumerate(selected_questions):
        st.write(f"**Q{i + 1}: {q['question']}**")
        st.write(f"Your answer: {answers.get(i) or 'Not answered'}")
        st.write(f"Correct answer: {q['answer']}")
        st.write(f"Explanation: {q['explanation']}")
        st.divider()

    if st.button("Try Another Test"):
        st.session_state.submitted = False
        st.session_state.answers = {}
        st.rerun()
