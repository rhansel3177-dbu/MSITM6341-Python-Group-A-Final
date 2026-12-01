"""Dashboard summary and GET /api/dashboard tests."""

import pandas as pd
import pytest

from ai.suggestions import RetentionAdvisor
from app import create_app
from ml.dashboard import build_dashboard_summary, build_dataset_summary
from ml.predict import ModelNotTrainedError

FAKE_METADATA = {
    "dataset_summary": {"total_customers": 4, "churned": 1, "churn_rate": 0.25,
                        "churn_by_contract": [{"contract": "Month-to-month", "rate": 0.5}]},
    "model_display_name": "Logistic Regression",
    "test_metrics": {"Accuracy": 0.7, "Recall": 0.8},
    "confusion_matrix": {"true_negative": 5, "false_positive": 2,
                         "false_negative": 1, "true_positive": 4},
    "n_test": 12,
    "test_risk_counts": {"Low": 6, "Medium": 4, "High": 2},
    "risk_cutoffs": {"medium": 0.4, "high": 0.7},
}


@pytest.fixture
def client(predictor):
    app = create_app(predictor=predictor, advisor=RetentionAdvisor(ai_provider=None))
    app.config["TESTING"] = True
    return app.test_client()


def test_dataset_summary_counts_and_rates():
    df = pd.DataFrame({
        "Contract": ["Two year", "Month-to-month", "Month-to-month", "One year"],
        "Churn": ["No", "Yes", "No", "No"],
    })
    summary = build_dataset_summary(df)
    assert summary["total_customers"] == 4
    assert summary["churned"] == 1
    assert summary["churn_rate"] == 0.25
    assert summary["churn_by_contract"] == [
        {"contract": "Month-to-month", "rate": 0.5},
        {"contract": "One year", "rate": 0.0},
        {"contract": "Two year", "rate": 0.0},
    ]


def test_summary_model_section_comes_from_metadata():
    summary = build_dashboard_summary(FAKE_METADATA)
    assert summary["model"] == {"name": "Logistic Regression", "accuracy": 0.7,
                                "recall": 0.8, "churners_caught": 4,
                                "churners_total": 5, "test_size": 12}
    assert summary["total_customers"] == 4
    assert summary["risk_counts"] == {"Low": 6, "Medium": 4, "High": 2}


def test_summary_from_old_metadata_asks_to_train_again():
    old_metadata = {k: v for k, v in FAKE_METADATA.items() if k != "dataset_summary"}
    with pytest.raises(ModelNotTrainedError, match="train.py again"):
        build_dashboard_summary(old_metadata)


def test_dashboard_endpoint_matches_the_mockup(client):
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    body = response.json
    assert body["total_customers"] == 7043
    assert body["churned"] == 1869
    assert body["churn_rate"] == pytest.approx(0.265, abs=0.0005)
    rates = {row["contract"]: row["rate"] for row in body["churn_by_contract"]}
    assert rates == {"Month-to-month": pytest.approx(0.427, abs=0.0005),
                     "One year": pytest.approx(0.113, abs=0.0005),
                     "Two year": pytest.approx(0.028, abs=0.0005)}
    assert body["model"]["churners_caught"] == 289
    assert body["model"]["churners_total"] == 374
    assert body["model"]["test_size"] == 1409
    assert sum(body["risk_counts"].values()) == 1409


def test_dashboard_wrong_method_returns_json_405(client):
    response = client.post("/api/dashboard", json={})
    assert response.status_code == 405
    assert "error" in response.json
