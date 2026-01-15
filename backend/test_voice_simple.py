"""Simple test to verify LiveVoice stays connected."""
import asyncio
from api.voice_config import MODEL, SYSTEM_INSTRUCTION
from api.voice_tools import build_tools
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

async def test_simple():
    """Test basic Gemini Live API connection."""
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    config = {
        "response_modalities": ["AUDIO"],
        "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "tools": build_tools(),
    }

    print("Connecting to Gemini Live API...")

    async with client.aio.live.connect(model=MODEL, config=config) as session:
        print("Connected! Waiting...")

        # Just wait and see if the connection stays alive
        await asyncio.sleep(10)

        print("Connection stayed alive for 10 seconds!")

if __name__ == "__main__":
    try:
        asyncio.run(test_simple())
    except KeyboardInterrupt:
        print("\nStopped")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
