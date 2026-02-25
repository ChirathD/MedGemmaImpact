"""Voice synthesis (Google Cloud TTS) for tribunal speakers: Charon, Kore; patient not synthesized."""

from .synthesis import (
    SPEAKER_VOICES,
    text_to_speech,
)

__all__ = ["text_to_speech", "SPEAKER_VOICES"]
