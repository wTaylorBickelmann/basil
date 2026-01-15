# Basil - Personal AI Scheduler PWA

A local-first, AI-powered task and schedule manager designed for iOS PWA with offline support.

## Features

- **Local-first architecture** with IndexedDB storage
- **AI assistant** (Gemini) for smart scheduling and task management
- **Three-view interface**: Board (Trello-style), Week Calendar, Chat
- **Voice input** with push-to-talk (MediaRecorder + server-side transcription)
- **Web Push notifications** for check-ins and reminders (iOS Home Screen PWA)
- **Offline-capable** with sync when online

## Quick Start

```bash
./start
```

This will:
1. Start the FastAPI backend on `https://localhost:8000`
2. Start the frontend dev server
3. (Optional) Start an HTTPS tunnel for iPhone testing

## Project Structure

```
basil/
├── frontend/          # PWA client
│   ├── src/
│   │   ├── components/
│   │   ├── lib/
│   │   └── styles/
│   ├── public/
│   └── package.json
├── backend/           # FastAPI server
│   ├── api/
│   ├── models/
│   ├── services/
│   └── requirements.txt
├── scripts/
│   └── start         # Development startup script
└── SPEC.md           # Full design specification
```

## Development

### Prerequisites

- Python 3.11+
- Node.js 18+
- A Gemini API key

### Environment Variables

Create a `.env` file in the `backend/` directory:

```
GEMINI_API_KEY=your_api_key_here
AUTH_SECRET=your_shared_secret
```

### Architecture

- **Client**: React PWA with Vite, Dexie (IndexedDB), Service Worker
- **Server**: FastAPI with SQLite (shadow mirror), APScheduler (push notifications)
- **AI**: Google Gemini with function calling for task management

## iOS PWA Installation

For full functionality (Web Push notifications):

1. Open the app in Safari on iOS
2. Tap the Share button
3. Select "Add to Home Screen"
4. Open from the Home Screen icon

## Limitations (v1)

- Single-user, single-device only
- No multi-device sync
- No external calendar integrations
- Offline reminders are best-effort (require sync)

## License

Personal use only.
