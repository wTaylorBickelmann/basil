import os
import tempfile
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()


class STTService:
    """Service for speech-to-text transcription."""

    def __init__(self):
        # For v1, STT is a placeholder
        # In production, integrate OpenAI Whisper or Google Speech-to-Text API
        pass

    async def transcribe(self, audio_data: bytes, mime_type: str = "audio/mp4") -> Dict[str, Any]:
        """
        Transcribe audio to text.

        Args:
            audio_data: Raw audio bytes
            mime_type: MIME type of the audio (default: audio/mp4 for iOS Safari)

        Returns:
            Dict with 'transcript' and optional 'confidence'
        """
        # NOTE: Gemini SDK audio transcription not available in current version
        # For production, integrate OpenAI Whisper or Google Speech-to-Text API
        # For now, return a helpful message

        try:
            audio_size_kb = len(audio_data) / 1024
            return {
                "transcript": f"[Audio transcription temporarily unavailable - received {audio_size_kb:.1f}KB audio. Please type your message instead, or integrate a dedicated STT service like OpenAI Whisper.]",
                "confidence": None
            }

        except Exception as e:
            return {
                "transcript": "",
                "error": str(e)
            }

    def _get_extension(self, mime_type: str) -> str:
        """Get file extension from MIME type."""
        mime_to_ext = {
            "audio/mp4": ".m4a",
            "audio/mpeg": ".mp3",
            "audio/wav": ".wav",
            "audio/webm": ".webm",
            "audio/ogg": ".ogg"
        }
        return mime_to_ext.get(mime_type, ".m4a")
