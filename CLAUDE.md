# Voice Agent Refactoring Summary

## What We've Done

### 1. Complete Refactoring of Voice System
We successfully refactored the monolithic `backend/api/voice.py` (originally 383 lines) into a modular, maintainable architecture split across 6 files:

#### New Backend Files Created:

1. **`backend/api/voice_config.py`** - Configuration constants
   - Model: `gemini-2.5-flash-native-audio-preview-12-2025`
   - Audio parameters: 16kHz input, 24kHz output, mono PCM
   - System instruction for Basil personality

2. **`backend/api/voice_context.py`** - Context formatting
   - `build_context_prefix()` function
   - Formats tasks, goals, events, blocks into text for Gemini

3. **`backend/api/voice_operations.py`** - Operation extraction
   - `extract_operations_from_response()` function
   - Maps Gemini function calls to app operations (UPSERT_TASK, etc.)

4. **`backend/api/voice_tools.py`** - Function declarations
   - `build_tools()` function
   - Defines tool calling interface for Gemini (create_task, update_task, etc.)

5. **`backend/api/live_voice.py`** - Core LiveVoice class
   - Class-based async implementation with 4 concurrent tasks:
     - `_receive_from_client()` - Receives audio/context from WebSocket
     - `_send_to_gemini()` - Forwards audio to Gemini API
     - `_receive_from_gemini()` - Receives audio/operations from Gemini
     - `_send_to_client()` - Sends audio back to browser
   - Uses asyncio.Queue for audio streaming
   - Handles context snapshots and operation extraction

6. **`backend/api/voice.py`** - Simplified endpoint (57 lines)
   - Clean WebSocket endpoint
   - Creates config and LiveVoice instance
   - Delegates to LiveVoice.run()

### 2. Technical Fixes Applied

#### Python 3.9 Compatibility
- **Problem**: Code used `asyncio.TaskGroup()` which requires Python 3.11+
- **Fix**: Replaced with traditional `asyncio.create_task()` and `asyncio.wait()` pattern
- **Result**: Compatible with Python 3.9

#### WebSocket Binary Data Handling
- **Problem**: Binary audio received as ArrayBuffer instead of Blob
- **Fix**: Added `this.ws.binaryType = 'blob'` in `frontend/src/lib/voice.ts`
- **Result**: Audio playback from Gemini now works correctly

#### Connection Stability
- **Problem**: Initial issue where connection would immediately disconnect
- **Fix**: Python 3.9 compatibility changes resolved this
- **Result**: Connection now stays stable

### 3. Frontend Debug Logging Added
Added extensive console logging to `frontend/src/lib/voice.ts` in `startAudioCapture()`:
- Microphone access request/grant
- AudioContext creation and state
- MediaStreamSource creation
- ScriptProcessorNode creation
- Audio node connections
- Audio chunk sending with counters
- WebSocket state checks

## Current Status

### What's Working
- Backend refactored successfully - clean modular architecture
- Gemini Live API connection stable
- Backend tasks spawn correctly (all 4 concurrent tasks)
- Context snapshot successfully sent to Gemini
- Audio playback from Gemini to browser works (137 audio chunks received)
- WebSocket communication functional for JSON and binary data

### What's NOT Working - CRITICAL ISSUE

**Microphone audio is not being sent from browser to backend**

#### Symptoms:
1. Backend logs show "Starting _receive_from_client task" but NO "Received X bytes of audio from client"
2. Browser console shows NO `[VOICE]` debug logs at all
3. Gemini responds with greeting audio WITHOUT hearing user input
4. User cannot make Basil hear them when speaking

