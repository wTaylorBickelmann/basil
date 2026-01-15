# Implementation Comparison: Working vs Basil

## Issue in Logs

From `logs/voice_session.log` at 22:07:30:
```
_receive_from_gemini: session.receive() completed normally
```

This happens only 3 seconds after Gemini starts responding. The session is closing prematurely.

## Critical Differences

### 1. Microphone Gating (MISSING IN BASIL) ⚠️

**Working Implementation Has This:**
```python
self.is_playing = asyncio.Event()

async def _listen_audio(self):
    while True:
        # CRITICAL: Don't send mic audio while AI is speaking
        if self.is_playing.is_set():
            await asyncio.sleep(0.01)
            continue

        data, _ = await asyncio.to_thread(self.mic_stream.read, CHUNK_SIZE)
        await self.audio_queue_mic.put({
            "data": bytes(data),
            "mime_type": f"audio/pcm;rate={SEND_SAMPLE_RATE}"
        })

async def _play_audio(self):
    while True:
        bytestream = await self.audio_queue_output.get()
        self.is_playing.set()  # Block mic input
        try:
            await asyncio.to_thread(self.spk_stream.write, bytestream)
        finally:
            self.is_playing.clear()  # Unblock mic input
```

**Why This Matters:**
- Prevents echo/feedback loops
- Prevents Gemini from hearing itself speak through the mic
- Prevents accidental turn interruptions
- Allows natural turn-taking

**Basil Doesn't Have This:**
- Browser mic keeps sending audio even while Basil is speaking
- Gemini may hear its own voice through the browser speakers -> mic
- This can cause interruptions or confuse the turn-taking system

---

### 2. Voice Activity Detection (VAD) - DIFFERENT APPROACH 🔴

**Working Implementation:**
```python
# NO custom VAD!
# Just continuously sends audio, lets Gemini handle turn detection naturally
while True:
    msg = await self.audio_queue_mic.get()
    await self.session.send_realtime_input(audio=msg)
    # That's it - no end_of_turn signals!
```

**Basil's Implementation:**
```python
# Custom VAD that EXPLICITLY sends end_of_turn
if consecutive_silence >= silence_chunks_needed:
    if last_turn_end_time is None or (current_time - last_turn_end_time) > 2.0:
        logger.info(f"Detected silence after speech - signaling end of turn")
        await self.session.send(input="", end_of_turn=True)  # ⚠️ PROBLEM!
        last_turn_end_time = current_time
        consecutive_silence = 0
        has_detected_speech = False
```

**The Issue:**
- Basil's VAD might be too aggressive
- Sending `end_of_turn=True` might be closing the session instead of just ending the turn
- The working implementation NEVER sends `end_of_turn=True` - it lets Gemini decide

**From Gemini Docs:**
> The Live API has built-in voice activity detection (VAD). You typically don't need to
> manually send turn-end signals unless you want explicit control.

---

### 3. Tool Call Handling - DIFFERENT ARCHITECTURE

**Working Implementation:**
```python
# Dedicated task for tool calls
async def _run_tool_calls(self):
    while True:
        tool_call = await self.tool_call_queue.get()
        for fc in tool_call.function_calls:
            fun = self.functions[fc.name]
            called = fun(**fc.args)

            if inspect.iscoroutine(called):
                result = await called
                result = self._wrap_function_result(fc, result)
                await self.session.send_tool_response(function_responses=[result])
```

**Basil's Implementation:**
```python
# Inline in _receive_from_gemini
ops = extract_operations_from_response(response)
if ops:
    # Send to client, let CLIENT execute them
    await self.websocket.send_json({
        "type": "operations",
        "operations": ops
    })
```

**Key Difference:**
- Working: Server executes tool calls and sends results back to Gemini
- Basil: Extracts operations and sends to browser, doesn't respond to Gemini

**This Could Be a Problem:**
- If Gemini is waiting for a tool response and doesn't get one, it might close the session
- Need to verify if your operations are being sent back to Gemini properly

---

### 4. Session Lifecycle

**Working Implementation:**
```python
async with (
    self.client.aio.live.connect(model=self.model, config=config) as session,
    asyncio.TaskGroup() as tg
):
    self.session = session
    # Create tasks...
    tg.create_task(self._listen_audio())
    tg.create_task(self._send_realtime())
    tg.create_task(self._receive_audio())
    tg.create_task(self._play_audio())

    # Run forever
    await asyncio.Future()  # Never completes - runs until interrupt
```

