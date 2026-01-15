# Basil - Quick Start Guide

## Environment Variables Explained

### Required Variables

**`GEMINI_API_KEY`**
- **What it is**: Your API key for Google's Gemini AI
- **Where to get it**: https://makersuite.google.com/app/apikey
- **What it's for**: Powers the AI assistant that creates tasks, schedules, and responds to your queries
- **Example**: `AIzaSyD...` (looks like a random string starting with AIza)

**`AUTH_SECRET`**
- **What it is**: A password/secret that protects your app
- **Where to get it**: You make it up! Just pick any random string
- **What it's for**: When you open the app, you'll need to enter this to log in
- **Example**: `my_super_secret_password_123` or any random string
- **Tip**: You can generate one with: `openssl rand -base64 32`

### Optional Variables (Can Leave Empty for Now)

**`VAPID_PRIVATE_KEY` / `VAPID_PUBLIC_KEY` / `VAPID_CLAIMS_EMAIL`**
- **What they're for**: Push notifications on iOS (reminders for check-ins and tasks)
- **For v1**: You can leave these blank - the app will work fine without them
- **If you want push notifications later**: Run this command to generate keys:
  ```bash
  python3 -c "from pywebpush import webpush; print(webpush.generate_vapid_keys())"
  ```

## Step-by-Step Setup

### 1. Get Your Gemini API Key

1. Go to https://makersuite.google.com/app/apikey
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key (it starts with `AIza...`)

### 2. Set Up Environment File

```bash
cd backend
cp .env.example .env
```

Now edit `backend/.env`:

```env
# REQUIRED: Replace with your actual Gemini API key
GEMINI_API_KEY=AIzaSyD...YOUR_ACTUAL_KEY_HERE...

# REQUIRED: Pick any random password (you'll use this to log into the app)
AUTH_SECRET=pick_any_password_you_want

# OPTIONAL: Database location (default is fine)
DATABASE_URL=sqlite:///./basil.db

# OPTIONAL: Leave these blank for now (only needed for push notifications)
VAPID_PRIVATE_KEY=
VAPID_PUBLIC_KEY=
VAPID_CLAIMS_EMAIL=mailto:your_email@example.com
```

Save the file.

### 3. Manual Start (Easier for First Time)

Instead of using `./start`, let's start things manually to see what's happening:

#### Terminal 1 - Backend

```bash
cd backend

# Create virtual environment (first time only)
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install dependencies (first time only)
pip install -r requirements.txt

# Generate SSL certificates (first time only)
mkdir -p cert
openssl req -x509 -newkey rsa:4096 -nodes \
  -out cert/cert.pem -keyout cert/key.pem -days 365 \
  -subj "/C=US/ST=State/L=City/O=Basil/CN=localhost"

# Start the backend
python main.py
```

You should see:
```
INFO:     Started server process
INFO:     Uvicorn running on https://0.0.0.0:8000
```

#### Terminal 2 - Frontend

Open a new terminal window:

```bash
cd frontend

# Install dependencies (first time only)
npm install

# Create .env file
echo "VITE_API_URL=https://localhost:8000" > .env

# Start the frontend
npm run dev
```

You should see:
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   https://localhost:3000/
  ➜  Network: use --host to expose
```

### 4. Open the App

1. Open your browser to: **https://localhost:3000**

2. You'll see an SSL warning (this is normal for local development):
   - Click "Advanced"
   - Click "Proceed to localhost" or "Accept the Risk and Continue"

3. You'll see the Basil login screen:
   - Enter the `AUTH_SECRET` password you set in `.env`
   - Click "Continue"

4. You're in! You should see the Board view with empty task columns.

## Testing It Works

### Test 1: Create a Task
1. In the Board view, type a task in the text box at the top
2. Click the "+" button
3. You should see the task appear in the INBOX column

### Test 2: Drag and Drop
1. Click and drag the task card to the NEXT column
2. It should move

### Test 3: AI Assistant
1. Click "Assistant" in the bottom navigation
2. Type: "Create 3 tasks: review code, write docs, fix bug"
3. Click "Send"
4. The assistant should respond and create those tasks
5. Click "Board" to see them

### Test 4: Voice (Optional)
1. In Assistant view, click the microphone button
2. Allow microphone access
3. Speak something like "Schedule my tasks for tomorrow"
4. Click the microphone again to stop
5. It should transcribe and process your request

## Troubleshooting

### "Port already in use" error

```bash
# Kill processes on ports 8000 and 3000
lsof -ti:8000 | xargs kill -9
lsof -ti:3000 | xargs kill -9
```

### "ModuleNotFoundError" in Python

Make sure you activated the virtual environment:
```bash
cd backend
source venv/bin/activate  # You should see (venv) in your prompt
pip install -r requirements.txt
```

### "Cannot find module" in npm

```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Backend starts but frontend can't connect

1. Make sure both servers are running (check both terminal windows)
2. Check `frontend/.env` has: `VITE_API_URL=https://localhost:8000`
3. Make sure you accepted the SSL certificate at https://localhost:8000/health first

### "Unauthorized" error

- Double-check the `AUTH_SECRET` in `backend/.env` matches what you're typing in the login screen
- The secret is case-sensitive

## What URLs to Use

- **Backend API**: https://localhost:8000
  - Health check: https://localhost:8000/health
  - API docs: https://localhost:8000/docs (FastAPI auto-generated)

- **Frontend App**: https://localhost:3000
  - This is what you open in your browser

## Next Steps

Once you have it running:

1. **Create some tasks** - Use the Board view or ask the Assistant
2. **Try scheduling** - Ask: "Schedule my tasks for today"
3. **Check the calendar** - Click Calendar to see your schedule
4. **Explore features** - Drag tasks, set priorities, add notes

## For iOS Testing (Later)

To test on your iPhone:

1. Find your computer's local IP:
   ```bash
   ifconfig | grep "inet " | grep -v 127.0.0.1
   ```

2. Update `frontend/.env`:
   ```
   VITE_API_URL=https://YOUR_IP:8000
   ```

3. Restart frontend server

4. On iPhone Safari, go to: `https://YOUR_IP:3000`
   - Tap "Add to Home Screen"
   - Open from home screen for full PWA experience

## Stop the Servers

Press `Ctrl+C` in each terminal window to stop the servers.
