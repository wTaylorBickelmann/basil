# Setup Guide

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **A Gemini API key** (get one at https://makersuite.google.com/app/apikey)

## Quick Start

1. **Clone the repository** (if you haven't already)

2. **Set up environment variables**

   Create `backend/.env`:
   ```bash
   cp backend/.env.example backend/.env
   ```

   Edit `backend/.env` and add your keys:
   ```
   GEMINI_API_KEY=your_actual_api_key_here
   AUTH_SECRET=any_random_string_you_choose
   ```

3. **Run the start script**

   ```bash
   ./start
   ```

   This will:
   - Install all dependencies
   - Generate SSL certificates for local HTTPS
   - Start both backend and frontend servers
   - Open the app at `https://localhost:3000`

4. **First-time login**

   When you open the app, you'll be prompted for the authentication secret.
   Enter the value you set for `AUTH_SECRET` in your `.env` file.

## Manual Setup

If you prefer to run things manually:

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Generate SSL certs
mkdir -p cert
openssl req -x509 -newkey rsa:4096 -nodes -out cert/cert.pem -keyout cert/key.pem -days 365

# Run server
python main.py
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Testing on iPhone

For full PWA functionality (including Web Push notifications), you need to test on an actual iOS device:

1. **Expose local server via tunnel** (optional but recommended)

   Use a tool like ngrok or localtunnel:
   ```bash
   npx localtunnel --port 3000 --subdomain basil-dev
   ```

2. **Or connect to same WiFi**

   Find your computer's local IP address and update `frontend/.env`:
   ```
   VITE_API_URL=https://192.168.1.XXX:8000
   ```

3. **Install on iPhone**

   - Open Safari on iPhone
   - Navigate to your app URL
   - Tap the Share button
   - Select "Add to Home Screen"
   - Open from the Home Screen icon

## Troubleshooting

### SSL Certificate Warnings

This is normal for local development with self-signed certificates. In your browser:
- Click "Advanced"
- Click "Proceed to localhost" (or similar)

### Port Already in Use

If ports 8000 or 3000 are in use:
```bash
# Kill existing processes
lsof -ti:8000 | xargs kill -9
lsof -ti:3000 | xargs kill -9
```

### Database Issues

If you need to reset the database:
```bash
rm backend/basil.db
```

The database will be recreated on next startup.

## Next Steps

Once running:

1. **Create your first task** in the Board view
2. **Try the Assistant** - ask it to "schedule my tasks for tomorrow"
3. **Enable notifications** (iOS only, requires Home Screen install)
4. **Set up check-ins** in Settings (coming soon)

## Development

### Backend Structure

- `backend/models/` - SQLAlchemy models
- `backend/api/` - FastAPI route handlers
- `backend/services/` - Business logic (AI, scheduling, STT)
- `backend/main.py` - App entry point

### Frontend Structure

- `frontend/src/components/` - React components
- `frontend/src/lib/` - Database, API client, sync logic
- `frontend/src/styles/` - CSS files

### Making Changes

Both servers support hot-reload:
- Backend: Edit Python files and uvicorn will reload
- Frontend: Edit React/TS files and Vite will hot-reload

## Production Deployment

See `SPEC.md` section 14 for deployment guidance.

For a personal deployment:
- Use a small VPS (DigitalOcean, Linode, etc.)
- Set up proper SSL with Let's Encrypt
- Use a process manager like systemd or supervisord
- Host frontend as static files (via nginx)
