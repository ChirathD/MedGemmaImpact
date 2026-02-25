"""
ADK FastAPI app entrypoint for TribunalHearing_01 and any other agents in this directory.
Run locally: uvicorn main:app --host 0.0.0.0 --port 8080
Cloud Run: CMD uses uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}
"""
import os

from google.adk.cli.fast_api import get_fast_api_app

# Discover agents from subdirs of this directory (e.g. TribunalHearing_01/)
_agents_dir = os.path.dirname(os.path.abspath(__file__))
_session_db_url = os.environ.get("SESSION_DB_URL")  # optional; default SQLite .adk/session.db

app = get_fast_api_app(
    agents_dir=_agents_dir,
    web=False,
    session_db_url=_session_db_url,
)
