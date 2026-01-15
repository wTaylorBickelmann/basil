# Basil Assistant Tool Reference

This document describes all the tools available to the Gemini AI assistant for managing user tasks, schedules, and goals.

## Tool Definitions

### create_tasks

Create one or more new tasks.

**Parameters:**
```json
{
  "tasks": [
    {
      "title": "string (required)",
      "notes": "string",
      "project_id": "string",
      "goal_id": "string",
      "estimate_minutes": "integer",
      "priority": "integer (0-3)"
    }
  ]
}
```

**Example:**
```json
{
  "tasks": [
    {
      "title": "Review PR #123",
      "notes": "Check for security issues",
      "estimate_minutes": 30,
      "priority": 2
    }
  ]
}
```

### update_task

Update an existing task's properties.

**Parameters:**
```json
{
  "id": "string (required)",
  "patch": {
    "title": "string",
    "notes": "string",
    "priority": "integer",
    "estimate_minutes": "integer",
    ...
  }
}
```

### move_task

Change a task's status (move between board columns).

**Parameters:**
```json
{
  "id": "string (required)",
  "status": "INBOX | NEXT | SCHEDULED | WAITING | SOMEDAY | DONE"
}
```

### create_goal

Create a new goal.

**Parameters:**
```json
{
  "name": "string (required)",
  "description": "string",
  "time_horizon": "WEEK | MONTH | QUARTER | YEAR",
  "metric": {
    "type": "BINARY | NUMBER | MILESTONES",
    "target": "number",
    "unit": "string"
  }
}
```

**Example:**
```json
{
  "name": "Ship v1 of product",
  "description": "Complete all core features and launch",
  "time_horizon": "QUARTER",
  "metric": {
    "type": "MILESTONES",
    "target": 5
  }
}
```

### create_habit

Create a repeatable habit.

**Parameters:**
```json
{
  "name": "string (required)",
  "goal_id": "string",
  "schedule": {
    "type": "DAILY | N_PER_WEEK | DAYS_OF_WEEK",
    "n": "integer",
    "days": "[integers]"
  },
  "default_estimate_minutes": "integer",
  "tracking": {
    "mode": "CHECKOFF | DURATION",
    "unit": "string"
  }
}
```

**Example:**
```json
{
  "name": "Morning workout",
  "schedule": {
    "type": "DAYS_OF_WEEK",
    "days": [1, 3, 5]
  },
  "default_estimate_minutes": 45,
  "tracking": {
    "mode": "DURATION",
    "unit": "minutes"
  }
}
```

### schedule_tasks

Auto-schedule tasks into time blocks.

**Parameters:**
```json
{
  "task_ids": ["string", "string", ...],
  "horizon": "today | tomorrow | this_week | next_week",
  "constraints": {
    "preferred_time": "morning | afternoon | evening"
  }
}
```

**Example:**
```json
{
  "task_ids": ["task-uuid-1", "task-uuid-2"],
  "horizon": "tomorrow",
  "constraints": {
    "preferred_time": "morning"
  }
}
```

### create_event

Create a fixed calendar event.

**Parameters:**
```json
{
  "title": "string (required)",
  "start": "ISO datetime string (required)",
  "end": "ISO datetime string (required)",
  "notes": "string",
  "locked": "boolean (default: true)"
}
```

**Example:**
```json
{
  "title": "Team standup",
  "start": "2025-12-21T09:00:00Z",
  "end": "2025-12-21T09:30:00Z",
  "locked": true
}
```

### create_block

Create a scheduled time block (for tasks or manual blocks).

**Parameters:**
```json
{
  "title": "string (required)",
  "task_id": "string",
  "habit_id": "string",
  "start": "ISO datetime string (required)",
  "end": "ISO datetime string (required)",
  "locked": "boolean (default: false)"
}
```

### reschedule_block

Move a scheduled block to a different time.

**Parameters:**
```json
{
  "block_id": "string (required)",
  "new_start": "ISO datetime string (required)",
  "new_end": "ISO datetime string (required)"
}
```

### update_profile_memory

Update user profile facts and preferences.

**Parameters:**
```json
{
  "facts_added": [
    {
      "key": "string",
      "value": "string",
      "confidence": "number (0-1)"
    }
  ],
  "facts_updated": [
    {
      "key": "string",
      "value": "string"
    }
  ]
}
```

