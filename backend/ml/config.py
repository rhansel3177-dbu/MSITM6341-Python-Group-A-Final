"""Settings shared by training and prediction.

Every path, column list and model setting lives here, so train.py and
predict.py can never disagree.
"""

from pathlib import Path

from domain.customer import CATEGORY_OPTIONS, NUMERIC_FIELDS

# ------------------------------------------------------------------------------
# Paths (backend/ml/config.py -> parents[1] is backend/, parents[2] the repo root)
# ------------------------------------------------------------------------------
# DECISION: the model files are found relative to backend/, not the repo root,
# so the API also works when only the backend/ folder is deployed (Vercel).
BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
RAW_DATA_FILE = ROOT_DIR / "data" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
MODELS_DIR = BACKEND_DIR / "models"
MODEL_FILE = MODELS_DIR / "churn_lr.joblib"
METADATA_FILE = MODELS_DIR / "churn_lr_metadata.json"

# ------------------------------------------------------------------------------
# Data split and model settings (same as the midterm)
# ------------------------------------------------------------------------------
TARGET = "Churn"
RANDOM_STATE = 42
TEST_SIZE = 0.2
MODEL_NAME = "logistic_regression"
MODEL_DISPLAY_NAME = "Logistic Regression"
# DECISION: C = 0.01 is the best value from the midterm GridSearchCV (F1 scoring).
LR_C = 0.01
DECISION_THRESHOLD = 0.5

# Midterm test set results for the tuned Logistic Regression
# (outputs/model_comparison.csv). train.py checks it reproduces them.
MIDTERM_METRICS = {"Accuracy": 0.742, "Precision": 0.510, "Recall": 0.773,
                   "F1": 0.614, "ROC AUC": 0.839}

# ------------------------------------------------------------------------------
# Columns
# ------------------------------------------------------------------------------
INTERNET_ADDONS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                   "TechSupport", "StreamingTV", "StreamingMovies"]
SERVICE_COLS = ["PhoneService", "MultipleLines"] + INTERNET_ADDONS

# Fields a retention team can change with an offer (services, contract,
# billing). Demographics and tenure cannot be changed, so they are left out.
CHANGEABLE_FIELDS = SERVICE_COLS + ["InternetService", "Contract",
                                    "PaperlessBilling", "PaymentMethod"]

# Engineered in FeatureEngineer (midterm engineer_features).
TENURE_GROUPS = ["0-12m", "13-24m", "25-48m", "49-72m"]
ENGINEERED_NUMERIC = ["NumServices", "AvgMonthlySpend"]

# Columns that are one hot encoded with drop="first", in a fixed order.
# Two value columns become one 0/1 column, like the midterm encode_binary.
CATEGORY_COLS = list(CATEGORY_OPTIONS) + ["TenureGroup"]
CATEGORY_LEVELS = {**CATEGORY_OPTIONS, "TenureGroup": TENURE_GROUPS}

# Continuous columns that StandardScaler scales (midterm NUMERIC_COLS).
SCALED_COLS = NUMERIC_FIELDS + ENGINEERED_NUMERIC

# Labels used in the "Why this prediction" chart.
DISPLAY_NAMES = {
    "gender": "Gender",
    "SeniorCitizen": "Senior citizen",
    "Partner": "Partner",
    "Dependents": "Dependents",
    "tenure": "Tenure",
    "PhoneService": "Phone service",
    "MultipleLines": "Multiple lines",
    "InternetService": "Internet",
    "OnlineSecurity": "Online security",
    "OnlineBackup": "Online backup",
    "DeviceProtection": "Device protection",
    "TechSupport": "Tech support",
    "StreamingTV": "Streaming TV",
    "StreamingMovies": "Streaming movies",
    "Contract": "Contract",
    "PaperlessBilling": "Paperless billing",
    "PaymentMethod": "Payment",
    "MonthlyCharges": "Monthly charges",
    "TotalCharges": "Total charges",
    "NumServices": "Number of services",
    "AvgMonthlySpend": "Average monthly spend",
    "TenureGroup": "Tenure group",
}
TOP_FACTORS = 6
