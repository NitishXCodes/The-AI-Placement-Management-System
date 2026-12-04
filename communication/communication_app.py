import time
import os
import os
import sys
import tempfile
from pathlib import Path

import streamlit as st

# Allow importing auth.py from the main project folder
BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
sys.path.insert(0, str(PROJECT_DIR))

from communication.communication_audio import process_speaking_audio
from communication.reading_test import get_random_reading_question, evaluate_reading
from communication.description_test import (
    get_random_description_task,
    evaluate_description
)
from communication.communication_engine import generate_report

import auth


st.set_page_config(
    page_title="AI Communication Analyser",
    page_icon="🎤",
    layout="wide"
)


# ---------------- SESSION STATE ----------------

if "speaking_features" not in st.session_state:
    st.session_state.speaking_features = None

if "reading_features" not in st.session_state:
    st.session_state.reading_features = None

if "description_features" not in st.session_state:
    st.session_state.description_features = None

if "reading_question" not in st.session_state:
    st.session_state.reading_question = get_random_reading_question()

if "description_task" not in st.session_state:
    st.session_state.description_task = get_random_description_task()

if "final_report" not in st.session_state:
    st.session_state.final_report = None

if "result_saved" not in st.session_state:
    st.session_state.result_saved = False


# ---------------- HELPERS ----------------

def save_audio_temp(audio_file):
    """Save browser-recorded audio temporarily for processing."""

    if audio_file is None:
        raise ValueError("Please record your audio first.")

    data_dir = BASE_DIR / "data"
    data_dir.mkdir(exist_ok=True)

    temp_file = tempfile.NamedTemporaryFile(
        suffix=".wav",
        prefix="assessment_",
        dir=data_dir,
        delete=False
    )

    try:
        temp_file.write(audio_file.getvalue())
        temp_file.close()
        return temp_file.name
    except Exception:
        temp_file.close()
        if os.path.exists(temp_file.name):
            os.remove(temp_file.name)
        raise


def process_audio_safely(audio_file, processor):
    """Process audio and remove the temporary file afterwards."""

    audio_path = save_audio_temp(audio_file)

    try:
        return processor(audio_path)
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)


def show_score(label, score):
    st.metric(label, f"{score:.2f} / 100")


# ---------------- HEADER ----------------

st.title("🎤 AI Communication Analyser")

st.write(
    "Improve your communication skills through three AI-powered "
    "assessment modules."
)

st.info(
    "Complete all three tests to generate your Communication Report. "
    "You can record audio directly using your browser."
)

st.warning(
    "Experimental assessment: These models were trained on synthetic "
    "data. Scores are demonstrations, not validated measures of "
    "real-world communication ability."
)

# Session token created by the Placement Predictor
token = st.query_params.get("token")


# ---------------- SPEAKING TEST ----------------

st.divider()
st.header("1. Speaking Test")

st.write(
    "Introduce yourself, explain your interests, your technical skills "
    "and your career goals."
)

speaking_audio = st.audio_input(
    "Record your Speaking Test",
    key="speaking_audio"
)

if st.button("Evaluate Speaking Test", key="evaluate_speaking"):

    if speaking_audio is None:
        st.error("Please record your speaking response first.")
    else:
        try:
            with st.spinner("Analysing your speaking audio..."):
                result = process_audio_safely(
                    speaking_audio,
                    process_speaking_audio
                )

                st.session_state.speaking_features = result["features"]

            st.success("Speaking Test evaluated successfully!")

            st.write("**Transcript:**")
            st.write(result["transcript"])

            st.metric(
                "Speaking Duration",
                f"{result['duration']:.2f} seconds"
            )

        except Exception as error:
            st.error(f"Speaking evaluation failed: {error}")


if st.session_state.speaking_features is not None:
    st.success("Speaking features saved for final assessment.")


# ---------------- READING TEST ----------------

st.divider()
st.header("2. Reading Test")

reading_question = st.session_state.reading_question

st.write("Read the following paragraph aloud:")

st.info(reading_question["prompt"])

if st.button("Get Another Reading Paragraph"):
    st.session_state.reading_question = get_random_reading_question()
    st.rerun()

reading_audio = st.audio_input(
    "Record your Reading Test",
    key="reading_audio"
)