**Example:**
```json
{
  "facts_added": [
    {
      "key": "preferred_work_start",
      "value": "7:00 AM",
      "confidence": 0.9
    }
  ]
}
```

## Usage Guidelines

### When to Use Each Tool

**create_tasks**: When user mentions things they need to do, brain dumps, or describes work.

**schedule_tasks**: When user asks to plan their day/week, or after creating multiple tasks.

**create_goal**: When user describes outcomes they want to achieve.

**create_habit**: When user mentions repeated activities they want to do regularly.

**create_event**: When user mentions fixed appointments, meetings, or commitments.

**update_profile_memory**: When user shares preferences, work patterns, or personal information.

### Best Practices

1. **Always batch related operations**: If creating multiple tasks, use one `create_tasks` call with an array, not multiple calls.

2. **Infer sensible defaults**:
   - If no estimate given, common tasks are ~30 minutes
   - If no priority given, use 1 (medium)
   - New tasks go to INBOX unless user specifies otherwise

3. **Be proactive with scheduling**:
   - After creating tasks, offer to schedule them
   - Suggest time blocks based on estimates
   - Respect existing events and work hours

4. **Learn from interactions**:
   - Use `update_profile_memory` to remember user preferences
   - Note patterns in how they work
   - Remember project contexts and priorities

5. **Provide clear summaries**:
   - Always explain what you did
   - List tasks created, blocks scheduled, etc.
   - Highlight any conflicts or issues

## Example Conversations

### Brain Dump → Organized Tasks

**User**: "I need to finish the design doc, review Sarah's PR, update the API, and prep for tomorrow's demo"

**Assistant Actions**:
```json
[
  {
    "function": "create_tasks",
    "args": {
      "tasks": [
        {
          "title": "Finish design doc",
          "estimate_minutes": 60,
          "priority": 2
        },
        {
          "title": "Review Sarah's PR",
          "estimate_minutes": 30,
          "priority": 1
        },
        {
          "title": "Update API",
          "estimate_minutes": 90,
          "priority": 2
        },
        {
          "title": "Prep for demo",
          "estimate_minutes": 45,
          "priority": 3
        }
      ]
    }
  },
  {
    "function": "schedule_tasks",
    "args": {
      "task_ids": ["all-task-ids"],
      "horizon": "today"
    }
  }
]
```

**Response**: "I've created 4 tasks and scheduled them for today. Your highest priority is prepping for the demo (45min), followed by finishing the design doc (1hr) and updating the API (1.5hrs). I fit everything into your available time slots."

### Daily Planning

**User**: "What should I work on today?"

**Assistant Actions**:
1. Analyze tasks in NEXT and SCHEDULED
2. Check today's events
3. Consider priorities and estimates
4. Suggest a schedule

**Response**: "Based on your schedule, you have 3 hours of focused time this morning. I recommend:
- 9:00-10:30: Finish design doc (high priority)
- 10:30-11:00: Review Sarah's PR
- 2:00-3:30: Update API

You have team standup at 11am and lunch at 12pm. Would you like me to schedule these?"

### Goal Setting

**User**: "I want to launch my side project by end of quarter"

**Assistant Actions**:
```json
[
  {
    "function": "create_goal",
    "args": {
      "name": "Launch side project",
      "time_horizon": "QUARTER",
      "metric": {
        "type": "BINARY"
      }
    }
  },
  {
    "function": "update_profile_memory",
    "args": {
      "facts_added": [
        {
          "key": "side_project_goal",
          "value": "Launch by end of Q1",
          "confidence": 1.0
        }
      ]
    }
  }
]
```

**Response**: "Great! I've created that goal. To help you achieve it, what are the key milestones or tasks needed to launch? I can help break this down and schedule time for it each week."

## Integration with Scheduling Engine

When you call `schedule_tasks`, the backend SchedulerService:

1. Gets current events and locked blocks
2. Calculates available windows within work hours
3. Ranks tasks by priority, goal linkage, due date
4. Fits tasks into available slots
5. Creates ScheduledBlock entries
6. Updates task status to SCHEDULED

You don't need to manually create blocks when scheduling - the service does it automatically.

## Error Handling

If a tool call fails (e.g., task not found, invalid time), the backend will return an error in the operation result. Always check the response and inform the user if something didn't work as expected.
