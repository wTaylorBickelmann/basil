"""
LiveVoice class for Gemini Live API with WebSocket streaming.
Class-based implementation similar to the LiveAudio pattern but adapted for WebSocket.
"""
import asyncio
import logging
import traceback
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import WebSocket, WebSocketDisconnect
from google import genai
import json
from datetime import datetime

from .voice_config import MODEL, SEND_SAMPLE_RATE
from .voice_tools import build_tools
from .voice_context import build_context_prefix
from .voice_operations import extract_operations_from_response

# Setup logger
logger = logging.getLogger('LiveVoice')
logger.setLevel(logging.INFO)

# Clear any existing handlers to avoid duplicates
logger.handlers.clear()

# Create logs directory if it doesn't exist
log_dir = Path(__file__).parent.parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

# Setup file handler (overwrites on each run)
log_file = log_dir / "voice_session.log"
file_handler = logging.FileHandler(log_file, mode='w')  # 'w' mode overwrites
file_handler.setLevel(logging.INFO)
file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)

# Also add console handler for real-time monitoring
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter('%(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(console_formatter)
logger.addHandler(console_handler)

# Log session start
logger.info(f"=== Voice Session Started at {datetime.now().isoformat()} ===")
logger.info(f"Log file: {log_file.absolute()}")


class LiveVoice:
    """
    Class-based implementation for Gemini Live API with WebSocket audio streaming.
    Similar to the LiveAudio class pattern but adapted for WebSocket communication.
    """

    def __init__(self, client: genai.Client, websocket: WebSocket, model: str = MODEL):
        """
        Initialize LiveVoice instance.

        Args:
            client: Gemini API client
            websocket: FastAPI WebSocket connection
            model: Model identifier to use
        """
        self.client = client
        self.websocket = websocket
        self.model = model

        # Queues for audio data
        self.audio_queue_to_gemini = asyncio.Queue()
        self.audio_queue_to_client = asyncio.Queue()

        # Store context snapshot
        self.context_snapshot: Optional[Dict[str, Any]] = None

        # Microphone gating - prevents echo/feedback while AI is speaking
        self.is_playing = asyncio.Event()

        # Session reference
        self.session = None

    async def run(self, config: Dict[str, Any]):
        """
        Main entry point to start the live voice session.

        Args:
            config: Configuration dict for the Gemini Live API session
        """
        self.config = config

        try:
            print("LiveVoice: About to connect to Gemini...")
            async with self.client.aio.live.connect(model=self.model, config=config) as session:
                print("LiveVoice: Connected to Gemini session")
                self.session = session
                logger.info("Connected to Gemini. Start speaking!")

                # Send initial connection confirmation
                await self.websocket.send_json({
                    "type": "status",
                    "message": "Connected - start speaking!"
                })
                print("LiveVoice: Sent connection confirmation to client")

                # Create all async tasks
                print("LiveVoice: Creating async tasks...")
                tasks = [
                    asyncio.create_task(self._receive_from_client(), name="receive_from_client"),
                    asyncio.create_task(self._send_to_gemini(), name="send_to_gemini"),
                    asyncio.create_task(self._receive_from_gemini(), name="receive_from_gemini"),
                    asyncio.create_task(self._send_to_client(), name="send_to_client"),
                ]
                print(f"LiveVoice: Created {len(tasks)} tasks")

                # Wait for any task to complete (usually means disconnect or error)
                print("LiveVoice: Waiting for tasks...")
                done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                print(f"LiveVoice: Wait completed - {len(done)} done, {len(pending)} pending")

                # Log which task completed
                for task in done:
                    task_name = task.get_name()
                    try:
                        result = task.result()
                        logger.info(f"Task {task_name} completed with result: {result}")
                    except WebSocketDisconnect:
                        logger.info(f"Task {task_name}: WebSocket disconnected")
                    except Exception as e:
                        logger.error(f"Task {task_name} failed with error: {e}")

                # Cancel remaining tasks
                for task in pending:
                    logger.info(f"Cancelling task: {task.get_name()}")
                    task.cancel()

                # Wait for cancellation to complete
                await asyncio.gather(*pending, return_exceptions=True)

        except WebSocketDisconnect:
            logger.info("WebSocket disconnected")
        except Exception as e:
            logger.error(f"Error in voice session: {e}")
            traceback.print_exc()
            # Attempt to send error to client
            try:
                await self.websocket.send_json({
                    "type": "error",
                    "message": str(e)
                })
            except:
                pass

    async def _receive_from_client(self):
        """
        Continuously receive data from the WebSocket client.
        Handles both audio bytes and JSON messages (context, text).
        """
        try:
            logger.info("Starting _receive_from_client task")
            audio_count = 0
            while True:
                data = await self.websocket.receive()

                if "bytes" in data:
                    # Client sent PCM audio - forward to Gemini
                    audio_bytes = data["bytes"]
                    audio_count += 1

                    # Log only first and every 50th audio chunk to reduce spam
                    if audio_count == 1 or audio_count % 50 == 0:
                        logger.info(f"Received audio chunk #{audio_count} ({len(audio_bytes)} bytes)")

                    # Context handling: Update system instruction instead of sending as text
                    # The Gemini Live API with AUDIO response mode doesn't accept text inputs
                    # Context should be embedded in the system instruction at session creation
                    if self.context_snapshot and audio_bytes:
                        logger.info("Context snapshot received (will be included in system instruction on next session)")
                        # Clear snapshot after first use
                        self.context_snapshot = None

                    await self.audio_queue_to_gemini.put(audio_bytes)

                elif "text" in data:
                    # Client sent text message (context or other metadata)
                    try:
                        message_data = json.loads(data["text"])
                        if message_data.get("type") == "context":
                            # Store context snapshot
                            # Note: With AUDIO-only response mode, we cannot send text to Gemini
                            # Context should be included in the system instruction or ignored
                            logger.info("Received context snapshot from client (stored but not sent to Gemini)")
                            self.context_snapshot = message_data.get("data", {})
                        elif message_data.get("type") == "text":
                            # Text inputs are not supported in AUDIO-only response mode
                            logger.warning("Text message received but cannot be sent in AUDIO-only mode")
                    except json.JSONDecodeError as e:
                        logger.error(f"Error parsing text message: {e}")

        except WebSocketDisconnect:
            logger.info("Client disconnected")
        except asyncio.CancelledError:
            logger.info("Receive from client task cancelled")
        except Exception as e:
            logger.error(f"Error receiving from client: {e}")
            raise

    async def _send_to_gemini(self):
        """
        Continuously send queued audio to Gemini.
        Uses Gemini's built-in voice activity detection (VAD) instead of custom implementation.
        IMPORTANT: Gates microphone while AI is speaking to prevent echo/feedback.
        """
        try:
            logger.info("Starting _send_to_gemini task")
            chunk_count = 0

            while True:
                audio_bytes = await self.audio_queue_to_gemini.get()
                chunk_count += 1

                # CRITICAL: Don't send mic audio while AI is speaking (prevents echo/interruptions)
                # This matches the working implementation's microphone gating
                if self.is_playing.is_set():
                    # Discard audio while playing - don't send to Gemini
                    if chunk_count % 100 == 0:
                        logger.debug(f"Discarding audio chunk #{chunk_count} (AI is speaking)")
                    continue

                # Log only first and every 100th chunk to reduce spam
                if chunk_count == 1 or chunk_count % 100 == 0:
                    logger.info(f"Sent {chunk_count} audio chunks to Gemini")

                # Send with proper mime type including sample rate
                # Let Gemini's built-in VAD handle turn detection - don't send manual end_of_turn signals
                await self.session.send_realtime_input(
                    audio={"data": audio_bytes, "mime_type": f"audio/pcm;rate={SEND_SAMPLE_RATE}"}
                )

        except asyncio.CancelledError:
            logger.info("Send to Gemini task cancelled")
        except Exception as e:
            logger.error(f"Error sending to Gemini: {e}")
            raise

    async def _receive_from_gemini(self):
        """
        Continuously receive model audio output and function calls from Gemini.
        Handles interruptions, audio data, and operations extraction.
        CRITICAL: Outer while True loop keeps receiving across multiple turns!
        """
        try:
            logger.info("Starting _receive_from_gemini task")
            response_count = 0

            # CRITICAL: Outer loop to keep receiving across turns
            # This matches the working implementation's pattern
            while True:
                async for response in self.session.receive():
                    response_count += 1

                    # Log only first, last in greeting burst, and every 20th response
                    if response_count == 1 or response_count % 20 == 0:
                        logger.info(f"Received response #{response_count} from Gemini")

                    server_content = getattr(response, "server_content", None)
                    if not server_content:
                        continue

                    # Handle interruptions
                    if getattr(server_content, "interrupted", False):
                        logger.info("User interrupted - clearing audio queue")
                        # Clear output queue on interruption
                        while not self.audio_queue_to_client.empty():
                            self.audio_queue_to_client.get_nowait()
                        await self.websocket.send_json({
                            "type": "status",
                            "message": "Interrupted"
                        })
                        continue

                    model_turn = getattr(server_content, "model_turn", None)
                    if not model_turn:
                        continue

                    # Extract operations from function calls
                    ops = extract_operations_from_response(response)
                    if ops:
                        logger.info(f"Extracted {len(ops)} operations from response")
                        # Send operations back to client for execution
                        await self.websocket.send_json({
                            "type": "operations",
                            "operations": ops
                        })

                    # Extract audio from response
                    audio_parts = 0
                    for part in model_turn.parts:
                        inline = getattr(part, "inline_data", None)
                        if inline and isinstance(inline.data, (bytes, bytearray)):
                            audio_parts += 1
                            self.audio_queue_to_client.put_nowait(bytes(inline.data))

                    # Only log when we actually get audio
                    if audio_parts > 0 and response_count % 10 == 0:
                        logger.info(f"Queued audio for playback (response #{response_count})")

                # If session.receive() completes, log it and loop back to receive again
                logger.info("Turn completed - waiting for next turn")

        except asyncio.CancelledError:
            logger.info("Receive from Gemini task cancelled")
            raise
        except Exception as e:
            logger.error(f"Error receiving from Gemini: {e}")
            # This error will propagate to TaskGroup and cancel other tasks
            raise

    async def _send_to_client(self):
        """
        Continuously send queued audio to the WebSocket client.
        Gates microphone while sending audio to prevent echo/feedback.
        """
        try:
            logger.info("Starting _send_to_client task")
            response_count = 0
            while True:
                audio_bytes = await self.audio_queue_to_client.get()
                response_count += 1

                # Gate microphone while we have audio to play
                self.is_playing.set()

                # Log only first and every 20th audio chunk sent to client
                if response_count == 1 or response_count % 20 == 0:
                    logger.info(f"Sent {response_count} audio chunks to client (mic gated)")

                # Send binary audio to client
                await self.websocket.send_bytes(audio_bytes)

                # Check if there's more audio queued - if not, ungate mic after a delay
                if self.audio_queue_to_client.empty():
                    # Small delay to ensure audio finishes playing before ungating mic
                    await asyncio.sleep(0.1)  # 100ms delay
                    # Only clear if queue is still empty (prevents race condition)
                    if self.audio_queue_to_client.empty():
                        self.is_playing.clear()
                        logger.debug("Mic ungated - ready for user input")

        except asyncio.CancelledError:
            logger.info("Send to client task cancelled")
        except Exception as e:
            logger.error(f"Error sending to client: {e}")
            raise
