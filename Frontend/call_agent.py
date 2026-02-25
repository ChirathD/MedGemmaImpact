"""
Example: call the TribunalHearing_01 agent via the Cloud Run API using requests.
Set APP_URL (and optionally user_id/session_id) once; then call run_agent(message).

TTS: voice_synthesis package (Google Cloud TTS v1beta1); tribunal_chair -> Charon, psychiatrist -> Kore.
"""
import json
import os
import uuid

import requests

from voice_synthesis import text_to_speech

# Optional: set GOOGLE_APPLICATION_CREDENTIALS for local dev (TTS); Cloud Run uses default credentials
_if_creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
_local_creds = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smart-iskole-147c919cf2d8.json")
if not _if_creds and os.path.isfile(_local_creds):
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _local_creds

# --- Agent API (override with AGENT_APP_URL / AGENT_APP_NAME in production) ---
APP_URL = os.environ.get("AGENT_APP_URL", "https://tribunal-hearing-01-582312997189.asia-southeast1.run.app")
APP_NAME = os.environ.get("AGENT_APP_NAME", "TribunalHearing_01")
USER_ID = os.environ.get("AGENT_USER_ID", "user_1")
SESSION_ID = os.environ.get("AGENT_SESSION_ID", "session_1")


def _parse_sse_response(response: requests.Response) -> list[dict]:
    """Parse Server-Sent Events response from /run_sse into a list of event dicts."""
    events = []
    for line in response.text.strip().split("\n"):
        if line.startswith("data: "):
            payload = line[6:]  # strip "data: "
            if payload.strip() == "[DONE]" or not payload.strip():
                continue
            try:
                events.append(json.loads(payload))
            except json.JSONDecodeError:
                pass
    return events


def run_agent(
    message: str,
    streaming: bool = False,
    *,
    user_id: str | None = None,
    session_id: str | None = None,
) -> list[dict] | requests.Response:
    """
    Send a message to the agent. Returns a list of event dicts (or raw Response if streaming=True).
    /run_sse always returns SSE format, so we parse it into events.
    """
    uid = user_id or USER_ID
    sid = session_id or SESSION_ID
    url = f"{APP_URL}/run_sse"
    payload = {
        "app_name": APP_NAME,
        "user_id": uid,
        "session_id": sid,
        "new_message": {
            "role": "user",
            "parts": [{"text": message}],
        },
        "streaming": streaming,
    }
    r = requests.post(url, json=payload, timeout=120)
    r.raise_for_status()
    if streaming:
        return r
    return _parse_sse_response(r)


def get_last_message(events: list[dict]) -> str | None:
    """Extract the last agent text from a list of run_sse events (content.parts[].text)."""
    for event in reversed(events):
        content = event.get("content") or {}
        for part in content.get("parts") or []:
            if "text" in part and part["text"]:
                return part["text"]
    return None


def parse_speaker_and_message(last_text: str) -> tuple[str | None, str]:
    """
    Parse agent output into (speaker, message). Agent may return JSON like
    {"speaker": "tribunal_chair", "message": "..."}. Returns (None, last_text) if not JSON.
    """
    text = (last_text or "").strip()
    if not text:
        return None, ""
    try:
        data = json.loads(text)
        if isinstance(data, dict) and "speaker" in data and "message" in data:
            return data["speaker"].strip(), (data["message"] or "").strip()
    except (json.JSONDecodeError, TypeError):
        pass
    return None, text


def start_new_session(user_id: str | None = None) -> str:
    """
    Start a new session (new conversation). Returns the new session_id.

    Usage:
        session_id = start_new_session()
        run_agent("Hello", session_id=session_id)
    """
    new_sid = str(uuid.uuid4())
    uid = user_id or USER_ID
    url = f"{APP_URL}/apps/{APP_NAME}/users/{uid}/sessions/{new_sid}"
    r = requests.post(url, json={}, timeout=10)
    r.raise_for_status()
    return new_sid


def ensure_session():
    """Create or update the session for current USER_ID/SESSION_ID (optional)."""
    url = f"{APP_URL}/apps/{APP_NAME}/users/{USER_ID}/sessions/{SESSION_ID}"
    r = requests.post(url, json={}, timeout=10)
    r.raise_for_status()
    return r.json()


if __name__ == "__main__":
    # Start a new conversation (required: run_sse returns 404 if session doesn't exist)
    new_sid = start_new_session()
    print(f"New session: {new_sid}")

    events = run_agent(
        "Good morning. I would like to open the tribunal hearing.",
        session_id=new_sid,
    )
    last = get_last_message(events)
    if not last:
        print("Events:", events)
        raise SystemExit(1)

    speaker, message = parse_speaker_and_message(last)
    print("Agent:", {"speaker": speaker or "(unknown)", "message": message[:200] + "..." if len(message) > 200 else message})

    # TTS: tribunal_chair -> Charon, psychiatrist -> Kore, patient -> skip
    if speaker and speaker != "patient":
        audio_path = text_to_speech(message, speaker)
        if audio_path:
            print(f"TTS saved: {audio_path.resolve()}")
    elif speaker == "patient":
        print("(Patient: no TTS)")
