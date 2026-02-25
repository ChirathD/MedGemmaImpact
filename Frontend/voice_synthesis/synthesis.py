"""
Google Cloud Text-to-Speech (v1beta1 / Gemini TTS).
Speaker -> voice: tribunal_chair -> Charon, psychiatrist -> Kore, patient -> no synthesis.
"""
import os
from pathlib import Path

from google.api_core.client_options import ClientOptions
from google.cloud import texttospeech_v1beta1 as texttospeech

TTS_LOCATION = "global"
API_ENDPOINT = (
    f"{TTS_LOCATION}-texttospeech.googleapis.com"
    if TTS_LOCATION != "global"
    else "texttospeech.googleapis.com"
)
MODEL = "gemini-2.5-flash-tts"
LANGUAGE_CODE = "en-us"

# Speaker role -> Gemini TTS voice name (patient is not synthesized)
SPEAKER_VOICES = {
    "tribunal_chair": "Charon",
    "psychiatrist": "Kore",
}


def text_to_speech(
    text: str,
    speaker: str,
    output_path: str | Path | None = None,
    use_rest: bool = True,
    prompt: str | None = None,
) -> Path | None:
    """
    Convert text to speech using Google Cloud TTS (v1beta1, Gemini model).
    Speaker must be tribunal_chair or psychiatrist; for patient, returns None (no synthesis).
    prompt: optional style hint (e.g. "Read aloud with Indian accent"); passed through if API supports it.
    Saves MP3 and returns path, or None if skipped/failed.
    """
    if not text or speaker == "patient":
        return None
    voice_name = SPEAKER_VOICES.get(speaker)
    if not voice_name:
        return None

    client = texttospeech.TextToSpeechClient(
        client_options=ClientOptions(api_endpoint=API_ENDPOINT),
        transport="rest" if use_rest else "grpc",
    )
    synthesis_input = texttospeech.SynthesisInput(
        text=text,
        **({"prompt": prompt} if prompt else {}),
    )
    voice = texttospeech.VoiceSelectionParams(
        name=voice_name,
        language_code=LANGUAGE_CODE,
        model_name=MODEL,
    )
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3,
    )
    response = client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config,
    )

    if output_path is None:
        output_path = Path("tts_output.mp3")
    output_path = Path(output_path)
    output_path.write_bytes(response.audio_content)
    return output_path
