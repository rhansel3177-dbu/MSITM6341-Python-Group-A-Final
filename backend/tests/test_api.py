"""API tests with Flask's test client (no server, no AI service needed)."""

import pytest

from ai.suggestions import RetentionAdvisor
from app import create_app


@pytest.fixture
def client(predictor):
    """A test client using the test model and rules only (no AI calls)."""
    app = create_app(predictor=predictor, advisor=RetentionAdvisor(ai_provider=None))
    app.config["TESTING"] = True
    return app.test_client()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok", "model": "logistic_regression"}


def test_predict_high_risk(client, high_risk_data):
    response = client.post("/api/predict", json={"model": "logistic_regression",
                                                 "customer": high_risk_data})
    assert response.status_code == 200
    body = response.json
    assert list(body) == ["probability", "risk_level", "model", "top_factors"]
    assert 0 <= body["probability"] <= 1
    assert body["risk_level"] == "High"
    assert len(body["top_factors"]) == 6


def test_predict_low_risk(client, low_risk_data):
    response = client.post("/api/predict", json={"customer": low_risk_data})
    assert response.status_code == 200
    assert response.json["risk_level"] == "Low"


@pytest.mark.parametrize("change, message", [
    ({"Contract": "Three year"}, "Contract 'Three year' is not valid"),
    ({"MonthlyCharges": "abc"}, "MonthlyCharges must be a number"),
    ({"MonthlyCharges": -10}, "MonthlyCharges cannot be negative"),
])
def test_predict_invalid_values_return_400(client, high_risk_data, change, message):
    high_risk_data.update(change)
    response = client.post("/api/predict", json={"customer": high_risk_data})
    assert response.status_code == 400
    assert message in response.json["error"]


def test_predict_missing_field_returns_400(client, high_risk_data):
    del high_risk_data["tenure"]
    response = client.post("/api/predict", json={"customer": high_risk_data})
    assert response.status_code == 400
    assert "tenure is required" in response.json["error"]


def test_predict_without_customer_returns_400(client):
    response = client.post("/api/predict", json={"model": "logistic_regression"})
    assert response.status_code == 400
    assert '"customer"' in response.json["error"]


def test_predict_unknown_model_returns_400(client, high_risk_data):
    response = client.post("/api/predict", json={"model": "random_forest",
                                                 "customer": high_risk_data})
    assert response.status_code == 400
    assert "random_forest" in response.json["error"]


def test_non_json_body_returns_400(client):
    response = client.post("/api/predict", data="tenure=3", content_type="text/plain")
    assert response.status_code == 400
    assert "JSON" in response.json["error"]


def test_suggestions_return_rules_without_ai(client, high_risk_data):
    response = client.post("/api/suggestions", json={"customer": high_risk_data})
    assert response.status_code == 200
    body = response.json
    assert body["source"] == "rules"
    assert 3 <= len(body["suggestions"]) <= 5
    for item in body["suggestions"]:
        assert set(item) == {"priority", "type", "title", "reason"}


def test_suggestions_work_before_predict(client, high_risk_data):
    """No prediction in the body: the server predicts first."""
    response = client.post("/api/suggestions", json={"customer": high_risk_data})
    assert response.status_code == 200


def test_suggestions_invalid_customer_returns_400(client, high_risk_data):
    high_risk_data["Contract"] = "Three year"
    response = client.post("/api/suggestions", json={"customer": high_risk_data})
    assert response.status_code == 400


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/unknown")
    assert response.status_code == 404
    assert "error" in response.json


def test_wrong_method_returns_json_405(client):
    response = client.get("/api/predict")
    assert response.status_code == 405
    assert "error" in response.json


def test_cors_allows_the_react_dev_server(client, high_risk_data):
    response = client.post("/api/predict", json={"customer": high_risk_data},
                           headers={"Origin": "http://localhost:5173"})
    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"


def test_cors_blocks_other_websites(client, high_risk_data):
    response = client.post("/api/predict", json={"customer": high_risk_data},
                           headers={"Origin": "https://evil.example"})
    assert "Access-Control-Allow-Origin" not in response.headers
