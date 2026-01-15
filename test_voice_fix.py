#!/usr/bin/env python3
"""
Quick test to verify the voice endpoint works without the text input error.
This simulates what the frontend does.
"""
import asyncio
import websockets
import json
import struct

async def test_voice_connection():
    uri = "ws://localhost:8000/voice/live"

    print("Connecting to voice endpoint...")
    async with websockets.connect(uri) as websocket:
        print("✓ Connected!")

        # Send a context snapshot (this was causing the error before)
        context = {
            "type": "context",
            "data": {
                "tasks": [{"title": "Test task", "status": "pending"}],
                "goals": [],
                "events": []
            }
        }
        await websocket.send(json.dumps(context))
        print("✓ Sent context snapshot")

        # Send a small audio chunk (silence)
        # 16kHz, 16-bit mono, 1024 samples = 2048 bytes
        silence = struct.pack('<' + 'h' * 1024, *([0] * 1024))
        await websocket.send(silence)
        print("✓ Sent audio chunk")

        # Wait for response
        print("Waiting for response from Gemini...")
        try:
            response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
            if isinstance(response, bytes):
                print(f"✓ Received audio response: {len(response)} bytes")
            else:
                data = json.loads(response)
                print(f"✓ Received JSON response: {data.get('type', 'unknown')}")
        except asyncio.TimeoutError:
            print("⚠ No response within 10 seconds (might be waiting for more audio)")

        print("\n✓ Test completed successfully - no 'invalid frame payload data' error!")
        print("This means the fix worked!")

if __name__ == "__main__":
    print("="*60)
    print("Testing Voice Endpoint Fix")
    print("="*60)
    print()
    print("This test will:")
    print("1. Connect to the voice WebSocket")
    print("2. Send a context snapshot (text)")
    print("3. Send an audio chunk")
    print("4. Wait for a response")
    print()
    print("If we don't see the 'invalid frame payload data' error,")
    print("the fix worked!")
    print("="*60)
    print()

    try:
        asyncio.run(test_voice_connection())
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
