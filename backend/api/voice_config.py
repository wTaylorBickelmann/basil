"""
Configuration constants for Gemini Live API voice streaming.
"""

# Model configuration
MODEL = "gemini-2.5-flash-native-audio-preview-12-2025"

# Audio configuration
CHANNELS = 1
SEND_SAMPLE_RATE = 16000
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE = 1024
DTYPE = "int16"  # 16-bit PCM

# System instruction for the voice assistant
SYSTEM_INSTRUCTION = """You are Basil, a personal AI scheduling assistant.
You help users manage tasks, goals, and schedules. Be concise and helpful.
When users tell you about tasks, acknowledge them and offer to help organize or schedule them.
Keep your responses brief and conversational.

You have access to the user's current tasks, goals, events, and schedule. Use the provided functions to create or update items when the user asks."""
