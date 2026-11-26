
import streamlit as st

st.set_page_config(page_title="AI Career Chatbot", page_icon="🤖")

st.title("🤖 AI Career Assistant")
st.write("Ask me about placements, coding, resumes, and interviews!")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Display previous messages
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# User input
user_input = st.chat_input("Ask your career question...")

if user_input:
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_input
    })

    question = user_input.lower()

    # Rule-based chatbot responses
    if "placement" in question or "placed" in question:
        response = (
            "To improve your placement chances, practice DSA, "
            "build projects, improve communication, and prepare "
            "for aptitude and technical interviews."
        )

    elif "java" in question:
        response = (
            "For Java interviews, study OOP, strings, arrays, "
            "collections, exception handling, and solve coding "
            "problems regularly."
        )

    elif "resume" in question or "cv" in question:
        response = (
            "Keep your resume concise. Highlight your skills, "
            "projects, education, internships, and measurable "
            "achievements. Use clear bullet points."
        )

    elif "interview" in question:
        response = (
            "Prepare your introduction, project explanations, "
            "OOP concepts, DSA, SQL, and common HR questions. "
            "Practice answering aloud."
        )

    elif "roadmap" in question or "study plan" in question:
        response = (
            "Start with programming fundamentals, then DSA, "
            "SQL, projects, aptitude, resume preparation, and "
            "mock interviews. Practice consistently every day."
        )

    elif "python" in question:
        response = (
            "Learn Python variables, conditions, loops, functions, "
            "lists, dictionaries, OOP, file handling, and libraries. "
            "Then build small projects."
        )

    elif "sql" in question or "database" in question:
        response = (
            "Study SELECT, WHERE, GROUP BY, HAVING, JOINs, "
            "subqueries, aggregate functions, and database design."
        )

    else:
        response = (
            "I can help with placement preparation, Java, Python, "
            "SQL, resumes, interviews, and study roadmaps. "
            "Try asking about one of these topics."
        )

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": response
    })

    st.rerun()
