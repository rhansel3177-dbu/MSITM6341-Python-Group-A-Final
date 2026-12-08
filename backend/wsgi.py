"""Production entry point: exposes the Flask app as `app`.

Vercel (see backend/vercel.json) and any WSGI server, such as
gunicorn wsgi:app, load this module. app.py stays an app factory, so
the tests can still build apps with their own predictor and advisor.

On Vercel the settings come from the project's Environment Variables
(AI_API_KEY, AI_BASE_URL, AI_MODEL, CORS_ORIGINS), not from a .env file.
"""

from app import create_app

app = create_app()
