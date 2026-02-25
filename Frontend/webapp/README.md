# Tribunal Hearing Web Chat

Small chat UI that talks to the TribunalHearing_01 agent: you send messages at the start and whenever the **patient** is the next speaker. For **tribunal_chair** and **psychiatrist** turns, the app auto-continues the conversation and plays each response as TTS.

## Setup

From the **MedGemma** project root (parent of `webapp`):

```bash
pip install -r webapp/requirements.txt
```

Set `GOOGLE_APPLICATION_CREDENTIALS` if needed for TTS (see main project).

For **Start Simulation** (character selection): set `SUPABASE_SERVICE_ROLE_KEY` so the app can update `participants_information.json` on Supabase Storage with the selected tribunal chair and psychiatrist names before the first LLM call.

## Run

From **MedGemma** (so `call_agent` and `voice_synthesis` can be imported):

```bash
python webapp/app.py
```

Or:

```bash
flask --app webapp.app run
```

Then open http://127.0.0.1:5000 in a browser.

## Flow

1. Type a message and click **Send** (or Enter) to start.
2. Agent replies with a speaker and message. **Tribunal Chair** and **Psychiatrist** replies are played as voice and the app automatically requests the next turn until the agent returns **Patient**.
3. When the next speaker is **Patient**, the status asks you to type the patient’s response. Type and send; the cycle continues.
