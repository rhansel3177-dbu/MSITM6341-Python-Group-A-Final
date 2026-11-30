"""Shared pytest fixtures.

Run all tests from the repo root or from backend/:
    pytest backend/tests        (or: cd backend && pytest)

The tests train their own model in a temporary folder, so they do not need
backend/models/ and never overwrite your saved model.
"""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from domain import CustomerProfile  # noqa: E402

# High risk example from the implementation guide and the demo script.
HIGH_RISK_CUSTOMER = {
    "customerID": "4821-KLMZQ", "gender": "Female", "SeniorCitizen": 0,
    "Partner": "No", "Dependents": "No", "tenure": 3, "PhoneService": "Yes",
    "MultipleLines": "No", "InternetService": "Fiber optic", "OnlineSecurity": "No",
    "OnlineBackup": "No", "DeviceProtection": "No", "TechSupport": "No",
    "StreamingTV": "No", "StreamingMovies": "No", "Contract": "Month-to-month",
    "PaperlessBilling": "Yes", "PaymentMethod": "Electronic check",
    "MonthlyCharges": 89.5, "TotalCharges": 268.5,
}

# Low risk example from the midterm (task_2_3 LOW_RISK_CUSTOMER).
LOW_RISK_CUSTOMER = {
    "gender": "Male", "SeniorCitizen": "No", "Partner": "Yes", "Dependents": "Yes",
    "tenure": 60, "PhoneService": "Yes", "MultipleLines": "Yes",
    "InternetService": "DSL", "OnlineSecurity": "Yes", "OnlineBackup": "Yes",
    "DeviceProtection": "Yes", "TechSupport": "Yes", "StreamingTV": "No",
    "StreamingMovies": "No", "Contract": "Two year", "PaperlessBilling": "No",
    "PaymentMethod": "Credit card (automatic)", "MonthlyCharges": 65.0,
    "TotalCharges": 3900.0,
}


@pytest.fixture
def high_risk_data():
    """A fresh copy of the high risk customer dict."""
    return dict(HIGH_RISK_CUSTOMER)


@pytest.fixture
def low_risk_data():
    """A fresh copy of the low risk customer dict."""
    return dict(LOW_RISK_CUSTOMER)


@pytest.fixture
def high_risk_profile():
    """The high risk customer as a validated CustomerProfile."""
    return CustomerProfile.from_dict(HIGH_RISK_CUSTOMER)


@pytest.fixture
def low_risk_profile():
    """The low risk customer as a validated CustomerProfile."""
    return CustomerProfile.from_dict(LOW_RISK_CUSTOMER)


@pytest.fixture(scope="session")
def trained_files(tmp_path_factory):
    """Train once per test run and save to a temporary folder.

    Returns:
        (model_path, metadata_path, metadata)
    """
    from ml.train import run_training

    folder = tmp_path_factory.mktemp("models")
    model_path = folder / "churn_lr.joblib"
    metadata_path = folder / "churn_lr_metadata.json"
    _, metadata = run_training(model_path=model_path, metadata_path=metadata_path)
    return model_path, metadata_path, metadata


@pytest.fixture(scope="session")
def predictor(trained_files):
    """A ChurnPredictor loaded from the temporary model files."""
    from ml.predict import ChurnPredictor

    model_path, metadata_path, _ = trained_files
    return ChurnPredictor.load(model_path, metadata_path)
