# Voice Agent Debugging - Testing Plan

## Step 1: Verify Frontend File is Loaded

1. **Start the application**:
   ```bash
   ./start
   ```

2. **Open browser DevTools** (F12 or Cmd+Option+I on Mac)

3. **Check Console for Module Load**:
   - You should immediately see: `[VOICE] voice.ts module loaded at: [timestamp]`
   - If you DON'T see this, the file hasn't been reloaded

4. **Force Hard Refresh**:
   - **Mac**: Cmd+Shift+R
   - **Windows/Linux**: Ctrl+Shift+F5
   - Check console again for the module load message

5. **Verify Source Code** (DevTools > Sources tab):
   - Navigate to `frontend/src/lib/voice.ts`
   - Look for line 5: should see `console.log('[VOICE] voice.ts module loaded...')`
   - If this line doesn't exist, the browser has cached the old version

## Step 2: Test Voice Connection

1. **Click "Start Voice Session"** in the UI

2. **Grant Microphone Permission** when prompted

3. **Check Console Logs** - You should see in order:
   ```
   [VOICE] VoiceService constructor called
   [VOICE] Connect method called - voice.ts file loaded!
   [VOICE] Creating WebSocket connection to: ws://127.0.0.1:8000/voice/live
   [VOICE] WebSocket OPEN event fired
   [VOICE] WebSocket readyState: 1
   [VOICE] Sending test binary message...
   [VOICE] Test binary message sent (200 bytes)
   [VOICE] Sending context snapshot...
   [VOICE] Context snapshot sent
   [VOICE] About to call startAudioCapture()...
   [VOICE] Requesting microphone access...
   [VOICE] Microphone access granted
   [VOICE] Created AudioContext, state: running
   [VOICE] Created MediaStreamSource
   [VOICE] Created ScriptProcessorNode
   [VOICE] onaudioprocess callback fired! WS state: 1, WS.OPEN: 1
   [VOICE] Connecting audio nodes...
   [VOICE] Audio nodes connected
   [VOICE] Audio capture started successfully
   [VOICE] Sent 1 audio chunks to server (8192 bytes each)
   [VOICE] Sent 10 audio chunks to server (8192 bytes each)
   ...
   ```

4. **Check Backend Logs** - Terminal running the backend should show:
   ```
   LiveVoice: About to connect to Gemini...
   LiveVoice: Connected to Gemini session
   LiveVoice: Sent connection confirmation to client
   LiveVoice: Creating async tasks...
   LiveVoice: Created 4 tasks
   LiveVoice: Waiting for tasks...
   LiveVoice - INFO - Connected to Gemini. Start speaking!
   LiveVoice - INFO - Starting _receive_from_client task
   LiveVoice - INFO - Starting _send_to_gemini task
   LiveVoice - INFO - Starting _receive_from_gemini task
   LiveVoice - INFO - Starting _send_to_client task
   LiveVoice - INFO - Received message #1 from client - type: <class 'dict'>, keys: dict_keys([...])
   LiveVoice - INFO - Message data structure: [(...), (...), (...)]
   LiveVoice - INFO - >>> RECEIVED AUDIO: 200 bytes from client <<<
   LiveVoice - INFO - Received message #2 from client - type: <class 'dict'>, keys: dict_keys([...])
   ...
   ```

## Step 3: Diagnose Based on Results

### Scenario A: No Browser Console Logs at All
**Diagnosis**: File not loaded or cached
**Fix**:
1. Clear browser cache completely
2. Stop and restart the dev server
3. Try a different browser (Chrome, Firefox)
4. Check browser Console for any JavaScript errors

### Scenario B: Logs Stop at "About to call startAudioCapture()"
**Diagnosis**: `startAudioCapture()` is throwing an error
**Fix**:
1. Check for microphone permission errors in console
2. Try in HTTPS context (iOS requires HTTPS for getUserMedia)
3. Check if AudioContext is blocked by browser policy

### Scenario C: "onaudioprocess callback" Never Fires
**Diagnosis**: ScriptProcessorNode not working
**Fix**:
1. AudioContext might be suspended - need user interaction first
2. ScriptProcessorNode deprecated - need to switch to AudioWorklet
3. Safari-specific issue with audio processing

### Scenario D: Backend Receives Messages but Not "bytes" Key
**Diagnosis**: WebSocket binary frame not being sent correctly
**Fix**:
1. Check the message structure logged by backend
2. If keys show "text" instead of "bytes", the binary isn't being sent as binary
3. May need to use `ws.send()` differently or check WebSocket configuration

### Scenario E: Backend Never Receives Test Binary Message
**Diagnosis**: WebSocket connection issue
**Fix**:
1. Check CORS settings
2. Verify WebSocket accepts binary frames
3. Check if FastAPI WebSocket route is configured correctly

## Step 4: Collect Diagnostic Information

When you run the test, collect:

1. **Full browser console output** (copy all [VOICE] logs)
2. **Full backend terminal output** (copy all LiveVoice logs)
3. **Browser DevTools Network tab**:
   - Find the WebSocket connection (WS or ws://)
   - Click on it
   - Check "Messages" tab to see what's being sent/received

4. **Any errors** in browser console (red messages)

## Step 5: Report Results

After testing, provide:
- Which scenario (A-E) matches your situation
- Console logs from browser
- Terminal logs from backend
- Any error messages

This will allow precise diagnosis and fix of the issue.
