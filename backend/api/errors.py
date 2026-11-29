"""JSON error handling shared by every route.

Every error, expected or not, returns {"error": "<message>"} with the right
status code, so React can always show response.error.
"""

import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """An error a route wants to return to the client.

    Attributes:
        message (str): shown to the user
        status (int): HTTP status code, 400 by default
    """

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def error_response(message, status):
    """Build the agreed error body: {"error": message}."""
    return jsonify({"error": message}), status


def register_error_handlers(app):
    """Return JSON instead of HTML pages for every error.

    Parameters:
        app (Flask): the application
    """

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return error_response(error.message, error.status)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # 404 unknown route, 405 wrong method, 413 body too large, and so on.
        return error_response(error.description, error.code)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Log the full stack trace for us, but never send it to the browser.
        logger.exception("Unexpected error: %s", error)
        return error_response("Something went wrong on the server.", 500)