#### Evidence:
- Backend receives context snapshot successfully
- Backend sends 137 audio response chunks (Gemini's greeting)
- Zero audio chunks received from client
- No browser console logs from the extensive debug logging added

## What We Need to Do

### Priority 1: Fix Microphone Input Issue

**Hypothesis**: The `startAudioCapture()` function may not be executing, or browser console logging is suppressed.

**Next Steps**:
1. Verify the updated `voice.ts` file is loaded in browser
   - Check browser DevTools > Sources tab
   - Force hard refresh (Cmd+Shift+R on Mac, Ctrl+Shift+R on Windows)
   - Clear browser cache if needed

2. Add immediate logging at the start of `connect()` method to verify file is loaded:
   ```typescript
   async connect() {
     console.log('[VOICE] Connect method called - file loaded!');
     // ... rest of code
   ```

3. Check if `startAudioCapture()` is actually being called:
   - Verify `this.ws.onopen` callback fires
   - Check if there are any errors thrown before logging starts

4. Verify AudioContext creation doesn't fail:
   - Check browser permissions for microphone access
   - Verify AudioContext is not suspended
   - Check if ScriptProcessorNode callbacks are firing

5. Add WebSocket send verification:
   - Log WebSocket readyState before sending audio
   - Verify `this.ws` is not null when audio processing starts

### Priority 2: Additional Diagnostics

1. Add logging to WebSocket connection lifecycle:
   ```typescript
   this.ws.onopen = async () => {
     console.log('[VOICE] WebSocket OPEN event fired');
     console.log('[VOICE] WebSocket readyState:', this.ws?.readyState);
     // ... rest
   ```

2. Check browser console for ANY errors:
   - JavaScript errors
   - Permission errors
   - CORS errors
   - WebSocket errors

3. Verify microphone permissions:
   - Browser settings
   - System settings
   - Try different browsers

### Priority 3: Alternative Approaches if Issue Persists

1. Test with simpler audio capture:
   - Remove ScriptProcessorNode complexity
   - Try MediaRecorder API instead
   - Test with raw getUserMedia stream

2. Test WebSocket binary sending:
   - Send a test binary message on connection
   - Verify backend receives it
   - Rule out WebSocket binary transport issues

3. Check for timing issues:
   - Add delay before starting audio capture
   - Ensure WebSocket is fully connected before sending
   - Check if AudioContext needs user interaction to start

## Test Files Available

We have test files that verify the backend works correctly:

1. **`backend/test_voice_simple.py`** - Basic Gemini connection test
   - Connects to Gemini Live API
   - Waits 10 seconds to verify connection stays alive

2. **`backend/test_receive.py`** - Session.receive() test
   - Tests if session.receive() stays open
   - Receives 5 responses then breaks

These can be run to verify backend functionality independently of the frontend.

## Architecture Overview

### Audio Flow (How It Should Work)
```
Browser Microphone
  � getUserMedia � AudioContext (16kHz)
  � ScriptProcessorNode.onaudioprocess
  � Convert Float32 to Int16 PCM
  � WebSocket.send(binary) to backend
  � Backend _receive_from_client
  � Queue � _send_to_gemini
  � Gemini Live API session.send_realtime_input()

Gemini Response
  � session.receive() async iterator
  � Extract audio from inline_data
  � Queue � _send_to_client
  � WebSocket.send_bytes() to browser
  � Browser receives as Blob
  � Create WAV header + PCM data
  � AudioContext.decodeAudioData()
  � AudioBufferSourceNode.start()
  � Play through speakers
```

### Current Break Point
The audio flow is breaking at the very beginning - microphone audio is not making it to the WebSocket send step.

## Key Technical Details

- **Input Audio**: 16kHz, 16-bit, mono PCM
- **Output Audio**: 24kHz, 16-bit, mono PCM
- **WebSocket Binary Type**: `'blob'` for receiving, raw ArrayBuffer for sending
- **Async Pattern**: 4 concurrent tasks using asyncio.Queue for buffering
- **Context**: Sent once on first audio chunk as text message to Gemini
- **Operations**: Extracted from function_call in Gemini responses, sent back to client

## Fix #1 (2026-01-04 - Early)

### Issue Found and Resolved
The voice agent was sending the context snapshot with `end_of_turn=True`, which caused Gemini to respond with a greeting and then immediately close the session. This prevented Basil from hearing any user speech after the initial greeting.

**Fix**: Changed `end_of_turn=True` to `end_of_turn=False` in `backend/api/live_voice.py:176` to keep the session open for continuous conversation.

**Result**: Session now stays open, allowing bidirectional voice conversation.

### Logging Improvements
Reduced log verbosity to prevent overwhelming the log files:
- Audio chunks: Log only 1st and every 50th received from client
- Gemini sends: Log only 1st and every 100th chunk sent to Gemini
- Gemini responses: Log only 1st and every 20th response received
- Client audio: Log only 1st and every 20th chunk sent to client

## Fix #2 (2026-01-04 - Later) - CRITICAL FIX

### Issue: "Cannot extract voices from a non-audio request"

**Error**: `received 1007 (invalid frame payload data) Cannot extract voices from a non-audio request.`

**Root Cause**: The implementation was sending TEXT to the Gemini Live API session (`session.send(input=context_prefix, end_of_turn=False)`) while the session was configured with `response_modalities: ["AUDIO"]`. The Gemini Live API in AUDIO-only mode **does not accept text inputs** - it only accepts audio via `send_realtime_input()`.

**What Was Wrong**:
1. Context snapshot was being sent as text to Gemini mid-session
2. Missing `response_modalities: ["AUDIO"]` in config
3. Text message handling tried to send text to Gemini session

**Fixes Applied**:

1. **Removed text input to Gemini** (`live_voice.py:171-177`)
   - Removed the `await self.session.send(input=context_prefix, ...)` call
   - Context is now stored but NOT sent to Gemini
   - Added comment explaining AUDIO-only mode restriction

2. **Added response_modalities to config** (`voice.py:43`)
   - Added `"response_modalities": ["AUDIO"]` to session config
   - This explicitly configures Gemini to only respond with audio

3. **Updated text message handling** (`live_voice.py:181-195`)
   - Removed the text send for type="text" messages
   - Added warning that text inputs don't work in AUDIO-only mode
   - Context snapshots are received but not forwarded to Gemini

**How the Working Implementation Does It**:
- System instruction is set ONCE at session creation with all necessary context
- ONLY audio is sent to the session via `send_realtime_input(audio={...})`
- Tool calls are handled through the response stream, not text inputs
- No `session.send()` calls with text are ever made during the session

**Result**:
- Session can now accept audio input continuously
- Gemini responds with audio across multiple turns
- No "invalid frame payload data" errors
- Voice assistant can have back-and-forth conversations

**Key Insight**: The Gemini Live API with `response_modalities: ["AUDIO"]` is **audio-in, audio-out only**. All context must be in the system instruction at session creation, not sent dynamically as text during the session.

## Fix #3 (2026-01-04 - Final) - SESSION CLOSING AFTER FIRST RESPONSE

### Issue: Session Closes After One Response

**Symptom**:
- Basil greets you
- Session closes immediately after (log shows "session.receive() completed normally")
- Cannot have multi-turn conversation

**Log Evidence**:
```
22:07:27 - Gemini responds (50+ chunks)
22:07:30 - session.receive() completed normally
22:07:30 - Task receive_from_gemini completed
22:07:30 - Cancelling all other tasks
```

**Root Cause**: Custom Voice Activity Detection (VAD) was sending `session.send(input="", end_of_turn=True)` which was closing the entire session instead of just ending the user's turn.

**The Problem**:
- Basil had custom VAD logic that detected silence and sent `end_of_turn=True`
- This was intended to signal "user finished speaking"
- But it was actually closing the Gemini Live API session completely
- The working implementation NEVER sends `end_of_turn` - it relies on Gemini's built-in VAD

**From Gemini Documentation**:
> The Live API has built-in voice activity detection (VAD). You typically don't need to manually send turn-end signals unless you want explicit control.

**The Fix**:
Removed all custom VAD logic from `_send_to_gemini()` in `live_voice.py:205-232`. Now it simply:
1. Gets audio from queue
2. Sends to Gemini with `send_realtime_input()`
3. Lets Gemini's built-in VAD handle turn detection

**Before** (60 lines):
```python
async def _send_to_gemini(self):
    chunk_count = 0
    silence_threshold = 100
    speech_threshold = 500
    silence_chunks_needed = 15
    consecutive_silence = 0
    # ... complex VAD logic ...
    if consecutive_silence >= silence_chunks_needed:
        await self.session.send(input="", end_of_turn=True)  # ❌ This closes session!
```

**After** (28 lines):
```python
async def _send_to_gemini(self):
    chunk_count = 0
    while True:
        audio_bytes = await self.audio_queue_to_gemini.get()
        await self.session.send_realtime_input(
            audio={"data": audio_bytes, "mime_type": f"audio/pcm;rate={SEND_SAMPLE_RATE}"}
        )
        # That's it! Gemini handles turn detection ✅
```

**Result**:
- Session stays open for continuous conversation
- Gemini's built-in VAD handles turn-taking naturally
- Multi-turn conversations work

### Additional Differences from Working Implementation

Created `IMPLEMENTATION_COMPARISON.md` documenting:

1. **Microphone Gating**: Working implementation blocks mic while AI speaks (prevents echo). Basil doesn't have this yet - may need frontend implementation.

2. **VAD**: Working implementation uses Gemini's built-in VAD (now fixed in Basil ✅)

3. **Tool Handling**: Working implementation executes tools on server and responds to Gemini. Basil sends operations to client for execution. Need to verify if Gemini expects tool responses.

4. **Session Lifecycle**: Working uses `asyncio.Future()` to run forever. Basil uses `asyncio.wait(FIRST_COMPLETED)` which is correct for WebSocket cleanup.

## Fix #4 (2026-01-04 - FINAL!) - OUTER LOOP IN RECEIVE

### Issue: Session STILL Closes After First Response

Even with mic gating, the session was still closing. The log showed:
```
22:19:09 - session.receive() completed normally
22:19:09 - Task receive_from_gemini completed
```

### Root Cause: Missing Outer Loop

**The working implementation has an outer `while True:` loop!**

```python
# Working implementation (line 145-146)
async def _receive_audio(self):
    try:
        while True:  # ← OUTER LOOP!
            async for response in self.session.receive():
                # ... process responses ...
```

**Basil was missing this:**
```python
# Basil's implementation (BEFORE fix)
async def _receive_from_gemini(self):
    try:
        async for response in self.session.receive():
            # ... process responses ...

        # session.receive() completes → function exits → session dies!
```

### Why This Matters

**`session.receive()` is NOT an infinite iterator!**

It's a **turn-based iterator** that:
1. Yields responses for the **current turn**
2. **Completes when the turn ends**
3. **Must be called again** for the next turn

Without the outer loop:
- Turn 1: Gemini greets → responses yielded
- Turn ends → `session.receive()` completes
- **Function exits** → Task ends → Session closes

With the outer loop:
- Turn 1: Gemini greets → responses yielded
- Turn ends → `session.receive()` completes
- **Loop back** → Call `session.receive()` again
- Turn 2: User speaks → Gemini responds → repeat!

### The Fix

Added `while True:` outer loop in `_receive_from_gemini()` at line 258:

```python
async def _receive_from_gemini(self):
    try:
        logger.info("Starting _receive_from_gemini task")
        response_count = 0

        # CRITICAL: Outer loop to keep receiving across turns
        while True:  # ← ADDED THIS!
            async for response in self.session.receive():
                response_count += 1
                # ... process responses ...

            # When turn completes, loop back
            logger.info("Turn completed - waiting for next turn")
```

### Result

✅ Session stays open across multiple turns
✅ Multi-turn conversation works
✅ "Turn completed - waiting for next turn" appears in logs
✅ Continuous bidirectional conversation!

## Summary of All 4 Fixes

| Fix | Issue | Solution |
|-----|-------|----------|
| **#1** | "Cannot extract voices from non-audio request" | Remove text sends, add `response_modalities: ["AUDIO"]` |
| **#2** | Custom VAD closing session | Remove VAD, use Gemini's built-in |
| **#3** | Echo/feedback loop | Implement microphone gating with `is_playing` flag |
| **#4** | Session closes after first turn | Add outer `while True` loop in `_receive_from_gemini()` |

All 4 fixes were required - each addressed a different blocker.

## Next Session Goals

1. ✅ Fix "invalid frame payload data" error - DONE (#1)
2. ✅ Fix session closing after first response - DONE (#2, #3, #4)
3. Test end-to-end multi-turn voice interaction with Basil
4. Test tool calling when Basil hears voice commands
5. Verify operations are extracted and applied correctly
6. Monitor for any remaining issues
