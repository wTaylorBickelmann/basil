"""Test script to debug voice assistant connection issues."""
import asyncio
import logging
from api.live_voice import LiveVoice
from api.voice_config import MODEL, SYSTEM_INSTRUCTION
from api.voice_tools import build_tools
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

class MockWebSocket:
    """Mock WebSocket for testing."""

    def __init__(self):
        self.messages = []
        self.closed = False

    async def send_json(self, data):
        print(f"[WS SEND JSON] {data}")
        self.messages.append(data)

    async def send_bytes(self, data):
        print(f"[WS SEND BYTES] {len(data)} bytes")

    async def receive(self):
        # Simulate waiting for client disconnect
        await asyncio.sleep(100)
        raise Exception("Mock disconnect")

    def close(self):
        self.closed = True


async def test_connection():
    """Test the LiveVoice connection."""
    print("Starting LiveVoice test...")

    # Initialize client
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    # Create mock WebSocket
    mock_ws = MockWebSocket()

    # Build config
    config = {
        "response_modalities": ["AUDIO"],
        "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "tools": build_tools(),
    }

    # Create LiveVoice instance
    live_voice = LiveVoice(client, mock_ws, model=MODEL)

    # Try to run (should connect and wait)
    try:
        await asyncio.wait_for(live_voice.run(config), timeout=5.0)
    except asyncio.TimeoutError:
        print("Connection successful! Running for 5 seconds...")
        print(f"Messages sent: {mock_ws.messages}")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_connection())
