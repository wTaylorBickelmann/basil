# Starting Basil Manually

Since the `./start` script might be having issues, here's how to start everything step-by-step manually.

## Quick Answer to Your Questions

### Environment Variables:

1. **`GEMINI_API_KEY`** ✅ (You already have this set!)
   - This is your Google Gemini AI key
   - Used for: AI assistant responses, speech-to-text

2. **`AUTH_SECRET`** ⚠️ (Currently set to placeholder)
   - **Change this to any password you want**
   - Example: `my_basil_password` or `secretkey123`
   - You'll type this password when logging into the app
   - **Action needed**: Edit `backend/.env` and change line 2 to something like:
     ```
     AUTH_SECRET=my_basil_password
     ```

3. **`VAPID_*` keys** (Leave blank for now)
   - Only needed for push notifications
   - The app works fine without them
   - You can add these later if you want iOS notifications

## Step 1: Update Your AUTH_SECRET

```bash
cd backend
# Edit the .env file and change AUTH_SECRET to any password you want
nano .env  # or use your favorite editor
```

Change this line:
```
AUTH_SECRET=your_random_secret_here
```

To something like:
```
AUTH_SECRET=my_password_123
```

Save and exit.

## Step 2: Start Backend (Terminal 1)

Open a terminal and run:

```bash
cd ~/Documents/code_projects/basil/backend

# Create and activate virtual environment (first time only)
python3 -m venv venv
source venv/bin/activate

# Install dependencies (first time only)
pip install -r requirements.txt

# Generate SSL certs (first time only)
mkdir -p cert
openssl req -x509 -newkey rsa:4096 -nodes \
  -out cert/cert.pem -keyout cert/key.pem -days 365 \
  -subj "/C=US/ST=CA/L=SF/O=Basil/CN=localhost"

# Start the server
python main.py
```

**What you should see:**
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on https://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Leave this terminal running!**

## Step 3: Start Frontend (Terminal 2)

Open a **new** terminal window and run:

```bash
cd ~/Documents/code_projects/basil/frontend

# Install dependencies (first time only)
npm install

# Create .env file (first time only)
echo "VITE_API_URL=https://localhost:8000" > .env

# Start the dev server
npm run dev
```

**What you should see:**
```
  VITE v5.x.x  ready in 500 ms

  ➜  Local:   https://localhost:3000/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

**Leave this terminal running too!**

## Step 4: Open in Browser

1. Open your browser (Chrome, Safari, Firefox, etc.)

2. Go to: **https://localhost:3000**

3. You'll see a security warning about the SSL certificate:
   - **Chrome**: Click "Advanced" → "Proceed to localhost (unsafe)"
   - **Safari**: Click "Show Details" → "visit this website"
   - **Firefox**: Click "Advanced" → "Accept the Risk and Continue"

   This is normal! It's because we're using a self-signed certificate for local development.

4. You should now see the Basil login screen!

5. Enter your `AUTH_SECRET` (the password you set in step 1)
   - Example: `my_password_123`

6. Click "Continue"

7. You're in! 🎉

## What You Should See

After logging in, you'll see:

- **Bottom navigation**: Three tabs (Board, Calendar, Assistant)
- **Board view** (default): Six columns for organizing tasks
- Empty for now - ready for you to add tasks!

## Test It Out

### Test 1: Create a Task Manually
1. In the Board view, there's a text input at the top
2. Type: "Test task"
3. Click the "+" button
4. You should see the task appear in the "INBOX" column

### Test 2: Use the AI Assistant
1. Click "Assistant" in the bottom navigation
2. Type: "Create 3 tasks: buy groceries, call mom, finish report"
3. Click "Send"
4. Wait a few seconds for the AI to respond
5. It should create those tasks
6. Click "Board" to see them!

## Troubleshooting

### Backend won't start - "Address already in use"

```bash
# Kill any process using port 8000
lsof -ti:8000 | xargs kill -9

# Then try starting backend again
cd backend
source venv/bin/activate
python main.py
```

### Frontend won't start - "Port 3000 in use"

```bash
# Kill any process using port 3000
lsof -ti:3000 | xargs kill -9

# Then try starting frontend again
cd frontend
npm run dev
```

### "ModuleNotFoundError: No module named 'fastapi'"

You need to activate the virtual environment:
```bash
cd backend
source venv/bin/activate  # You should see (venv) in your prompt
python main.py
```

### Frontend shows "Failed to fetch" or connection errors

1. Make sure backend is running (check Terminal 1)
2. Visit https://localhost:8000/health in your browser
3. Accept the SSL certificate warning there too
4. Then try the frontend again

### "Unauthorized" error when logging in

The `AUTH_SECRET` in your `.env` file doesn't match what you typed.
- Check `backend/.env` file
- Make sure you typed the exact same password
- Passwords are case-sensitive!

## How to Stop

Press `Ctrl+C` in each terminal window to stop the servers.

## URLs Reference

- **Frontend (what you open)**: https://localhost:3000
- **Backend API**: https://localhost:8000
- **API Documentation**: https://localhost:8000/docs (FastAPI auto-generated docs)
- **Health Check**: https://localhost:8000/health

## What's Next?

Once you have it running:
- Create some tasks using the Board or Assistant
- Ask the Assistant: "Schedule my tasks for tomorrow"
- Check out the Calendar view to see your schedule
- Try the voice input (microphone button in Assistant)

See **QUICKSTART.md** for more detailed testing and iOS setup.
