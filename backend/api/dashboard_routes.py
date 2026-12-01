"""Dashboard screen endpoint.

GET /api/dashboard -> total customers, churn rate, churn by contract,
                      model results and customers by risk level

The summary is built once in create_app() and stored in app.extensions.
"""

from flask import Blueprint, current_app, jsonify

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")

DASHBOARD_KEY = "dashboard_summary"


@dashboard_bp.get("/dashboard")
def dashboard():
    """Return the Dashboard numbers (same for every request)."""
    return jsonify(current_app.extensions[DASHBOARD_KEY])
