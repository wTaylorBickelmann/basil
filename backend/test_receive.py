"""Test if session.receive() stays open."""
import asyncio
from api.voice_config import MODEL, SYSTEM_INSTRUCTION
from api.voice_tools import build_tools
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

async def test_receive():
    """Test session.receive() behavior."""
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    config = {
        "response_modalities": ["AUDIO"],
        "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "tools": build_tools(),
    }

    print("Connecting...")

    async with client.aio.live.connect(model=MODEL, config=config) as session:
        print("Connected! Starting receive loop...")

        count = 0
        async for response in session.receive():
            count += 1
            print(f"Received response {count}: {response}")

            if count >= 5:
                print("Received 5 responses, breaking...")
                break

        print("Receive loop completed. Waiting 5 seconds...")
        await asyncio.sleep(5)
        print("Done!")

if __name__ == "__main__":
    asyncio.run(test_receive())
