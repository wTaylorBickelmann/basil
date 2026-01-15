# Personal AI Scheduler PWA v1 Design Spec

## 1) Goals and non-goals

### Goals (v1)

* **Local-first task + schedule manager** that works offline (create/edit tasks/events/blocks).
* **Assistant-driven check-ins** (configurable times) that:
  * asks about goals + week progress
  * brain-dump → organized board
  * updates tomorrow/this week schedule (time blocking)
  * creates/updates goals + habits + tasks
* **"What should I do next?"** that uses current schedule + tasks + goals.
* **Three linked UIs**:
  * Board (Trello-style)
  * Week Calendar
  * Chat (push-to-talk + text)

### Non-goals (v1)

* Multi-device sync (phone ↔ laptop) **not required**
* External calendar integrations (Google/Apple/Outlook) **not in v1**
* Team/collaboration
* Fine-grained permission/confirmation flows (assistant can act freely)

---

## 2) Platform constraints to bake in

These directly affect voice + reminders:

* **iOS Web Push works for "Home Screen web apps"** (installed via "Add to Home Screen"), using Push API/Notifications API/Service Workers. ([WebKit](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/))
* **Background Sync API is not supported on iOS Safari**, so you can't rely on "sync later in the background." Sync has to happen while the app is open/foregrounded (or via user action). ([Can I Use](https://caniuse.com/background-sync))
* **SpeechRecognition is not available in iOS "web apps added to Home Screen" (PWA) in at least some Safari/WebKit configurations**. Plan for a fallback that records audio and transcribes on the server. ([WebKit Bugzilla](https://bugs.webkit.org/show_bug.cgi?id=225298))
* **"Notification Triggers" (true offline scheduled web notifications) isn't a viable plan** (Google stopped pursuing it). So time-based reminders should be done via **Web Push** + server scheduling. ([Chrome for Developers](https://developer.chrome.com/docs/web-platform/notification-triggers))
* **Audio capture in iOS PWA should use MediaRecorder + feature detection**, and expect Safari to produce MP4/AAC commonly. ([WebKit](https://webkit.org/blog/11353/mediarecorder-api/))

**Implication for v1:** offline edits are solid, but **offline reminders are not guaranteed**. Reminders will be "best effort" via push when network is available.

---

## 3) Architecture overview

### Components

1. **PWA Client (iOS + web)**
   * UI: Board / Calendar / Chat
   * Local database: IndexedDB (local-first)
   * Service worker: caching + push handling
   * Voice: MediaRecorder → upload audio to backend

2. **Python Backend (FastAPI)**
   * AI orchestration (Gemini + tool calls)
   * Speech-to-text endpoint
   * Push subscription registry
   * Notification scheduler (check-ins + upcoming blocks)
   * Optional: "shadow copy" of data for push scheduling + backup

### Source of truth (v1)

* **Client is canonical** (local DB).
* Server is a **shadow mirror** used for:
  * AI context (when online)
  * push scheduling
  * backup/export

Because you're single-user + single-device for v1, this keeps conflict logic simple.

---

## 4) Core data model

All objects share:
* `id: UUID`
* `created_at, updated_at: ISO timestamp`
* `deleted_at?: ISO timestamp` (tombstone for deletes)
* `rev: int` (local incrementing revision, helpful for debugging)

### Task
* `title: string`
* `notes: string`
* `status: enum` = `INBOX | NEXT | SCHEDULED | WAITING | SOMEDAY | DONE`
* `project_id?: UUID`
* `goal_id?: UUID`
* `habit_id?: UUID`
* `tags: string[]`
* `priority: 0..3` (0 low, 3 critical)
* `estimate_minutes?: int`
* `due_date?: date`
* `due_window?: { start: datetime, end: datetime }` (optional, for "sometime tomorrow afternoon")
* `energy?: enum` = `LOW | MED | HIGH` (optional v1)
* `last_scheduled_block_id?: UUID`

### Project
* `name: string`
* `color?: string`
* `sort_order: int`

### Goal (outcome-focused)
* `name: string`
* `description: string`
* `time_horizon?: enum` = `WEEK | MONTH | QUARTER | YEAR`
* `metric?: { type: enum(BINARY|NUMBER|MILESTONES), target?: number, unit?: string }`
* `active: bool`

### Habit (repeatable process)
* `name: string`
* `goal_id?: UUID`
* `schedule: { type: enum(DAILY|N_PER_WEEK|DAYS_OF_WEEK), n?: int, days?: int[] }`
* `default_estimate_minutes?: int`
* `preferred_time_windows?: [{start_time: "HH:MM", end_time: "HH:MM"}]` (optional v1)
* `tracking: { mode: enum(CHECKOFF|DURATION), unit?: string }`

### Event (fixed calendar item)
* `title: string`
* `notes?: string`
* `start: datetime`
* `end: datetime`
* `kind: enum` = `PERSONAL | WORK | OTHER`
* `locked: bool` (default true)

### ScheduledBlock (time block for tasks/habits)
* `title: string` (often derived from Task/Habit)
* `start: datetime`
* `end: datetime`
* `source: enum` = `TASK | HABIT | MANUAL`
* `task_id?: UUID`
* `habit_id?: UUID`
* `locked: bool` (default false for task blocks; true for manual if you want)
* `completed_at?: datetime`

### CheckIn
* `type: enum` = `MORNING | EVENING | WEEKLY`
* `scheduled_for: datetime`
* `completed_at?: datetime`
* `transcript: string` (raw)
* `summary: string` (assistant-generated)
* `extracted_updates: Operation[]` (see below)

### UserProfile (assistant memory, structured + notes)
* `timezone: string`
* `work_hours: { weekdays: {start, end}, weekend?: {start, end} }`
* `checkin_schedule: { morning?: time, evening?: time, weekly?: {day, time} }`
* `personal_facts: [{ key, value, confidence, updated_at }]`
* `preferences: { scheduling_style, focus_blocks, break_length, ... }`

---

## 5) Operations model (how assistant updates data)

Even though you want "no confirmation," you still want **safety via an audit trail**.

Define an **Operation** schema (append-only log):
* `op_id: UUID`
* `ts: datetime`
* `source: enum = USER_UI | ASSISTANT`
* `type: enum = UPSERT_TASK | DELETE_TASK | UPSERT_EVENT | ...`
* `payload: object`

Client behavior:
* Apply ops immediately.
* Persist ops to local DB.
* Maintain **Undo stack** (at least "undo last assistant turn").

Server behavior:
* Accept ops for mirroring + scheduling.
* Last-write-wins via `updated_at` (fine for v1).

---

## 6) Offline-first storage and sync

### Local storage (client)
* IndexedDB via a wrapper (Dexie is a common choice)
* Tables:
  * `tasks, projects, goals, habits, events, blocks, checkins, profile`
  * `oplog` (pending + applied ops)
  * `push_subscription` (if granted)

### Sync strategy (v1, simple + robust)

Because Background Sync isn't available on iOS Safari:

* Sync triggers:
  * on app launch
  * when the app becomes visible
  * when network comes online **while app is open**
  * after any assistant turn (since you'll be online anyway)
  * manual "Sync now" button in settings (for sanity/debug)

Sync algorithm:
1. Client keeps `last_server_ack_ts`.
2. On sync:
   * POST `/sync/push` with all local ops since last ack (or just push snapshot if you prefer simplest).
   * Server responds with `ack_ts` and any server-side housekeeping (e.g., cleared scheduled pushes).
3. Server uses mirrored data to schedule pushes.

**Note:** If you edit schedule offline, server won't know until you reconnect, so push reminders may be stale until the next sync. That's acceptable for v1.

---

## 7) Scheduling engine rules (deterministic, assistant-controlled)

You want the assistant to auto-schedule, but the *engine* should be consistent.

### Defaults (configurable in Settings)
* Work hours: **Weekdays 9:00–17:00**, Weekend off (editable)
* Block granularity: **15 minutes**
* Default task estimate if missing: **30 minutes**
* Buffers:
  * 5 min between blocks (optional)
  * lunch 12:00–13:00 (optional)

### Scheduling policy
* Events are fixed unless `locked=false`.
* ScheduledBlocks can be moved by the assistant.
* Auto-schedule prioritizes:
  1. Tasks linked to active goals
  2. Tasks due soon
  3. High priority
  4. Habits (if configured as time-blocked)

### Core algorithm (v1)

Given a target horizon (tomorrow / this week):
1. Build busy intervals from Events + locked blocks.
2. Determine available windows within work hours.
3. Create a ranked list of candidate tasks:
   * status in INBOX/NEXT
   * not DONE
   * (optional) not already scheduled
4. For each task:
   * pick a window that fits duration; if none, split into chunks (e.g., 2×30m)
   * create ScheduledBlock(s)
   * set task status → SCHEDULED

### Overload behavior

If there's not enough time:
* Move lowest-ranked tasks to SOMEDAY
* Or push them to later in week
* Always produce a "schedule summary" in chat ("I couldn't fit X; moved to SOMEDAY").

---

## 8) Assistant design

### Assistant "capabilities"

Assistant can:
* Create/update/delete tasks/projects/goals/habits
* Create/update/delete events and scheduled blocks
* Reschedule blocks
* Mark tasks/blocks complete
* Write check-in summaries
* Update user profile memory

### Assistant guardrails (without confirmations)

Even with "full access," include these *silent* guardrails:
* Always write changes as **Operation list**
* Always return a **human-readable summary** of what changed
* Keep an **Undo last assistant turn** action in UI

### Tool API (examples)

Your backend exposes tools to the LLM; the LLM returns tool calls; backend converts them to Operations.

Tools (minimum set):
* `create_tasks([{title, notes?, project?, goal?, estimate?}])`
* `update_task(id, patch)`
* `move_task(id, status)`
* `create_goal({name, metric?})`
* `create_habit({name, schedule, goal_id?})`
* `schedule_tasks({task_ids, horizon, constraints?})`
* `create_event({title, start, end, locked=true})`
* `create_block({task_id?, habit_id?, start, end, locked?})`
* `reschedule_block(block_id, new_start, new_end)`
* `log_checkin({type, transcript, summary, extracted_ops})`
* `update_profile_memory({facts_added, facts_updated})`

### Check-in scripts (default)

Configurable, but ship a good default.

**Morning**
* "What's the most important thing to move forward today?"
* "Any meetings or constraints I should know about?"
* "Energy level today (low/med/high)?"
* "Any goal you want to prioritize today?"

**Evening**
* "What did you get done today?"
* "What blocked you?"
* "What should I schedule for tomorrow?"
* "Any habit check-ins?"

**Weekly**
* "How did the week go vs your goals?"
* "What should change next week?"
* "Any new projects or goals?"

Assistant outputs:
* Updated tasks/goals/habits
* A proposed schedule for tomorrow/this week (and since v1 is auto-apply, it applies it)
* A short summary + next steps

---

## 9) Voice (push-to-talk) spec

### Client behavior
* UI: mic button (hold-to-record or tap-to-toggle; v1 can be tap-to-start, tap-to-stop)
* Use `MediaRecorder` if available; do **feature detection** and don't hardcode formats.
* Expect Safari often records MP4/AAC.

### Server behavior
* Endpoint: `POST /stt`
  * input: audio blob
  * output: `{ transcript, confidence? }`
* Then send transcript through same assistant flow as text.

### Why not Web Speech API for v1?

Even if Safari supports speech recognition in-browser, it may not work in installed Home Screen web apps.
So v1 should rely on "record + transcribe server-side" for reliability.

---

## 10) Notifications + reminders (PWA)

### Requirements
* Reminders for:
  * check-ins (at configured times)
  * scheduled blocks (at start time, optional "5 minutes before" later)

### Implementation
* Use **Web Push** for Home Screen PWA on iOS.
* Server stores:
  * push subscription
  * upcoming reminders derived from events/blocks + check-in schedule
* Server scheduler (APScheduler/Celery beat) enqueues pushes.

### Limitations to document in-product
* If you are offline or haven't synced recent offline edits, reminders may be late/stale.
* You must install the PWA to Home Screen for push support on iOS.
* Don't attempt "local scheduled notifications" via Notification Triggers; it's not a dependable cross-platform path.

---

## 11) UI spec

### Navigation
* Bottom tabs on mobile:
  1. **Board**
  2. **Calendar**
  3. **Assistant**
* On wide screens (desktop web): optional split layout:
  * left: board
  * center: week calendar
  * right: assistant

### Board view (Trello-style)
* Columns: `INBOX, NEXT, SCHEDULED, WAITING, SOMEDAY, DONE`
* Drag/drop:
  * Task → another column updates status
  * Task → calendar creates ScheduledBlock and moves status to SCHEDULED
* Quick capture:
  * "+" adds task to INBOX
  * mic → brain dump → assistant creates many tasks

### Calendar view (week)
* Displays:
  * Events (fixed)
  * ScheduledBlocks (task/habit blocks)
* Interactions:
  * Drag to move blocks
  * Resize to change duration
  * Tap empty slot → create manual block or event
  * Tap block → open details + mark done

### Assistant view (chat)
* Threaded conversation with:
  * text input
  * mic button
* Each assistant response includes:
  * natural language response
  * collapsible "Changes applied" list (created/updated tasks, blocks moved, etc.)
  * "Undo last assistant turn"

---

## 12) Backend API (FastAPI)

Minimal endpoints:

### Health / dev
* `GET /health`

### Data sync / mirror
* `POST /sync/push` → `{ops: Operation[], device_id}`
* `GET /sync/snapshot` → full snapshot (mainly for recovery)

### Assistant
* `POST /assistant/turn`
  * input: `{message, context_snapshot?, now, timezone}`
  * output: `{reply_text, ops: Operation[], summary, updated_profile?}`

### Speech to text
* `POST /stt` → `{transcript}`

### Push
* `POST /push/subscribe` (store subscription)
* `POST /push/unsubscribe`
* `POST /push/test`

---

## 13) Auth (personal-only, simple)

Because you're not shipping publicly:
* Use a single **shared secret** stored as an env var on the server.
* Client prompts once for the secret and stores it locally.
* All requests use `Authorization: Bearer <secret>`.

This keeps random internet traffic from hitting your endpoints without you building a full auth system.

---

## 14) Dev + deployment workflow (with `./start`)

### Repo layout
* `frontend/` (PWA)
* `backend/` (FastAPI)
* `scripts/start` (executable)

### `./start` should do
1. Start backend (uvicorn) on `https://localhost:...` for local testing
2. Start frontend dev server
3. Optionally start a public HTTPS tunnel for iPhone testing (recommended for realistic PWA/push tests)

**Note:** Service workers need HTTPS (except localhost). For iPhone testing, a tunnel is the smoothest path.

### Deployment (personal)
* Host backend on a small VPS
* Host frontend as static files (or same server)
* HTTPS via a standard cert
* Enable web push endpoints

---

## 15) Suggested build order (so you don't get stuck)

1. **Local DB + Board + Calendar** (no AI)
   * drag/drop, create/edit, time-blocking
2. **Assistant (text-only)** with tool ops + auto-apply + undo
3. **Check-in scheduling (in-app prompts first)** then **Web Push**
4. **Voice** (MediaRecorder → /stt → assistant)
5. Goals/Habits deeper logic + weekly review
