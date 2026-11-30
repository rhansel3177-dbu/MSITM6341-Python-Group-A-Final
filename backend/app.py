"""Flask REST API for the Telco Churn Prediction app.

Run (from the repo root or from backend/), after training the model once:
    python backend/ml/train.py
    python backend/app.py

Endpoints:
    GET  /api/health        -> {"status": "ok", "model": ...}
    GET  /api/dashboard     -> dataset and model numbers for the Dashboard
    POST /api/predict       -> churn probability, risk level, top factors
    POST /api/suggestions   -> retention suggestions (AI with rule fallback)

Structure: create_app() builds and configures the app (the "app factory"
pattern). Tests call create_app() with their own predictor and advisor, and
each feature adds its routes as a Blueprint in backend/api/.
"""

import logging
import os
import sys
from pathlib import Path

# Make "api", "domain", "ml" and "ai" importable when this file runs as a script.
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv  # noqa: E402
from flask import Flask, jsonify  # noqa: E402
from flask_cors import CORS  # noqa: E402

from ai.suggestions import RetentionAdvisor  # noqa: E402
from api.churn_routes import ADVISOR_KEY, PREDICTOR_KEY, churn_bp  # noqa: E402
from api.dashboard_routes import DASHBOARD_KEY, dashboard_bp  # noqa: E402
from api.errors import register_error_handlers  # noqa: E402
from ml.config import ROOT_DIR  # noqa: E402
from ml.dashboard import build_dashboard_summary  # noqa: E402
from ml.data import load_clean_data  # noqa: E402
from ml.predict import ChurnPredictor  # noqa: E402

# The Vite dev server for the React app runs on port 5173 by default.
DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
MAX_REQUEST_BYTES = 16 * 1024  # a customer profile is well under 1 KB


def create_app(predictor=None, advisor=None, dashboard=None):
    """Create and configure the Flask app.

    The model is loaded once here, not per request. If it is missing, the app
    stops at startup with a clear message to run train.py first.

    Parameters:
        predictor (ChurnPredictor or None): None loads backend/models/
        advisor (RetentionAdvisor or None): None reads the AI settings in .env
        dashboard (dict or None): None builds the summary from the CSV and the model metadata
    Returns:
        Flask
    """
    load_dotenv(ROOT_DIR / ".env")
    configure_logging()

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    app.json.sort_keys = False  # keep the JSON keys in the agreed order

    # DECISION: allow only the React dev server by default, not every website.
    origins = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    CORS(app, resources={r"/api/*": {"origins": [o.strip() for o in origins]}})

    app.extensions[PREDICTOR_KEY] = predictor or ChurnPredictor.load()
    app.extensions[ADVISOR_KEY] = advisor or RetentionAdvisor.from_env()
    app.extensions[DASHBOARD_KEY] = dashboard or build_dashboard_summary(
        load_clean_data()[0], app.extensions[PREDICTOR_KEY].metadata)

    register_error_handlers(app)
    app.register_blueprint(churn_bp)
    app.register_blueprint(dashboard_bp)

    @app.get("/api/health")
    def health():
        """Check that the API is up and the model is loaded."""
        return jsonify({"status": "ok", "model": app.extensions[PREDICTOR_KEY].model_name})

    return app


def configure_logging():
    """Log to the console with time and level (LOG_LEVEL in .env, default INFO)."""
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


if __name__ == "__main__":
    create_app().run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )
