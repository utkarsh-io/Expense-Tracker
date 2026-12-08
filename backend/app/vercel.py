"""Vercel entrypoint with the API mounted below the public /api path."""

from app.main import create_app

app = create_app(api_prefix="/api")
