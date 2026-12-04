"""Train the integrated placement model from data/placement_skills.csv."""
from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "placement_skills.csv"
MODEL_DIR = BASE_DIR / "model"
FEATURES = ['cgpa', 'internships_count', 'projects_count', 'certifications_count', 'coding_skill_score', 'aptitude_score', 'communication_skill_score', 'logical_reasoning_score', 'mock_interview_score', 'attendance_percentage', 'backlogs', 'extracurricular_score']
TARGET = "placement_status"

def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")
    df = pd.read_csv(DATA_PATH)
    missing = [c for c in FEATURES + [TARGET] if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset missing columns: {missing}")
    df = df[FEATURES + [TARGET]].copy()
    for c in FEATURES:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    labels = df[TARGET].astype(str).str.strip().str.lower()
    valid = labels.isin(["placed", "not placed"])
    df = df.loc[valid]
    y = labels.loc[valid].map({"not placed": 0, "placed": 1}).astype(int)
    X = df[FEATURES]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    model = Pipeline([("imputer", SimpleImputer(strategy="median")), ("classifier", HistGradientBoostingClassifier(max_iter=250, learning_rate=0.08, max_leaf_nodes=25, l2_regularization=1.0, random_state=42))])
    print(f"Training on {len(X_train):,} rows...")
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    prob = model.predict_proba(X_test)[:, 1]
    metrics = {"dataset_rows": int(len(df)), "train_rows": int(len(X_train)), "test_rows": int(len(X_test)), "features": FEATURES, "target": TARGET, "model": "HistGradientBoostingClassifier", "accuracy": float(accuracy_score(y_test, pred)), "precision": float(precision_score(y_test, pred, zero_division=0)), "recall": float(recall_score(y_test, pred, zero_division=0)), "f1_score": float(f1_score(y_test, pred, zero_division=0)), "roc_auc": float(roc_auc_score(y_test, prob)), "confusion_matrix": confusion_matrix(y_test, pred).tolist(), "class_mapping": {"Not Placed": 0, "Placed": 1}, "note": "Holdout results on supplied dataset; not a guarantee of real-world performance."}
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_DIR / "placement_model.pkl")
    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()
