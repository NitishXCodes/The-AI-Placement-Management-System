
import streamlit as st
import pandas as pd
import joblib

# Load trained model
model = joblib.load("model/placement_model.pkl")

st.set_page_config(
    page_title="AI Placement Predictor",
    page_icon="🎓",
    layout="centered"
)

st.title("🎓 AI Placement Predictor")
st.write("Enter your details to explore your placement prediction.")

st.info(
    "This is an educational demo trained on a tiny illustrative "
    "dataset. Its predictions are not reliable indicators of actual hiring."
)

# Student inputs
st.header("Student Details")

cgpa = st.number_input(
    "CGPA", min_value=0.0, max_value=10.0, value=7.5, step=0.1
)

tenth = st.number_input(
    "10th Percentage", min_value=0.0, max_value=100.0, value=80.0
)

twelfth = st.number_input(
    "12th Percentage", min_value=0.0, max_value=100.0, value=80.0
)

internships = st.number_input(
    "Number of Internships", min_value=0, max_value=20, value=1
)

projects = st.number_input(
    "Number of Projects", min_value=0, max_value=30, value=2
)

coding = st.slider("Coding Score", 0, 100, 70)

communication = st.slider("Communication Score (out of 10)", 0, 10, 7)

backlogs = st.number_input(
    "Number of Backlogs", min_value=0, max_value=20, value=0
)

# Predict
if st.button("🔮 Predict Placement", use_container_width=True):

    student = pd.DataFrame([{
        "cgpa": cgpa,
        "tenth_percentage": tenth,
        "twelfth_percentage": twelfth,
        "internships": internships,
        "projects": projects,
        "coding_score": coding,
        "communication_score": communication,
        "backlogs": backlogs
    }])

    prediction = model.predict(student)[0]

    st.subheader("Your Result")

    if prediction == 1:
        st.success("The model predicts: You are Placed! 🎉")
    else:
        st.warning("The model predicts: You are Not Placed.")

    st.caption(
        "This is a model prediction, not a hiring decision or guarantee."
    )
