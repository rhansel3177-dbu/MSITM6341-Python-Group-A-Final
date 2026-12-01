"""Customer screen endpoints: churn prediction and retention suggestions.

POST /api/predict       -> probability, risk level, top factors
POST /api/suggestions   -> 3 to 5 retention suggestions (AI, or rules as fallback)

The predictor and the advisor are created once in create_app() and stored in
app.extensions, so every request reuses them (no model loading per request).
"""

from flask import Blueprint, current_app, jsonify, request

from api.errors import ApiError
from domain import CustomerProfile, ValidationError

churn_bp = Blueprint("churn", __name__, url_prefix="/api")

PREDICTOR_KEY = "churn_predictor"
ADVISOR_KEY = "retention_advisor"


def get_predictor():
    """Return the ChurnPredictor created at startup."""
    return current_app.extensions[PREDICTOR_KEY]


def get_advisor():
    """Return the RetentionAdvisor created at startup."""
    return current_app.extensions[ADVISOR_KEY]


def read_json_body():
    """Return the request body as a dict, or raise a 400 ApiError."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError("Request body must be a JSON object with Content-Type: application/json.")
    return body


def read_customer(body):
    """Validate body["customer"] and return a CustomerProfile.

    Raises:
        ApiError: 400 when the customer is missing or invalid
    """
    if "customer" not in body:
        raise ApiError('Request body must include "customer".')
    try:
        return CustomerProfile.from_dict(body["customer"])
    except ValidationError as error:
        raise ApiError(str(error)) from error


def check_model_name(body):
    """Accept an optional "model" field, but only the model we serve.

    The frontend may still send "model": "logistic_regression". Any other
    value gets a clear 400 instead of being silently ignored.
    """
    requested = body.get("model")
    served = get_predictor().model_name
    if requested is not None and requested != served:
        raise ApiError(f'Unknown model "{requested}". This API serves "{served}".')


@churn_bp.post("/predict")
def predict():
    """Predict churn for one customer.

    Request:  {"model": "logistic_regression" (optional), "customer": {...19 fields}}
    Response: {"probability", "risk_level", "model", "top_factors"}
    """
    body = read_json_body()
    check_model_name(body)
    profile = read_customer(body)
    return jsonify(get_predictor().predict(profile).to_dict())


@churn_bp.post("/suggestions")
def suggestions():
    """Create retention suggestions for one customer.

    Request:  {"customer": {...19 fields}, "prediction": {...} (optional, ignored)}
    Response: {"source": "ai" | "rules", "suggestions": [...]}

    DECISION: the prediction is computed again on the server instead of
    trusting the one the browser sends. It takes milliseconds, it cannot be
    tampered with, and the button works even before "Predict churn risk".

    include_guide=True adds the what if results, so the AI knows which
    changes lower the risk and unsafe suggestions can be removed.
    """
    profile = read_customer(read_json_body())
    prediction = get_predictor().predict(profile, include_guide=True)
    result = get_advisor().suggest(profile, prediction)
    return jsonify(result.to_dict())