if st.button("Evaluate Reading Test", key="evaluate_reading"):

    if reading_audio is None:
        st.error("Please record your reading response first.")
    else:
        try:
            with st.spinner("Checking your reading accuracy..."):

                def reading_processor(path):
                    return evaluate_reading(
                        path,
                        reading_question["prompt"]
                    )

                result = process_audio_safely(
                    reading_audio,
                    reading_processor
                )

                st.session_state.reading_features = result["features"]

            st.success("Reading Test evaluated successfully!")

            st.write("**Detected Transcript:**")
            st.write(result["transcript"])

            st.metric(
                "Reading Duration",
                f"{result['duration']:.2f} seconds"
            )

        except Exception as error:
            st.error(f"Reading evaluation failed: {error}")


if st.session_state.reading_features is not None:
    st.success("Reading features saved for final assessment.")


# ---------------- DESCRIPTION TEST ----------------

st.divider()
st.header("3. Image Description Test")

task = st.session_state.description_task

st.write("Observe the image and describe what is happening.")

st.subheader(task["prompt"])

st.image(
    str(task["image_path"]),
    caption=f"Scene: {task['scene']}",
    use_container_width=True
)

if st.button("Get Another Description Image"):
    st.session_state.description_task = get_random_description_task()
    st.rerun()

description_audio = st.audio_input(
    "Record your Image Description",
    key="description_audio"
)

if st.button("Evaluate Description Test", key="evaluate_description"):

    if description_audio is None:
        st.error("Please record your image description first.")
    else:
        try:
            with st.spinner("Analysing your image description..."):

                def description_processor(path):
                    return evaluate_description(path, task)

                result = process_audio_safely(
                    description_audio,
                    description_processor
                )

                st.session_state.description_features = result["features"]

            st.success("Description Test evaluated successfully!")

            st.write("**Detected Transcript:**")
            st.write(result["transcript"])

            st.metric(
                "Description Duration",
                f"{result['duration']:.2f} seconds"
            )

        except Exception as error:
            st.error(f"Description evaluation failed: {error}")


if st.session_state.description_features is not None:
    st.success("Description features saved for final assessment.")


# ---------------- FINAL REPORT ----------------

st.divider()
st.header("📊 Final Communication Report")

all_completed = all([
    st.session_state.speaking_features is not None,
    st.session_state.reading_features is not None,
    st.session_state.description_features is not None
])

if all_completed:

    if st.button("Generate Final Communication Report"):

        try:
            with st.spinner("Generating your final report..."):

                report = generate_report(
                    st.session_state.speaking_features,
                    st.session_state.reading_features,
                    st.session_state.description_features
                )

                st.session_state.final_report = report

        except Exception as error:
            st.error(f"Report generation failed: {error}")

else:
    st.info(
        "Complete Speaking, Reading and Description tests "
        "to unlock your final report."
    )


# ---------------- DISPLAY REPORT ----------------

report = st.session_state.final_report

if report is not None:

    st.success("Your Communication Report is ready!")

    col1, col2, col3 = st.columns(3)

    with col1:
        show_score("Speaking", report["speaking_score"])

    with col2:
        show_score("Reading", report["reading_score"])

    with col3:
        show_score("Description", report["description_score"])

    st.divider()

    st.subheader("Overall Communication Score")

    st.metric(
        "Overall Score",
        f"{report['overall_score']:.2f} / 100"
    )

    st.subheader("Performance Level")
    st.write(f"### {report['level']}")

    st.caption(
        "Speaking weight: 35% | Reading weight: 30% | "
        "Description weight: 35%"
    )

    st.warning(
        "This report is experimental because the underlying models "
        "were trained on synthetic data."
    )

        # -------- SAVE AND EXIT --------

    if token and not st.session_state.result_saved:

        if st.button(
            "💾 Save & Exit Test",
            use_container_width=True
        ):
            try:
                saved = auth.save_communication_result(token, report)

                if saved:
                    st.session_state.result_saved = True

                    st.success(
                        "Communication result saved successfully! "
                        "Closing the analyser..."
                    )

                    time.sleep(1)
                    os._exit(0)

                else:
                    st.error(
                        "Result could not be saved. "
                        "Your session may have expired or already been used."
                    )

            except Exception as error:
                st.error(f"Could not save result: {error}")

    elif not token:
        st.info(
            "Open this application through the Placement Predictor "
            "to save your result."
        )

    else:
        st.success("Your result has already been saved.")