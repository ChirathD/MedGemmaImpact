"""
Flask backend for tribunal hearing chat: proxies agent API and serves TTS audio.
Run from MedGemma: python webapp/app.py   or   flask --app webapp.app run
"""
import json
import os
import sys
import tempfile

import requests

# Add parent (MedGemma) to path so we can import call_agent and voice_synthesis
_medgemma = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _medgemma not in sys.path:
    sys.path.insert(0, _medgemma)

# Load .env from project root and cwd (for SUPABASE_SERVICE_ROLE_KEY, etc.)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(_medgemma, ".env"))
    load_dotenv()  # also load .env from current working directory
except ImportError:
    pass

from flask import Flask, Response, jsonify, request
from flask_cors import CORS

# Import after path is set
import call_agent as agent
from voice_synthesis import text_to_speech

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

# Supabase Storage: update participants_information.json with selected chair/psych names
PARTICIPANTS_JSON_PUBLIC_URL = (
    "https://wezdottyiobbukhfvrfx.supabase.co/storage/v1/object/public"
    "/ColorPickerAssests/tribunal_hearing_data/participants_information.json"
)
SUPABASE_STORAGE_UPLOAD_URL = (
    "https://wezdottyiobbukhfvrfx.supabase.co/storage/v1/object"
    "/ColorPickerAssests/tribunal_hearing_data/participants_information.json"
)


@app.route("/")
def index():
    return app.send_static_file("landing.html")


@app.route("/characters")
def characters():
    return app.send_static_file("characters.html")


@app.route("/chat")
def chat():
    return app.send_static_file("chat.html")


@app.route("/api/session", methods=["POST"])
def create_session():
    """Create a new session; returns { session_id }."""
    session_id = agent.start_new_session()
    return jsonify({"session_id": session_id})


@app.route("/api/run_agent", methods=["POST"])
def run_agent():
    """
    Body: { message, session_id }.
    Returns: { session_id, speaker, message } or error.
    """
    data = request.get_json() or {}
    message = (data.get("message") or "").strip()
    session_id = data.get("session_id")
    if not message:
        return jsonify({"error": "message is required"}), 400
    if not session_id:
        session_id = agent.start_new_session()
    try:
        events = agent.run_agent(message, session_id=session_id)
    except Exception as e:
        return jsonify({"error": str(e)}), 502
    last = agent.get_last_message(events)
    if not last:
        return jsonify({"error": "No response", "session_id": session_id}), 502
    speaker, msg = agent.parse_speaker_and_message(last)
    return jsonify({
        "session_id": session_id,
        "speaker": speaker or "unknown",
        "message": msg,
    })


INDIAN_ACCENT_CHARACTERS = {"Rajesh Gupta", "Dr. Priya Sharma"}


@app.route("/api/tts", methods=["POST"])
def tts():
    """
    Body: { text, speaker [, character_name ] }.
    speaker must be tribunal_chair or psychiatrist.
    If character_name is Rajesh Gupta or Dr. Priya Sharma, uses "Read aloud with Indian accent"; else no prompt.
    Returns: MP3 audio binary.
    """
    data = request.get_json() or {}
    text = (data.get("text") or "").strip()
    text = text.replace("*", "")  # strip markdown bold/italic before TTS
    text = " ".join(text.split())  # collapse runs of whitespace
    speaker = (data.get("speaker") or "").strip()
    character_name = (data.get("character_name") or "").strip()
    if not text or not speaker or speaker == "patient":
        return jsonify({"error": "text and speaker (tribunal_chair or psychiatrist) required"}), 400
    prompt = "Read aloud with Indian accent" if character_name in INDIAN_ACCENT_CHARACTERS else ""
    path = None
    try:
        fd, path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)
        out = text_to_speech(text, speaker, prompt=prompt, output_path=path)
        if not out or not out.exists():
            return jsonify({"error": "TTS failed"}), 500
        with open(path, "rb") as f:
            audio_bytes = f.read()
        return Response(audio_bytes, mimetype="audio/mpeg")
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if path and os.path.exists(path):
            try:
                os.unlink(path)
            except OSError:
                pass


@app.route("/api/update_participants", methods=["POST"])
def update_participants():
    """
    Body: { tribunal_chair_name, psychiatrist_name }.
    Fetches current participants_information.json from Supabase, updates
    tribunal_chair.name and psychiatrist.name, uploads back (requires
    SUPABASE_SERVICE_ROLE_KEY in env).
    """
    data = request.get_json() or {}
    chair_name = (data.get("tribunal_chair_name") or "").strip()
    psych_name = (data.get("psychiatrist_name") or "").strip()
    if not chair_name or not psych_name:
        return jsonify({"error": "tribunal_chair_name and psychiatrist_name required"}), 400

    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not service_key:
        return jsonify({"error": "SUPABASE_SERVICE_ROLE_KEY not configured"}), 503

    try:
        r = requests.get(PARTICIPANTS_JSON_PUBLIC_URL, timeout=10)
        r.raise_for_status()
        payload = r.json()
    except requests.RequestException as e:
        return jsonify({"error": f"Failed to fetch participants JSON: {e}"}), 502
    except ValueError as e:
        return jsonify({"error": f"Invalid participants JSON: {e}"}), 502

    if "tribunal_chair" not in payload:
        payload["tribunal_chair"] = {}
    if "psychiatrist" not in payload:
        payload["psychiatrist"] = {}
    payload["tribunal_chair"]["name"] = chair_name
    payload["psychiatrist"]["name"] = psych_name

    try:
        body = json.dumps(payload, indent=2)
        upload = requests.post(
            SUPABASE_STORAGE_UPLOAD_URL,
            data=body.encode("utf-8"),
            headers={
                "Authorization": f"Bearer {service_key}",
                "Content-Type": "application/json",
                "x-upsert": "true",
            },
            timeout=15,
        )
        if not upload.ok:
            return (
                jsonify({"error": f"Supabase upload failed: {upload.status_code} {upload.text}"}),
                502,
            )
    except requests.RequestException as e:
        return jsonify({"error": f"Failed to upload participants JSON: {e}"}), 502

    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
