"""Train the churn pipeline once and save it for Flask.

Run from the repo root or from backend/:
    python backend/ml/train.py      (or: cd backend && python ml/train.py)

What it does:
    1. Loads and cleans the Kaggle data (TelcoDataLoader, TelcoDataCleaner).
    2. Splits it 80/20 (stratified, random_state 42), the same split as the midterm.
    3. Fits the pipeline: FeatureEngineer -> encoding + scaling -> Logistic Regression.
    4. Evaluates it on the 1,409 test customers and checks it matches the midterm.
    5. Saves backend/models/churn_lr.joblib and churn_lr_metadata.json.

Flask only LOADS these files, so a prediction takes milliseconds.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Make "domain" and "ml" importable when this file runs as a script.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import joblib  # noqa: E402
import sklearn  # noqa: E402
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,  # noqa: E402
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split  # noqa: E402

from domain.customer import CATEGORY_OPTIONS, MODEL_FIELDS, NUMERIC_FIELDS  # noqa: E402
from domain.prediction import HIGH_CUTOFF, MEDIUM_CUTOFF, RiskLevel  # noqa: E402
from ml.config import (DECISION_THRESHOLD, LR_C, METADATA_FILE,  # noqa: E402
                       MIDTERM_METRICS, MODEL_DISPLAY_NAME, MODEL_FILE, MODEL_NAME,
                       RANDOM_STATE, RAW_DATA_FILE, TEST_SIZE)
from ml.dashboard import build_dataset_summary  # noqa: E402
from ml.data import load_clean_data, split_features_target  # noqa: E402
from ml.pipeline import build_pipeline, feature_sources  # noqa: E402

# A metric may differ from the midterm by at most this much.
METRIC_TOLERANCE = 0.005


def split_data(X, y):
    """Stratified 80/20 split with the midterm seed.

    Returns:
        X_train, X_test, y_train, y_test
    """
    return train_test_split(X, y, test_size=TEST_SIZE, stratify=y,
                            random_state=RANDOM_STATE)


def train_pipeline(X_train, y_train):
    """Fit a new churn pipeline on the training data.

    Returns:
        Pipeline (fitted)
    """
    return build_pipeline().fit(X_train, y_train)


def evaluate(pipeline, X_test, y_test):
    """Compute the test set metrics at the 0.5 decision threshold.

    Parameters:
        pipeline (Pipeline): fitted churn pipeline
        X_test (DataFrame), y_test (Series): held out test data
    Returns:
        metrics (dict): Accuracy, Precision, Recall, F1, ROC AUC
        confusion (dict): true/false positives and negatives
        probabilities (ndarray): churn probability per test customer
    """
    probabilities = pipeline.predict_proba(X_test)[:, 1]
    predicted = (probabilities >= DECISION_THRESHOLD).astype(int)
    metrics = {
        "Accuracy": accuracy_score(y_test, predicted),
        "Precision": precision_score(y_test, predicted, zero_division=0),
        "Recall": recall_score(y_test, predicted),
        "F1": f1_score(y_test, predicted),
        "ROC AUC": roc_auc_score(y_test, probabilities),
    }
    tn, fp, fn, tp = confusion_matrix(y_test, predicted).ravel()
    confusion = {"true_negative": int(tn), "false_positive": int(fp),
                 "false_negative": int(fn), "true_positive": int(tp)}
    return {k: round(float(v), 4) for k, v in metrics.items()}, confusion, probabilities


def count_risk_levels(probabilities):
    """Count test customers per risk level (for the Dashboard).

    Returns:
        dict: {"Low": n, "Medium": n, "High": n}
    """
    counts = {level.value: 0 for level in RiskLevel}
    for probability in probabilities:
        counts[RiskLevel.from_probability(float(probability)).value] += 1
    return counts


def compare_with_midterm(metrics):
    """Return the metrics that differ from the midterm by more than the tolerance.

    Returns:
        dict: metric -> (new value, midterm value); empty when everything matches
    """
    return {name: (metrics[name], expected)
            for name, expected in MIDTERM_METRICS.items()
            if abs(metrics[name] - expected) > METRIC_TOLERANCE}


def build_metadata(pipeline, X_train, metrics, confusion, risk_counts, n_test,
                   cleaning_report, dataset_summary):
    """Collect what Flask and the explainer need besides the pipeline itself.

    feature_means is the average transformed training customer. The
    explainer compares each customer against it to find the top factors.
    dataset_summary holds the Dashboard's dataset numbers, so the API never
    has to read the CSV.

    Returns:
        dict: JSON serializable metadata
    """
    names, sources = feature_sources(pipeline)
    transformed = pipeline[:-1].transform(X_train)
    return {
        "data_cleaning": cleaning_report.to_dict(),
        "model": MODEL_NAME,
        "model_display_name": MODEL_DISPLAY_NAME,
        "params": {"C": LR_C, "class_weight": "balanced"},
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "n_train": int(len(X_train)),
        "n_test": int(n_test),
        "decision_threshold": DECISION_THRESHOLD,
        "risk_cutoffs": {"medium": MEDIUM_CUTOFF, "high": HIGH_CUTOFF},
        "test_metrics": metrics,
        "confusion_matrix": confusion,
        "test_risk_counts": risk_counts,
        "dataset_summary": dataset_summary,
        "input_schema": {
            "fields": MODEL_FIELDS,
            "numeric": NUMERIC_FIELDS,
            "categories": CATEGORY_OPTIONS,
        },
        "feature_names": names,
        "feature_sources": sources,
        "feature_means": [round(float(v), 8) for v in transformed.mean(axis=0)],
    }


def save(pipeline, metadata, model_path=MODEL_FILE, metadata_path=METADATA_FILE):
    """Write the pipeline (joblib) and the metadata (JSON)."""
    Path(model_path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_path)
    Path(metadata_path).write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def run_training(data_path=RAW_DATA_FILE, model_path=MODEL_FILE,
                 metadata_path=METADATA_FILE):
    """Load, train, evaluate and save. Used by main() and by the tests.

    Returns:
        pipeline (Pipeline), metadata (dict)
    """
    clean_df, cleaning_report = load_clean_data(data_path)
    X, y = split_features_target(clean_df)
    X_train, X_test, y_train, y_test = split_data(X, y)
    pipeline = train_pipeline(X_train, y_train)
    metrics, confusion, probabilities = evaluate(pipeline, X_test, y_test)
    risk_counts = count_risk_levels(probabilities)
    metadata = build_metadata(pipeline, X_train, metrics, confusion,
                              risk_counts, len(X_test), cleaning_report,
                              build_dataset_summary(clean_df))
    save(pipeline, metadata, model_path, metadata_path)
    return pipeline, metadata


def main():
    """Train, print a summary, and stop with an error if the midterm is not reproduced."""
    print(f"Training {MODEL_DISPLAY_NAME} (C={LR_C}) on {RAW_DATA_FILE.name} ...")
    pipeline, metadata = run_training()

    cleaning = metadata["data_cleaning"]
    print(f"Cleaning: {cleaning['rows_out']} customers kept, "
          f"{cleaning['blank_total_charges']} blank TotalCharges set to $0, "
          f"{cleaning['duplicates_removed']} duplicates removed")
    print(f"Train: {metadata['n_train']} customers, test: {metadata['n_test']} customers, "
          f"{len(metadata['feature_names'])} features")
    print("\nTest set results (threshold 0.5) vs midterm:")
    for name, value in metadata["test_metrics"].items():
        print(f"  {name:<10} {value:.3f}   (midterm {MIDTERM_METRICS[name]:.3f})")
    print(f"\nRisk levels on the test set: {metadata['test_risk_counts']}")
    print(f"Saved {MODEL_FILE}")
    print(f"Saved {METADATA_FILE}")

    differences = compare_with_midterm(metadata["test_metrics"])
    if differences:
        print(f"\nWARNING: results differ from the midterm: {differences}")
        sys.exit(1)
    print("\nOK: the saved pipeline reproduces the midterm results.")


if __name__ == "__main__":
    main()
