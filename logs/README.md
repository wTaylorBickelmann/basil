# Voice Session Logs

This directory contains logs from voice agent sessions.

## Log Files

- **`voice_session.log`** - Backend voice session logs (overwrites on each new session)
  - Location: `backend/../logs/voice_session.log`
  - Format: Timestamped logs from the LiveVoice backend
  - Overwrites: Yes (each new voice session starts fresh)

## Accessing Frontend Logs

Frontend logs are stored in browser memory and can be accessed via the browser console:

### Method 1: Copy to Clipboard
```javascript
// In browser DevTools console
copy(getVoiceLogs())
```

### Method 2: Download as File
```javascript
// In browser DevTools console
downloadVoiceLogs()
```
This will download a file named `voice-logs-[timestamp].txt`

### Method 3: View in Console
```javascript
// In browser DevTools console
console.log(getVoiceLogs())
```

## Typical Session Flow

### Backend Log Pattern:
```
2026-01-04T... - LiveVoice - INFO - === Voice Session Started at 2026-01-04T... ===
2026-01-04T... - LiveVoice - INFO - Log file: /path/to/logs/voice_session.log
2026-01-04T... - LiveVoice - INFO - Connected to Gemini. Start speaking!
2026-01-04T... - LiveVoice - INFO - Starting _receive_from_client task
2026-01-04T... - LiveVoice - INFO - Starting _send_to_gemini task
2026-01-04T... - LiveVoice - INFO - Starting _receive_from_gemini task
2026-01-04T... - LiveVoice - INFO - Starting _send_to_client task
2026-01-04T... - LiveVoice - INFO - Received message #1 from client...
2026-01-04T... - LiveVoice - INFO - >>> RECEIVED AUDIO: 8192 bytes from client <<<
```

### Frontend Log Pattern:
```
[2026-01-04T...] [VOICE] voice.ts module loaded
[2026-01-04T...] [VOICE] VoiceService constructor called
[2026-01-04T...] [VOICE] Connect method called
[2026-01-04T...] [VOICE] WebSocket OPEN event fired
[2026-01-04T...] [VOICE] Requesting microphone access...
[2026-01-04T...] [VOICE] Microphone access granted
[2026-01-04T...] [VOICE] onaudioprocess callback fired!
[2026-01-04T...] [VOICE] Sent 10 audio chunks to server (8192 bytes each)
```

## Debugging Tips

1. **Check if audio is being sent:**
   - Frontend: Look for "Sent X audio chunks to server"
   - Backend: Look for ">>> RECEIVED AUDIO: X bytes from client <<<"

2. **Check if audio is being received:**
   - Backend: Look for "Sending audio response X"
   - Frontend: Look for "Received audio blob: X bytes"

3. **Check connection status:**
   - Frontend: Look for "WebSocket OPEN event fired" and "WebSocket readyState: 1"
   - Backend: Look for "Connected to Gemini" and all 4 tasks starting

4. **Common Issues:**
   - No "RECEIVED AUDIO" logs = WebSocket binary transmission problem
   - "onaudioprocess callback" never fires = ScriptProcessorNode issue
   - Audio received but no playback = AudioContext decode/playback issue

## Sharing Logs for Debugging

When reporting issues, please provide:

1. **Backend log**: Share the entire `voice_session.log` file
2. **Frontend log**: Run `downloadVoiceLogs()` in console and share the file
3. **Context**: Describe what you were doing when the issue occurred

This will help diagnose issues quickly and accurately.