**Basil's Implementation:**
```python
async with self.client.aio.live.connect(model=self.model, config=config) as session:
    self.session = session

    tasks = [
        asyncio.create_task(self._receive_from_client(), name="receive_from_client"),
        asyncio.create_task(self._send_to_gemini(), name="send_to_gemini"),
        asyncio.create_task(self._receive_from_gemini(), name="receive_from_gemini"),
        asyncio.create_task(self._send_to_client(), name="send_to_client"),
    ]

    # Wait for FIRST task to complete
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

    # Cancel remaining tasks
    for task in pending:
        task.cancel()
```

**The Difference:**
- Working: Uses `asyncio.Future()` that never completes - runs indefinitely
- Basil: Returns when **any** task completes

**Why Basil's Approach is Correct:**
- In a WebSocket context, you want to exit when the client disconnects
- If `_receive_from_gemini` completes (session closes), you should clean up

**But the problem is:** `_receive_from_gemini` shouldn't complete during normal conversation!

---

## 🔍 Why Is Basil's Session Closing?

From the log, `session.receive()` completes normally after just one response cycle. Possible causes:

### Theory 1: VAD Ending the Session
Your custom VAD sends:
```python
await self.session.send(input="", end_of_turn=True)
```

**Hypothesis:** This might be closing the entire session instead of just ending the user's turn.

**Test:** Try removing the VAD completely and see if the session stays open.

### Theory 2: Echo/Feedback Loop
Without mic gating:
- Basil speaks through browser speakers
- Browser mic picks up Basil's voice
- Audio sent back to Gemini
- Gemini interprets this as user interruption
- Session gets confused and closes

**Test:** Try implementing mic gating in the frontend.

### Theory 3: Tool Response Missing
If Gemini calls a tool and never receives a response, it might timeout/close.

**Test:** Check if Gemini is making tool calls that aren't being responded to.

---

## 🎯 Recommended Fixes (Priority Order)

### Fix #1: Remove Custom VAD (HIGHEST PRIORITY)
The working implementation doesn't use custom VAD. Try this first.

**Change in `_send_to_gemini()`:**
```python
async def _send_to_gemini(self):
    try:
        logger.info("Starting _send_to_gemini task")
        chunk_count = 0

        while True:
            audio_bytes = await self.audio_queue_to_gemini.get()
            chunk_count += 1

            if chunk_count == 1 or chunk_count % 100 == 0:
                logger.info(f"Sent {chunk_count} audio chunks to Gemini")

            # Just send audio - let Gemini handle turn detection
            await self.session.send_realtime_input(
                audio={"data": audio_bytes, "mime_type": f"audio/pcm;rate={SEND_SAMPLE_RATE}"}
            )
            # NO VAD - NO end_of_turn signals!
```

Remove all the VAD logic (lines 213-260).

### Fix #2: Implement Mic Gating in Frontend
Add logic to stop sending mic audio while Basil is speaking.

**In `frontend/src/lib/voice.ts`:**
```typescript
private isPlaying = false;

private startAudioCapture() {
  // ... existing setup ...

  scriptNode.onaudioprocess = (event) => {
    // Don't send audio while playing response
    if (this.isPlaying) {
      return;
    }

    // ... rest of audio processing ...
  };
}

private async playAudioChunk(pcmData: ArrayBuffer) {
  this.isPlaying = true;
  try {
    // ... play audio ...
  } finally {
    this.isPlaying = false;
  }
}
```

### Fix #3: Verify Tool Response Handling
Ensure tool calls are being responded to properly. The working implementation sends tool responses back to Gemini:

```python
await self.session.send_tool_response(function_responses=[result])
```

Check if Basil needs to do this too.

---

## Summary Table

| Feature | Working Implementation | Basil | Impact |
|---------|----------------------|-------|---------|
| Mic Gating | ✅ Yes | ❌ No | Could cause echo/interruptions |
| Custom VAD | ❌ No (uses Gemini's) | ✅ Yes | **Likely causing session to close** |
| Tool Execution | On server | On client | May need server response to Gemini |
| Session Lifecycle | Infinite (Future) | First-completed | Correct for WebSocket |
| Audio Flow | Local (sounddevice) | Remote (WebSocket) | Architecture difference |

---

## Next Steps

1. **Try Fix #1 first** - Remove custom VAD, let Gemini handle turn detection
2. If that works but causes interruption issues, **add Fix #2** - Mic gating
3. If sessions still close unexpectedly, **investigate Fix #3** - Tool response handling

The most likely culprit is the custom VAD sending `end_of_turn=True`.
