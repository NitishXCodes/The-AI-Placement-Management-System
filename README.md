# 🎓 AI Placement Management System

An AI-based student placement management system built using Python, Streamlit, and Machine Learning. It helps students explore placement predictions, practice technical skills, prepare for interviews, and track their progress.

## 🚀 Features

- **Placement Prediction:** Predict placement outcomes using a trained Machine Learning model.
- **Student Authentication:** Student registration and login system.
- **Career Chatbot:** Rule-based chatbot that answers career and coding-related questions.
- **Mock Interview:** Practice Java, Python, SQL, DSA, and HR interview questions.
- **Skill Mock Tests:** Attempt subject-wise MCQ tests.
- **My Progress:** View previous mock test and interview results.

## 🛠️ Technologies Used

- Python
- Streamlit
- Pandas
- Scikit-learn
- Joblib
- SQLite
- Machine Learning

## 📁 Project Structure

```text
placement_project/
│
├── data/
│   └── placement.csv
│
├── model/
│   └── placement_model.pkl
│
├── app.py
├── auth.py
├── chatbot.py
├── interview.py
├── main.py
├── mock_test.py
├── train.py
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/NitishXCodes/The-AI-Placement-Management-System.git
```

### 2. Open the project folder

```bash
cd The-AI-Placement-Management-System
```

### 3. Create a virtual environment (optional)

```bash
python -m venv venv
```

### 4. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

## ▶️ Run the Project

Run the integrated application:

```bash
streamlit run main.py
```

To run the standalone placement predictor:

```bash
streamlit run app.py
```

## 🤖 Machine Learning Model

The placement prediction model uses Logistic Regression with StandardScaler in a Scikit-learn Pipeline.

The model is trained using the student placement dataset available in `data/placement.csv`.

To retrain the model:

```bash
python train.py
```

**Note:** This project uses a small illustrative dataset of 12 records. Predictions are for educational demonstration only and should not be treated as reliable real-world placement predictions.

## 👥 Team Members

1. **Nitish Chaudhary** – Team Leader
2. **Raunak Singh**
3. **Suraj Kumar Sharma**
4. **Priyanshu Saraswat**

## 🎯 Project Purpose

The goal of this project is to provide students with a simple platform to explore placement predictions, improve technical skills, practice interviews, and monitor their preparation progress.

---

**Developed as a college project.**