# Logging Setup Complete ✅

I've set up comprehensive logging for your voice agent debugging sessions.

## What Changed

### Backend (`backend/api/live_voice.py`)
- ✅ File-based logging to `logs/voice_session.log`
- ✅ Log file **overwrites** on each new session (fresh start every time)
- ✅ Dual output: both file AND console
- ✅ Timestamps on every log entry
- ✅ Session start banner with timestamp and log file location

### Frontend (`frontend/src/lib/voice.ts`)
- ✅ Centralized `voiceLog()` function
- ✅ All logs stored in memory (last 500 entries)
- ✅ Export functions available in browser console:
  - `getVoiceLogs()` - Returns all logs as string
  - `downloadVoiceLogs()` - Downloads logs as text file
- ✅ Timestamps on every log entry

## How to Use

### 1. Start a Voice Session

```bash
./start
```

### 2. After Testing, Collect Logs

**Backend Log:**
```bash
# Log file location (printed at session start)
cat logs/voice_session.log
```

Or just grab the file at: `logs/voice_session.log`

**Frontend Log:**
```javascript
// In browser DevTools console (F12 or Cmd+Option+I)
downloadVoiceLogs()
```

This downloads a file like `voice-logs-2026-01-04T12:30:45.678Z.txt`

### 3. Share Both Files

Send me:
1. `logs/voice_session.log` (backend)
2. `voice-logs-[timestamp].txt` (frontend)

## What to Look For

### ✅ Everything Working
```
Backend: >>> RECEIVED AUDIO: 8192 bytes from client <<<
Frontend: [VOICE] Sent 10 audio chunks to server (8192 bytes each)
```

### ❌ Audio Not Being Sent
```
Frontend: [VOICE] Sent 10 audio chunks to server
Backend: (no "RECEIVED AUDIO" messages)
```
This means WebSocket binary data isn't arriving.

### ❌ Microphone Not Working
```
Frontend: [VOICE] About to call startAudioCapture()
Frontend: (no "Microphone access granted" message)
```
This means getUserMedia failed or permission denied.

### ❌ ScriptProcessorNode Not Firing
```
Frontend: [VOICE] Created ScriptProcessorNode
Frontend: (no "onaudioprocess callback fired!" message)
```
This means the audio processing callback never executed.

## Next Steps

1. **Run a test session** with the voice agent
2. **Speak into the microphone** for 5-10 seconds
3. **Download both logs** (backend file + frontend download)
4. **Share them with me** for analysis

The detailed logging will show exactly where the audio pipeline is breaking.

## Pro Tips

- The backend log file is at the **root `/logs/` directory** (not in `backend/`)
- Frontend logs are **only in memory** - download them before closing the browser
- Each new voice session **overwrites** the backend log (fresh start)
- You can run `getVoiceLogs()` in console anytime to see current logs
