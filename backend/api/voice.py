"""
FastAPI WebSocket endpoint for Gemini Live API voice streaming.
Refactored to use class-based LiveVoice implementation.
"""
from fastapi import APIRouter, WebSocket
from google import genai
import os
from dotenv import load_dotenv

from .live_voice import LiveVoice
from .voice_config import MODEL, SYSTEM_INSTRUCTION
from .voice_tools import build_tools

load_dotenv()

router = APIRouter(prefix="/voice")

# Configure Gemini client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


@router.websocket("/live")
async def voice_live(websocket: WebSocket):
    """
    WebSocket endpoint for Gemini native audio streaming with function calling.

    Client sends:
    - PCM audio chunks (16kHz, 16-bit, mono) as bytes
    - Context snapshot as JSON message

    Server sends:
    - Audio responses from Gemini as bytes
    - Status updates and operations as JSON
    """
    print("WebSocket endpoint called - accepting connection")
    await websocket.accept()
    print("WebSocket accepted")

    try:
        # Build configuration for the session
        # IMPORTANT: response_modalities must include AUDIO for voice output
        config = {
            "response_modalities": ["AUDIO"],
            "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "tools": build_tools(),
        }
        print("Config built, creating LiveVoice instance")

        # Create and run the LiveVoice session
        live_voice = LiveVoice(client, websocket, model=MODEL)
        print("LiveVoice instance created, running...")
        await live_voice.run(config)
        print("LiveVoice.run() completed")
    except Exception as e:
        print(f"ERROR in voice_live endpoint: {e}")
        import traceback
        traceback.print_exc()
