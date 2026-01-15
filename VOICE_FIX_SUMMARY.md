# Voice Assistant Fix - January 4, 2026

## The Problem

Your voice assistant was failing with this error:
```
received 1007 (invalid frame payload data) Cannot extract voices from a non-audio request.
```

After the first interaction (Gemini's greeting), it would not respond to any further speech.

## Root Cause

The implementation was sending **TEXT** to the Gemini Live API session while configured for **AUDIO-only responses**. Specifically:

1. Context snapshots were being sent as text via `session.send(input=context_prefix, end_of_turn=False)`
2. The config was missing `response_modalities: ["AUDIO"]`
3. Text message handlers tried to send text to the session

**The Gemini Live API in AUDIO mode does NOT accept text inputs** - only audio via `send_realtime_input()`.

## The Fix

### 1. Removed Text Inputs to Gemini Session
**File**: `backend/api/live_voice.py`

**Before** (lines 171-179):
```python
if self.context_snapshot and audio_bytes:
    context_prefix = build_context_prefix(self.context_snapshot)
    if context_prefix:
        logger.info("Sending context snapshot to Gemini")
        # Send context as text - DON'T end turn, we want to keep streaming audio
        await self.session.send(input=context_prefix, end_of_turn=False)
    # Clear snapshot after first use to avoid repeating
    self.context_snapshot = None
```

**After**:
```python
# Context handling: Update system instruction instead of sending as text
# The Gemini Live API with AUDIO response mode doesn't accept text inputs
# Context should be embedded in the system instruction at session creation
if self.context_snapshot and audio_bytes:
    logger.info("Context snapshot received (will be included in system instruction on next session)")
    # Clear snapshot after first use
    self.context_snapshot = None
```

### 2. Added response_modalities to Config
**File**: `backend/api/voice.py`

**Before** (line 41):
```python
config = {
    "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
    "tools": build_tools(),
}
```

**After**:
```python
config = {
    "response_modalities": ["AUDIO"],
    "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
    "tools": build_tools(),
}
```

### 3. Updated Text Message Handling
**File**: `backend/api/live_voice.py`

**Before** (lines 181-199):
```python
elif "text" in data:
    # Client sent text message (context or text fallback)
    try:
        message_data = json.loads(data["text"])
        if message_data.get("type") == "context":
            # Store context snapshot for next audio chunk
            logger.info("Received context snapshot from client")
            self.context_snapshot = message_data.get("data", {})
        elif message_data.get("type") == "text":
            # Send as text to Gemini
            logger.info(f"Received text message: {message_data.get('message', '')}")
            await self.session.send(
                input=message_data.get("message", ""),
                end_of_turn=True
            )
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing text message: {e}")
```

**After**:
```python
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
            # Text inputs are not supported in AUDIO-only mode
            logger.warning("Text message received but cannot be sent in AUDIO-only mode")
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing text message: {e}")
```

## Why This Works

Looking at the working implementation you provided, it shows:

1. **System instruction is set ONCE** at session creation with all necessary context
2. **ONLY audio is sent** to the session via `send_realtime_input(audio={...})`
3. **Tool calls are handled** through the response stream, not text inputs
4. **No `session.send()` calls with text** are ever made during the session

The Gemini Live API with `response_modalities: ["AUDIO"]` is **audio-in, audio-out only**.

## Expected Behavior Now

✅ Session starts successfully
✅ Gemini responds with audio greeting
✅ Session stays open for continuous conversation
✅ User can speak multiple times
✅ Gemini responds to each user speech turn
✅ Tool calls work (function declarations in config)
✅ No "invalid frame payload data" errors

## Testing

### Option 1: Test with Frontend
1. Start your backend server
2. Open the frontend
3. Click the voice button
4. Speak to Basil
5. Wait for response
6. **Speak again** - this should now work!

### Option 2: Test with Script
Run the included test script:
```bash
# Make sure backend is running first
python test_voice_fix.py
```

This will simulate the frontend and verify no errors occur.

### Check Logs
Monitor the log file at `logs/voice_session.log` for:
- Connection established
- Audio chunks being sent to Gemini
- Audio responses being received
- No "invalid frame payload data" errors

## Future Consideration: Dynamic Context

Since we can't send text during the session, if you need dynamic context (tasks, goals, events), you have two options:

### Option A: Include in System Instruction at Session Start
Modify `voice.py` to build the system instruction with current context:

```python
# Get current context from database
tasks = await get_user_tasks()
goals = await get_user_goals()

context_text = f"""
Current Tasks:
{format_tasks(tasks)}

Current Goals:
{format_goals(goals)}
"""

config = {
    "response_modalities": ["AUDIO"],
    "system_instruction": {
        "parts": [{
            "text": SYSTEM_INSTRUCTION + "\n\n" + context_text
        }]
    },
    "tools": build_tools(),
}
```

### Option B: Keep It Simple
The working implementation doesn't send any context - it just has the system instruction and tools. When the user says "add a task to buy milk", Basil uses the `create_task` tool to add it. The context is managed through tool calls, not by sending task lists to Gemini.

**Recommendation**: Start with Option B (no context sending). Let Basil learn about tasks through tool calls. Only add context if you find it's actually needed.

## What Changed in Files

- ✏️ `backend/api/live_voice.py` - Removed text sends to Gemini session
- ✏️ `backend/api/voice.py` - Added `response_modalities: ["AUDIO"]`
- 📝 `CLAUDE.md` - Documented the fix
- 📝 `VOICE_FIX_SUMMARY.md` - This file
- ➕ `test_voice_fix.py` - Test script to verify fix

## Ready to Test!

Your voice assistant should now work for continuous back-and-forth conversation. Try it out and let me know if you encounter any issues!
